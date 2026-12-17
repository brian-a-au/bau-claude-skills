# Standards

This folder holds the standards that the Adobe tooling repos share. It has three standards.

- [The Adobe credentials standard, version 1](adobe-credentials-v1.md)
- [The release standard, version 1](release-v1.md)
- [The Dependabot standard, version 1](dependabot-v1.md)

## Adobe credentials standard, version 1

The standard says how a tool finds, checks, shows and protects an Adobe OAuth Server-to-Server credential. A credential is the four fields `org_id`, `client_id`, `secret` and `scopes`. The standard covers seven tools: `aa_auto_sdr`, `aa-health-duckdb`, `cja_auto_sdr`, `cja-health-duckdb`, `cja-audit-log-monitor`, `sdr-visualizer` and `sdr-grader`.

The rules have three levels. The levels are ordered by how much a rule can change for a person who already uses a tool.

| Level | What it covers | Rules |
|---|---|---|
| 1, safety | A tool never prints any part of a secret, and it shows the client ID masked. The files it writes are private. It checks profile names. | L1.1 to L1.4 |
| 2, visibility | The tools share field names, variable names and a profile folder per product. Each tool has a config check that does not call Adobe, and a live test that reports sign-in and product access as two results with shared codes. | L2.1 to L2.6 |
| 3, strict lookup | A tool looks for a credential in one order and takes all four fields from one source. A tool has no default scopes. A value in `.env` is read as written. | L3.1 to L3.4 |

The standard also gives a fixed form for a notice or an error that a tool prints on stderr, `Notice [code]: message` and `Error [code]: message`. The form is advice in version 1. With it, a tool that runs another tool as a child process can show that tool's notices and errors.

The standard says that Levels 1 and 2 do not change which credential a tool uses, and that Level 3 can. Rule L2.4 is a known exception, which the standard lists under its known faults. A tool therefore first prints a notice when a Level 3 rule would change the result, and applies the rule in a later release that it names.

The standard is a target. It does not describe any one tool as it is today. Each tool repo has a `known-differences.json` file that lists the rules the tool does not meet yet.

The standard also lists the known faults of version 1, e.g., two parts of the text that disagree, and says what a tool does until a later version settles them.

Version 1 comes with 89 shared test cases. Each tool runs the cases that apply to it. 29 cases test Level 1, 40 test Level 2 and 20 test Level 3.

## Release standard, version 1

The standard says how the seven tool repos release a new version. A release is a version on PyPI and a GitHub release, both made from one signed tag. The owner gives the go for the exact merge commit. The tag push then publishes with no approval step. The release workflow of each repo checks the tag and the built files before the upload. It checks PyPI and the GitHub release after the upload.

The standard describes each repo as it is today. It holds these parts.

- The release steps that hold in every repo
- A table of the gates of each repo
- The recovery steps for a failed run
- One short section per repo

Each repo's own release doc has the detail.

## Dependabot standard, version 1

The standard says how the eight repos handle the pull requests that Dependabot opens. It sets one schedule, one set of groups and a wait after each release. An update of a short list of trusted development tools merges with no person when a shared review script allows it and every required check passes. The owner merges every other update, e.g., an update of a runtime dependency or a GitHub Action. Security updates have a time limit by severity. The release workflow builds each package in a job that installs no development package.

Every repo meets the standard, the first seven since 2026-12-09 and cja-health-duckdb since its start on 2026-12-16. Its section "Per repository" lists the exceptions.

## Files

| File | What it is |
|---|---|
| [`adobe-credentials-v1.md`](adobe-credentials-v1.md) | The rules of the Adobe credentials standard |
| [`release-v1.md`](release-v1.md) | The release standard |
| [`dependabot-v1.md`](dependabot-v1.md) | The Dependabot standard |
| [`codes-v1.json`](codes-v1.json) | The codes for the results of the live test, and for errors, notices and warnings |
| [`schemas/`](schemas/) | The JSON shapes for the config check, the live test and a tool's list of known differences |
| [`cases/adobe-credentials-v1/`](cases/adobe-credentials-v1/) | The shared test cases |
| [`cases/README.md`](cases/README.md) | The format of a case and how a tool runs the cases |
| [`sync_cases.py`](sync_cases.py) | Copies the cases, the shapes and the codes into a tool repo, and removes the copied files that the standard no longer has |
| [`dependabot/dependabot_review.py`](dependabot/dependabot_review.py) | The shared review script that decides whether a Dependabot pull request may merge with no person |
| [`sync_dependabot.py`](sync_dependabot.py) | Copies the review script into a repo's `scripts` folder and records its commit and SHA-256 |
| [`dependabot/dependabot-policy.yml`](dependabot/dependabot-policy.yml) | The template of the `dependabot-policy` workflow |
| [`dependabot/dependabot-auto-merge.yml`](dependabot/dependabot-auto-merge.yml) | The template of the `dependabot-auto-merge` workflow |
| [`dependabot/dependabot.yml`](dependabot/dependabot.yml) | The template of `.github/dependabot.yml` |

The version is in the file names. The rest of this paragraph is about the credentials standard, and [`release-v1.md`](release-v1.md#versions-of-this-standard) says how the release standard changes. From the first release of a tool against version 1 on, a change that would make a passing tool fail gets a new version number, and the old files stay. A change that cannot make a passing tool fail can go into the files of the current version, and the standard lists it with its date.
