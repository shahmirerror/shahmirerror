"""Refresh the profile's contribution cards from aggregate GitHub GraphQL data."""
from __future__ import annotations

import argparse
from datetime import datetime, timedelta, timezone
import html
import hashlib
import json
import os
from pathlib import Path
import re
from string import Template
import sys
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
PKT = timezone(timedelta(hours=5), "Asia/Karachi")
QUERY = """query ProfileActivity($login: String!) {
  user(login: $login) {
    repositories(privacy: PUBLIC, isFork: false, ownerAffiliations: [OWNER]) { totalCount }
    contributionsCollection {
      startedAt endedAt restrictedContributionsCount
      contributionCalendar { totalContributions }
    }
  }
}"""
MARKERS = re.compile(r"(<!-- ACTIVITY:START -->\n).*?(\n<!-- ACTIVITY:END -->)", re.S)


def timestamp(value):
    parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if parsed.tzinfo is None:
        raise ValueError("GitHub timestamps must include a timezone")
    return parsed


def number(value):
    if type(value) is not int or value < 0:
        raise ValueError("GitHub contribution/repository counts must be nonnegative integers")
    return value


def snapshot(payload, username, checked_at):
    if not re.fullmatch(r"[A-Za-z0-9-]{1,39}", username):
        raise ValueError("Invalid GitHub username")
    if payload.get("errors"):
        raise ValueError("GitHub returned GraphQL errors; keeping the last successful snapshot")
    user = payload["data"]["user"]
    activity = user["contributionsCollection"]
    total = number(activity["contributionCalendar"]["totalContributions"])
    restricted = number(activity["restrictedContributionsCount"])
    repositories = number(user["repositories"]["totalCount"])
    if restricted > total:
        raise ValueError("Restricted contributions cannot exceed the calendar total")
    start, end = timestamp(activity["startedAt"]), timestamp(activity["endedAt"])
    if start >= end:
        raise ValueError("Invalid contribution reporting period")
    if checked_at.tzinfo is None:
        raise ValueError("Refresh timestamp must include a timezone")
    return {"username": username, "total": total, "restricted": restricted,
            "visible": total-restricted, "public_repositories": repositories,
            "period_start": start.isoformat(), "period_end": end.isoformat(),
            "checked_at": checked_at.astimezone(timezone.utc).isoformat()}


def fetch(username, token):
    if not token:
        raise ValueError("Set GH_TOKEN or GITHUB_TOKEN; no credential is stored in the repository")
    request = urllib.request.Request("https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": username}}).encode(),
        headers={"Authorization": "Bearer "+token, "Content-Type": "application/json",
                 "User-Agent": "shahmirerror-profile-activity", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return json.load(response)
    except urllib.error.HTTPError as exc:
        raise ValueError(f"GitHub request failed with HTTP {exc.code}; previous snapshot retained") from None
    except urllib.error.URLError as exc:
        raise ValueError("GitHub request failed; previous snapshot retained") from exc


def date_label(value):
    return value.strftime("%d %b %Y").lstrip("0")


def render(data, root):
    checked = timestamp(data["checked_at"]).astimezone(PKT)
    start, end = (timestamp(data[k]).astimezone(PKT) for k in ("period_start", "period_end"))
    total, restricted, visible, repositories = (data[k] for k in ("total", "restricted", "visible", "public_repositories"))
    ratio = restricted/total if total else 0
    period = f"{date_label(start)}–{date_label(end)}"
    updated = checked.strftime("%d %b %Y %H:%M PKT").lstrip("0")
    description = (f"Updated {updated}. {total:,} total contributions: {restricted:,} restricted "
                   f"and {visible:,} visible to the refresh token. {repositories:,} public repositories excluding forks. "
                   f"GitHub reporting period: {period} (Asia/Karachi). Not lifetime commit totals.")
    values = {"username": data["username"], "description": html.escape(description), "total": f"{total:,}",
              "restricted": f"{restricted:,}", "visible": f"{visible:,}",
              "repositories": f"{repositories:,}", "updated": "Updated · "+updated,
              "restricted_width": f"{808*ratio:.3f}", "restricted_percent": f"{ratio*100:.1f}",
              "badge": "Private contributions included" if restricted else "Private counts not reported",
              "total_font_size": "90" if len(f"{total:,}") <= 6 else "72" if len(f"{total:,}") <= 9 else "58"}
    outputs = {}
    for theme in ("light", "dark"):
        name = f"github-activity-{theme}.svg"
        outputs["assets/"+name] = Template((root/"templates"/name).read_text(encoding="utf-8")).substitute(values)
    # GitHub/browser image proxies can keep an older SVG under the same URL.
    # Change the URL when its rendered content changes, for both picture sources
    # as well as the fallback image; unchanged content keeps a stable URL.
    images = {theme: "./assets/github-activity-"+theme+".svg?v="+
              hashlib.sha256(outputs["assets/github-activity-"+theme+".svg"].encode()).hexdigest()[:16]
              for theme in ("light", "dark")}
    user = data["username"]
    block = f'''<a href="https://github.com/{user}?tab=overview">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="{images['dark']}">
    <source media="(prefers-color-scheme: light)" srcset="{images['light']}">
    <img src="{images['light']}" width="880" alt="{html.escape(description, quote=True)}">
  </picture>
</a>

<sub>Auto-refresh: hourly, subject to GitHub Actions availability. Last successful refresh: {updated}. GitHub reporting period: {period} (Asia/Karachi). Private/restricted counts are anonymized; visible counts reflect the refresh token's access. These are contributions, not lifetime commits.</sub>

[Explore the live contribution calendar ↗](https://github.com/{user}?tab=overview) · [Refresh details](docs/activity-refresh.md)'''
    readme = (root/"README.md").read_text(encoding="utf-8")
    if len(MARKERS.findall(readme)) != 1:
        raise ValueError("README must contain exactly one activity marker pair")
    outputs["README.md"] = MARKERS.sub(lambda m: m[1]+block+m[2], readme)
    outputs["assets/github-activity.json"] = json.dumps(data, indent=2)+"\n"
    return outputs


def update(root, payload, username="shahmirerror", checked_at=None):
    data = snapshot(payload, username, checked_at or datetime.now(timezone.utc))
    # Validate and render every output before writing anything. API/schema failures
    # leave the last successful public snapshot intact rather than zeroing it.
    outputs = render(data, root)
    for relative, content in outputs.items():
        (root/relative).write_text(content, encoding="utf-8")
    return data


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--username", default="shahmirerror")
    args = parser.parse_args()
    try:
        data = update(ROOT, fetch(args.username, os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")), args.username)
    except (ValueError, KeyError, TypeError, OSError) as exc:
        print(f"Activity refresh failed: {exc}", file=sys.stderr)
        return 1
    print(f"Refreshed @{data['username']}: {data['total']:,} contributions, {data['public_repositories']} public non-fork repositories")
    return 0


if __name__ == "__main__":
    sys.exit(main())
