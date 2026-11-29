# Adobe credentials standard, version 2

This standard says how the Adobe tooling repos find, check, show and protect an Adobe OAuth Server-to-Server credential. It covers these tools:

- aa_auto_sdr
- aa-health-duckdb
- cja_auto_sdr
- cja-audit-log-monitor
- sdr-visualizer
- sdr-grader

The standard is a target. It does not describe any one tool as it is today. Each tool repo has a `known-differences.json` file that lists the rules the tool does not meet yet. The shape of that file is in [`schemas/known-differences-v2.schema.json`](schemas/known-differences-v2.schema.json).

The shared test cases are in [`cases/adobe-credentials-v2/`](cases/adobe-credentials-v2/). Each case names the rule it tests. [`cases/README.md`](cases/README.md) explains how a tool runs them.

## Words used here

- **Credential.** The four fields `org_id`, `client_id`, `secret` and `scopes`.
- **Source.** One place a credential can come from, e.g., a profile.
- **Product.** `aa` for Adobe Analytics tools and `cja` for Customer Journey Analytics tools.
- **Notice.** One line on stderr that says a later release will act differently. A notice never changes the result of the run.

## The three levels

The rules have three levels. The levels are ordered by how much a rule can change for a person who already uses a tool.

- **Level 1, safety.** Every tool meets these rules in its next release. None of them changes which credential a tool uses.
- **Level 2, visibility.** Every tool meets these rules in its next release. They add output and options, and they change no lookup result.
- **Level 3, strict lookup.** These rules can change which credential a tool uses. A tool first ships a release that prints a notice when the rule would change the result. It applies the rule in its next breaking release.

## Level 1: safety

### L1.1 No part of a secret is printed

A tool never prints any character of the secret. This covers logs, errors, machine output, exception text and the arguments of a child process.

- A secret that is set is shown as `****`. The four stars have a fixed length, so they do not show how long the secret is.
- Machine output reports the secret as a true or false value named `secret_set`.
- A tool that passes a credential to a worker or a child process uses the environment or a file path, never the command line.

### L1.2 The client ID is masked one way

A tool shows the first 4 characters of the client ID, then `****`, then the last 4 characters, e.g., `1a2b****9y0z`. A client ID of 8 characters or fewer is shown as `****`. Each tool has one function that does this, and every place that shows a client ID calls it.

### L1.3 Files are private

- A file that a tool writes with a credential in it has mode 0600.
- A folder that a tool creates for credentials has mode 0700. A folder that already exists is left as it is.
- When a tool reads a credential file that the group or other users can read, it prints one warning per run. It checks the target of a symlink, not the link.
- These checks are skipped on Windows, where the mode bits do not describe access.

### L1.4 Profile names are checked

A profile name holds the letters a to z and A to Z, digits, dots, underscores and hyphens only. It starts with a letter or a digit, and it is 64 characters or fewer. A tool checks the name before it builds a path, on read and on write, so a name cannot point outside the profiles folder.

## Level 2: visibility

### L2.1 Fields

The credential fields are `org_id`, `client_id`, `secret` and `scopes`.

- File keys are lower case.
- A key that the tool does not know is ignored, with one debug log line that names the key.
- `scopes` is copied exactly as the Adobe Developer Console shows it. A tool does not add, remove or reorder scopes.
- `sandbox` is optional. The CJA tools read it. The Analytics tools accept it in a file and ignore it.
- The Analytics company is not a credential field, because one credential can see several companies.

### L2.2 Variable names

The environment variables are `ORG_ID`, `CLIENT_ID`, `SECRET` and `SCOPES`. aa-health-duckdb keeps its `AHD_ORG_ID`, `AHD_CLIENT_ID`, `AHD_SECRET` and `AHD_SCOPES` names as well.

### L2.3 Profiles stay per product

- Analytics tools share `~/.aa/orgs/<name>/`.
- CJA tools share `~/.cja/orgs/<name>/`.

A profile folder holds `config.json`. The two folders are not merged, because an Analytics credential and a CJA credential often differ in APIs, product profiles and scopes.

### L2.4 A config check that does not call Adobe

Each tool that looks up a credential has a command that reports how it would find the credential, without a network call. The command reports these things:

- Every source that supplied a value, with the path of each file.
- Every source that was skipped because it was partial, with the names of the missing fields.
- The profile, when one is used.
- The client ID, masked as in L1.2.
- Whether the secret is set.
- The scopes.
- Any problems, e.g., a missing field. The problem codes are in [`codes-v2.json`](codes-v2.json) under `errors`.
- Any notices from Level 3.

The command has a JSON output. The shape is the same in every tool and is in [`schemas/config-check-v1.schema.json`](schemas/config-check-v1.schema.json). The shape did not change in version 2, so it keeps its name.

### L2.5 A live test with two results

Each tool that calls Adobe has a command that tests the credential. The command reports two results separately, because one can pass while the other fails.

