---
name: cja-auto-sdr
description: Run the cja_auto_sdr CLI to generate Solution Design Reference docs from Adobe CJA Data Views, diff and snapshot changes, run org-wide governance reports, and publish to Notion. Use for CJA SDR generation, audits, or migration validation.
---

# cja-auto-sdr

Guide for the [`cja_auto_sdr`](https://github.com/brian-a-au/cja_auto_sdr) CLI, which automates Solution Design Reference (SDR) documentation from Adobe Customer Journey Analytics.

## When to use

- Generating SDR docs from CJA Data Views.
- Diffing Data Views or tracking configuration changes over time.
- Running an org-wide governance report across many Data Views.
- Publishing an SDR registry to Notion.
- Setting up CJA audits in CI/CD.

For the Adobe API credentials this tool needs, use the `adobe-cja-api-setup` skill. For a full generate-grade-visualize workflow, use the `sdr-workflow` skill. For the complete flag matrix, see [reference.md](reference.md).

## Install and configure

```bash
uv tool install cja-auto-sdr          # PyPI (recommended)
uvx cja-auto-sdr --list-dataviews     # run once without installing
pip install cja-auto-sdr              # pip alternative
```

Requires Python 3.11+. The CLI command is `cja_auto_sdr` (underscore). For clustering, env, completion, and Notion support: `uv tool install "cja-auto-sdr[full]"`.

Since 3.15.0, the tool looks for the credential in one strict order, Level 3 of the Adobe credentials standard:

1. `--profile NAME` or `--config-file PATH`. Giving both is the error `profile_and_config_both_given`. `--config` is a second name for `--config-file`.
2. A profile named by `CJA_PROFILE`.
3. The environment variables.
4. A `.env` file in the working folder.
5. `./config.json`.

The first source that holds any credential field is used whole. If it lacks a field, the run stops with the error `partial_source` and names the missing fields. The tool never takes some fields from one source and the rest from another, and it never falls back to a lower source. A profile is its `config.json` only.

The tool reads `.env` as a source of its own and does not load it into the environment. It reads only the working folder, not parent folders, and it reads each value as written, so `${NAME}` is not filled in. Only upper case names count, and `.env` cannot set `CJA_PROFILE`. Set `PYTHON_DOTENV_DISABLED=1` to skip `.env`. Fields: `ORG_ID` (`...@AdobeOrg`), `CLIENT_ID`, `SECRET`, `SCOPES`. All four are required. The Developer Console project needs both the CJA API and the AEP API. Generate a template with `cja_auto_sdr --sample-config`.

For multiple orgs, use profiles (stored in `~/.cja/orgs/<name>/`, or in `$CJA_HOME/orgs/` when `CJA_HOME` is set). A profile name starts with a letter or a digit and has 64 characters or fewer. It holds letters, digits, dots, underscores and hyphens.

```bash
cja_auto_sdr --profile-add client-a   # create interactively
cja_auto_sdr --profile client-a --list-dataviews
cja_auto_sdr --profile-test client-a  # sign-in, then the data views call
```

The tool creates a new profile folder with mode 0700 and writes `config.json` in it with mode 0600. When the group or other users can read a credential file, the tool prints the warning `file_readable_by_others`. Run `chmod 600` on that file.

## Verify setup

```bash
cja_auto_sdr --show-config            # where the credential comes from, no API call
cja_auto_sdr --validate-config        # check credentials and connectivity
cja_auto_sdr --list-dataviews         # list accessible Data Views
```

`--show-config` lists every source that holds a value, with the path of each file. It shows the client ID as its first 4 characters, `****`, and its last 4 characters, and it never shows the secret. It exits 0 when the credential is ready to use and 1 when it is not. Add `--format json` for the JSON shape `adobe-credentials/v1/config-check`. A file that the tool cannot use, e.g., a config file that is not valid JSON, is the problem `file_unreadable`. When no source gives a credential, the problem is `no_credential`.

`--profile-test NAME` reports sign-in and the data views call as two results. It exits 0 when both pass and 1 when one fails. Add `--format json` for the JSON shape `adobe-credentials/v1/live-test`. A failed result has one of these codes:

- `bad_client_id`, `bad_secret`, `scopes_rejected` or `sign_in_failed` at sign-in. HTTP 429 or a 5xx status at sign-in is always `sign_in_failed`, and you can wait a few minutes and try again.
- `no_product_access` when CJA answers HTTP 401 or 403. Add the CJA API and the AEP API to the credential, and add its technical account to a CJA product profile.
- `product_check_failed` when CJA answers, but the answer shows neither access nor missing access, e.g., HTTP 503 after the retries.
- `unreachable` when no answer came, at either step.

When the lookup stops, the tool prints one line on stderr that starts with `Error [code]:`, e.g., `Error [partial_source]: ...`. With `--log-format json` or `--agent-mode`, it is a JSON log record instead, with `code`, `kind` set to `error`, and `missing` for a partial source.

The one notice left is `dotenv_and_config_differ`. The tool prints it when `.env` gives the credential and `./config.json` holds a different one. A notice never changes the result or the exit code. The tool also prints warnings, each on a line that starts with `Warning [code]:`, e.g., `profile_dotenv_not_read` when a profile folder holds a `.env` file, which the tool does not read.

Upgrading from 3.14 can change which credential the tool uses. Run `cja_auto_sdr --show-config` to see the source it picks.

## Generate

```bash
cja_auto_sdr dv_12345                 # single Data View by ID (Excel default)
cja_auto_sdr "Production Analytics"   # by name (exact match)
cja_auto_sdr dv_12345 --open          # open the result
cja_auto_sdr dv_12345 --stats         # quick component count, no full report
cja_auto_sdr dv_1 dv_2 dv_3 --continue-on-error   # batch, keep going on failure
cja_auto_sdr dv_12345 --format all --output-dir ./reports
```

Formats: `excel` (default), `csv`, `json`, `html`, `markdown`, `notion`, `ossie`, `all`. `ossie` is not part of `all`. Add inventory sheets with `--include-segments`, `--include-derived`, `--include-calculated`, or `--include-all-inventory`.

## Diff and snapshots

```bash
cja_auto_sdr --diff dv_12345 dv_67890 --changes-only      # compare two Data Views
cja_auto_sdr dv_12345 --snapshot ./baseline.json          # save a snapshot
cja_auto_sdr dv_12345 --diff-snapshot ./baseline.json     # current vs snapshot
cja_auto_sdr --compare-snapshots ./old.json ./new.json    # two files, no API calls
cja_auto_sdr --diff dv_12345 dv_67890 --format markdown   # or json, excel
```

Watch for drift: `cja_auto_sdr --watch dv_12345 --interval 1h --watch-threshold 5`. When you generate an SDR, `--git-commit` also commits the data view to a git repository (add `--git-push` to push). It has no effect with a diff or with `--snapshot`.

`sdr-grader` and `sdr-visualizer` do not read the file that `--snapshot` writes. They read the SDR JSON file from `--include-all-inventory --format json`.

## Org report and Notion

```bash
cja_auto_sdr --org-report --cluster                       # governance across all Data Views
cja_auto_sdr --org-report --duplicate-threshold 5 --fail-on-threshold   # exit 2 above 5 near-duplicate pairs
cja_auto_sdr dv_12345 --format notion --notion-create-database   # first-time Notion registry
```

`--fail-on-threshold` has no effect without `--duplicate-threshold` or `--isolated-threshold`. `--cluster` needs the `clustering` extra, which `[full]` includes.

## Quality gates for CI

```bash
cja_auto_sdr dv_12345 --fail-on-quality HIGH              # exit 2 if HIGH or worse
cja_auto_sdr --diff dv_prod dv_staging --warn-threshold 10   # exit 3 if more than 10 percent changed
```

Exit codes: `0` success, `1` error, `2` a policy or quality gate failed, a diff found changes, or the command line was wrong, `3` diff warn threshold exceeded, `130` stopped with Ctrl+C. An option that a command does not use gives a warning on stderr and does not change the exit code (since 3.19.0).

## Common troubleshooting

| Symptom | Fix |
|---------|-----|
| `Configuration file not found` | `cja_auto_sdr --sample-config` to generate a template |
| `HTTP 401 Unauthorized` | Confirm the Client Secret is current (see `adobe-cja-api-setup`) |
| `HTTP 403 Forbidden` | Confirm both CJA API and AEP API are in the project |
| `Data view not found` | `--list-dataviews`; names are exact match |
| `No data views found` | Check product-profile permissions in the Admin Console |

Add `--dry-run` to validate without generating output.
