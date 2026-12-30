# aa-auto-sdr reference

Full flag matrix for the `aa_auto_sdr` CLI. Verified 2026-09-22. The credential parts were checked against 1.27.0 on 2026-12-08. The flags, formats and exit codes were checked against 1.29.2 on 2026-12-29. The command is `aa_auto_sdr`; the PyPI package is `aa-auto-sdr`. Read-only, Adobe Analytics 2.0 API only, Python 3.11+.

## Install

```bash
uv tool install aa-auto-sdr
uv tool install "aa-auto-sdr[completion,notion]"       # extras (env is empty since 1.26.0)
uvx aa-auto-sdr --list-reportsuites                     # run once
pip install aa-auto-sdr
# dev:
git clone https://github.com/brian-a-au/aa_auto_sdr && cd aa_auto_sdr && uv sync --all-extras
```

## Credentials

Precedence: `--profile NAME` or `--config PATH` (not both, exit 2) > `AA_PROFILE` > env vars > `.env` in the working folder > `config.json` in the working folder. The four fields always come from one source. The lookup uses the first source that holds any of the four fields. If it holds only some, the run exits 10 with `Error [partial_source]`, which names the missing fields. `.env` is read as written, with upper-case names only. Every install reads `.env` since 1.26.0. The tool does not search parent folders for it.

```
ORG_ID="YOUR_ORG_ID@AdobeOrg"
CLIENT_ID="YOUR_CLIENT_ID"
SECRET="YOUR_CLIENT_SECRET"
SCOPES="openid,AdobeID,additional_info.projectedProductContext"
```

Recommended extra scopes for broader org access: `read_organizations`, `additional_info.job_function`.

| Flag | Purpose |
|------|---------|
| `--profile-add NAME` | Capture credentials -> `~/.aa/orgs/NAME/config.json` (mode 0600, new folders 0700) |
| `--profile NAME` | Use a named profile |
| `--config PATH` | Read the credential from a JSON file at any path. Not with `--profile` or `--profile-test` |
| `--profile-list` | List profiles |
| `--profile-show NAME` | Show a profile with the client ID masked and the secret as `****` |
| `--profile-test NAME` | Live test: sign-in, then the company check. `--format json` for the `adobe-credentials/v1/live-test` JSON |
| `--profile-import NAME FILE` | Import (with `--profile-overwrite` to replace) |
| `--show-config` | Which credential source resolved, no network call. `--format json` for the `adobe-credentials/v1/config-check` JSON |
| `--config-status` | The full lookup chain, no network call. `--format json` as for `--show-config` |
| `--validate-config` / `--sample-config` | Check the credential shape without calling Adobe, or print a template |

Profile names: letters, digits, dots, underscores and hyphens, starting with a letter or a digit, 64 characters or fewer. A bad name exits 10. The client ID is masked everywhere as the first 4 characters, `****` and the last 4 characters, e.g., `aaaa****4444`.

`--show-config` and `--config-status` exit 0 when a credential was found and 10 when not. Problem codes include `file_unreadable` (a missing `--config` file, or a file that is not valid JSON or not one JSON object) and `no_credential`.

Live test codes: `bad_client_id`, `bad_secret`, `scopes_rejected` and `sign_in_failed` at sign-in. `no_product_access` (no Analytics company, or HTTP 401 or 403), `product_check_failed` (Analytics answered, but the answer shows neither access nor missing access) and `unreachable` (no answer) for the company check. HTTP 429 or a 5xx at sign-in is always `sign_in_failed`. Every command that talks to Adobe makes the same company check: `no_product_access` exits 11, and `product_check_failed` or no answer exits 12.

An error that stops the credential lookup is one line on stderr, `Error [code]: message`, e.g., `Error [partial_source]: ...`. Under `--output -` the JSON error envelope follows on the last line. A notice is one line, `Notice [code]: message`. The only notice is `dotenv_and_config_differ`. A warning starts with `warning:`. Notices and warnings never change the exit code. A profile folder whose name breaks the rule is refused with exit 10, and the error gives the rename command. A credential file that the group or others can read gives a warning with the `chmod 600` fix.

## Generate

```bash
aa_auto_sdr <RSID>                     # Excel default
aa_auto_sdr "Report Suite Name"        # case-insensitive exact match
aa_auto_sdr <RSID> --output-dir /path
aa_auto_sdr <RSID> --metrics-only      # or --dimensions-only
aa_auto_sdr <RSID> --dry-run           # preview paths, no write
aa_auto_sdr <RSID> --open
```

Name matching: `--name-match exact|insensitive|fuzzy` (default `insensitive`, which needs the whole name but ignores upper and lower case). A name matching N suites generates N SDRs.

## Batch and sampling

```bash
aa_auto_sdr RS1 RS2 RS3                 # positional batch
aa_auto_sdr --batch RS1 RS2 --workers 4 --fail-fast
aa_auto_sdr --batch RS1 RS2 RS3 RS4 RS5 --sample 2 --sample-seed 42
aa_auto_sdr --batch prod.us prod.eu dev.us --sample 2 --sample-stratified
```

## Formats

`--format json|csv|html|markdown|excel|notion|ossie|all`. Aliases: `reports` (Excel+MD), `data` (CSV+JSON), `ci` (JSON+MD). `ossie` writes an Apache Ossie semantic model (`<RSID>.ossie.json`) and a portability report (`<RSID>.ossie.portability.json`). It is not part of `all` or of an alias.

