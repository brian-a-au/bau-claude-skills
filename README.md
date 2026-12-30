# Claude Code Skills

A collection of Claude Code skills for Adobe Analytics and Customer Journey Analytics. Use them to understand the core concepts, set up API access, and run the Solution Design Reference tools for generating, grading, visualizing, and tracking your implementation. Three more skills cover monitoring. They check the health of Adobe Analytics report suites and of CJA data views, and they watch the CJA audit logs.

## Skills

### Concepts

| Skill                                                                                      | What it does                                                                                                                                            |
| ------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [adobe-analytics-concepts](skills/adobe-analytics-concepts/SKILL.md)                       | Explains Adobe Analytics concepts such as eVars, props, events, scopes, attribution, tracking design, and governance. It does not connect to live data. |
| [customer-journey-analytics-concepts](skills/customer-journey-analytics-concepts/SKILL.md) | Explains CJA concepts such as connections, data views, datasets, identity and stitching, and cross channel analysis. It does not connect to live data.  |

### Setup

| Skill                                                                  | What it does                                                                                                                                              |
| ---------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [adobe-analytics-api-setup](skills/adobe-analytics-api-setup/SKILL.md) | Sets up Adobe Analytics API 2.0 access with OAuth Server to Server auth, for `aa_auto_sdr`. Use it to configure credentials or to fix 401 and 403 errors. |
| [adobe-cja-api-setup](skills/adobe-cja-api-setup/SKILL.md)             | Sets up Adobe CJA and AEP API access with OAuth Server to Server auth, for `cja_auto_sdr`. Use it to configure credentials or to fix 401 and 403 errors.  |

### SDR tooling

