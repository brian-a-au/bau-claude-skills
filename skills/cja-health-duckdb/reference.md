# cja-health-duckdb reference

Option tables for the `chd` CLI. Checked on 2026-12-17 against version 0.1.0. The command is `chd`. The PyPI package is `cja-health-duckdb`. It is read-only against Customer Journey Analytics and needs Python 3.12 or newer. The full docs are in the repo's [`docs/`](https://github.com/brian-a-au/cja-health-duckdb/tree/main/docs) folder.

## Shared options

| Option | Purpose |
|---|---|
| `--profile NAME` | On every command. Use `~/.cja/orgs/NAME/config.json` and `~/.cja/orgs/NAME/chd.duckdb`. It can go before or after the command. `CJA_PROFILE` sets it too. |
| `--config PATH` | Use this credential file. It wins over `CJA_PROFILE`, the credential variables, `.env` and `./config.json`. Not with `--profile`. With it, `chd` uses no profile, also not for the database. Only on `config`, `check`, `dataviews`, `segments`, `run` and `individual`. |
| `--db PATH` | Use this database file. On `run`, `individual`, `render`, `alerts`, `runs`, `prune`, `export` and `import`. |
| `--verbose` | Debug detail to stderr. Put it before the command, e.g., `chd --verbose run ...`. |
| `--version` | Prints `chd` and the version, e.g., `chd 0.1.0`. Use it without a command. |

The commands that sign in are `check`, `dataviews`, `segments`, `run` and `individual`. The commands `config`, `runs`, `render`, `alerts`, `export`, `prune` and `import` never call Adobe. Only `run` and `import` create a new database. The other commands stop when the file does not exist.

## Commands

| Command | What it does |
|---|---|
| `chd config [--format json]` | Shows which credential the tool finds and where it comes from, with the client ID masked. No calls to Adobe. Exits 1 when it finds no whole credential. |
| `chd check [--data-view D] [--format json]` | Tests the sign-in. With `--data-view`, also counts the components, tests anomaly detection, and tests the report that counts a dimension. Names any missing permission. Exits 5 for limited access. `--format json` prints a `sign_in` result and a `product_access` result, each with a code. |
| `chd dataviews` | Lists the data views the credential can see. Exits 0 when it sees none, and says how to add them to the product profile. |
| `chd segments --data-view D` | Lists the segments usable with that data view. |
| `chd run` | Fetches 92 days, stores a run, writes the HTML report. |
| `chd individual --run N --dimension D --metric M` | Adds a pair to a stored run and writes the report again. 3 requests. |
| `chd render --run N` | Writes the report of a stored run again, with no calls to Adobe. |
| `chd alerts` | Prints alerts of stored runs as text, JSON or CSV. |
| `chd runs` | Lists stored runs, newest number first. |
| `chd prune --run N` / `--before DATE` | Deletes stored runs. Asks first unless `--yes`. Keeps "running" runs unless `--force`. |
| `chd export --out DIR` | Writes every stored run as Parquet files and a `manifest.json`. |
| `chd import SOURCE` | Copies runs from another database or an export folder. |

## `run` options

| Option | Default | Purpose |
|---|---|---|
| `--data-view` | | Data view by ID or name. Repeat for several. Needs this or `--all-data-views`. |
| `--all-data-views` | | Every data view the credential sees, in the order of their names. |
| `--segment` | none | Filter every request by a segment, by ID or name. |
| `--dimension`, `--metric` | page name field by Occurrences | The first Individual Component Summary pair. |
| `--date YYYY-MM-DD` | today in the data view's time zone | Treat this date as today. Cannot be in the future. |
| `--lag-days` | 0 | Move the run date back, 0 to 7 days, for data that lands late. |
| `--include`, `--exclude` | | Choose components by ID, name or schema path. `*` matches any text. Repeat for several. `--exclude` wins. |
| `--alerts-for` | | Let `lookup`, `profile` or `time` components raise alerts. Repeat for several. |
| `--dry-run` | | Print the components and the number of requests a run would make. Reads no report and writes no file. |
| `--change-alert` | 30 | Large drop slider start, 10 to 100 in steps of 5. |
| `--spike-alert` | 50 | Large spike slider start, 10 to 200 in steps of 10. |
| `--anomaly-method` | `adobe` | `adobe`, `weekday-median`, `weekday-iqr`, `weekday-trend`. |
| `--anomaly-sensitivity` | `normal` | `low`, `normal`, `high`. Local methods only. |
| `--out` | `./reports/` | Folder for the HTML report. |
| `--batch-size` | 20 | Columns per trend request, 1 to 100. |
| `--workers` | 8 | Requests at the same time, 1 to 16. |

With several data views, a failed data view does not stop the others. The exit code is that of the worst data view. Adobe allows 12 requests in any 6 seconds per user. Two `chd` commands at the same time with one credential can go over that limit.

## `alerts` options

