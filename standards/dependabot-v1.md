# Dependabot standard, version 1

This standard says how the Adobe tooling repositories handle the pull requests that Dependabot opens. It says which updates Dependabot proposes and when. It says which of them merge with no person, and which wait for the owner. It covers these repositories:

- [cja_auto_sdr](https://github.com/brian-a-au/cja_auto_sdr)
- [aa_auto_sdr](https://github.com/brian-a-au/aa_auto_sdr)
- [aa-health-duckdb](https://github.com/brian-a-au/aa-health-duckdb)
- [cja-audit-log-monitor](https://github.com/brian-a-au/cja-audit-log-monitor)
- [sdr-visualizer](https://github.com/brian-a-au/sdr-visualizer)
- [sdr-grader](https://github.com/brian-a-au/sdr-grader)
- [bau-claude-skills](https://github.com/brian-a-au/bau-claude-skills), this repository, with the exceptions listed under [Per repository](#per-repository)

The first six repositories publish a package to PyPI. This standard calls them the PyPI repositories.

The standard is a target. It does not describe any one repository as it is today. The section [Per repository](#per-repository) lists what each repository still needs to change.

## Words used here

- **The owner.** The person who owns the repositories.
- **Update.** One Dependabot pull request. It can change one package or a group of packages.
- **Version update.** An update that Dependabot opens on its weekly schedule.
- **Security update.** An update that Dependabot opens because of a Dependabot alert for a known vulnerability.
- **Development dependency.** A package that the repository uses only to test, lint or build, e.g., `pytest`. A package that a user gets when they install the tool from PyPI, directly or through another package, is not a development dependency, even if the repository also uses it to test.
- **Runtime dependency.** Any package that a user gets when they install the tool from PyPI.
- **Trusted tool.** A development dependency that the repository names in the list it passes to the review script. Only a trusted tool can merge with no person.
- **Review script.** The script that the `dependabot-policy` check runs. It decides whether an update may merge with no person.
- **Auto-merge workflow.** The workflow that merges an update with no person, after the review script allowed it.
- **Behind.** A branch is behind when `main` has a commit that the branch does not have.

## Summary

| Kind of update | Group | Wait after a release | Merge |
|---|---|---|---|
| Trusted tools, minor or patch | `dev-minor-and-patch` | 4 days | The auto-merge workflow, when the review script allows it |
| Other packages, minor or patch | `runtime-minor-and-patch` | 4 days | The owner |
| Any package, major | One pull request per package | 4 days | The owner |
| GitHub Actions, minor or patch | `actions-minor-and-patch` | 7 days | The owner |
| GitHub Actions, major | One pull request per action | 7 days | The owner |
| Security updates of a trusted tool | One pull request per package | None | The auto-merge workflow, when the review script allows it. Otherwise the owner. |
| Other security updates | One pull request per package | None | The owner, within the times in [Security updates](#security-updates) |
| A change to the lockfile format | Any | Any | The owner |
| Docker images and other ecosystems | One group per ecosystem | 7 days | The owner |

These rules are owner decisions. A later version can change them.

1. **Owner decision.** Only trusted tools merge with no person, for minor and patch updates. A trusted tool runs in CI and on the owner's computer, where the Adobe credentials and the key that signs release tags are. So the list stays short, and holds only well-known tools, e.g., `ruff` and `pytest`. A minor update has the same risk of a release that someone took over as a patch update. The difference is that a minor update breaks CI more often, and CI catches that.
2. **Owner decision.** GitHub Actions never merge with no person. Every release workflow publishes to PyPI. An action that someone took over could change what the workflow publishes. A pin to a commit SHA protects only the commit that the owner checked.
3. **Owner decision.** Runtime dependencies never merge with no person, because users install them.
4. **Owner decision.** `main` keeps the rule that a branch must be up to date before a merge. The owner brings an update up to date with a `@dependabot rebase` comment. Version 1 has no workflow that does this for the owner. See [Keeping pull requests up to date](#keeping-pull-requests-up-to-date).
5. **Owner decision.** The times to handle a security update in [Security updates](#security-updates).

## The Dependabot config

Each repository has one `.github/dependabot.yml`. It follows these rules.

### Schedule

Each ecosystem has a weekly schedule on its own day.

| Ecosystem | Day |
|---|---|
| `uv`, or `pip` in bau-claude-skills | Monday |
| `github-actions` | Wednesday |
| Every other ecosystem, e.g., `docker` | Friday |

### Wait after a release

Dependabot proposes a release only after it has been public for some days. GitHub sets a wait of 3 days by default. The config still states each wait, so that a reader does not need to know the default.

- `uv` and `pip` have `cooldown` with `default-days: 4`. The review script also asks that every file of a release has been on PyPI for 3 days. A release often uploads its files over some hours. With a wait of only 3 days in Dependabot, the last file could be too new when the script runs, and the update would need the owner.
- `github-actions` and every other ecosystem have `cooldown` with `default-days: 7`. These updates always need the owner, so a longer wait costs nothing. A compromised action was often found only after some days.

The config uses only `default-days`. The ecosystems `github-actions` and `docker` do not accept the keys for each kind of semantic version.

A release that someone took over, or that is broken, is often removed from PyPI within the wait. The wait does not apply to security updates.

### Groups

The `uv` ecosystem has these groups, in this order. Dependabot puts a package into the first group that matches it.

1. `dev-minor-and-patch`, with `update-types: ["minor", "patch"]` and `patterns` that name each trusted tool. Each pattern is an exact package name, with no wildcard.
2. `runtime-minor-and-patch`, with `update-types: ["minor", "patch"]` and `patterns: ["*"]`.

The group `dev-minor-and-patch` lists the trusted tools by name because Dependabot cannot tell development dependencies apart for `uv`. The option `dependency-type` does not work for `uv` groups.

The group only decides which updates Dependabot puts together. It does not decide what may merge with no person. The review script has its own list of trusted tools, and the two lists hold the same names. If the lists differ, the script still allows only the names on its own list. If a runtime dependency gets into the group by mistake, the script stops the whole group from merging with no person. So a mistake in the group makes more manual work, and it never lets a runtime dependency merge with no person.

The `github-actions` ecosystem has one group, `actions-minor-and-patch`, with `update-types: ["minor", "patch"]` and `patterns: ["*"]`.

A major update is in no group. Dependabot opens one pull request for each.

No ecosystem has a group for security updates. Dependabot then opens one pull request for each package. A security fix that breaks CI does not hold back another security fix.

### Commit message prefixes

| Ecosystem | Prefix |
|---|---|
| `uv` and `pip` | `build` |
| Every other ecosystem | `ci` |

### Exceptions

A repository can ignore a package or turn off an ecosystem. The config then has a comment that gives the reason. The section [Per repository](#per-repository) lists each exception.

## The release workflow

A trusted tool can merge with no person. So no trusted tool, and no other development package, can be able to change what the release workflow publishes.

- The job that builds the package and writes its hashes installs no development dependency. `uv sync` and `uv run` install the group `dev` unless told not to, so this job passes `--no-dev`, or does not sync the project at all. It does not use `--all-extras` or an extra that holds development tools. Lint and tests run in an earlier job.
- The build job installs the build backend, e.g., `hatchling`, with a hash for each package. It does this in one of two ways:
  - From `uv.lock`, in a dependency group `build` that only the build job installs. The job runs `uv sync --locked --only-group build --no-install-project`, then `uv build --no-build-isolation`.
  - From a list with a hash for each package. The job passes `--build-constraints` with that list and `--require-hashes` to `uv build`.
  A package that uses the `uv_build` backend meets this rule through the pinned `uv`.
- The build job runs nothing else after the build, e.g., no test that installs the new wheel. Such a test installs packages from PyPI that `uv.lock` does not control. It runs in a later job, which gets the files from the build job and checks their hashes.
- The build job does not use the `setup-uv` cache. Another workflow writes that cache with development packages in it.
- Every tool that the release workflow runs is pinned to an exact version with a hash, in `uv.lock` or in a requirements file. A tool that the workflow downloads by name, e.g., with `uvx twine`, is not allowed.
- Every workflow pins the version of `uv` that `setup-uv` installs.
- The build job gives the SHA-256 of its `SHA256SUMS` file as a job output. Each job that publishes or uploads the files lists the build job in its own `needs`, and compares the `SHA256SUMS` that it downloads with that output before it checks the files. It stops when the output is empty or differs.
- Each job that publishes or uploads the files also stops when the downloaded folder holds a file that `SHA256SUMS` does not list. `sha256sum -c` alone does not catch an extra file.
- A later job that runs development packages, e.g., one that tests the wheel, has only read permissions. It cannot publish, write a release or change the artifact that the build job uploaded.
- A tool that the release workflow runs is never a trusted tool.

## The review script

Every PyPI repository runs the review script as the required check `dependabot-policy`. The script reads the lockfile of `main` and the lockfile of the pull request as data. It never installs a package from the pull request and never runs code from it.

The workflow passes the list of trusted tools to the script as arguments. The script uses only the Python standard library, so it does not read `dependabot.yml`. Each name is an exact package name. The script compares names in the normal form that PyPI uses, so that `_` and `-` count as the same.

The script allows a merge with no person only when all of these hold:

- Dependabot opened the pull request from a `dependabot/uv/` branch of the same repository, against `main`.
- Dependabot made every commit on the branch. The script reads all commits of the pull request from the GitHub API. For each commit, the author is the account `dependabot[bot]`, checked by its account ID, the committer is GitHub, the signature is verified, and the commit has one parent. A commit from any other account, or a merge commit, means that a person must review the update. A `@dependabot rebase` keeps these rules true, because Dependabot makes new commits.
- The pull request changes only `uv.lock`.
- Every package that changes is a trusted tool and a direct development dependency. The script follows every path from the runtime dependencies and from every optional extra. A package on any such path is not allowed.
- Every version moves forward within the same major version. A prerelease, a postrelease, a version that moves back, and a version in another form are not allowed.
- No other package changes, and no new package is added.
- The lockfile format `revision` does not change.
- Each file has the expected PyPI URL, file name and SHA-256 hash, and each matches the release data on PyPI. A file that PyPI marks as yanked is not allowed.
- PyPI shows that every new file has been public for at least 3 days. The script checks this itself, so that a mistake in the Dependabot config cannot remove the wait.

When a rule about the kind of update does not hold, the check still passes, with the result "manual merge required". A security update must not be blocked because it is new or because it changes a runtime dependency.

The check fails in these cases:

- A file does not match its URL, name or hash on PyPI, or PyPI marks it as yanked. This can mean that someone changed a package, so the owner looks at it before any merge.
- The script cannot read a lockfile, or cannot reach the GitHub or PyPI API.

The script compares files with PyPI only for an update that meets every other rule above. Such an update changes only trusted tools to plain version numbers, and the script reads only `https://pypi.org/pypi/<name>/<version>/json` for them. So the data in a pull request never decides which address the script reads. Every other update waits for the owner, and the `dependency-review` check runs on it.

The script does not approve the pull request. `main` does not require an approving review, so an approval adds nothing. The setting that lets GitHub Actions approve pull requests stays off. The script does not read the branch protection or the auto-merge setting of the repository. The merge itself cannot skip a required check, so the script does not need to check them.

There is one review script, kept in this repository under `standards/`, that each repository copies unchanged. Each repository passes its own values as arguments in its workflow, e.g., the package name and the names of the required checks. The script holds no value for one repository. The copy step works in the same way as `sync_cases.py` for the credentials cases. The copy step also reports each repository whose copy differs from the script in this repository. The other repositories do not check this in CI, so a change here does not break their CI.

## The auto-merge workflow

Each PyPI repository has `.github/workflows/dependabot-auto-merge.yml`, with these rules.

- It starts on `workflow_run`, when one of the required workflows completes. It does not start on `pull_request`.
- It runs only for a branch that starts with `dependabot/uv/`. It filters on this in `on.workflow_run.branches`, and it checks it again in the job.
- It sets `concurrency` on the job, not on the workflow. A setting on the workflow lets a run for another workflow cancel a run that waits to merge.
- It runs the review script of `main`, never the script of the pull request.
- It acts only when every required check passed on the current head commit, and the branch is not behind `main`.
- It merges with `gh pr merge --squash --match-head-commit <sha>`, so that it merges only the commit that it reviewed. It does not use `--auto`, so the repository does not need the setting that allows auto-merge.
- It never uses administrator rights to skip a check.
- It uses only the built-in `GITHUB_TOKEN`.
- It also has `workflow_dispatch` with a pull request number, so the owner can run the review again for an older pull request.

## Keeping pull requests up to date

`main` keeps the rule that a branch must be up to date. Without it, a pull request that passed its checks against an older `main` could merge. A merge by the auto-merge workflow uses the built-in `GITHUB_TOKEN`, and such a merge starts no workflow on `main`. So no check would test the result.

When an update is behind `main`, the owner comments `@dependabot rebase` on it. Dependabot then pushes the update itself, usually within a few minutes, and the push starts the checks. Dependabot rebases an update by itself only when it has a merge conflict, not when it is only behind. So when two updates change the same lines of `uv.lock`, Dependabot rebases the second one by itself after the first one merges.

No person and no workflow brings a Dependabot branch up to date in another way, e.g., with the "Update branch" button or with `gh pr update-branch`. Such a push adds a commit that Dependabot did not make. Dependabot then stops maintaining the pull request, and the review script no longer allows it to merge with no person.

Most weeks this needs little work. The group `dev-minor-and-patch` usually merges within minutes of the Monday run, before the owner merges anything. The owner then rebases `runtime-minor-and-patch` once, before merging it.

Version 1 has no workflow that rebases updates on a schedule. Such a workflow would need a GitHub App key with the right to write to every repository. Once the updates are grouped, it would have at most one update to handle in each repository.

## Security updates

Dependabot alerts and Dependabot security updates are on in every repository. Dependabot opens one pull request for each package, and does not wait before it opens it.

**Owner decision.** The owner merges a security update, or closes it with a reason, within these times after Dependabot opens it:

| Highest severity in the update | Runtime dependency | Development dependency |
|---|---|---|
| Critical | 2 days | 2 days |
| High | 2 days | 7 days |
| Moderate | 7 days | 30 days |
| Low | 30 days | 30 days |

A development dependency does not reach users, so it gets more time. A security update of a trusted tool can merge with no person under the same rules as a version update.

A merge changes only `uv.lock`. Users who install from PyPI do not use `uv.lock`, so the merge alone does not reach them. For a runtime dependency, the owner also does these steps within the same time:

1. Raises the lowest allowed version in `pyproject.toml` to the fixed version. When the package is not a direct dependency, the owner raises the direct dependency that needs it, or adds a lowest allowed version for the package itself.
2. Makes a release, as the release standard describes.

When Dependabot cannot make a security update, e.g., because of the exception in sdr-grader, the owner fixes the alert by hand within the same times.

## Repository settings

Every repository has these settings.

- Dependabot alerts are on.
- Dependabot security updates are on.
- Secret scanning and push protection are on.
- Only squash merges are allowed.
- A merged branch is deleted.
- GitHub Actions cannot approve pull requests.
- No repository stores a long-lived secret, e.g., a personal access token or a GitHub App key, for Dependabot.
- `main` is protected, also for administrators. A change needs a pull request, and the branch must be up to date. No approving review is required.
- `dependency-review` is a required check, together with the repository's own CI checks. Each PyPI repository also requires `dependabot-policy`.

## What the owner does

- Merges or closes each update that needs the owner. For a runtime dependency, the owner reads the release notes of each package for a change in behavior.
- Merges or closes each security update within the times above, and makes a release when the times above ask for one.
- Comments `@dependabot rebase` on an update that is behind `main`.
- Raises the pinned `uv` version in CI when Dependabot runs a newer `uv`. Otherwise each update changes the lockfile format, and each one needs a manual merge.
- Adds a package to the trusted tools only when it is a well-known development tool. The change to the list is a normal pull request.

## Per repository

This table shows what each repository has on 2026-12-08, against what the standard asks for. Every repository has the GitHub default wait of 3 days where it states no wait.

| Repository | Review script | Auto-merge workflow | Groups | Stated wait | Days | Release build installs dev packages |
|---|---|---|---|---|---|---|
| cja_auto_sdr | Own copy, 4 named tools, patch only | `workflow_run` | `dev-tools-patch`, `minor-and-patch`, `actions` | 3 days | One day for all | Yes, `--dev`, and runs `uvx twine` |
| aa_auto_sdr | Own copy, 4 named tools, patch only | `workflow_run` | `dev-tool-patches`, `dependencies`, `actions` | None | One day for all | Yes, `--all-extras` |
| aa-health-duckdb | None | `pull_request`, merges all minor and patch | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all | Yes, `--dev` |
| cja-audit-log-monitor | None | `pull_request`, merges all minor and patch | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all | Yes, runs the `dev` extra after the build |
| sdr-visualizer | Own copy, named tools, patch only | `workflow_run` | `actions` only, `uv` not grouped | 3 days for `uv` | One day for all | Yes, `--dev` |
| sdr-grader | Own copy, 3 named tools, patch only | `workflow_run` | `actions` only, `uv` not grouped | None | One day for all | Yes, `--all-extras` |
| bau-claude-skills | None | None | `python-minor-and-patch`, `actions-minor-and-patch` | None | One day for all | No release |

Each repository needs these changes to meet the standard:

- **Every repository.** State the waits. Move to the days in the schedule. Limit the actions group to minor and patch updates where it is not limited yet.
- **Every PyPI repository.** Build the release in a job that installs no development dependency, pins the build backend with hashes and uses no cache. Move the wheel tests to a later job. Replace the own review script, or add one, with the shared script. Rename the groups to `dev-minor-and-patch`, `runtime-minor-and-patch` and `actions-minor-and-patch`. Turn off the setting that lets GitHub Actions approve pull requests in the four repositories that have it on.
- **cja_auto_sdr.** Pin `twine` in `uv.lock`, or run it from the locked environment, in a job after the build. Pin the `uv` version in `setup-uv`.
- **cja_auto_sdr and cja-audit-log-monitor.** Change the comment `# release/v1` after the pin of `pypa/gh-action-pypi-publish` to the version number of that commit, so that Dependabot can tell minor and major updates apart.
- **aa-health-duckdb and cja-audit-log-monitor.** Add the review script and the required check `dependabot-policy`. Replace the `pull_request` auto-merge workflow with the `workflow_run` design. Until then, both repositories merge GitHub Actions updates and runtime updates with no person, so this change comes first.
- **cja-audit-log-monitor.** Move the development tools from the optional extra `dev` to `[dependency-groups]`. The review script treats every optional extra as runtime, so until this move no update can merge with no person.
- **aa-health-duckdb.** Add `dependency-review` to the required checks. The workflow exists since 2026-12-08, but the check is not required.
- **sdr-visualizer and sdr-grader.** Group the `uv` updates.

These exceptions stay in version 1:

- **sdr-visualizer** ignores `aanalytics2` and `cjapy`. They are exact pins of the Workspace SDKs. A new version needs new tests first, so the owner updates them by hand.
- **sdr-grader** ignores every package in `requirements/` for `pip`, also for security updates. Dependabot's pip updater drops the environment markers of that file. The owner fixes those alerts by hand. sdr-grader also updates the Docker image of `actionlint`, as the ecosystem `docker`.
- **bau-claude-skills** has no auto-merge workflow and no review script. All of its packages are for CI only, and it gets about one update a week. It also holds the shared review script, so the owner reviews every change to it. The owner merges each update.

## Known limits

- Dependabot raises no alert for a GitHub Action that a workflow pins to a commit SHA. Every repository pins its actions in this way. So the owner learns about a vulnerable action only from the weekly version update, or from another source. A later version can add a scanner for workflows.
- Security updates for Docker images are limited. The owner treats the weekly `docker` update in sdr-grader as the way to get fixes.
- The review script allows a merge with no person only when no other package changes. A minor update of a trusted tool sometimes also changes a package that the tool needs. Such an update needs the owner.
- A person with write access to a repository could push a commit to a Dependabot branch with Dependabot as the author. The review script rejects such a commit only when GitHub did not sign it. The owner is the only person with write access.
- The review script cannot see what a new version of a package does. The wait, the PyPI hash checks and the full CI are the guards.
- A merge by the built-in `GITHUB_TOKEN` starts no workflow on `main`, e.g., a workflow that refreshes a badge. The checks ran on the pull request before the merge, on a branch that was up to date, so the code on `main` is the code that the checks tested.
- GitHub's merge queue would remove the need to rebase by hand. It is not available for repositories that a personal account owns.

## Versions of this standard

A change that lets more updates merge with no person gets a new version number. A change that only makes the standard stricter, or that only fixes the text, goes into version 1, and this section lists it with its date.

- 2026-12-08. Allowed the build backend to come from a `build` group in `uv.lock`. Added the rules that publishing jobs check `SHA256SUMS` against an output of the build job and refuse files it does not list, that jobs with development packages have only read permissions, and that a release tool is never a trusted tool. Said when the review script compares files with PyPI.
- 2026-12-08. Removed the background section, so that the standard states only the policy. The rule that no repository stores a long-lived secret for Dependabot moved to the section on repository settings.
