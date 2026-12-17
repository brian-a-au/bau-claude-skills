---
name: cja-health-duckdb
description: Run the chd CLI (PyPI cja-health-duckdb) to check the health of Customer Journey Analytics data views, finding anomalies, large drops and spikes, and drops to zero for every dimension and metric, with runs stored in DuckDB and an offline HTML report. Use for CJA data view health checks, daily alert emails or Slack posts, re-rendering stored runs, or querying run history with SQL.
---

# cja-health-duckdb

Guide for the [`cja-health-duckdb`](https://github.com/brian-a-au/cja-health-duckdb) CLI. It checks the health of a Customer Journey Analytics (CJA) data view. It does for a data view what `aa-health-duckdb` does for an Adobe Analytics report suite, and it started as a copy of that tool. It reads from the CJA API and never changes anything in Adobe. It is an unofficial tool.

## When to use

- Checking whether the dimensions and metrics of a data view still collect data as usual.
- Getting yesterday's alerts for one data view or every data view, as text, JSON or CSV.
- Setting up a daily check that emails or posts alerts only when there are any.
- Writing a report again from a stored run, e.g., with another anomaly method, with no calls to Adobe.
- Querying the history of runs with SQL in DuckDB.

For the full option tables, the JSON fields and the DuckDB tables, see [reference.md](reference.md). For the Adobe credential, use the `adobe-cja-api-setup` skill. To document a data view rather than check its health, use the `cja-auto-sdr` skill. For an Adobe Analytics report suite, use the `aa-health-duckdb` skill.

## Install

```bash
uv tool install cja-health-duckdb      # or: pipx install cja-health-duckdb
```

Needs Python 3.12 or newer. The package is `cja-health-duckdb`, but the command is `chd`. There is no `cja-health-duckdb` command. Do not run `pip install chd`. That installs an unrelated project with the same name.

## Credentials

The credential is an OAuth Server-to-Server credential with two APIs, the Customer Journey Analytics API and the Adobe Experience Platform API. Its technical account must be in a CJA product profile that holds the data views, their dimensions and metrics, and the permission for anomaly detection.

`chd` uses the first of these sources that holds any of the four values. This is the order of the Adobe credentials standard, Level 3, which `cja_auto_sdr` and the other companion tools share. `chd` follows it from its first release, 0.1.0.

1. `--profile NAME` or `--config PATH`. `--profile` reads `~/.cja/orgs/NAME/config.json`, the same file as `cja_auto_sdr`. A profile made with `cja_auto_sdr --profile-add` works in `chd` with no other setup. The two options cannot be used together.
2. The `CJA_PROFILE` variable. It names a profile, as `--profile` does. `--config` wins over it.
3. The environment variables `ORG_ID`, `CLIENT_ID`, `SECRET` and `SCOPES`. Each name can also have `CHD_` in front, e.g., `CHD_SECRET`, and the two forms can be mixed. When both forms of one name are set with different values, the command stops with `variable_forms_differ`.
4. A `.env` file in the folder where you run `chd`, with the four plain names. `chd` reads only these four lines and reads each value as written. It does not look in parent folders, and it puts nothing from the file into the environment.
5. `./config.json` in the folder where you run `chd`, with the keys `org_id`, `client_id`, `secret` and `scopes`.

`chd` takes all four values from the one source that it uses, and never fills in a missing value from another source. A source that holds only some of the four stops the command with `Error [partial_source]: Missing credential keys in ...`, which names the source and the missing keys. With `--config`, `chd` uses no profile, also not for the database, so runs go to `./data/chd.duckdb`. `chd` only reads profiles. Create or test them with `cja_auto_sdr --profile-add` and `cja_auto_sdr --profile-test`. CJA needs no login company, so there is no `--company` option.

`chd config` shows which credential `chd` finds and where it comes from, with no call to Adobe. It shows the client ID as its first 4 and last 4 characters, e.g., `1a2b****9y0z`, and a secret that is set as `****`. It exits 0 when it finds a whole credential and 1 when it does not. `chd config --format json` and `chd check --format json` print the JSON shapes of the Adobe credentials standard. When the lookup fails, `chd` prints one line on stderr in the form `Error [code]: message`. In the JSON of `chd check`, a failed call to CJA has one of these codes:

- `no_product_access` when CJA answers HTTP 401 or 403, or with `--data-view`, when the credential sees too little of the data view.
- `product_check_failed` when CJA answers with another error, e.g., HTTP 503 after the tries.
- `unreachable` when no answer came.

On macOS and Linux, `chd` warns when other users can read the profile, the config file or the `.env` file. Fix it with `chmod 600` on that file.

## A typical session

```bash
chd config --profile prod                            # which credential is used? no call to Adobe
chd check --profile prod                             # does the sign-in work?
chd dataviews --profile prod                         # which data views can it see?
chd check --profile prod --data-view "My Data View"  # full access, incl. anomaly detection?
chd run --profile prod --data-view "My Data View"    # fetch 92 days, store a run, write the HTML report
chd runs --profile prod                              # list stored runs and their numbers
```

- `--data-view` takes a data view ID (exact case) or a name (any case). A name that matches more than one data view stops the command and lists their IDs. On `run`, give it more than once for several data views, or use `--all-data-views`. `check` and `segments` take one `--data-view`.
- `chd run --data-view X --dry-run` prints each component that a run would check, and how many requests the run would make. It reads no report and writes no file.
- The report goes to `./reports/` unless you give `--out`. The run prints its path.
- With a profile, the database is `~/.cja/orgs/NAME/chd.duckdb`. Without one it is `./data/chd.duckdb`. `--db PATH` overrides both.
- So pass the same `--profile` (or set `CJA_PROFILE`) on every command, including `runs`, `render`, `alerts` and `individual`. Without it, those commands look in `./data/chd.duckdb` and do not find the runs.

## What a run checks

A run checks every dimension and metric of the data view, also the ones hidden from reporting. A dimension is counted by the events where it has a value. Each component gets a source: `standard`, `event`, `summary`, `derived`, `lookup` or `profile`. The report groups the components by dataset first and by kind second.

- The components of lookup and profile datasets and the standard time dimensions, e.g., Day, raise no alert by default. `--alerts-for lookup`, `--alerts-for profile` or `--alerts-for time` turns their alerts on.
- `--include PATTERN` and `--exclude PATTERN` choose components by ID, name or schema path, with `*` for any text. `--exclude` wins.
- `--lag-days N`, from 0 to 7, moves the run date back for data that lands late, e.g., a summary dataset that lands after midnight.
- A derived field's alert is listed under a component that it is built from, when both alert on the same day, so one break counts once.

## Dimension by metric pairs

The Individual Component Summary shows a dimension by a metric. The default is the page name field by Occurrences.

```bash
chd run --data-view "My Data View" --dimension "Page Name" --metric "Orders"
chd individual --run 3 --dimension page --metric revenue    # add a pair to stored run 3 (3 requests)
```

`--dimension` and `--metric` take a full ID (`variables/page`), a short ID (`page`) or a name.

## Alerts

`chd alerts` reads stored runs only. It never calls Adobe. The alerts are for the day before the run date, so after a run today, they are yesterday's alerts.

```bash
chd alerts --data-view dv_webstore                       # text, latest finished run of the data view
chd alerts --all-data-views --new-only --format json     # only alerts that started on that day
chd alerts --run 2 --format csv > alerts.csv
```

- `--data-view` here takes only the exact data view ID, as `chd runs` lists it. It does not look up names.
- There is no `--date yesterday`. `--date YYYY-MM-DD` only decides whether a run counts as old.
- Exit codes: `0` printed alerts, `4` no alerts, `1` error, `2` bad option. A daily job can send only when the exit code is 0.
- If today's run failed, `alerts` uses the latest older finished run. It adds a `Warning:` line, and the JSON has `"stale": true`. So exit 0 can mean old alerts, and exit 4 can hide a failed run. Check the exit code of `chd run` too, or read `stale` from `--format json`.
- When one data view in `--data-view` has no finished run, `alerts` prints the others but exits 1, so an `&&` after it sends nothing.

## Daily job that sends only when there are alerts

```bash
chd run --profile prod --all-data-views
chd alerts --profile prod --all-data-views > alerts.txt && mail -s "CJA Health alerts" team@example.com < alerts.txt
```

In cron or launchd, use the full path to `chd` (find it with `command -v chd`, often `~/.local/bin/chd`), because the job's PATH may not include it. `chd` itself sends no email. The repo has example scripts, `docs/examples/send_alerts.py` for HTML email and `send_slack.py` for Slack, which read `chd alerts --format json`. Download each one from the release tag that matches the installed `chd`, as the repo's `docs/email-alerts.md` and `docs/slack-alerts.md` show. Both scripts also warn about old runs, so prefer them over the plain `mail` line. The repo's `docs/scheduling.md` covers cron, launchd and Windows Task Scheduler. Add `--yes` to `chd prune` in a scheduled job, because it cannot answer the prompt.

## Anomaly methods

`--anomaly-method` takes `adobe` (default), `weekday-median`, `weekday-iqr` or `weekday-trend`. `--anomaly-sensitivity` takes `low`, `normal` or `high`, and works only with the three local methods. With `adobe`, `low` or `high` is an error. `CHD_ANOMALY_METHOD` and `CHD_ANOMALY_SENSITIVITY` set the defaults for `run`, `individual`, `render` and `alerts`. Set them once in a scheduled job so the report and the alerts flag the same values.

With `adobe`, only metrics get expected values and unusual flags. Adobe gives them only with a daily trend of a metric, so a dimension is never an unusual value. A dimension can still be a large drop, a large spike or a drop to zero. The three local methods flag the dimensions too.

```bash
chd render --run 3 --anomaly-method weekday-median    # rebuild the report, no calls to Adobe
```

The method is not stored with the run, so you can `render` any stored run with any method.

## When the report has no Adobe anomaly flags

First check whether the missing flags are on dimensions only. That is normal with the `adobe` method, as the section above says, and needs no fix. When the metrics have no flags either, the credential's product profile does not allow anomaly detection. The run still finishes, but the report has no expected values or Adobe flags, and it says so. `chd check --data-view <data view>` shows "Anomaly detection: not allowed" and exits 5.

- Fix: in the Adobe Admin Console, add the permission for anomaly detection to the CJA product profile that holds the technical account. Then run `chd check --data-view <data view>` to confirm.
- Workaround with no new run: `chd render --run N --anomaly-method weekday-median`.

When `chd check` shows "Dimension counts: not allowed", Adobe refused the report that counts a dimension. A run then checks the metrics but no dimension. The product profile probably hides the dimensions of the data view.

## Common mistakes

- Running `cja-health-duckdb`. The command is `chd`.
- Installing with `pip install chd`. That is an unrelated project. Install `cja-health-duckdb`.
- Leaving out `--profile` on `runs`, `render`, `alerts` or `individual`. They then look in `./data/chd.duckdb`.
- Passing a data view name to `chd alerts --data-view`. It takes only the exact ID.
- Writing `--date yesterday`. Dates are `YYYY-MM-DD`, and `alerts` reports the day before the run date on its own.
- Using the `ahd` option names. `chd` has `--data-view` in place of `--rsid`, `--all-data-views` in place of `--all-suites`, `dataviews` in place of `suites`, and no `--company`.
- Looking for an Adobe Analytics profile. `chd` reads `~/.cja/orgs/`, not `~/.aa/orgs/`.

## Exit codes

`0` worked. `1` failed, or a run ended "failed", or the credential lookup stopped with an `Error [code]` line (except the case under `2`), or `chd config` found no whole credential, or `alerts` found a data view with no finished run. `2` bad option on the command line, or `--profile` together with `--config` on any command but `config`, which also prints `Error [profile_and_config_both_given]`, or `check` got a `--data-view` that matches nothing the credential can see, or matches more than one data view. `3` `run` or `individual` finished with some problems ("partial"). `4` `alerts` found no alerts. `5` `check` found limited access or could not run a check. `130` stopped with Ctrl-C. `141` the program that reads the output closed it early, e.g., `head`.
