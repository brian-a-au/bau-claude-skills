---
name: sdr-workflow
description: Orchestrate the Adobe SDR toolchain end to end - generate an SDR/snapshot (aa_auto_sdr or cja_auto_sdr), grade it (sdr-grader), visualize it (sdr-visualizer), and diff/trend for change tracking. Use for onboarding audits, pre-migration validation, drift monitoring, or PR/CI gating of an Adobe Analytics or CJA implementation.
---

# sdr-workflow

Orchestrate the Adobe Solution Design Reference toolchain: generate, grade, visualize, and track changes across an Adobe Analytics or CJA implementation. This skill chains the tools; each individual skill has the full flag detail.

## When to use

- Auditing a new Adobe Analytics or CJA implementation end to end.
- Validating an implementation before or during a migration.
- Monitoring configuration drift on a schedule.
- Gating pull requests or CI on quality and change thresholds.

## The toolchain

| Tool | Skill | Role |
|------|-------|------|
| `aa_auto_sdr` | `aa-auto-sdr` | Generate + snapshot Adobe Analytics report suites |
| `cja_auto_sdr` | `cja-auto-sdr` | Generate + snapshot CJA Data Views |
| `sdr-grader` | `sdr-grader` (in the sdr-grader repo) | Grade a snapshot against a rubric |
| `sdr-visualizer` | `sdr-visualizer` | Build a browsable HTML catalog |

All four tools install from PyPI (`uv tool install ...`) and use OAuth Server-to-Server credentials. The setup differs by platform: for Adobe Analytics use the `adobe-analytics-api-setup` skill, and for CJA use the `adobe-cja-api-setup` skill.

The generators write two kinds of JSON file, and they are not interchangeable:

- The SDR JSON file, from `--format json`. The grader and the visualizer read this one. Where their docs say "snapshot", they mean this file.
- The diff snapshot, from `--snapshot` or `--auto-snapshot`. Only the diff and trend commands of the same generator read it. The grader stops with exit code 1 on it, and the visualizer with exit code 3.

The grader and the visualizer read no credential to grade or show a snapshot file. With `--dataview` or `--rsid`, they run the generator, which finds the credential by its own lookup. Add `--profile NAME` to pass a profile to the generator (sdr-grader 1.8.0 and sdr-visualizer 1.3.0 or newer). The generator runs in your working folder and reads a `.env` file there, so such a file can change the credential.

## Pick the platform

- Adobe Analytics report suites: use `aa_auto_sdr` and target suites by RSID or name.
- Customer Journey Analytics data views: use `cja_auto_sdr` and target Data Views by ID or name.

The examples below show the AA commands; swap in the CJA equivalents (`cja_auto_sdr <dv_ID>`, `--diff-snapshot`, `--include-all-inventory` for the grader) when the platform is CJA.

The playbooks keep the SDR JSON files in a folder named `sdr`, with the date in each filename. Use one folder for each report suite or data view. The grader and the visualizer take the newest file in the folder, and `--trend` orders the files by the date in the name.

## Playbook 1: onboarding audit

Generate, grade, and visualize a suite so a new team can see the whole implementation.

```bash
mkdir -p sdr
aa_auto_sdr <RSID> --profile <profile> --format json --output - > sdr/<RSID>_$(date +%F).json
sdr-grader sdr/ --output grade.html                 # newest file -> grade
sdr-visualizer sdr/ --output catalog.html
aa_auto_sdr --render-from sdr/<RSID>_$(date +%F).json --format excel   # Excel SDR, no second call to Adobe
```

Open `grade.html` for the scorecard and `catalog.html` for the browsable catalog. For CJA, there is no `--render-from`, so run `cja_auto_sdr` again with `--format excel`. To read a grade-report JSON in detail, use the canonical `sdr-grader` skill.

## Playbook 2: pre-migration validation

Baseline, make the change, then diff and re-grade to confirm nothing regressed.

```bash
aa_auto_sdr <RSID> --profile <profile> --snapshot   # baseline
sdr-grader --rsid <RSID> --profile <profile> --output before.html --json before.json
# ... perform the migration or config change ...
aa_auto_sdr <RSID> --profile <profile> --snapshot   # new state
aa_auto_sdr --diff <RSID>@previous <RSID>@latest --profile <profile> --format markdown --output diff.md
sdr-grader --rsid <RSID> --profile <profile> --output after.html --json after.json   # re-grade
```

Compare the before and after grades. Make both with the same version of `sdr-grader`, because a new version can change the grade of the same implementation. Then review `diff.md` for added, removed, and changed components. For CJA, use `cja_auto_sdr --diff-snapshot ./baseline.json <dv_ID>`.

## Playbook 3: drift monitoring

Watch a suite on an interval and alert when it moves.

```bash
aa_auto_sdr rs_prod_us --profile <profile> --watch --interval 1h --auto-snapshot --watch-threshold 5
aa_auto_sdr rs_prod_us --profile <profile> --trending-window 30d --format json   # 30-day drift report
# on a schedule, e.g., once a week:
mkdir -p sdr
aa_auto_sdr rs_prod_us --profile <profile> --format json --output - > new.json && mv new.json sdr/rs_prod_us_$(date +%F).json
sdr-visualizer sdr/ --trend --output trend.html
sdr-grader sdr/ --trend --output grade-trend.html
```

The `mv` runs only when the export worked, so a failed run leaves no empty file in the folder. Add `--git-commit --git-push` to the `aa_auto_sdr --watch` command to commit each snapshot to git for an audit trail.

## Playbook 4: PR / CI gating

Fail the pipeline on quality regressions or large changes. Wire the exit codes.

```bash
aa_auto_sdr <RSID> --profile <profile> --fail-on-quality HIGH   # exit 17 if HIGH or worse
sdr-grader --rsid <RSID> --profile <profile> --fail-below B   # exit 2 if grade below B
aa_auto_sdr --diff <RSID>@previous <RSID>@latest --profile <profile> --warn-threshold 10   # exit 3 at >= 10 changes
```

The `--warn-threshold` of `cja_auto_sdr` is a percentage and not a number of changes.

Exit-code reference for a CI script:

- `aa_auto_sdr`: `0` success, `3` diff warn threshold, `10` bad config or missing credential, `11` sign-in failure, `12` API request failed, `17` quality gate breached. Run `aa_auto_sdr --exit-codes` for the full list.
- `cja_auto_sdr`: `0` success, `1` error, `2` policy or quality gate, or a diff found changes, `3` diff warn threshold.
- `sdr-visualizer`: `0` success, `1` runtime error, `3` invalid input.
- `sdr-grader`: `0` success, `1` runtime error or a wrong option, `2` grade below `--fail-below` or nothing to grade, `3` rubric or suppression validation failure. Before 1.12.0, a wrong option gave `2`. Pin the `sdr-grader` version in CI, because a new version can move a grade across the `--fail-below` limit.

## Notes

- Keep credentials out of the repo; inject them in CI. See `adobe-analytics-api-setup` (Adobe Analytics) or `adobe-cja-api-setup` (CJA). Before a CI run, `aa_auto_sdr --show-config` or `cja_auto_sdr --show-config` shows which credential the generator will use, with no call to Adobe.
- The grader auto-detects platform from the snapshot. For CJA, generate with `--include-all-inventory` so all checks have evidence; AA includes inventory by default.
