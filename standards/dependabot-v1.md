# Dependabot standard, version 1

This standard says how the Adobe tooling repos handle the pull requests that Dependabot opens. It says which updates Dependabot proposes and when. It says which of them merge with no person, and which wait for the owner. It covers these repositories:

- [cja_auto_sdr](https://github.com/brian-a-au/cja_auto_sdr)
- [aa_auto_sdr](https://github.com/brian-a-au/aa_auto_sdr)
- [aa-health-duckdb](https://github.com/brian-a-au/aa-health-duckdb)
- [cja-audit-log-monitor](https://github.com/brian-a-au/cja-audit-log-monitor)
- [sdr-visualizer](https://github.com/brian-a-au/sdr-visualizer)
- [sdr-grader](https://github.com/brian-a-au/sdr-grader)
- [bau-claude-skills](https://github.com/brian-a-au/bau-claude-skills), this repository, with the exceptions listed under [Per repository](#per-repository)

The standard is a target. It does not describe any one repository as it is today. The section [Per repository](#per-repository) lists what each repository still needs to change.

## Why this standard exists

On 2026-12-08 the repositories handled Dependabot in two different ways.

- Four repositories ran a review script that lets only patch updates of a few named test tools merge with no person. The owner merged about 90% of the Dependabot pull requests by hand. Over the last 40 such pull requests per repository, the median time to merge was 8 to 21 hours, and the longest was 5 to 13 days.
- Two repositories merged every minor and patch update with no person, with no review script and no wait after a release. This included updates to runtime dependencies and to GitHub Actions.

Pull requests also waited because `main` requires a branch to be up to date before a merge. When one Dependabot pull request merges, every other open one is behind `main`. GitHub does not bring such a branch up to date by itself.

This standard sets one policy for all repositories. It aims for these results:

- The owner merges only the updates that can change what users install, or that can change the release workflow.
- Every other update merges with no person once all required checks pass.
- No update waits only because its branch is behind `main`.

## Words used here

- **The owner.** The person who owns the repositories.
- **Update.** One Dependabot pull request. It can change one package or a group of packages.
- **Version update.** An update that Dependabot opens on its weekly schedule.
- **Security update.** An update that Dependabot opens because of a Dependabot alert for a known vulnerability.
- **Development dependency.** A package that the repository uses only to test, lint or build, e.g., `pytest`. A package that a user gets when they install the tool from PyPI, directly or through another package, is not a development dependency, even if the repository also uses it to test.
- **Runtime dependency.** Any package that a user gets when they install the tool from PyPI.
- **Review script.** The script that the `dependabot-policy` check runs. It decides whether an update may merge with no person.
- **Auto-merge.** A merge that GitHub makes with no person, after every required check passed.
- **Behind.** A branch is behind when `main` has a commit that the branch does not have.

## Summary

| Kind of update | Group | Wait after a release | Merge |
|---|---|---|---|
| Development dependencies, minor or patch | `dev-minor-and-patch` | 3 days | Auto-merge, when the review script allows it |
| Runtime dependencies, minor or patch | `runtime-minor-and-patch` | 3 days | The owner |
| Any package, major | One pull request per package | 3 days | The owner |
| GitHub Actions, minor or patch | `actions-minor-and-patch` | 3 days | The owner |
| GitHub Actions, major | One pull request per action | 3 days | The owner |
| Security updates, every kind | `security` | None | The owner, within the times in [Security updates](#security-updates) |
| A change to the lockfile format | Any | Any | The owner |
| Docker images and other ecosystems | One group per ecosystem | 3 days | The owner |

Three rules from this table are owner decisions. A later version can change them.

1. **Owner decision.** Development dependencies merge with no person for both minor and patch updates. Version 1 does not limit this to a list of named tools. Such a package runs in CI and on the owner's computer, where the Adobe credentials are. The 3 day wait and the review script are the guards.
2. **Owner decision.** GitHub Actions never merge with no person. Every release workflow publishes to PyPI. An action that someone took over could change what the workflow publishes. A pin to a commit SHA protects only the commit that the owner checked.
3. **Owner decision.** Runtime dependencies never merge with no person, because users install them.

## The Dependabot config

Each repository has one `.github/dependabot.yml`. It follows these rules.

### Schedule

Each ecosystem has a weekly schedule on its own day, so that the weekly updates of one repository do not wait on each other.

| Ecosystem | Day |
|---|---|
| `uv`, or `pip` in bau-claude-skills | Monday |
| `github-actions` | Wednesday |
| Every other ecosystem, e.g., `docker` | Friday |

### Wait after a release

Every version update has `cooldown` with `default-days: 3`. Dependabot then proposes a release only after it has been public for 3 days. A release that someone took over, or that is broken, is often removed from PyPI within that time. The wait does not apply to security updates. Dependabot does not delay them.

### Groups

Each ecosystem has these groups, in this order. Dependabot puts a package into the first group that matches it.

1. `security`, with `applies-to: security-updates` and `patterns: ["*"]`. All security updates of the ecosystem go into one pull request.
2. `dev-minor-and-patch`, for the minor and patch updates of development dependencies only.
3. `runtime-minor-and-patch`, for the minor and patch updates of every other package.

A major update is in no group. Dependabot opens one pull request for each.

The group `dev-minor-and-patch` must hold only development dependencies. When Dependabot cannot tell development dependencies apart for an ecosystem, the repository lists them by name in `patterns`. If a runtime dependency gets into this group, the review script stops the whole group from auto-merging. So a mistake in the group makes more manual work, and it never lets a runtime dependency merge with no person.

The GitHub Actions ecosystem has the groups `security` and `actions-minor-and-patch`.

### Commit message prefixes

| Ecosystem | Prefix |
|---|---|
| `uv` and `pip` | `build` |
| `github-actions` | `ci` |
| Every other ecosystem | `ci` |

### Exceptions

A repository can ignore a package or turn off an ecosystem. The config then has a comment that gives the reason. The section [Per repository](#per-repository) lists each exception.

## The review script

Every repository that has `uv.lock` runs the review script as the required check `dependabot-policy`. The script reads the lockfile of `main` and the lockfile of the pull request as data. It never installs a package from the pull request and never runs code from it.

The script allows an auto-merge only when all of these hold:

- Dependabot opened the pull request from a `dependabot/uv/` branch of the same repository, against `main`.
- The pull request changes only `uv.lock`.
- Every package that changes is a direct development dependency. The script follows every path from the runtime dependencies and every optional extra, and a package on any such path is not allowed.
- Every version moves forward within the same major version. A prerelease, a postrelease, a version that moves back, and a version in another form are not allowed.
- No other package changes, and no new package is added.
- The lockfile format `revision` does not change.
- Each file has the expected PyPI URL, file name and SHA-256 hash, and each matches the release data on PyPI. A file that PyPI marks as yanked is not allowed.

When any rule does not hold, the check still passes, with the result "manual merge required". The check fails only when the script cannot read a lockfile or cannot reach the GitHub or PyPI API.

Today the four repositories that have a review script each keep their own copy, and the copies differ. Version 1 asks for one script, kept in this repository under `standards/`, that each repository copies unchanged. The copy step works in the same way as `sync_cases.py` for the credentials cases.

## The auto-merge workflow

Each repository has `.github/workflows/dependabot-auto-merge.yml`, with these rules.

- It starts on `workflow_run`, when one of the required workflows completes. It does not start on `pull_request`.
- It runs the review script of `main`, never the script of the pull request.
- It acts only when every required check passed on the current head commit, and the branch is not behind `main`.
- It merges with `gh pr merge --squash --match-head-commit <sha>`, so that it merges only the commit that it reviewed.
- It never uses administrator rights to skip a check.
- It also has `workflow_dispatch` with a pull request number, so the owner can run the review again for an older pull request.

The two repositories that use a `pull_request` workflow with `gh pr merge --auto` move to this design. That design merges every minor and patch update, including runtime dependencies and GitHub Actions.

## Keeping pull requests up to date

`main` keeps the rule that a branch must be up to date. Without it, a pull request that passed its checks against an older `main` could merge. A merge by the built-in `GITHUB_TOKEN` starts no workflow on `main`, so no check would test the result.

Each repository has `.github/workflows/dependabot-catch-up.yml`. It runs every hour and on `workflow_dispatch`. Each run does these steps:

1. It lists the open Dependabot pull requests whose branch is behind `main`.
2. It keeps those whose last `dependabot-policy` result allows an auto-merge.
3. It updates the branch of the oldest one with `gh pr update-branch`.

The workflow updates one pull request per run. When that pull request merges, the next run updates the next one. So CI runs once for each update, and not again for every update each time one merges.

The workflow must use a token from a GitHub App, not the built-in `GITHUB_TOKEN`. GitHub starts no workflow for a push that the built-in token makes. With that token, the updated branch would get no checks, so it could never merge. The owner makes one GitHub App, gives it the right to write contents and pull requests, and installs it on every repository. Each repository stores the app ID and private key as the secrets `CATCH_UP_APP_ID` and `CATCH_UP_APP_KEY`.

**Owner decision.** Version 1 uses a GitHub App and not a personal access token. A personal token acts as the owner, and it expires.

The catch-up workflow does not update a pull request that needs the owner. For such a pull request, the owner comments `@dependabot rebase`. Dependabot then pushes the update itself, and the push starts the checks. In the pull requests checked on 2026-12-08, Dependabot did this within 1 to 6 minutes.

## Security updates

Dependabot alerts and Dependabot security updates are on in every repository. All security updates of one ecosystem come in the group `security`. Dependabot does not wait 3 days before it opens them.

**Owner decision.** The owner merges a security update, or closes it with a reason, within these times after Dependabot opens it:

| Highest severity in the update | Time |
|---|---|
| Critical or high | 2 days |
| Moderate | 7 days |
| Low | 30 days |

When Dependabot cannot make a security update, e.g., because of the exception in sdr-grader, the owner fixes the alert by hand within the same times.

## Repository settings

Every repository has these settings.

- Dependabot alerts are on.
- Dependabot security updates are on.
- Secret scanning and push protection are on.
- Auto-merge is allowed.
- Only squash merges are allowed.
- A merged branch is deleted.
- `main` is protected, also for administrators. A change needs a pull request, and the branch must be up to date.
- `dependency-review` and `dependabot-policy` are required checks, together with the repository's own CI checks. bau-claude-skills has no `uv.lock`, so it does not need `dependabot-policy`.

## What the owner does

- Merges or closes each update that needs the owner. For a runtime dependency, the owner reads the release notes of each package for a change in behavior.
- Merges or closes each security update within the times above.
- Comments `@dependabot rebase` on an update that needs the owner and is behind `main`.
- Raises the pinned `uv` version in CI when Dependabot runs a newer `uv`. Otherwise each update changes the lockfile format, and each one needs a manual merge.

## Per repository

This table shows what each repository has on 2026-12-08, against what the standard asks for.

| Repository | Review script | Auto-merge workflow | Catch-up workflow | Groups | Wait | Days |
|---|---|---|---|---|---|---|
| cja_auto_sdr | Own copy, 4 named tools, patch only | `workflow_run` | None | `dev-tools-patch`, `minor-and-patch`, `actions` | 3 days | One day for all |
| aa_auto_sdr | Own copy, 4 named tools, patch only | `workflow_run` | None | `dev-tool-patches`, `dependencies`, `actions` | None | One day for all |
| aa-health-duckdb | None | `pull_request`, merges all minor and patch | None | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all |
| cja-audit-log-monitor | None | `pull_request`, merges all minor and patch | None | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all |
| sdr-visualizer | Own copy, named tools, patch only | `workflow_run` | None | `actions` only, `uv` not grouped | 3 days for `uv` | One day for all |
| sdr-grader | Own copy, 3 named tools, patch only | `workflow_run` | None | `actions` only, `uv` not grouped | None | One day for all |
| bau-claude-skills | None | None | None | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all |

Each repository needs these changes to meet the standard:

- **Every repository.** Add the `security` group and the 3 day wait. Move to the days in the schedule. Add the catch-up workflow.
- **The four repositories with a review script.** Replace the own copy with the shared script. Rename the groups to `dev-minor-and-patch`, `runtime-minor-and-patch` and `actions-minor-and-patch`.
- **aa-health-duckdb and cja-audit-log-monitor.** Add the review script and the required check `dependabot-policy`. Replace the `pull_request` auto-merge workflow with the `workflow_run` design. Until then, both repositories merge GitHub Actions updates and runtime updates with no person.
- **aa-health-duckdb.** Add `dependency-review` to the required checks. The workflow exists since 2026-12-08, but the check is not required.
- **sdr-visualizer and sdr-grader.** Group the `uv` updates.

These exceptions stay in version 1:

- **sdr-visualizer** ignores `aanalytics2` and `cjapy`. They are exact pins of the Workspace SDKs. A new version needs new tests first, so the owner updates them by hand.
- **sdr-grader** ignores every package in `requirements/` for `pip`, also for security updates. Dependabot's pip updater drops the environment markers of that file. The owner fixes those alerts by hand. sdr-grader also updates the Docker image of `actionlint`, as the ecosystem `docker`.
- **bau-claude-skills** has no auto-merge, no review script and no catch-up workflow. All of its packages are for CI only, and it gets about one update a week. The owner merges each one.

## Known limits

- A merge by the built-in `GITHUB_TOKEN` starts no workflow on `main`, e.g., a workflow that refreshes a badge. The checks ran on the pull request before the merge, on a branch that was up to date, so the code on `main` is the code that the checks tested.
- The review script cannot see what a new version of a package does. The 3 day wait, the PyPI hash checks and the full CI are the guards.
- GitHub's merge queue would remove the need for the catch-up workflow. It is not available for repositories that a personal account owns.

## Versions of this standard

A change that lets more updates merge with no person gets a new version number. A change that only makes the standard stricter, or that only fixes the text, goes into version 1, and this section lists it with its date.