```bash
aa_auto_sdr <RSID> --format json --output -  | jq '.report_suite'   # pipe
aa_auto_sdr <RSID> --template ~/aa_en_BRD_SDR_template.xlsx         # Adobe template
aa_auto_sdr <RSID> --format notion            # Notion publish
aa_auto_sdr --notion-create-database          # one-command registry
aa_auto_sdr --render-from ./reports/<RSID>.json --format excel   # another format from a saved file, no call to Adobe
```

Adobe template download: `https://cdn.experienceleague.adobe.com/assets/Adobe-Enterprise-Docs/analytics-learn.en/main/help/implementation/implementation-basics/assets/aa_en_BRD_SDR_template.xlsx`

## Discovery and inspection

```bash
aa_auto_sdr --list-reportsuites [--format json --output -]
aa_auto_sdr --list-virtual-reportsuites
aa_auto_sdr --list-metrics <RSID>
aa_auto_sdr --list-dimensions <RSID>
aa_auto_sdr --list-segments <RSID>
aa_auto_sdr --list-calculated-metrics <RSID>
aa_auto_sdr --list-classification-datasets <RSID>
aa_auto_sdr --describe-reportsuite <RSID>
aa_auto_sdr --stats <RSID> [RS2 RS3]
aa_auto_sdr --inventory-summary
aa_auto_sdr --interactive
```

List modifiers: `--filter PATTERN`, `--exclude PATTERN`, `--sort name|id`, `--limit N`.

## Snapshots

```bash
aa_auto_sdr <RSID> --snapshot
aa_auto_sdr <RSID> --auto-snapshot [--keep-last 10 | --keep-since 30d]
aa_auto_sdr --list-snapshots [<RSID>] --profile prod [--format json]
aa_auto_sdr --prune-snapshots <RSID> --profile prod --keep-last 10 [--dry-run | --yes]
```

Storage: `~/.aa/orgs/<profile>/snapshots/`, or `~/.aa/orgs/default/snapshots/` without `--profile`. `--snapshot-dir PATH` sets another folder. `--list-snapshots` and `--trending-window` need `--profile` or `--snapshot-dir`. `sdr-grader` and `sdr-visualizer` do not read these files. They read the output of `--format json`.

## Diff

```bash
aa_auto_sdr --diff a.json b.json
aa_auto_sdr --diff <RSID>@latest <RSID>@previous
aa_auto_sdr --diff <RSID>@2026-04-26T17-29-01+00-00 <RSID>@latest
aa_auto_sdr --diff git:HEAD~1:snapshots/x.json git:HEAD:snapshots/x.json
```

Diff formats: `--format console|json|markdown|pr-comment`.
Modifiers: `--side-by-side`, `--summary`, `--ignore-fields description,tags`, `--extended-fields`, `--quiet-diff`, `--diff-labels A=Before B=After`, `--reverse-diff`, `--changes-only`, `--show-only dimensions,metrics`, `--max-issues 50`, `--warn-threshold 10` (exit 3 at threshold).

## Trend and watch

```bash
aa_auto_sdr <RSID> --trending-window 30d --profile prod
aa_auto_sdr <RSID> --compare-with-prev
aa_auto_sdr rs_prod_us --watch --interval 1h [--agent-mode] [--watch-threshold 5]
aa_auto_sdr rs_prod_us --watch --interval 1h --format notion
aa_auto_sdr rs_prod_us --git-commit [--git-push]
```

## Quality and auditing

```bash
aa_auto_sdr <RSID> --audit-naming
aa_auto_sdr <RSID> --flag-stale
aa_auto_sdr <RSID> --quality-report json
aa_auto_sdr <RSID> --fail-on-quality HIGH
aa_auto_sdr <RSID> --quality-policy ./policy.json
```

## Diagnostics, logging, help

```bash
aa_auto_sdr <RSID> --show-timings
aa_auto_sdr <RSID> --run-summary-json PATH   # or - for stdout
aa_auto_sdr <RSID> --max-retries 6 --retry-base-delay 1.0 --retry-max-delay 30.0
aa_auto_sdr -V | --version
aa_auto_sdr -h | --help
aa_auto_sdr --exit-codes
aa_auto_sdr --explain-exit-code 11
aa_auto_sdr --completion bash|zsh|fish
```

Retry defaults: 3 retries, 0.5s base, 10s cap.

## Exit codes and errors

- `0`: success.
- `2`: argument or usage error.
- `3`: `--warn-threshold` CI gate triggered.
- `10`: bad config or missing credential. `11`: sign-in failure or no Analytics company. `12`: Analytics API request failed.
- `13`: report suite not found. `14`: batch partial success. `15`: output writer failure. `16`: snapshot failure. `17`: `--fail-on-quality` gate breached. `130`: stopped with Ctrl+C.
- The quality flags with an action that runs no audit, e.g., `--trending-window`, exit 2.
- Pipe-path failures emit a machine-readable JSON error envelope on stderr.
- Use `--exit-codes` and `--explain-exit-code <CODE>` for the full reference plus remediation.

## Resources

| Resource | URL |
|----------|-----|
| Repository | https://github.com/brian-a-au/aa_auto_sdr |
| Adobe Analytics 2.0 API | https://developer.adobe.com/analytics-apis/docs/2.0/ |
| Developer Console | https://developer.adobe.com/console/ |