- **Sign-in.** The tool asks Adobe's sign-in service for a token.
- **Product access.** The tool calls the product to learn whether the credential can use it. This can be more than one call, e.g., a call that finds the Analytics company and a call that lists its report suites. A tool that uses an Adobe client library may let the library get its own token. The result covers every call that the tool makes for this step.

The command has a JSON output. The shape is in [`schemas/live-test-v2.schema.json`](schemas/live-test-v2.schema.json).

A failed result has a code from the `codes` list in [`codes-v2.json`](codes-v2.json). A tool reports only the codes it can detect. For any other sign-in failure it reports `sign_in_failed` with Adobe's own message. The message is cut to 200 characters, and any secret in it is removed.

When the product access step fails, the tool reports one of these codes:

- `no_product_access` when the product answers that the credential has no access. Rule L2.6 says which answers these are.
- `product_check_failed` when the product answers, but the answer shows neither access nor missing access. This is HTTP 429 or a 5xx status that is still there after the tool's retries, a 4xx status other than 401 and 403, or HTTP 200 with an answer that the tool cannot read. The message names the HTTP status, or says that the tool could not read the answer.
- `unreachable` when no answer came, e.g., the connection failed or timed out.

At sign-in, `unreachable` also means that the answer did not come from Adobe, e.g., HTTP 200 with no token.

### L2.6 "No access" has one message per product

The product answers that the credential has no access in these ways:

- HTTP 401 or 403 from the product. A tool may first get a new token and try once more.
- For Analytics, a discovery answer with no company.

The tool then reports `no_product_access` with the message for its product. These are the messages:

- **Analytics.** The message says that the credential sees no Analytics company. The fix is to add the credential's technical account to an Analytics product profile in the Admin Console.
- **CJA.** The message says that the credential cannot reach Customer Journey Analytics. An empty list, e.g., no data views or no audit logs, does not mean that access is missing, because a credential with access can get an empty list. The fix is to add the Customer Journey Analytics API and the Adobe Experience Platform API to the credential, and to add its technical account to a CJA product profile.

## Level 3: strict lookup

A tool applies these rules in its next breaking release. That is 0.2.0 for aa-health-duckdb and cja-audit-log-monitor, and the next major version for the other tools. Until then, the tool prints a notice when a rule would change the result. The notice codes are in [`codes-v2.json`](codes-v2.json) under `notices`.

### L3.1 Lookup order

A tool looks for the credential in this order and uses the first source that it finds.

1. `--profile <name>` or `--config <path>`. Both given together is an error.
2. The tool's profile variable. This is `AA_PROFILE` for Analytics tools and `CJA_PROFILE` for CJA tools.
3. The environment variables.
4. `.env` in the working folder. A tool reads it as a source of its own. The tool does not search parent folders and does not load the file into the environment. It reads each value as written, as rule L3.4 says.
5. The tool's default config file.

### L3.2 One source wins whole

The four credential fields come from one source. A tool does not mix fields from two sources. A source that has some of the four fields and not all of them is an error that names the missing fields. The rule covers the four credential fields only, so other settings can still come from another source.

### L3.3 No default scopes

A tool has no built-in scopes. A credential without scopes is an error.

### L3.4 A value in .env is read as written

A tool reads each value in a `.env` file as it is written. It does not replace `${NAME}` or `$NAME` with the value of a variable, from the environment or from another line of the file. This holds with or without quotes around the value. The tool still removes the quotes around a value.

The four credential fields are meant to be copied exactly from the Adobe Developer Console. A value that the tool fills in from the environment also comes from a second source, which rule L3.2 does not allow.

## Versions of this standard

The version is in the file names. A change that would make a passing tool fail gets a new version number, and the old files stay. Version 1 is in [`adobe-credentials-v1.md`](adobe-credentials-v1.md).

## Changes from version 1

Version 2 has every fix that version 1 got on 2026-11-29. It also has these changes, which can make a tool that passes version 1 fail:

- The new code `product_check_failed` is for a product check that fails for a reason other than missing access. `unreachable` now means that no answer came, and at sign-in also an answer that did not come from Adobe. Rule L2.5 says when a tool reports each code. The cases signin-011, signin-012 and signin-013 test it.
- Rule L2.6 now says which answers mean that access is missing. HTTP 401 and 403 from the product are `no_product_access` for both products. Case signin-014 tests it.
- The new rule L3.4 says that a tool reads a value in `.env` as written. The new notice `dotenv_value_replaced` is for a tool that still fills in `${NAME}`. The cases lookup-013, lookup-014 and lookup-015 test them.
- Rule L1.4 now says that the letters in a profile name are the letters a to z and A to Z.
- The live test shape is now `live-test-v2`. Its `schema` value is `adobe-credentials/v2/live-test`, and each step lists the codes that it allows.
- `known-differences.json` now has the `spec` value `adobe-credentials/v2`.