| Skill                                                                              | What it does                                                                                                                                                    |
| ---------------------------------------------------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [aa-auto-sdr](skills/aa-auto-sdr/SKILL.md)                                         | Runs the `aa_auto_sdr` CLI to generate Solution Design Reference docs from Adobe Analytics report suites, with batch runs, snapshots, diffs, and quality gates. |
| [cja-auto-sdr](skills/cja-auto-sdr/SKILL.md)                                       | Runs the `cja_auto_sdr` CLI to generate SDR docs from CJA Data Views, diff and snapshot changes, run org wide reports, and publish to Notion.                   |
| [sdr-visualizer](skills/sdr-visualizer/SKILL.md)                                   | Runs `sdr-visualizer` to turn SDR snapshots into an HTML catalog you can browse and search, with a reference graph and Changes and Trend views.                 |
| [sdr-grader](https://github.com/brian-a-au/sdr-grader/tree/main/skills/sdr-grader) | Reads and explains an `sdr-grader` grade report. This skill lives in the [sdr-grader repo](https://github.com/brian-a-au/sdr-grader), so install it from there. |

### Monitoring

| Skill | What it does |
| ----- | ------------ |
| [aa-health-duckdb](skills/aa-health-duckdb/SKILL.md) | Runs the `ahd` CLI to check the health of Adobe Analytics report suites. It finds anomalies, large drops and spikes, and drops to zero for every custom event, eVar and prop, stores each run in DuckDB, and writes an offline HTML report. It also covers daily alert emails. |
| [cja-health-duckdb](skills/cja-health-duckdb/SKILL.md) | Runs the `chd` CLI to check the health of CJA data views. It finds anomalies, large drops and spikes, and drops to zero for every dimension and metric, stores each run in DuckDB, and writes an offline HTML report. It also covers daily alert emails. |
| [cja-audit-log-monitor](skills/cja-audit-log-monitor/SKILL.md) | Runs `cja-audit-log-monitor` to search, export and watch CJA audit logs. It covers alert rules for bulk deletes, exports and shares, anomaly scans, and sending alerts to Slack or a webhook. |

### Workflow

| Skill                                        | What it does                                                                                                                                                               |
| -------------------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [sdr-workflow](skills/sdr-workflow/SKILL.md) | Ties the SDR tools together. It walks you through generating, grading, visualizing, and diffing an implementation for audits, migrations, drift monitoring, and CI gating. |

## The SDR ecosystem

These skills wrap a set of command line tools. Each tool installs from PyPI with `uv tool install`.

| Tool                                                           | Role                                                      |
| -------------------------------------------------------------- | --------------------------------------------------------- |
| [aa_auto_sdr](https://github.com/brian-a-au/aa_auto_sdr)       | Generate SDR docs and snapshots from Adobe Analytics      |
| [cja_auto_sdr](https://github.com/brian-a-au/cja_auto_sdr)     | Generate SDR docs and snapshots from CJA                  |
| [sdr-grader](https://github.com/brian-a-au/sdr-grader)         | Grade a snapshot against a rubric and produce a scorecard |
| [sdr-visualizer](https://github.com/brian-a-au/sdr-visualizer) | Build an HTML catalog you can browse from a snapshot      |

The `sdr-grader` skill listed above lives in its own repository, so install it from there. The `sdr-workflow` skill in this collection covers how to run the grader as part of the full workflow.

### How it fits together

![How the SDR tools fit together](assets/how-it-fits-together.svg)

You set up credentials once and generate an SDR from Adobe Analytics or CJA. The generators write two kinds of JSON file. `sdr-grader` and `sdr-visualizer` read the SDR file that `--format json` writes. The file that `--snapshot` writes is only for the diff and trend commands of the generator that made it. The `sdr-workflow` skill runs this whole flow end to end.

The diagram is editable: open [`assets/how-it-fits-together.excalidraw`](assets/how-it-fits-together.excalidraw) at [excalidraw.com](https://excalidraw.com) to change it.

## Monitoring tools

The three monitoring skills wrap these tools. They do not use SDR snapshots. Each one calls Adobe directly and only reads data.

| Tool | Role |
| ---- | ---- |
| [aa-health-duckdb](https://github.com/brian-a-au/aa-health-duckdb) | Check the health of Adobe Analytics report suites, with run history in DuckDB |
| [cja-health-duckdb](https://github.com/brian-a-au/cja-health-duckdb) | Check the health of CJA data views, with run history in DuckDB |
| [cja-audit-log-monitor](https://github.com/brian-a-au/cja-audit-log-monitor) | Search, export and watch CJA audit logs, with alert rules |

## Standards

The [`standards/`](standards/) folder holds the rules that these tools share. The first one is the [Adobe credentials standard](standards/adobe-credentials-v1.md). It says how a tool finds, checks, shows and protects an Adobe credential, and it comes with shared test cases that each tool runs. The standard is a target, and each tool repo lists the rules it does not meet yet in its `known-differences.json` file.

Level 3 of the credentials standard sets one strict order for the credential lookup. Five tools apply it: `cja-audit-log-monitor` since 0.1.6, `cja_auto_sdr` since 3.15.0, `aa_auto_sdr` since 1.27.0, `aa-health-duckdb` since 0.2.0 and `cja-health-duckdb` since its first release, 0.1.0. `sdr-grader` does not look up a credential, so Level 3 does not apply to it. In its `--dataview` and `--rsid` modes, `cja_auto_sdr` or `aa_auto_sdr` does the lookup. `sdr-visualizer` also leaves the lookup to those tools, except when it collects workspace usage. That lookup still differs from Level 3 in a few ways, and the tool's `known-differences.json` lists them.

The second one is the [release standard](standards/release-v1.md). It says how each tool repo releases a new version to PyPI and GitHub from one signed tag. It also lists the checks that each release workflow makes before and after the upload.

The third one is the [Dependabot standard](standards/dependabot-v1.md). It says which dependency updates merge with no person and which wait for the owner. It also sets one schedule and one set of groups for every repo, and keeps development packages out of the release build.

## Installation

You need [Claude Code](https://docs.anthropic.com/en/docs/claude-code) installed and configured. There are two ways to install the skills.

### Option A: Install as a plugin (recommended)

Add this repo as a plugin marketplace, then install the plugin. You get versioned installs and one-command updates.

```
/plugin marketplace add brian-a-au/bau-claude-skills
/plugin install bau-claude-skills@bau-claude-skills
```

The skills are then available in every session, namespaced as `/bau-claude-skills:<skill-name>`, for example `/bau-claude-skills:aa-auto-sdr`. Update later with:

```
/plugin marketplace update
```

### Option B: Copy the skill folders

Clone the repo and copy the skills you want into your Claude skills directory.

```bash
mkdir -p ~/.claude/skills
git clone https://github.com/brian-a-au/bau-claude-skills.git
cd bau-claude-skills

# one skill
cp -r skills/adobe-analytics-api-setup ~/.claude/skills/

# or all of them
cp -r skills/* ~/.claude/skills/
```

Check the install with `ls ~/.claude/skills/`, then start a new session.

Update later by pulling and copying again:

```bash
cd bau-claude-skills
git pull
cp -r skills/* ~/.claude/skills/
```

## Requirements

The skills only need Claude Code. You do not need anything else to read the concepts or follow the setup steps.

The skills drive a set of SDR command line tools. Each tool is a separate package on PyPI. You only need the tools you plan to use. Install each one with [uv](https://docs.astral.sh/uv/), which is the recommended way, or with `pip install` and the same package name.

| Tool | Python | Install |
| ---- | ------ | ------- |
| `aa_auto_sdr` | 3.11 or newer | `uv tool install aa-auto-sdr` |
| `cja_auto_sdr` | 3.11 or newer | `uv tool install cja-auto-sdr` |
| `sdr-grader` | 3.11 or newer | `uv tool install sdr-grader` |
| `sdr-visualizer` | 3.11 or newer | `uv tool install sdr-visualizer` |
| `ahd` | 3.12 or newer | `uv tool install aa-health-duckdb` |
| `chd` | 3.12 or newer | `uv tool install cja-health-duckdb` |
| `cja-audit-log-monitor` | 3.11 or newer | `uv tool install cja-audit-log-monitor` |

The tools read live data from Adobe, so they need OAuth Server to Server credentials. Set these up once with the `adobe-analytics-api-setup` skill for Adobe Analytics, or the `adobe-cja-api-setup` skill for CJA. Each tool finds the credentials in one of these ways:

- `aa_auto_sdr` and `ahd` read the profiles in `~/.aa/orgs/`.
- `cja_auto_sdr`, `cja-audit-log-monitor` and `chd` read the profiles in `~/.cja/orgs/`.
- These five tools can also read environment variables, a `.env` file in the working folder or a config file.
- `sdr-grader` and `sdr-visualizer` pass `--profile NAME` to the generator they run.

## Checks

CI runs these checks on every pull request. You can run them locally too:

```bash
python3 scripts/validate_skills.py
python3 -m pip install --require-hashes --no-deps -r requirements-ci.txt
python3 scripts/check_schemas.py
python3 -m unittest discover -s tests
```

`validate_skills.py` checks the skills, the plugin manifests and the standard with the standard library only. `check_schemas.py` checks the shared cases and the worked examples in `tests/fixtures/schemas/` against the JSON shapes of the standard, with the pinned `jsonschema` package. The tests also check `standards/sync_cases.py`.
