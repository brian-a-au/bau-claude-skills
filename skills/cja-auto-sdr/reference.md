# cja-auto-sdr reference

Full flag matrix for the `cja_auto_sdr` CLI. Verified 2026-09-22. The credential parts and `--format ossie` were checked against 3.15.0 on 2026-12-08. The flags, sheets and exit codes were checked against 3.19.1 on 2026-12-29. The command is `cja_auto_sdr`; the PyPI package is `cja-auto-sdr`.

## Install

```bash
uv tool install cja-auto-sdr          # PyPI
uv tool install "cja-auto-sdr[full]"  # clustering + env + completion + notion
uvx cja-auto-sdr --list-dataviews     # run once
pip install cja-auto-sdr              # pip
# dev:
git clone https://github.com/brian-a-au/cja_auto_sdr.git && cd cja_auto_sdr && uv sync
```

Python 3.11+.

## Credentials

Precedence (since 3.15.0): `--profile NAME` or `--config-file PATH` (also `--config PATH`; not both) > `CJA_PROFILE` > environment variables > `.env` in the working folder > `./config.json`. The first source that holds any field is used whole. The tool does not look for `.env` in parent folders. `PYTHON_DOTENV_DISABLED=1` makes it skip `.env`.

Fields: `ORG_ID` (`YOUR_ORG_ID@AdobeOrg`), `CLIENT_ID`, `SECRET`, `SCOPES`. Developer Console project must include both CJA API and AEP API. See the `adobe-cja-api-setup` skill.

Profiles stored in `~/.cja/orgs/<name>/` (`config.json` only; a `.env` file there is not read). `CJA_HOME` moves `~/.cja`. A profile name starts with a letter or a digit, has 64 characters or fewer, and holds letters, digits, dots, underscores and hyphens. New profile folders get mode 0700, and `config.json` gets mode 0600.

| Flag | Purpose |
|------|---------|
| `--profile NAME` | Use a named profile |
| `--profile-add NAME` | Create a profile interactively |
| `--profile-test NAME` | Live test: sign-in, then the data views call. `--format json` for the `adobe-credentials/v1/live-test` JSON. Exit 0 when both pass, 1 when not |
| `--profile-list` / `--profile-show NAME` | List profiles, or show one with the client ID masked |
| `--profile-import NAME FILE` | Import a profile (with `--profile-overwrite` to replace) |
| `--show-config` | Where the credential comes from, no API call. `--format json` for the `adobe-credentials/v1/config-check` JSON. Exit 0 when ready, 1 when not |
| `--config-status` / `--config-json` | Older status report, without an API call. Its output is unchanged |
| `--sample-config` | Print a config.json template |
| `--validate-config` | Verify credentials and connectivity |

The client ID is masked everywhere as the first 4 characters, `****` and the last 4 characters, e.g., `1234****cdef`.

Live test codes: `bad_client_id`, `bad_secret`, `scopes_rejected` and `sign_in_failed` at sign-in. `no_product_access` (CJA answered HTTP 401 or 403), `product_check_failed` (CJA answered, but the answer shows neither access nor missing access) and `unreachable` (no answer) for the data views call. HTTP 429 or a 5xx status at sign-in is always `sign_in_failed`. Config check problems include `file_unreadable` (a file that is missing, is not valid JSON or is not one JSON object) and `no_credential`.

Lookup errors include `partial_source` (the source lacks a field, and the error names it), `profile_and_config_both_given`, `file_unreadable` and `no_credential`. A lookup error prints one line `Error [code]: message` on stderr, or a JSON log record with `--log-format json`.

The one notice is `dotenv_and_config_differ`, on a line that starts with `Notice [code]:`. It never changes the result or the exit code. Warnings start with `Warning [code]:`. The warning `file_readable_by_others` asks you to run `chmod 600` on a credential file. The tool's own warnings are `profile_dotenv_not_read`, `dotenv_name_not_read`, `dotenv_value_read_as_written`, `dotenv_unreadable` and `upper_case_key`.

## Generation and discovery

| Command | Purpose |
|---------|---------|
| `cja_auto_sdr dv_ID` / `"Name"` | Generate SDR for one Data View |
| `cja_auto_sdr --interactive` | Guided selection |
| `cja_auto_sdr --stats dv_ID` | Quick component count |
| `--list-dataviews` | List Data Views |
| `--list-connections` | List data connections |
| `--list-datasets` | Data Views with dataset associations |
| `--list-metrics dv_ID` | Metrics |
| `--list-dimensions dv_ID` | Dimensions |
| `--list-segments dv_ID` | Segments |
| `--list-calculated-metrics dv_ID` | Calculated metrics |
| `--describe-dataview dv_ID` | Detailed inspection |

Discovery modifiers: `--filter PATTERN` and `--exclude PATTERN` (regex), `--sort FIELD` (e.g., `--sort name`, or `--sort=-name` for descending order), `--limit N`.

