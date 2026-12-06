# Automatic contribution overview

The profile cards are generated from aggregate GitHub GraphQL data, not hand-edited counts.
The workflow runs at minute 17 of every hour (UTC), on relevant updates to `main`, or via
**Actions → Refresh profile activity → Run workflow**. Schedules are best effort; GitHub can
delay/drop runs. The new workflow must be merged to the default branch before scheduling works.

Each successful run refreshes both themed SVGs, the managed README activity block, accessible
alt text, reporting dates and `assets/github-activity.json`. The displayed last-success time
uses Asia/Karachi (UTC+05:00). The last successful snapshot remains if the API or schema fails;
a failure is visible in Actions rather than replaced with invented zeroes. The rest of the
README, professional details and header assets are outside the generator's managed block.
Each card reference includes a version derived from its SVG content, including both
`picture` sources and the fallback image. Changed card contents therefore get new URLs
instead of reusing a cached image of an older snapshot.

## What the numbers mean

- **Total:** `contributionCalendar.totalContributions` for GitHub's returned reporting window.
- **Private / restricted:** `restrictedContributionsCount`, anonymized contributions GitHub
  reports as restricted to the refresh token. This depends on the account's private-count
  sharing setting and token access. Zero means none reported, not proof of no private work.
- **Visible:** total minus restricted. This is visibility to the token, not an unconditional
  public/private classification. The workflow token has access only to this public profile repo.
- **Public repositories:** owned public repositories, excluding forks, from the API connection's
  total count; no first-page-only counting or hard-coded repository list.

These are contributions, **not lifetime commits**. GitHub decides which activity qualifies and
when it appears. The reporting window is read from the response, so it rolls forward without
editing years/dates. No private repository names, commit messages or other private details
are requested or stored. Only aggregate counters and timestamps are committed.

## Access and activation

The workflow uses the automatic, short-lived `GITHUB_TOKEN`; no personal token/extra secret
is required. Its refresh job has `contents: write` to commit the generated files as
`github-actions[bot]`. Tests have read-only permissions, and pull requests cannot run the
write job. The refresh runs only on this repository's `main`, and concurrency prevents
simultaneous refresh jobs from racing each other. Bot commits do not create contributions
under your identity or recursively trigger the workflow.

GitHub must allow Actions and bot pushes. Account billing locks, disabled Actions, or branch
rules can block updates. An account-level restriction must be resolved before scheduled refreshes can run.
The displayed last-success time makes a stale snapshot visible; it does not claim to be live.

Public-repository schedules can also be disabled after 60 days of repository inactivity.
Re-enable the workflow in Actions if necessary. The hourly successful bot commits normally
keep this repository active. No third-party stats-image service or public credential is used.

## Local refresh and checks

Python 3.10+ with the standard library is enough:

```sh
python -m unittest discover -s tests -v
python scripts/update_activity.py
```

The refresh command reads `GH_TOKEN` or `GITHUB_TOKEN` from the environment. Use an existing
appropriate token locally; never paste one into the README, script, issue or workflow file.
A broader local token can change what GitHub classifies as restricted versus visible.
Edit templates in `templates/` for design changes; generated SVGs will be overwritten.
Keep exactly one `ACTIVITY:START` / `ACTIVITY:END` marker pair in the README.

The initial refresh was run successfully against GitHub on December 6, 2026, returning
8,110 total contributions, 8,035 restricted, 75 visible and 13 public non-fork repositories.
Nine local tests passed, including both SVG themes, reporting window/timezone,
zero and large counts, malformed API data, API failures, README scope and output integrity.

References: [GraphQL contribution fields](https://docs.github.com/en/graphql/reference/users),
[scheduled workflow behavior](https://docs.github.com/en/actions/reference/workflows-and-actions/events-that-trigger-workflows),
[disabled schedules](https://docs.github.com/en/actions/how-tos/manage-workflow-runs/disable-and-enable-workflows).
