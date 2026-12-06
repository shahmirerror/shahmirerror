# Automatic contribution overview

The profile cards are generated from aggregate GitHub GraphQL data, not hand-edited counts.
An external **Codex scheduled task** runs the updater every hour at minute 17, in Asia/Karachi.
It uses the connected GitHub account to commit the generated files directly to `main`.
It does not use GitHub Actions runners, so the Actions billing restriction does not prevent
this refresh route. No new hosting account, personal token or repository secret is required.

The task is managed in Codex/ChatGPT's Scheduled tasks, not the repository's Actions tab.
It uses that service's task execution and connected GitHub access, so those must remain
available. An enabled schedule is not a guarantee of uninterrupted or exact real-time delivery.
Check the task's recorded runs if the displayed refresh time becomes stale. Pause the task
there to stop updates. No task identifier or private task URL is published in this repository.

Each successful run refreshes both themed SVGs, the managed README activity block, accessible
alt text, reporting dates and `assets/github-activity.json`. The displayed last-success time
uses Asia/Karachi (UTC+05:00). The last successful snapshot remains if the API or schema fails;
a failure is reported in the scheduled task rather than replaced with invented zeroes.
Professional details and header assets are outside the generator's managed block.
Each card reference includes a version derived from its SVG content, including both
`picture` sources and the fallback image. Changed contents get new URLs instead of reusing
an image cached from an older snapshot.

## What the numbers mean

- **Total:** `contributionCalendar.totalContributions` for GitHub's returned reporting window.
- **Private / restricted:** `restrictedContributionsCount`, anonymized contributions GitHub
  reports as restricted to the refresh token. This depends on the account's private-count
  sharing setting and token access. Zero means none reported, not proof of no private work.
- **Visible:** total minus restricted. This is visibility to the token, not an unconditional
  public/private classification. A connected account can have different access from an
  Actions repository token, so the split can differ between refresh methods.
- **Public repositories:** owned public repositories, excluding forks, from the API connection's
  total count; no first-page-only counting or hard-coded repository list.

These are contributions, **not lifetime commits**. GitHub decides what qualifies and when
activity appears; totals can also decrease when GitHub recalculates them. The reporting
window comes from the response. No private repository names or commit messages are requested
or stored. Only aggregate counters and timestamps are committed.

## External task's write scope

The task starts from a fresh checkout of this repository's current `main`, runs the existing
updater and checks, and can commit only these generated outputs:

- `README.md`, with changes confined to the `ACTIVITY:START` / `ACTIVITY:END` block.
- `assets/github-activity-light.svg` and `assets/github-activity-dark.svg`.
- `assets/github-activity.json`.

It preserves source/templates, professional text and unrelated edits. It never force-pushes,
changes account/billing settings, or writes credentials into the repository. A dedicated
`Profile activity updater` author (`profile-activity-updater@automation.invalid`) keeps
scheduled updates separate from your personal commit identity. A rejected push or missing
access is reported instead of bypassed. GitHub branch permissions still apply.

## Optional GitHub Actions fallback

The old hourly Actions schedule has been removed to avoid two automatic writers. The
workflow remains for code tests and an optional **manual** refresh via `workflow_dispatch`.
It uses the automatic `GITHUB_TOKEN` with a write job restricted to manual dispatch on
`main`. This fallback still depends on Actions availability; the external task does not.
It does not automatically take over if the external task is paused.

## Local refresh and checks

Python 3.10+ with the standard library is enough:

```sh
python -m unittest discover -s tests -v
python scripts/update_activity.py
```

The updater reads `GH_TOKEN` or `GITHUB_TOKEN` from the environment. Never paste credentials
into the README, script, issue, workflow or task prompt. Edit templates in `templates/` for
design changes; generated SVGs will be overwritten. Keep exactly one activity marker pair.

Validation: ten local tests passed. A real API refresh and direct Git push were exercised
outside Actions. Tests cover both themes, image cache versions, count/schema validation,
reporting dates/timezone, empty/large calendars, README scope and previous-snapshot retention.
An enabled task records a future schedule; its run history confirms actual scheduled execution.

References: [GitHub GraphQL contribution fields](https://docs.github.com/en/graphql/reference/users).
