# Release standard, version 1

This standard says how the Adobe tooling repos release a new version of their tool. It covers these repositories:

- [cja_auto_sdr](https://github.com/brian-a-au/cja_auto_sdr)
- [aa_auto_sdr](https://github.com/brian-a-au/aa_auto_sdr)
- [aa-health-duckdb](https://github.com/brian-a-au/aa-health-duckdb)
- [cja-health-duckdb](https://github.com/brian-a-au/cja-health-duckdb)
- [cja-audit-log-monitor](https://github.com/brian-a-au/cja-audit-log-monitor)
- [sdr-visualizer](https://github.com/brian-a-au/sdr-visualizer)
- [sdr-grader](https://github.com/brian-a-au/sdr-grader)

The standard describes what is true on the `main` branch of each repository on 2026-12-09, and of cja-health-duckdb on 2026-12-17. It is a reference to use during a release. Each repository's own release doc has the detail, and this standard links to it.

## Words used here

- **Release.** One version of a tool on PyPI and one GitHub release, both made from one signed tag.
- **Release tag.** A signed, annotated tag `vX.Y.Z` on the merge commit of the release pull request.
- **Release workflow.** The file `.github/workflows/release.yml` of a repository. A pushed release tag starts it.
- **Build job.** The job `build` of the release workflow. It builds the wheel and the source package and writes their hashes to `SHA256SUMS`. It installs no development package, so lint and the tests run in a job before it. After it, the job `check-dist` checks the built files.
- **Upload job.** The job of the release workflow that uploads the files to PyPI. It is `publish` in six repositories and `publish-pypi` in sdr-grader.
- **The owner.** The person who owns the seven repositories. "The owner's account" is the owner's GitHub account. "The owner's signing key" is the key that signs a release tag.

## Scope

A release here is a version on PyPI and a GitHub release that come from one signed tag. The tag push starts the release workflow. The workflow builds the files that it uploads once. It then uploads them to PyPI and makes the GitHub release.

This repository, bau-claude-skills, publishes nothing to PyPI. It holds the skills and the standards. The standard covers only the seven tool repositories.

A change that does not change the installed package needs no release, e.g., a change to a workflow or to the docs. It merges to `main` with no new version and no tag. The release docs of cja_auto_sdr and aa_auto_sdr say so.

## Summary

| Repository | PyPI package | Latest release | Release workflow | Release doc | Record | Additions |
|---|---|---|---|---|---|---|
| cja_auto_sdr | `cja-auto-sdr` | [Latest](https://github.com/brian-a-au/cja_auto_sdr/releases/latest) | `release.yml`, 6 jobs | [`RELEASING.md`](https://github.com/brian-a-au/cja_auto_sdr/blob/main/RELEASING.md) | No | Dry run, version sync check, test count check |
| aa_auto_sdr | `aa-auto-sdr` | [Latest](https://github.com/brian-a-au/aa_auto_sdr/releases/latest) | `release.yml`, 6 jobs | [`RELEASING.md`](https://github.com/brian-a-au/aa_auto_sdr/blob/main/RELEASING.md) | No | Dry run, version sync check, smoke test on each supported Python |
| aa-health-duckdb | `aa-health-duckdb` | [Latest](https://github.com/brian-a-au/aa-health-duckdb/releases/latest) | `release.yml`, 6 jobs | [`docs/development.md`](https://github.com/brian-a-au/aa-health-duckdb/blob/main/docs/development.md#release-a-new-version) | No | Dry run, version sync check, a check of the data files in the wheel |
| cja-health-duckdb | `cja-health-duckdb` | [Latest](https://github.com/brian-a-au/cja-health-duckdb/releases/latest) | `release.yml`, 6 jobs | [`docs/development.md`](https://github.com/brian-a-au/cja-health-duckdb/blob/main/docs/development.md#release-a-new-version) | No | Dry run, version sync check, a check of the data files in the wheel |
| cja-audit-log-monitor | `cja-audit-log-monitor` | [Latest](https://github.com/brian-a-au/cja-audit-log-monitor/releases/latest) | `release.yml`, 6 jobs | [`docs/development.md`](https://github.com/brian-a-au/cja-audit-log-monitor/blob/main/docs/development.md#releases) | No | Change fragments, version sync check, local `scripts/ci.sh` |
| sdr-visualizer | `sdr-visualizer` | [Latest](https://github.com/brian-a-au/sdr-visualizer/releases/latest) | `release.yml`, 7 jobs | [`docs/RELEASING.md`](https://github.com/brian-a-au/sdr-visualizer/blob/main/docs/RELEASING.md) | Yes | Release tiers, browser job, gate scripts |
| sdr-grader | `sdr-grader` | [Latest](https://github.com/brian-a-au/sdr-grader/releases/latest) | `release.yml`, 13 jobs | [`docs/RELEASE_CHECKLIST.md`](https://github.com/brian-a-au/sdr-grader/blob/main/docs/RELEASE_CHECKLIST.md) | Yes | Release tiers, draft release first, its own recovery table |

Each link opens the repository's latest GitHub release. Its version is also the version in the repository's version file and the top dated section of its changelog. The table names no version number, so it stays correct when a repository makes a release.

## The release model

The release model has these rules.

1. **The owner gives the go.** The go names the version and the exact merge commit. Nothing is tagged before the go.
2. **A signed, annotated tag is pushed.** The tag is `vX.Y.Z` on that merge commit, signed with the owner's signing key.
3. **The tag push publishes.** The push starts the release workflow. The workflow uploads to PyPI and makes the GitHub release with no approval step. No person approves a deployment. The tag push is therefore the release decision.
4. **The workflow holds every gate.** Since no person approves the upload, the workflow itself makes every check before the upload. The section on the gates lists the checks.
5. **Nothing is uploaded unless the build ended with success.** The next section says how the workflow makes sure of this.
6. **A version is published once.** PyPI never takes the same version twice. A tag is never moved.

The sdr-grader full tier is the one exception to rule 3. For a full tier release, the owner puts a required reviewer back on the `pypi` environment before the tag push. The run then waits for the owner's approval before the upload. The owner removes the reviewer after publication.

### Nothing is uploaded unless the build ended with success

The upload is its own job. The upload job lists the build job and `check-dist` in `needs`. GitHub starts a job only when every job that it needs ended with success. So when a gate fails, its job fails, and GitHub never starts the upload job. In six repositories, no job on the path to the upload uses `continue-on-error`. No such job has a condition that lets it run after a failure, e.g., `always()`. sdr-grader works in another way, as the end of this section says.

The upload job does not build again. It fetches the files that the build job made and `check-dist` checked, and it uploads those files. It first checks them against the build job's `SHA256SUMS`. In sdr-grader it does so only in the first attempt of a run, as the end of this section says. A test in each repository pins the jobs that the upload job waits for, as the table below says.

A test also pins that the upload job does not build, in these repositories.

- cja_auto_sdr
- aa-health-duckdb
- cja-health-duckdb
- cja-audit-log-monitor
- sdr-grader

In aa_auto_sdr and sdr-visualizer, the test or the policy script checks that the upload job checks the build job's files against `SHA256SUMS`.

| Repository | The upload job waits for | Test that pins it |
|---|---|---|
| cja_auto_sdr | `build` and `check-dist` | `tests/test_release_workflow.py`, e.g., `test_the_upload_needs_every_gate_and_cannot_skip_one` and `test_only_build_builds_and_later_jobs_use_its_files` |
| aa_auto_sdr | `build` and `check-dist` | `tests/meta/test_release_workflow.py`, e.g., `test_publish_needs_the_build_and_check_dist_jobs` and `test_every_release_check_still_runs_before_publish` |
| aa-health-duckdb | `build` and `check-dist` | `tests/test_packaging.py`, e.g., `test_the_upload_needs_every_gate_and_runs_only_when_they_pass` |
| cja-health-duckdb | `build` and `check-dist` | `tests/test_packaging.py`, e.g., `test_the_upload_needs_every_gate_and_runs_only_when_they_pass` |
| cja-audit-log-monitor | `ci`, `build` and `check-dist` | `tests/test_release_workflow.py`, e.g., `test_the_upload_job_waits_for_every_gate` and `test_the_built_files_are_the_uploaded_files` |
| sdr-visualizer | `browser-perf`, `gates`, `build` and `check-dist` | `scripts/check_workflow_policy.py`, which `tests/test_workflow_policy.py` tests, e.g., `test_publish_needs_every_gate_job` |
| sdr-grader | `build`, `check-dist`, `draft-github`, `install-smoke`, `plugin-smoke` and `verify-prepublication` | `tests/test_workflow_security.py`, e.g., `test_release_check_dist_runs_the_checks_after_the_build_and_gates_publication` |

sdr-grader works in another way. Its upload job `publish-pypi` lists six jobs in `needs`, but it checks the result of only four of them: `draft-github`, `install-smoke`, `plugin-smoke` and `verify-prepublication`. Each of these four waits for the build, directly or through another job. The draft job `draft-github` runs only when `candidate` ended with success and when `check-dist` or `recover` ended with success. These jobs use `always()` with an explicit condition on the result of each job they check, because a rerun takes the files of an earlier build. `build` and `check-dist` run only in the first attempt of a run, so no rerun builds again. In a later attempt, `recover` takes the same files from the draft release and checks them, and the upload job checks the files only by their attestations. The upload job runs only when each of the four jobs ended with success.

### Who may do what

| Who | What |
|---|---|
| The owner | Gives the go. Makes the release tag with the owner's signing key, and pushes it. In the sdr-grader full tier, puts the reviewer on `pypi` back and removes it again. |
| An agent | May push the release tag only when the owner asks for that release, in the session, for the exact merge commit. It uses the owner's account and the owner's signing key. It never pushes a release tag on its own. |
| Unattended runs | Never publish, e.g., a scheduled job or CI. |
| Anyone else | Cannot create a `v*` tag, because a tag ruleset stops them. |

Six repositories state the agent rule, in these files.

- cja_auto_sdr, in `RELEASING.md` and `AGENTS.md`
- aa_auto_sdr, in `AGENTS.md` and `CLAUDE.md`
- aa-health-duckdb, in `docs/development.md`
- cja-health-duckdb, in `docs/development.md`
- cja-audit-log-monitor, in `docs/development.md`
- sdr-visualizer, in `docs/RELEASING.md` and `AGENTS.md`

The sdr-grader checklist says that the owner, or a helper on the owner's go, pushes the tag.

## The release steps

These steps are the common path in the seven repositories. Each repository's release doc adds its own steps, e.g., a record. Steps 2 and 3 differ per repository, as they say.

1. **Open the release pull request.** It sets the new version in the version files and adds the changelog section. The section of each repository below names its files.
2. **Merge it and wait for the checks on `main`.** `main` is protected, so the required checks must pass first. Use the merge method that the repository's release doc gives.
3. **Optional dry run.** Where the repository has one, choose "Run workflow" on the `release` workflow, or run `gh workflow run release.yml --ref main`. A dry run runs every job before the upload and uploads nothing.
   - It runs `checks`, `build` and `check-dist` in these repositories: cja_auto_sdr, aa_auto_sdr, aa-health-duckdb, cja-health-duckdb.
   - In sdr-visualizer it runs `browser-perf`, `gates`, `build` and `check-dist`.
   - cja-audit-log-monitor has no dry run. In sdr-grader, "Run workflow" starts a test harness, not a dry run of a release.
4. **Get the go.** The owner gives the go for the version and the merge commit, by its hash.
5. **Make the tag.** Make a signed, annotated tag on the merge commit.

   ```bash
   git switch main && git pull
   git tag -s vX.Y.Z <merge commit> -m "Release vX.Y.Z"
   ```

6. **Check the tag.** Run `git tag -v vX.Y.Z`. It must show a good signature.
7. **Push only that tag.** Run `git push origin vX.Y.Z`. This publishes the release. GitHub prints a notice that the push bypassed a tag ruleset, which is expected, as [The two tag rulesets](#the-two-tag-rulesets) says.
8. **Watch the run to its end.**

   ```bash
   run_id="$(gh run list --workflow release.yml --branch vX.Y.Z --limit 1 --json databaseId --jq '.[0].databaseId')"
   gh run watch "$run_id" --exit-status
   ```

9. **Check after publication.** Check that PyPI shows the version, e.g., on `https://pypi.org/project/<package>/`. Check that `gh release view vX.Y.Z` shows the files.
10. **Write the record.** sdr-visualizer and sdr-grader ask for a record of each release. The other five repositories ask for none.

## The gates before the upload

Every release workflow checks these things before anything is uploaded. A gate is a step of the build job, or of a job that the upload job waits for.

- **The tag.** It is a signed, annotated tag, and GitHub verifies its signature. The workflow reads the tag from the GitHub API, because a tag ruleset cannot require a signed tag.
- **The commit.** The tag points to the commit of the run, and that commit is on `main`.
- **The version.** The tag is `v` plus the version of the package.
- **The changelog.** `CHANGELOG.md` has a section for the version.
- **Lint and tests.** They pass on the tagged commit.
- **The build.** The files that are uploaded come from one build of the wheel and the source package. In cja-audit-log-monitor, the job `ci` also builds the package once more as a check, and that build is not uploaded.
- **The installed wheel.** The workflow installs the built wheel in a new environment and runs the command.

Nothing is uploaded unless the build ended with success. The upload is its own job, and it lists `build` and `check-dist` in `needs`. In sdr-grader it also waits for other jobs that check the built files. GitHub starts a job only when every job that it needs ended with success. So a failed gate stops the run before the upload. The upload job uploads the files that the build job made and `check-dist` checked, and it does not build again. The [release model](#nothing-is-uploaded-unless-the-build-ended-with-success) names the jobs that each upload job waits for, and the test that pins it.

The table shows which repository has which gate. A mark means that the gate is in that repository's `release.yml`.

| Gate | cja_auto_sdr | aa_auto_sdr | aa-health-duckdb | cja-health-duckdb | cja-audit-log-monitor | sdr-visualizer | sdr-grader |
|---|---|---|---|---|---|---|---|
| Tag is signed and annotated, and GitHub verifies it | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Tag points to the commit of the run | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Commit is on `main` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Tag matches the package version | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Changelog has a section for the version | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Lint | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Tests | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| The uploaded files come from one build | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Smoke test of the installed wheel | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| README links in the package work on PyPI | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Version files agree | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Upload job checks the files against `SHA256SUMS` | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

Some gates work in their own way in some repositories.

- In cja_auto_sdr, `scripts/check_pypi_readme_links.py` checks the README links. It reads the README with `markdown-it-py`. `checks` runs it on `README.md`, and `check-dist` runs it on the built packages. A test in `tests/test_check_pypi_readme_links.py` checks `README.md` with it too.
- In aa_auto_sdr, `scripts/check_distribution_readme_links.py` checks the README links in the built packages. It reads the README with `markdown-it-py`. It runs in `check-dist`. The job `gate` of `release-gate.yml` runs it for each pull request too, with the dev group.
- In aa-health-duckdb and cja-health-duckdb, a step of `check-dist` checks the README links in the built wheel. The step has no script of its own.
- In cja-audit-log-monitor, lint and the tests run in the job `ci`, which calls `ci.yml`. The build job stops when the repository is private, because `ci.yml` then skips its jobs.
- In cja-audit-log-monitor, `scripts/check_version_sync.py` checks that the version files agree. `scripts/check_pypi_readme_links.py` checks the README links in the built packages. The first runs in `build`, before the build, and the second runs in `check-dist`. The job `ci` and `scripts/ci.sh` run both too.
- In sdr-visualizer, the browser tests and the performance gates run in the job `browser-perf`. `scripts/release_gates.py` checks the tag and the changelog. Its command `versions` checks that the version files agree, and the `version-sync` check of each pull request runs it too. Its command `readme-links` checks the README links in the built packages, and the `lint` check of each pull request runs it too.
- In sdr-grader, `scripts/check_version_sync.py --tag` checks that the tag matches the version. It also checks the dated changelog heading. `scripts/verify_published_readme.py` checks the README links in `verify-prepublication`, before the upload. It checks the description on PyPI again after the upload. The smoke test installs the wheel and the source package on four Python versions. `check-dist` writes `release-artifacts.json`, which lists the built files and their provenance. The upload job checks the files against the build job's `SHA256SUMS`. In a later attempt of a run, `build` does not run, so the upload job checks the files only by their attestations.
- In aa-health-duckdb and cja-health-duckdb, `scripts/check_version_sync.py` checks that the version files agree. The lint workflow runs it for each pull request too.
- In aa-health-duckdb, the smoke test reads the version of the installed package with Python. It does not run `ahd --version`, which came with 0.1.25.
- In cja-health-duckdb, the smoke test also reads the version of the installed package with Python. It runs `chd --help`, and it does not run `chd --version`.

## The GitHub tag and the GitHub release

### The two tag rulesets

Each of the seven repositories has these two rulesets. Both cover the tags `refs/tags/v*` and are active.

| Ruleset | What it forbids | Who may bypass it |
|---|---|---|
| Protect release tags | Deleting a `v*` tag. Moving it with a force push. Updating it to point to another commit. | Nobody |
| Restrict release tag creation to owner | Creating a `v*` tag | The owner's account only |

So only the owner's account can create a release tag. Once a release tag exists, nobody can change it or delete it, not even the owner. A mistake therefore always needs a new version.

When the owner's account pushes a release tag, GitHub accepts the tag and prints a notice that the push bypassed the ruleset. The notice starts with `Bypassed rule violations for refs/tags/vX.Y.Z` and ends with `Cannot create ref due to creations being restricted`. This notice is expected and is not a rejection. An agent that pushes the tag with the owner's account sees the same notice. To check the push, compare the tag on GitHub, from `gh api repos/brian-a-au/<repository>/git/ref/tags/vX.Y.Z`, with the local tag, and check that the release workflow started.

These release docs name both rulesets.

- cja_auto_sdr, `RELEASING.md`
- aa_auto_sdr, `RELEASING.md`
- aa-health-duckdb, `docs/development.md`
- cja-health-duckdb, `docs/development.md`
- cja-audit-log-monitor, `docs/development.md`
- sdr-visualizer, `docs/RELEASING.md`
- sdr-grader, `docs/RELEASE_CHECKLIST.md`, in "Hosted controls"

### How each workflow makes the GitHub release

The workflow makes the GitHub release. Nobody makes a release by hand, and nobody adds or replaces its files by hand, except as a repository's recovery steps say.

| Repository | Job | How | Release notes | Assets |
|---|---|---|---|---|
| cja_auto_sdr | `github-release`, after the upload | `softprops/action-gh-release` | The `CHANGELOG.md` section | Wheel, source package, `SHA256SUMS` |
| aa_auto_sdr | `github-release`, after the upload | `softprops/action-gh-release` | The `CHANGELOG.md` section | Wheel, source package, `SHA256SUMS` |
| aa-health-duckdb | `github-release`, after the upload | `softprops/action-gh-release` | The `CHANGELOG.md` section and an install line | Wheel, source package, `SHA256SUMS` |
| cja-health-duckdb | `github-release`, after the upload | `softprops/action-gh-release` | The `CHANGELOG.md` section and an install line | Wheel, source package, `SHA256SUMS` |
| cja-audit-log-monitor | `github-release`, after the upload | `gh release create` | The text "See CHANGELOG.md for details." | Wheel, source package, `SHA256SUMS` |
| sdr-visualizer | `github-release`, after the upload | `softprops/action-gh-release` | Notes that GitHub writes | Wheel, source package, `SHA256SUMS` |
| sdr-grader | `draft-github` before the upload, `publish-github` after it | A draft release, published later with `gh release edit` | Notes that GitHub writes | Wheel, source package, `release-artifacts.json` |

In every repository the GitHub release becomes public only after the PyPI upload. In cja-audit-log-monitor, the job `github-release` attaches the `SHA256SUMS` that the build job wrote.

sdr-grader makes a draft release right after `check-dist`, before the smoke jobs. The draft holds the built files. The job `publish-github` checks that the draft still holds the exact files, and then it publishes the draft. On a tag push it runs in the `github-release` environment, which allows only `v*.*.*` tags and has no required reviewer. On a run started by hand it runs in the `release-verifier-harness` environment.

## The PyPI release

- **Trusted publishing.** Each workflow uploads with PyPI trusted publishing. GitHub gives the upload job a short-lived token that PyPI checks. No PyPI token is stored in any repository or in the Actions secrets. In six repositories, only the upload job gets the `id-token: write` permission. In sdr-grader, `build` also gets it, to make the build attestations.
- **The `pypi` environment.** The upload job runs in the `pypi` environment. The environment allows only tags that match `v*.*.*`. It has no required reviewer, so nothing waits for a person.
- **The registered names.** PyPI trusts one publisher for each project. The publisher names the repository. It also names the workflow file `release.yml` and the environment `pypi`. Never rename the workflow file or the environment, or PyPI refuses the upload.
- **Attestations.** PyPI keeps a publish attestation for each file that trusted publishing uploads. It is the provenance of the file, and it names the repository and the workflow. sdr-grader also makes GitHub build attestations for its files, in `build` and again after the upload.
- **The upload action.** Every workflow uploads with `pypa/gh-action-pypi-publish`, pinned to a commit.

These answers of the public GitHub API confirm the environments on 2026-12-01, and for cja-health-duckdb on 2026-12-17.

- Each of the seven repositories has a `pypi` environment with the tag rule `v*.*.*` and no required reviewer.
- sdr-grader also has a `github-release` environment with the tag rule `v*.*.*` and no required reviewer.

On a run started by hand, the sdr-grader jobs `publish-pypi` and `publish-github` run in the environment `release-verifier-harness`. That run publishes nothing.

## The checks after the upload

The jobs after the upload check what was published. They compare the public files with the files that the build job made.

| Check | cja_auto_sdr | aa_auto_sdr | aa-health-duckdb | cja-health-duckdb | cja-audit-log-monitor | sdr-visualizer | sdr-grader |
|---|---|---|---|---|---|---|---|
| Job | `verify-release` | `verify-release` | `verify` | `verify` | `verify` | `verify-publication` | `verify-pypi-publication`, `verify-public`, `verify-completion` |
| PyPI digests equal the built files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| GitHub release assets equal the built files | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Provenance for each file | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| Time limit on every wait | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| A wrong digest fails at once | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |
| A file on PyPI that was not built fails at once | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ | ✓ |

PyPI and GitHub can take some minutes to show a new version. So each check tries again a bounded number of times, and the job's time limit is above the sum of its waits. A wrong digest, or a file on PyPI that was not built, is a real mismatch. Every workflow fails on a real mismatch in the end. The PyPI wait loop of each workflow sets how soon.

- cja_auto_sdr waits only while PyPI does not list every built file, for at most 20 tries. It fails at once on both kinds of mismatch.
- aa_auto_sdr, aa-health-duckdb and cja-health-duckdb wait until PyPI lists every built file. They then compare names and digests, so both kinds of mismatch fail at once at that point.
- cja-audit-log-monitor waits only while PyPI does not list every built file, for at most 10 tries. It fails at once on both kinds of mismatch.
- sdr-visualizer fails at once on a file that was not built. It fails at once on a wrong digest after PyPI lists every built file.
- sdr-grader waits only while PyPI has no page for the version, or answers with a passing fault, e.g., HTTP 503. It then fails at once on both kinds of mismatch.

The provenance checks differ in what they ask.

- cja_auto_sdr and cja-audit-log-monitor check that PyPI has a provenance for each file.
- aa_auto_sdr checks that the provenance names the repository and `release.yml`.
- aa-health-duckdb and cja-health-duckdb check that an attestation names each file with its built digest.
- sdr-visualizer checks that the provenance names the repository and `release.yml`. It also checks that the provenance names the tag and the commit.
- sdr-grader checks its attestations with `gh attestation verify` before it uses the files. It also installs the public release and compares its output with the output of the built files.

A failure after the upload does not undo the release. The files are on PyPI already. The next section says what to do.

## Recovery

### A job fails before the upload

Nothing is on PyPI, and the version is not published.

1. Read the log of the failed job.
2. When the cause is in the code or in the files, fix it in a new pull request. Release the next patch version with a new tag. The old tag stays where it is.
3. When the cause is outside the code, e.g., a network error, the aa_auto_sdr release doc says that a rerun of the failed jobs can finish the release. sdr-grader has its own rules, below.

### A job fails after the upload

The files are on PyPI. PyPI never takes the same file twice.

1. Read the log of the failed job first.
2. When the cause is outside the files, e.g., PyPI was slow, choose "Re-run failed jobs". It runs the failed job and the jobs after it, with the files that the build job kept. It does not upload again.
3. Never choose "Re-run all jobs" after the upload. It builds the files again and runs the upload job again. PyPI refuses the files because they already exist, so the upload job fails and the run stops. A new source package would also have other digests than the published one.
4. When a check found a real mismatch, rerun nothing. Find the cause, and release the next patch version.

A rerun of the failed jobs needs the files that the build job kept. GitHub keeps them for a limited time, so rerun soon.

In cja-audit-log-monitor, a rerun of `github-release` fails when the release already exists. Its release doc then says to add a missing file by hand and run the checks of `verify` by hand. It also says not to write a new `SHA256SUMS`.

### The rules that always hold

- A version is never published twice.
- A tag is never moved.
- When the run of a tag cannot finish, the release is abandoned. The tag stays, and the next patch version is used.

sdr-grader 1.8.1 is the one real case. Its tag `v1.8.1` exists, and no file of 1.8.1 reached PyPI or a GitHub release. The run stopped at the README link check before the draft existed. A rerun of the failed jobs then passed the link check, but GitHub skipped the draft job. 1.8.2 replaced 1.8.1 with the same product code.

### sdr-grader

sdr-grader has its own [recovery table](https://github.com/brian-a-au/sdr-grader/blob/main/docs/RELEASE_CHECKLIST.md#recovery-procedure). Follow it, not the steps above. Before each rerun, find the state of the release in the table and use only the recovery of that row.

| State of the release | Recovery |
|---|---|
| No exact draft exists, and no file is on PyPI. A job before the draft failed. | Rerun nothing. Keep the tag, and release a new version from a new commit. |
| No file is on PyPI, and the release is still a draft with the exact files. | A complete rerun ("Re-run all jobs"). |
| Some files are on PyPI with the right digests, and the exact draft exists. | A complete rerun. Only the missing file is uploaded. |
| All files are on PyPI with the right digests, and the exact draft exists. | A complete rerun. The upload is skipped, and publication goes on with the same files. |
| A file name or a digest on PyPI differs from the built files. | Stop. Upload nothing, and do not publish the draft. Choose a new version only after a review. |
| The GitHub release is public, and a check of the public files fails. | "Re-run failed jobs" only. Never build or replace a file. |

In a complete rerun, `build` does not run again. `recover` takes the files from the draft and checks them. The checklist also says why a rerun of the failed jobs is not used for a job behind a success condition. GitHub skipped such jobs in these reruns.

### Has a repository used this recovery?

| Repository | Used in a real release | Source |
|---|---|---|
| cja_auto_sdr | No | `RELEASING.md` |
| aa_auto_sdr | No | `RELEASING.md` |
| aa-health-duckdb | No. Its release 0.1.25 needed no recovery. | `docs/development.md` |
| cja-health-duckdb | No. Its release 0.1.0 needed no recovery. | `docs/development.md` |
| cja-audit-log-monitor | No | `docs/development.md` |
| sdr-visualizer | No | `docs/RELEASING.md` |
| sdr-grader | Yes, in the runs of 1.8.0 and 1.8.1 | `docs/RELEASE_CHECKLIST.md`, `docs/releases/1.8.2-readiness.md` |

## Per repository

### cja_auto_sdr

- **PyPI package.** `cja-auto-sdr`
- **Commands.** `cja_auto_sdr` and `cja-auto-sdr`
- **Release workflow.** `release.yml`. Its jobs run in this order: `checks` → `build` → `check-dist` → `publish` → `github-release` → `verify-release`.
- **Release doc.** [`RELEASING.md`](https://github.com/brian-a-au/cja_auto_sdr/blob/main/RELEASING.md)
- **Version files.** `src/cja_auto_sdr/core/version.py` holds the version. `scripts/check_version_sync.py` checks the version in 8 tracked files.
- **Changelog.** A heading per version, e.g., `## [3.14.1] - 2026-11-30`, under an `Unreleased` section.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - A dry run with "Run workflow". It runs `checks`, `build` and `check-dist`, without the tag checks.
  - `scripts/check_version_sync.py --require-tag` and `scripts/update_test_counts.py --check` run in `checks`.
  - The unit tests have a coverage gate of 95%.

### aa_auto_sdr

- **PyPI package.** `aa-auto-sdr`
- **Commands.** `aa_auto_sdr` and `aa-auto-sdr`
- **Release workflow.** `release.yml`. Its jobs run in this order: `checks` → `build` → `check-dist` → `publish` → `github-release` → `verify-release`.
- **Release doc.** [`RELEASING.md`](https://github.com/brian-a-au/aa_auto_sdr/blob/main/RELEASING.md)
- **Version files.** `src/aa_auto_sdr/core/version.py` is the single source. `tests/test_version.py` holds the expected version. `scripts/check_version_sync.py` checks that `pyproject.toml` and the top changelog heading agree with `version.py`.
- **Changelog.** A heading per version, e.g., `## [1.26.1] — 2026-11-30`.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - A dry run with "Run workflow". It runs `checks`, `build` and `check-dist`.
  - `checks` also runs `uv lock --check` and the version sync check.
  - The smoke test in `check-dist` installs the wheel with pip on Python 3.11 to 3.15.

### aa-health-duckdb

- **PyPI package.** `aa-health-duckdb`
- **Command.** `ahd`
- **Release workflow.** `release.yml`. Its jobs run in this order: `checks` → `build` → `check-dist` → `publish` → `github-release` → `verify`.
- **Release doc.** [`docs/development.md`](https://github.com/brian-a-au/aa-health-duckdb/blob/main/docs/development.md#release-a-new-version), section "Release a new version"
- **Version files.** `version` in `pyproject.toml` holds the version. `uv.lock` and `tool_version` in `known-differences.json` repeat it, and `scripts/check_version_sync.py` checks that they agree. The release pull request also puts the new tag in the download links of `docs/email-alerts.md` and `docs/slack-alerts.md`, and tests check it.
- **Changelog.** A heading per version, e.g., `## 0.1.25 (2026-12-01)`.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - A dry run with "Run workflow". It runs `checks`, `build` and `check-dist`.
  - `scripts/check_version_sync.py` runs in `checks`, before the build, also on a dry run.
  - Lint also runs `mypy`. The tests have a coverage gate of 95%.
  - `scripts/check_wheel.py` runs the installed wheel on made-up data, so a missing data file stops the release.
  - `ahd --version` came with 0.1.25. The smoke test does not run it.

### cja-health-duckdb

- **PyPI package.** `cja-health-duckdb`
- **Command.** `chd`
- **Release workflow.** `release.yml`. Its jobs run in this order: `checks` → `build` → `check-dist` → `publish` → `github-release` → `verify`.
- **Release doc.** [`docs/development.md`](https://github.com/brian-a-au/cja-health-duckdb/blob/main/docs/development.md#release-a-new-version), section "Release a new version"
- **Version files.** `version` in `pyproject.toml` holds the version. `uv.lock` and `tool_version` in `known-differences.json` repeat it, and `scripts/check_version_sync.py` checks that they agree. The release pull request also puts the new tag in the download links of `docs/email-alerts.md` and `docs/slack-alerts.md`, and tests check it.
- **Changelog.** A heading per version, e.g., `## 0.1.0 (2026-12-17)`.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - A dry run with "Run workflow". It runs `checks`, `build` and `check-dist`.
  - `scripts/check_version_sync.py` runs in `checks`, before the build, also on a dry run.
  - Lint also runs `mypy`. The tests have a coverage gate of 95%.
  - `scripts/check_wheel.py` runs the installed wheel on made-up data, so a missing data file stops the release.
  - The smoke test runs `chd --help` and reads the version of the installed package with Python. It does not run `chd --version`.

### cja-audit-log-monitor

- **PyPI package.** `cja-audit-log-monitor`
- **Command.** `cja-audit-log-monitor`
- **Release workflow.** `release.yml`. Its jobs run in this order: `ci` → `build` → `check-dist` → `publish` → `github-release` → `verify`.
- **Release doc.** [`docs/development.md`](https://github.com/brian-a-au/cja-audit-log-monitor/blob/main/docs/development.md#releases), section "Releases"
- **Version files.** `version` in `pyproject.toml` holds the version. `tool_version` in `known-differences.json` and `uv.lock` repeat it, and `scripts/check_version_sync.py` checks that they agree.
- **Changelog.** Change fragments. Each pull request adds a file to `changes/`. At release time, `python scripts/changelog.py release <version>` writes the dated section, e.g., `## [0.1.7] - 2026-11-30`, and deletes the fragments.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - `scripts/ci.sh` runs the checks of `ci.yml` on a local machine.
  - `build` builds into `dist/packages` and writes `SHA256SUMS` to `dist/`. The upload takes only `dist/packages`, so `SHA256SUMS` does not go to PyPI.
  - `scripts/check_version_sync.py` runs in `build`, and `scripts/check_pypi_readme_links.py` runs in `check-dist`. The job `ci` and `scripts/ci.sh` run both too.
  - The job `ci` runs `ci.yml` on the tagged commit, with tests on four Python versions and on the lowest and newest dependencies.
  - It has no dry run, because the workflow has no "Run workflow" trigger.

### sdr-visualizer

- **PyPI package.** `sdr-visualizer`
- **Commands.** `sdr-visualizer` and `cja-lineage`
- **Release workflow.** `release.yml`. Its jobs run in this order: `browser-perf` → `gates` → `build` → `check-dist` → `publish` → `github-release` → `verify-publication`.
- **Release doc.** [`docs/RELEASING.md`](https://github.com/brian-a-au/sdr-visualizer/blob/main/docs/RELEASING.md)
- **Version files.** These files hold the version, and `scripts/release_gates.py versions` checks that they agree.
  - `pyproject.toml`
  - `src/sdr_visualizer/__init__.py`
  - `uv.lock`
  - `tool_version` in `known-differences.json`
  - Each HTML file under `examples/`
- **Changelog.** A heading per version, e.g., `## [1.3.4] - 2026-11-30`, with a link definition for the version.
- **Release assets.** Wheel, source package, `SHA256SUMS`
- **Own additions.**
  - Release tiers. Each release is in one of three tiers, from patch to full. The tier sets the checks and the record.
  - A record of each release, posted as a comment on the release pull request, from the template of its tier.
  - `scripts/release_gates.py` checks the tag and the changelog before the upload. It checks the publication after the upload.
  - `scripts/release_gates.py` also checks that the version files agree, and that the README links in the built packages work on PyPI. The first check runs in `gates`, and the second runs in `check-dist`. Both run on a dry run too.
  - `scripts/check_workflow_policy.py` checks the release workflow, e.g., that the upload job needs every gate job.
  - The job `browser-perf` runs the browser tests and the performance gates.
  - A dry run with "Run workflow".

### sdr-grader

- **PyPI package.** `sdr-grader`
- **Command.** `sdr-grader`
- **Release workflow.** `release.yml` with these jobs in order of need.
  1. `candidate`
  2. `build`, in the first attempt only, or `recover`, in a later attempt
  3. `check-dist`, in the first attempt only
  4. `draft-github`
  5. `install-smoke` and `plugin-smoke`
  6. `verify-prepublication`
  7. `publish-pypi`
  8. `verify-pypi-publication`
  9. `publish-github`
  10. `verify-public`
  11. `verify-completion`
- **Release doc.** [`docs/RELEASE_CHECKLIST.md`](https://github.com/brian-a-au/sdr-grader/blob/main/docs/RELEASE_CHECKLIST.md)
- **Version files.** `src/sdr_grader/__init__.py`. `scripts/check_version_sync.py` checks it with the changelog and other files.
- **Changelog.** A heading per version, e.g., `## 1.8.2 — 2026-12-01`, under an `Unreleased changes` section.
- **Release assets.** Wheel, source package, `release-artifacts.json`
- **Own additions.**
  - Release tiers. Each release is in one of three tiers, from patch to full.
  - A record of each release in `docs/releases/<version>-readiness.md`.
  - The draft release holds the built files before any smoke job runs. Its files do not change after that.
  - `verify-prepublication` checks the links of the README before the upload.
  - The `github-release` environment guards the job that publishes the draft.
  - `scripts/retry_gh.py` tries a GitHub call again on a passing fault, e.g., HTTP 503, for at most 60 seconds.
  - In the full tier, the owner puts a required reviewer back on `pypi` before the tag push and removes it after publication.
  - "Run workflow" starts a test harness with made-up cases. It publishes nothing.

## Known limits

- The first six repositories changed their release workflow on 2026-12-01. The first release of each of them after that date is the first real run of its new gates, its new checks after the upload and the upload with no approval step. The run of that release shows how they went. cja-health-duckdb had this workflow from the start, and its first release, 0.1.0, was the first real run of it.
- In sdr-grader, the draft-first order and the README link check first ran in a real release in 1.8.2. The signed tag gate, `scripts/retry_gh.py` and the release with no approval step first ran in a real release in 1.9.0.
- The smoke test of aa-health-duckdb reads the version of the installed package with Python. It does not run `ahd --version`, although 0.1.25 has that command.
- The smoke test of cja-health-duckdb also reads the version with Python. It does not run `chd --version`, although 0.1.0 has that command.

## Versions of this standard

The version is in the file name. A change that a repository must act on, e.g., a new gate, gets a new version number, and the old file stays. A change that asks nothing new of a repository, e.g., a fix to a fact, can go into this file. The list below then names it with its date.

## Changes to version 1

### 2026-12-17

- The standard covers cja-health-duckdb, which made its first release, 0.1.0, on 2026-12-17. Its release workflow has the same six jobs and the same gates as the release workflow of aa-health-duckdb. The summary, the tables, the lists of repositories and a new section under [Per repository](#per-repository) name it. The known limits say that its first release was the first real run of its workflow. This asks nothing new of the other repositories.

### 2026-12-09

- The section on the tag rulesets and step 7 of the release steps say that GitHub prints a notice when the owner's account bypasses the ruleset on a tag push, and that the notice is not a rejection.
- The job names and the job order follow the release workflows after the change that keeps development packages out of the build. Each repository now has a job `check-dist` between `build` and the upload. In cja_auto_sdr, aa_auto_sdr, aa-health-duckdb and sdr-visualizer, lint and the tests moved from `build` to a job before it. This changes only the text.
- The sdr-grader upload job checks the files against `SHA256SUMS` in the first attempt of a run, as in the other repositories.
- The summary table gives the new number of jobs of each release workflow.
- The standard now describes `main` on 2026-12-09.

### 2026-12-08

- The summary table links each repository's latest release in place of a version number, so it no longer goes out of date with each release.
- Step 2 of the common path no longer lists a merge method per repository. The repository's release doc gives it.
- The known limits say which release first ran the new gates in general terms, and name the sdr-grader release that ran its new parts.

### 2026-12-01

- The first version.