| Option | Purpose |
|---|---|
| `--run N` | Alerts of one stored run. |
| `--data-view ID` | Latest finished run of the data view. Exact ID only, no names. Repeat for several. |
| `--all-data-views` | Latest finished run of every data view in the database. |
| `--segment ID` | With `--data-view` or `--all-data-views`, use runs with this segment. |
| `--format text\|json\|csv` | Default `text`. |
| `--new-only` | Only alerts that started on the day. Exit 4 when none are new. |
| `--every-alert` | In text, list every alert of a data-view-wide event, not only the first 5. |
| `--change-alert`, `--spike-alert` | A percent above 0, at most 100 for drops and 200 for spikes. Decimals work, e.g., `27.5`. |
| `--anomaly-method`, `--anomaly-sensitivity` | As in `run`. |
| `--date YYYY-MM-DD` | Only decides whether a run counts as old. |

JSON shape: `{"format_version": 1, "runs": [...]}`. Each run has `run_id`, `data_view_id`, `data_view_name`, `segment_id`, `status`, `day`, `method`, `method_name`, `sensitivity`, `threshold`, `spike_threshold`, `current_day`, `stale`, `failed_after`, `warning`, `events`, `dataset_events` and `alerts`. `threshold` and `spike_threshold` are shares, e.g., `0.3` is 30 percent. Each alert has `alert` (`unusual`, `large drop`, `large spike`, `dropped to zero`), `anomaly`, `component_id`, `name`, `group`, `metric_type`, `value`, `usual`, `expected`, `pct_vs_usual`, `since`, `days`, `at_least`, `is_new`, `event` and `also`. `pct_vs_usual` is also a share. `also` lists the derived fields whose alerts are listed under this alert. Ignore fields you do not know, because later versions add fields.

A data-view-wide event is 10 or more alerts of one kind that cover at least half of the components that collected data and can raise alerts, e.g., when the whole data view stopped collecting. A dataset event is 3 or more alerts that cover at least half of the components of one dataset that collected data and can raise alerts, e.g., when one dataset stopped.

## DuckDB

| You ran `chd` with | The file is |
|---|---|
| no profile | `./data/chd.duckdb` |
| `--profile prod` | `~/.cja/orgs/prod/chd.duckdb` |
| `--db PATH` | that file |

Open it with `duckdb -readonly <file>`. The `duckdb` CLI (2.0 or newer) is a separate install, e.g., `brew install duckdb`. The `latest_runs` view has the columns of `runs`, e.g., `run_id`, `data_view_id`, `data_view_name`, `segment_id`, `today` and `status`. While `chd run`, `chd individual`, `chd prune` or `chd import` writes to the file, nothing else can open it. An open `duckdb` session blocks those four commands.

Tables: `runs`, `datasets`, `left_out`, `components`, `groups`, `daily_values`, `pairs`, `top_items`, `issues`, and `schema_version` and `views_version` for the layout. Views: `latest_runs` (latest finished run per data view and segment) and `component_days`. Table macros: `alerts(run, ...)`, `data_view_events(run, ...)`, `dataset_events(run, ...)` and `anomaly_days(run, ...)`.

```sql
FROM latest_runs SELECT run_id, data_view_name, today, status;
FROM alerts((SELECT max(run_id) FROM latest_runs WHERE data_view_id = 'dv_webstore' AND segment_id IS NULL));
```

The repo's `docs/duckdb.md` has recipes for alert emails, owner routing and digests across data views and organizations.

## Troubleshooting

| Symptom | Cause and fix |
|---|---|
| "The credential cannot reach Customer Journey Analytics" | CJA answered HTTP 401 or 403. Add the CJA API and the Adobe Experience Platform API to the credential, put its technical account in a CJA product profile, and check the org ID. |
| `check` signs in but sees no data views | The product profile holds no data views. Add them in the Admin Console. |
| "No dimensions or metrics of this data view are visible" | The product profile hides them. Add the data view's dimensions and metrics to it. |
| No Adobe flags on dimensions | Normal. With `adobe`, only metrics get expected values and unusual flags. Use a local `--anomaly-method` to flag dimensions. |
| No Adobe anomaly flags or expected values on metrics | The product profile does not allow anomaly detection. Add the permission, or use a local `--anomaly-method`. |
| "Dimension counts: not allowed" | Adobe refused the report that counts a dimension, so a run checks only the metrics. The product profile probably hides the dimensions. |
| Warning about 20 percent fewer components than last time | Data did not stop. The run cannot see some components. Usually the product profile changed, or the run used a different credential. |
| "is in use by another program" | A `duckdb` session or another `chd` command has the file open. Close it. |
| A run stays "running" | The process stopped without Ctrl-C, e.g., the window closed. Make a new run. `chd prune --run N --force` deletes the old one. |
| "does not know --new-only" in the example scripts | The `chd` they found is the unrelated `chd` project. Install `cja-health-duckdb`. |
