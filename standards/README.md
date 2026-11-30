# Standards

This folder holds the standards that the Adobe tooling repos share. The first one is the Adobe credentials standard, version 1.

## Adobe credentials standard, version 1

The standard says how a tool finds, checks, shows and protects an Adobe OAuth Server-to-Server credential. A credential is the four fields `org_id`, `client_id`, `secret` and `scopes`. Six tools follow the standard: `aa_auto_sdr`, `aa-health-duckdb`, `cja_auto_sdr`, `cja-audit-log-monitor`, `sdr-visualizer` and `sdr-grader`.

The rules have three levels. The levels are ordered by how much a rule can change for a person who already uses a tool.

| Level | What it covers | Rules |
|---|---|---|
| 1, safety | A tool never prints any part of a secret, and it shows the client ID masked. The files it writes are private. It checks profile names. | L1.1 to L1.4 |
| 2, visibility | The tools share field names, variable names and a profile folder per product. Each tool has a config check that does not call Adobe, and a live test that reports sign-in and product access as two results with shared codes. | L2.1 to L2.6 |
| 3, strict lookup | Every tool looks for a credential in one order and takes all four fields from one source. No tool has default scopes. A value in `.env` is read as written. | L3.1 to L3.4 |

Levels 1 and 2 do not change which credential a tool uses. Level 3 can. A tool therefore first prints a notice when a Level 3 rule would change the result, and applies the rule in a later release that it names.

The standard is a target. Each tool repo has a `known-differences.json` file that lists the rules the tool does not meet yet.

Version 1 comes with 89 shared test cases, which each tool runs against itself. 29 cases test Level 1, 40 test Level 2 and 20 test Level 3.

## Files

| File | What it is |
|---|---|
| [`adobe-credentials-v1.md`](adobe-credentials-v1.md) | The rules |
| [`codes-v1.json`](codes-v1.json) | The codes for sign-in results, errors, notices and warnings |
| [`schemas/`](schemas/) | The JSON shapes for the config check, the live test and a tool's list of known differences |
| [`cases/adobe-credentials-v1/`](cases/adobe-credentials-v1/) | The shared test cases |
| [`cases/README.md`](cases/README.md) | The format of a case and how a tool runs the cases |
| [`sync_cases.py`](sync_cases.py) | Copies the cases, the shapes and the codes into a tool repo |

The version is in the file names. A change that would make a passing tool fail gets a new version number, and the old files stay.
