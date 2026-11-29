# Standards

This folder holds the standards that the Adobe tooling repos share.

| File | What it is |
|---|---|
| [`adobe-credentials-v1.md`](adobe-credentials-v1.md) | Version 1 of the rules for how a tool finds, checks, shows and protects an Adobe credential |
| [`adobe-credentials-v2.md`](adobe-credentials-v2.md) | Version 2 of the same rules, with a new code for a failed product check and a rule for values in `.env` |
| [`codes-v1.json`](codes-v1.json) and [`codes-v2.json`](codes-v2.json) | The codes for sign-in results, errors, notices and warnings |
| [`schemas/`](schemas/) | The JSON shapes for the config check, the live test and a tool's list of known differences |
| [`cases/adobe-credentials-v1/`](cases/adobe-credentials-v1/) and [`cases/adobe-credentials-v2/`](cases/adobe-credentials-v2/) | The shared test cases of each version |
| [`cases/README.md`](cases/README.md) | The format of a case and how a tool runs the cases |
| [`sync_cases.py`](sync_cases.py) | Copies the cases, the shapes and the codes of one version into a tool repo |

The version is in the file names. A change that would make a passing tool fail gets a new version number, and the old files stay. A fix that makes no passing tool fail goes into the files of the version it fixes, and the spec of that version lists it with its date. `SOURCE.json`, which `sync_cases.py` writes, records the commit that a tool copied.

`scripts/validate_skills.py` checks these files in CI.