## Output

| Flag | Values / notes |
|------|----------------|
| `--format` | `excel` (default), `csv`, `json`, `html`, `markdown`, `notion`, `ossie`, `all`. `ossie` (since 3.15.0) writes an Apache Ossie semantic model (`<base>.ossie.json`) and a portability report (`<base>.ossie.portability.json`). It works only for SDR generation and is not part of `all` |
| `--output-dir PATH` | Directory (default: current) |
| `--output PATH` / `-` | File path or stdout |
| `--open` | Open the generated file |

The Excel workbook has the sheets Metadata, Coverage, Data Quality, DataView, Metrics and Dimensions, then one sheet for each inventory that you ask for.

## Inventory

`--include-segments`, `--include-derived`, `--include-calculated`, `--include-all-inventory`, `--inventory-only`, `--inventory-summary`.

## Component filtering

`--metrics-only`, `--dimensions-only`. `--filter` and `--sort` are for the discovery commands, and `--filter` also for the org report.

## Batch and parallel

Positional list or `--batch dv_1 dv_2 dv_3`; `--workers N` (1-256, auto-tuned); `--continue-on-error`.

## Quality and validation

`--skip-validation`; `--fail-on-quality CRITICAL|HIGH|MEDIUM|LOW|INFO` (exit 2 if breached); `--quality-report json|csv` (writes only the quality report, with no SDR files). `--fail-on-quality` with `--inventory-only` is an error (exit 1), because no validation runs, unless you add `--quality-report`.

## Diff and snapshots

| Command | Purpose |
|---------|---------|
| `--diff dv_1 dv_2` | Compare two Data Views |
| `--snapshot ./baseline.json dv_ID` | Save a snapshot |
| `--diff-snapshot ./baseline.json dv_ID` | Current vs snapshot |
| `--compare-snapshots old.json new.json` | Compare two files |
| `--list-snapshots` | List saved snapshots |
| `--prune-snapshots --keep-last N` | Remove old snapshots. Add `--dry-run` to list them and delete nothing (3.19.0 or newer; older versions delete the files) |

Diff modifiers: `--auto-snapshot`, `--keep-last N`, `--keep-since PERIOD`, `--auto-prune` (keeps the last 20 and the last 30 days when you give neither of the two), `--changes-only`, `--diff-labels "Before" "After"`, `--metrics-only`, `--dimensions-only`, `--format-pr-comment`, `--warn-threshold PERCENT`, `--quiet-diff`.

## Org-wide analysis (CJA-specific)

`--org-report` with `--cluster`, `--org-stats`, `--filter`, `--exclude`, `--limit N`, `--include-names`, `--skip-similarity`, `--core-threshold 0.7`, `--duplicate-threshold N`, `--isolated-threshold PERCENT`, `--fail-on-threshold` (exit 2 when one of these two limits is exceeded; no effect without one of them).

## Notion (CJA-specific)

`--format notion`; `--notion-create-database`; `--notion-prune-orphans [--dry-run]`; `--notion-repair-database [--dry-run]`; `--notion-print-database-schema`. Env: `NOTION_TOKEN`, `NOTION_PARENT_PAGE_ID`, `NOTION_DATABASE_ID`, `NOTION_DATABASE_TITLE`. The tool reads them from the environment, or else from `.env` in the working folder.

## Git integration

`--git-init --git-dir ./sdr-snapshots`, `--git-commit`, `--git-push`, `--git-message "text"`. They work when you generate an SDR. They have no effect with a diff, `--snapshot`, `--quality-report` or `--inventory-summary`, or when the SDR goes to stdout. A failed push exits 1.

## Watch and trending

`--watch dv_ID --interval 1h|6h|1d`, `--watch-threshold N`.

## Other

`--dry-run`, `--no-color` (or `NO_COLOR`), `FORCE_COLOR`, `--version`, `--help`. The cache options, e.g., `--enable-cache`, have no effect since 3.19.1, and version 4.0 will remove them.

## Exit codes

| Code | Meaning |
|------|---------|
| 0 | Success |
| 1 | General error |
| 2 | Policy threshold exceeded (`--fail-on-threshold`), quality gate breached (`--fail-on-quality`), diff found changes, or bad command line |
| 3 | Diff warn threshold exceeded |
| 130 | Stopped with Ctrl-C |
| 143 | Stopped with SIGTERM |

## Environment variables

```bash
export ORG_ID="your_org_id@AdobeOrg"
export CLIENT_ID="your_client_id"
export SECRET="your_client_secret"
export SCOPES="your_scopes"
export NOTION_TOKEN="..."             # for --format notion
export NOTION_DATABASE_ID="..."
```

## Resources

| Resource | URL |
|----------|-----|
| Repository | https://github.com/brian-a-au/cja_auto_sdr |
| CJA API docs | https://developer.adobe.com/cja-apis/docs/ |
| Developer Console | https://developer.adobe.com/console/ |
