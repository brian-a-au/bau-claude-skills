# Standards

This folder holds the standards that the Adobe tooling repos share.

| File | What it is |
|---|---|
| [`adobe-credentials-v1.md`](adobe-credentials-v1.md) | The rules for how a tool finds, checks, shows and protects an Adobe credential |
| [`codes-v1.json`](codes-v1.json) | The codes for sign-in results, errors, notices and warnings |
| [`schemas/`](schemas/) | The JSON shapes for the config check, the live test and a tool's list of known differences |
| [`cases/adobe-credentials-v1/`](cases/adobe-credentials-v1/) | The shared test cases |
| [`cases/README.md`](cases/README.md) | The format of a case and how a tool runs the cases |
| [`sync_cases.py`](sync_cases.py) | Copies the cases, the shapes and the codes into a tool repo |

The version is in the file names. Version 1 was changed twice on 2026-11-29, before any tool had made a release against it. From the first release of a tool against version 1 on, a change that would make a passing tool fail gets a new version number, and the old files stay. The spec lists each change to version 1 with its date. `SOURCE.json`, which `sync_cases.py` writes, records the commit that a tool copied.

`scripts/validate_skills.py` checks these files in CI.
