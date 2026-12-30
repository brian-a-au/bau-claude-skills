---
name: aa-auto-sdr
description: Run the aa_auto_sdr CLI to generate Solution Design Reference docs from Adobe Analytics report suites (Excel/CSV/JSON/HTML/Markdown/Ossie), batch and sample across suites, snapshot and diff for change tracking, template-fill the Adobe BRD/SDR template, and gate on quality. Use for Adobe Analytics SDR generation, audits, or CI checks.
---

# aa-auto-sdr

Guide for the [`aa_auto_sdr`](https://github.com/brian-a-au/aa_auto_sdr) CLI, which automates Solution Design Reference (SDR) documentation from Adobe Analytics report suites using the Analytics 2.0 API. It is read-only against Adobe Analytics.

## When to use

- Generating SDR docs from Adobe Analytics report suites.
- Documenting many suites in one batch, or sampling a subset.
- Snapshotting and diffing report suites to track configuration changes.
- Filling the official Adobe BRD/SDR Excel template.
- Gating a pipeline on naming or quality rules.

For the Adobe API credentials this tool needs, use the `adobe-analytics-api-setup` skill. To turn the JSON output into a browsable catalog, use the `sdr-visualizer` skill. To grade an implementation, use the `sdr-grader` tool and its skill. For a full generate-grade-visualize workflow, use `sdr-workflow`. For the complete flag matrix, see [reference.md](reference.md).

## Install and configure

```bash
uv tool install aa-auto-sdr           # PyPI (recommended)
uvx aa-auto-sdr --list-reportsuites   # run once without installing
pip install aa-auto-sdr              # pip alternative
```

Requires Python 3.11+. The CLI command is `aa_auto_sdr` (underscore). For completion and Notion support: `uv tool install "aa-auto-sdr[completion,notion]"`. Since 1.26.0, `python-dotenv` is a required dependency, so every install reads `.env`. The `env` extra is now empty, and it still installs.

Credentials resolve in this order: `--profile NAME` or `--config PATH` > `AA_PROFILE` > environment variables > `.env` in the working folder > `config.json` in the working folder. `--config` reads a JSON credential file at any path. `--config` together with `--profile` is an error (exit 2). The four fields always come from one source. The lookup uses the first source that holds any of them. If that source holds only some, the run stops with exit 10 and `Error [partial_source]`, which names the missing fields. In `.env`, only the upper-case names are read, and each value is read as written, with no `${NAME}` filled in. Fields: `ORG_ID` (`...@AdobeOrg`), `CLIENT_ID`, `SECRET`, `SCOPES` (for example `openid,AdobeID,additional_info.projectedProductContext`).

For multiple orgs, use profiles (stored in `~/.aa/orgs/<name>/config.json`). A profile name starts with a letter or a digit and has 64 characters or fewer. It holds letters, digits, dots, underscores and hyphens. A name that breaks the rule exits 10 with `invalid profile name`. The tool writes the profile file with mode 0600 and creates new profile folders with mode 0700.

```bash
aa_auto_sdr --profile-add prod        # capture credentials interactively
aa_auto_sdr <RSID> --profile prod
aa_auto_sdr --profile-test prod       # sign-in, then the company check
```

## Verify setup

```bash
aa_auto_sdr --show-config             # which credential source resolved, no call to Adobe
aa_auto_sdr --list-reportsuites       # list accessible report suites
```

`--show-config` and `--config-status` make no network call. They show the client ID as its first 4 characters, `****`, and its last 4 characters, and the secret only as `****`. Add `--format json` for the JSON shape `adobe-credentials/v1/config-check`. The exit code is 0 when a credential was found and 10 when not. A file that the tool cannot use, e.g., a `--config` file that does not exist, is the problem `file_unreadable`. When no source gives a credential, the problem is `no_credential`.

`--profile-test NAME` reports sign-in and the company check as two results. Add `--format json` for the JSON shape `adobe-credentials/v1/live-test`. A failed result has one of these codes:

- `bad_client_id`, `bad_secret`, `scopes_rejected` or `sign_in_failed` at sign-in. HTTP 429 or a 5xx status at sign-in is always `sign_in_failed`, and you can wait a few minutes and try again.
- `no_product_access` when sign-in worked and the credential sees no Analytics company, or Analytics answers HTTP 401 or 403. Add the technical account to an Analytics product profile.
- `product_check_failed` when Analytics answers, but the answer shows neither access nor missing access, e.g., HTTP 503 after the retries.
- `unreachable` when no answer came, at either step.

Every command that talks to Adobe makes the same company check. `no_product_access` exits 11, and `product_check_failed` exits 12.

Since 1.27.0, the lookup is strict, as Level 3 of the credentials standard asks. An error that stops the lookup is one line on stderr in the form `Error [code]: message`, e.g., `Error [partial_source]: ...`. A notice is one line in the form `Notice [code]: message`. The only notice is `dotenv_and_config_differ`, which says that `.env` and `config.json` hold different credentials and the run uses `.env`. A notice never changes the exit code. Under `--output -`, the error line comes first and the JSON error envelope is on the last line of stderr.

A profile folder that already exists under a name that breaks the rule is not read and not written. The command exits 10 with `invalid_profile_name`, and the error gives the command that renames the folder.

## Generate

```bash
aa_auto_sdr <RSID>                    # single suite (Excel default)
aa_auto_sdr "Report Suite Name"       # by name (case-insensitive exact match)
aa_auto_sdr <RSID> --open             # open the result
aa_auto_sdr RS1 RS2 RS3               # batch (auto-detected)
aa_auto_sdr --batch RS1 RS2 --workers 4 --fail-fast
aa_auto_sdr --batch RS1 RS2 RS3 RS4 RS5 --sample 2 --sample-seed 42   # reproducible sample
```

Formats: `--format json|csv|html|markdown|excel|notion|ossie|all`. `ossie` writes an Apache Ossie semantic model and a portability report, and is not part of `all`. Aliases: `reports` (Excel+Markdown), `data` (CSV+JSON), `ci` (JSON+Markdown). Fill the Adobe template with `--template ~/aa_en_BRD_SDR_template.xlsx`.

## Snapshots, diff, and trend

```bash
aa_auto_sdr <RSID> --snapshot                         # capture alongside generation
aa_auto_sdr <RSID> --auto-snapshot --keep-last 10     # snapshot every run, keep 10
aa_auto_sdr --list-snapshots <RSID> --profile prod    # needs --profile or --snapshot-dir
aa_auto_sdr --diff <RSID>@latest <RSID>@previous      # compare two snapshots
aa_auto_sdr --diff a.json b.json --format pr-comment  # GitHub-friendly diff
aa_auto_sdr <RSID> --trending-window 30d --profile prod   # 30-day drift
```

Snapshots live in `~/.aa/orgs/<profile>/snapshots/`. Without `--profile`, they are saved in `~/.aa/orgs/default/snapshots/`, so give the same `--profile` when you save and when you compare. `--snapshot-dir PATH` sets another folder. Diff tokens include `<RSID>@latest`, `<RSID>@previous`, a timestamp, or `git:REF:path`.

A snapshot is not the file that `sdr-grader` and `sdr-visualizer` read. They read the SDR JSON file that `--format json` writes, and they stop with an error on a snapshot.

## Watch mode

```bash
aa_auto_sdr rs_prod_us --watch --interval 1h --watch-threshold 5
aa_auto_sdr rs_prod_us --watch --interval 1h --agent-mode   # NDJSON output
aa_auto_sdr rs_prod_us --watch --interval 1h --git-commit --git-push
```

## Quality gates for CI

```bash
aa_auto_sdr <RSID> --audit-naming --quality-report json
aa_auto_sdr <RSID> --flag-stale
aa_auto_sdr <RSID> --fail-on-quality HIGH             # exit non-zero if HIGH or worse
aa_auto_sdr --diff a.json b.json --warn-threshold 10  # exit 3 if >= 10 changes
```

## Common troubleshooting

```bash
aa_auto_sdr --validate-config         # validate credentials
aa_auto_sdr --exit-codes              # list every exit code
aa_auto_sdr --explain-exit-code 11    # explain a code plus remediation
```

Exit `0` is success; exit `3` is the `--warn-threshold` gate. Exit `10` is a bad config or a missing credential, `11` a sign-in failure or no Analytics company, and `12` a failed Analytics API request. Pipe-path failures print a machine-readable JSON error envelope on stderr. For auth errors (`401`/`403`), see the `adobe-analytics-api-setup` skill.
