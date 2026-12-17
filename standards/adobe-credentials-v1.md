# Adobe credentials standard, version 1

This standard says how the Adobe tooling repos find, check, show and protect an Adobe OAuth Server-to-Server credential. It covers these tools:

- aa_auto_sdr
- aa-health-duckdb
- cja_auto_sdr
- cja-health-duckdb
- cja-audit-log-monitor
- sdr-visualizer
- sdr-grader

The standard is a target. It does not describe any one tool as it is today. Each tool repo has a `known-differences.json` file that lists the rules the tool does not meet yet. The shape of that file is in [`schemas/known-differences-v1.schema.json`](schemas/known-differences-v1.schema.json). A tool can also keep a difference on purpose. It then sets `decision` to true in that entry, and the summary gives the reason.

The shared test cases are in [`cases/adobe-credentials-v1/`](cases/adobe-credentials-v1/). Each case names the rule it tests. [`cases/README.md`](cases/README.md) explains how a tool runs them.

## Words used here

- **Credential.** The four fields `org_id`, `client_id`, `secret` and `scopes`.
- **Source.** One place a credential can come from, e.g., a profile.
- **Product.** `aa` for Adobe Analytics tools and `cja` for Customer Journey Analytics tools.
- **Notice.** One line on stderr that says a later release will act differently. A notice never changes the result of the run.
- **Error line.** One line on stderr that gives the code of an error from the codes file, when a credential lookup stops the run.

## The three levels

The rules have three levels. The levels are ordered by how much a rule can change for a person who already uses a tool.

- **Level 1, safety.** Every tool meets these rules in its next release. None of them changes which credential a tool uses.
- **Level 2, visibility.** Every tool meets these rules in its next release. They add output and options, and they change no lookup result.
- **Level 3, strict lookup.** These rules can change which credential a tool uses. A tool first ships a release that prints a notice when the rule would change the result. It applies the rule in a later release that it names, as the section on Level 3 says.

## Lines on stderr

A tool can print a notice, and an error that stops a credential lookup, in a fixed form. With this form, a tool that runs another tool as a child process can find these lines in the child's stderr and show them, while it hides the rest of that output.

- A notice line is `Notice [code]: message`.
- An error line is `Error [code]: message`.

`code` is a code from [`codes-v1.json`](codes-v1.json), under `notices` or under `errors`. `message` is the rest of the line. Rule L1.1 applies to it, so it holds no character of the secret. A tool prints each such line once per run.

A tool that runs another tool as a child process, and hides the child's stderr, may print the child's notice lines and error lines on its own stderr. It prints each line once, and it removes terminal control characters from the line first.

In version 1 the form is advice. A tool that prints its notices and errors in another form still meets the standard. No case tests the form. A later version can make it a rule.

The form helps most with Level 3. Rule L3.2 stops a run with `partial_source` where a tool used to skip the source and go on. A person who runs the tool through another tool sees the reason only when the error line reaches them.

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

The credential fields are `org_id`, `client_id`, `secret` and `scopes`. The rules for keys are for the JSON files that hold a credential: a profile's `config.json`, a `--config` file and the default config file.

- File keys are lower case. A key in upper case, e.g., `ORG_ID`, is a key that the tool does not know, so the tool does not read it.
- A key that the tool does not know is ignored, with one debug log line that names the key. Some files also hold settings of the tool that are not credential fields, e.g., alert rules. In such a file the tool may print a warning for an unknown key instead, so that a person finds a setting with a wrong name.
- In `.env`, the tool reads the four variable names of rule L2.2 and ignores the other names. It does not need to log them, because a `.env` file often holds the settings of other programs.
- `scopes` is copied exactly as the Adobe Developer Console shows it. A tool does not add, remove or reorder scopes.
- `sandbox` is optional. The CJA tools read it. The Analytics tools accept it in a file and ignore it.
- The Analytics company is not a credential field, because one credential can see several companies.

### L2.2 Variable names

The environment variables are `ORG_ID`, `CLIENT_ID`, `SECRET` and `SCOPES`. aa-health-duckdb keeps its `AHD_ORG_ID`, `AHD_CLIENT_ID`, `AHD_SECRET` and `AHD_SCOPES` names as well. cja-health-duckdb keeps its `CHD_ORG_ID`, `CHD_CLIENT_ID`, `CHD_SECRET` and `CHD_SCOPES` names as well.

The names are upper case, in the environment and in `.env`. A name in another case, e.g., `secret` or `Client_Id`, is not one of these variables. On Windows the environment does not keep names in different case apart, so the rule for the environment holds where the system keeps case.

### L2.3 Profiles stay per product

- Analytics tools share `~/.aa/orgs/<name>/`.
- CJA tools share `~/.cja/orgs/<name>/`.

A profile folder holds `config.json`. The two folders are not merged, because an Analytics credential and a CJA credential often differ in APIs, product profiles and scopes.

A tool may let one variable move the folder. The variable is `AA_HOME` for Analytics tools and `CJA_HOME` for CJA tools. It names the folder that takes the place of `~/.aa` or `~/.cja`, so a profile is then in `$CJA_HOME/orgs/<name>/`. A tool that reads the variable shows the profile path in its config check. A tool does not have to read it.

### L2.4 A config check that does not call Adobe

Each tool that looks up a credential has a command that reports how it would find the credential, without a network call. The command reports these things:

- Every source that supplied a value, with the path of each file.
- Every source that was skipped because it was partial, with the names of the missing fields.
- The profile, when one is used.
- The client ID, masked as in L1.2.
- Whether the secret is set.
- The scopes.
- Any problems, e.g., a missing field. The problem codes are in [`codes-v1.json`](codes-v1.json) under `errors`.
- Any notices from Level 3.

The command has a JSON output. The shape is the same in every tool and is in [`schemas/config-check-v1.schema.json`](schemas/config-check-v1.schema.json).

A file that the lookup reads and cannot use is a problem with the code `file_unreadable`. This covers a `--config` file that does not exist, and a profile, a `--config` file or a default config file that is not valid JSON or does not hold one JSON object. The message names the file and the problem. The lookup stops there and does not go on to a lower source. Every command that looks up a credential reports this error with the same code.

A tool may print warnings of its own, with codes that are not in the codes file. Such a code does not use the name of a code in the standard.

### L2.5 A live test with two results

Each tool that calls Adobe has a command that tests the credential. The command reports two results separately, because one can pass while the other fails.

- **Sign-in.** The tool asks Adobe's sign-in service for a token.
- **Product access.** The tool calls the product to learn whether the credential can use it. This can be more than one call, e.g., a call that finds the Analytics company and a call that lists its report suites. A tool that uses an Adobe client library may let the library get its own token. The result covers every call that the tool makes for this step.

The command has a JSON output. The shape is in [`schemas/live-test-v1.schema.json`](schemas/live-test-v1.schema.json). The command may test only a named profile, e.g., `--profile-test <name>`.

A failed result has a code from the `codes` list in [`codes-v1.json`](codes-v1.json). A tool reports only the codes it can detect. For any other sign-in failure it reports `sign_in_failed` with Adobe's own message.

At sign-in, HTTP 429 or a 5xx status that is still there after the tool's tries is `sign_in_failed`. The message names the HTTP status and says that the cause can be at Adobe, so the person can wait and try again. A tool does not have to try more than once.

A message that a tool takes from Adobe is cut to 200 characters. This holds for every message from Adobe, at sign-in and in the product step. The tool first removes any secret from the text and then cuts it, so that no part of a secret is left. The limit is for the text from Adobe. The tool's own words around it do not count.

This rule is at Level 2, so a tool meets all of it, with the codes below, in its next release. When the product access step fails, the tool reports one of these codes:

- `no_product_access` when the product answers that the credential has no access. Rule L2.6 says which answers these are.
- `product_check_failed` when the product answers, but the answer shows neither access nor missing access. This is HTTP 429 or a 5xx status that is still there after the tool's retries, a 4xx status other than 401 and 403, or HTTP 200 with an answer that the tool cannot read. The message names the HTTP status, or says that the tool could not read the answer.
- `unreachable` when no answer came, e.g., the connection failed or timed out.

At sign-in, `unreachable` also means that the answer did not come from Adobe, e.g., HTTP 200 with no token.

A tool may sign in again during the product step, e.g., when a token runs out or when the product answers HTTP 401. When that sign-in fails, the product step fails with these codes:

- `unreachable` when the sign-in step would give `unreachable` for the same answer, e.g., when no answer came.
- `product_check_failed` for every other answer, e.g., HTTP 400 with `invalid_client`, or HTTP 503. The message says that the tool could not sign in again, and it gives the reason.

The first sign-in worked, so the credential worked a moment before. A failed second sign-in therefore does not show that access to the product is missing.

An option that names one thing in the product, e.g., `--rsid` for one report suite, is not part of either result. When the name matches nothing that the credential can see, or matches more than one thing, the tool reports a usage error. It reports it as it reports any other wrong option, with the exit code that it uses for a usage error. It does not report a code of the live test for it, and it does not print the JSON of the live test for that run.

### L2.6 "No access" has one message per product

The product answers that the credential has no access in these ways:

- HTTP 401 or 403 from the product. A tool may first get a new token and try once more.
- For Analytics, a discovery answer with no company.

The tool then reports `no_product_access` with the message for its product. These are the messages:

- **Analytics.** The message says that the credential sees no Analytics company. The fix is to add the credential's technical account to an Analytics product profile in the Admin Console.
- **CJA.** The message says that the credential cannot reach Customer Journey Analytics. An empty list, e.g., no data views or no audit logs, does not mean that access is missing, because a credential with access can get an empty list. The fix is to add the Customer Journey Analytics API and the Adobe Experience Platform API to the credential, and to add its technical account to a CJA product profile.

## Level 3: strict lookup

A tool applies these rules in a later release that it names. The release is in `planned` in the tool's `known-differences.json`, and the tool's changelog says that this release can change which credential the tool uses. The release does not have to be a new major version. Until then, the tool prints a notice when a rule would change the result. The notice codes are in [`codes-v1.json`](codes-v1.json) under `notices`.

A command that looks up a credential prints each notice of that lookup once per run, as one line on stderr. A command that looks up no credential, e.g., one that lists profiles, prints no notice. The config check lists the notices in its output, and it may also print them on stderr.

Rule L2.2 says that the variable names are upper case. A tool that still reads a name in another case, e.g., `secret`, prints the notice `variable_name_case` when such a name supplied or replaced a credential field. It does so until the release that it names stops reading such names. That release can change which credential the tool uses.

### L3.1 Lookup order

A tool looks for the credential in this order and uses the first source that it finds.

1. `--profile <name>` or `--config <path>`. Both given together is an error.
2. The tool's profile variable. This is `AA_PROFILE` for Analytics tools and `CJA_PROFILE` for CJA tools.
3. The environment variables.
4. `.env` in the working folder. A tool reads it as a source of its own. The tool does not search parent folders and does not load the file into the environment. It reads each value as written, as rule L3.4 says. This is about the credential lookup. After the lookup, a command may read settings that are not credential fields from `.env` in its own way, when no credential lookup runs after that in the same run.
5. The tool's default config file.

### L3.2 One source wins whole

The four credential fields come from one source. A tool does not mix fields from two sources. A source that has some of the four fields and not all of them is an error that names the missing fields. `scopes` counts like the other three fields, so a source with `org_id`, `client_id` and `secret` and no `scopes` is a partial source. The rule covers the four credential fields only, so other settings can still come from another source.

### L3.3 No default scopes

A tool has no built-in scopes. A credential without scopes is an error. The error is `partial_source`, and it names `scopes`, as rule L3.2 says.

### L3.4 A value in .env is read as written

A tool reads each value in a `.env` file as it is written. It does not replace `${NAME}` or `$NAME` with the value of a variable, from the environment or from another line of the file. This holds with or without quotes around the value. The tool still removes the quotes around a value.

The four credential fields are meant to be copied exactly from the Adobe Developer Console. A value that the tool fills in from the environment also comes from a second source, which rule L3.2 does not allow.

Until a tool applies this rule, it prints the notice `dotenv_value_replaced` each time it fills in a value from `.env`. A tool that reads the values as written already meets the rule and prints no notice.

## Known faults of version 1

A review of the first tool releases against version 1 found these faults. A fix for them could make a passing tool fail, so a later version settles them. No case, no shape and no rule changes for them in version 1. Each item says what a tool does until then.

1. **Case check-004 contradicts rule L3.2.** check-004 gives the same sources as case partial-002. Both have the environment variables without `secret` and `scopes`, and a default config file with credential B. partial-002 expects the error `partial_source`, as rule L3.2 says. check-004 expects the config check to report the environment variables as a skipped source, and it has no `until_rule`, so a tool that meets L3.2 runs it too. Under L3.2 the partial source stops the lookup, so it is not skipped in favor of a lower source. Until a later version settles this, a tool that meets L3.2 reports the partial source in `sources` with `skipped` set to `partial` and with `missing`, beside the problem `partial_source`. That output passes both cases.
2. **A Level 2 rule changes a lookup result.** The section on the levels says that the Level 2 rules change no lookup result. Rule L2.4 says that `file_unreadable` stops the lookup, so a tool that used to pass over a file that it cannot read, and use a lower source, gets a different result. Until a later version settles this, a tool that stops at the file meets L2.4. A tool that cannot stop there yet without changing the result for a person lists L2.4 in `known-differences.json`, and its changelog names the release that makes the change.
3. **The live test shape cannot describe a run with no credential.** The shape requires `source` and its `kind`, and no `kind` means that no source was found. aa-health-duckdb, cja-health-duckdb and cja-audit-log-monitor print no live test JSON when they find no credential. Until a later version settles this, a live test that finds no credential may print no JSON. It reports the error `no_credential` as it reports its other errors, with its usual exit code.
4. **The text on when a notice prints disagrees.** The section on Level 3 says that a command prints each notice of a lookup once per run. Rule L3.4 says that a tool prints `dotenv_value_replaced` each time it fills in a value from `.env`. Until a later version settles this, a tool may print `dotenv_value_replaced` once per run, or once for each value that it fills in. Both pass the cases.
5. **The levels section promises more than `known-differences.json` asks.** The section on the levels says that every tool meets Levels 1 and 2 in its next release. `known-differences.json` lets a difference have no `planned` release, and nothing stops a tool from listing a Level 1 or Level 2 rule there. Until a later version settles this, a tool lists every Level 1 or Level 2 rule that it does not meet yet, with `planned` when it has a release in mind. An entry without `planned` is an open difference.
6. **Nine codes have no case.** No case expects these codes:
   - `wrong_org` under `codes`.
   - `profile_and_config_both_given` under `notices`. Case lookup-003 tests only the error of the same name.
   - `profile_variable_not_used` under `notices`.
   - `plain_variables_not_used` under `notices`.
   - `default_scopes_used` under `notices`.
   - `variable_name_case` under `notices`. Fault 11 says more about it.
   - `config_file_not_read` under `notices`.
   - `dotenv_in_parent_folder` under `notices`. Case lookup-008 tests only the rule of L3.1 that a `.env` file in a parent folder is not read.
   - `dotenv_sets_profile_variable` under `notices`. Case lookup-009 tests only the rule of L3.1 that `.env` cannot set the profile variable.

   Until a later version adds cases, a tool that can detect one of these uses the code as the codes file says, and tests it in its own tests.
7. **Rule L2.4 names JSON, but one tool's config file is YAML.** Rule L2.4 and the meaning of `file_unreadable` say "not valid JSON". The config file of cja-audit-log-monitor is YAML or JSON. Until a later version settles this, a config file in another format, e.g., YAML, is `file_unreadable` when the reader of that format cannot read it, or when it does not hold one mapping. The text of a `not_json` source in the cases is not valid YAML either, so the cases hold for such a tool.
8. **Case perm-007 cannot catch a check of the link itself on Linux.** The case reads a config file with mode 0644 through a symlink and expects one warning. On Linux a symlink always has mode 0777, so a tool that checks the mode of the link and not of the target also sees a file that others can read, and gives the same one warning. On macOS a new symlink usually has mode 0755, so the same holds there. Until a later version settles this, a tool checks the target, as rule L1.3 says. A tool repo that wants to test this can add a test of its own with a private target behind the link, which must give no warning.
9. **The rules for the two variable forms of aa-health-duckdb exist only in the cases.** Rule L2.2 says only that aa-health-duckdb keeps its `AHD_` names as well. Which form wins, when the notice `variable_forms_differ` prints, and that both forms with different values stop the run from 0.2.0 are in the cases forms-001 to forms-005 alone. Until a later version puts them in the rules, aa-health-duckdb follows those cases. cja-health-duckdb keeps its `CHD_` names under the same rules. The cases forms-001 to forms-005 name only aa-health-duckdb, so cja-health-duckdb tests these rules in its own tests.
10. **A listed case can fail for a new reason without notice.** The adapter test of each tool treats a case that `known-differences.json` lists as passed when any check of the case fails. A listed case can therefore start to fail for a new reason, e.g., a crash, and the run still passes. This is a fault of the test design, not of a rule. Until a later version settles it, [`cases/README.md`](cases/README.md) advises how an adapter can check the reason.
11. **No shared case tests the case of variable names.** Rule L2.2 says that the variable names are upper case, and the section on Level 3 names the notice `variable_name_case`. No shared case tests either of them yet. A new case could make a passing tool fail, so the case belongs in the next version. Until then, a tool tests the rule in its own tests.

## Versions of this standard

The version is in the file names. Version 1 was changed twice on 2026-11-29, before any tool had made a release against it. From the first release of a tool against version 1 on, a change that would make a passing tool fail gets a new version number, and the old files stay. A change that cannot make a passing tool fail can go into the files of the current version, and the list below names it with its date.

## Changes to version 1

### 2026-12-17

This change adds cja-health-duckdb to the tools that the standard covers. No case, no shape and no code changed.

#### Changes that cannot make a tool fail

- The list of tools at the top names cja-health-duckdb.
- Rule L2.2 says that cja-health-duckdb keeps its `CHD_` names as well.
- Known faults 3 and 9 name cja-health-duckdb where it acts as aa-health-duckdb does.

### 2026-12-02

This change adds advice on the form of a line on stderr. No case, no shape and no code changed.

#### Changes that cannot make a tool fail

- The new section "Lines on stderr" gives a fixed form for a notice line, `Notice [code]: message`, and for an error that stops a credential lookup, `Error [code]: message`. The form is advice in version 1.
- Before this change, the standard gave the error codes only for the output of the config check. A tool that runs another tool as a child process and hides its stderr, e.g., sdr-grader, had no way to find the error that stopped the child's lookup. The section says that such a tool may print the child's notice lines and error lines.
- "Words used here" has the new term "Error line".

### 2026-11-30

These changes record what a review of the first tool releases against version 1 found. No case and no shape changed.

#### Changes that cannot make a tool fail

- The new section "Known faults of version 1" lists the faults that a later version settles, and says what a tool does until then.
- Rule L2.2 now says that the variable names are upper case, in the environment and in `.env`, and that a name in another case is not one of these variables. No case tests it.
- The section on Level 3 now says that a tool that still reads a name in another case prints the notice `variable_name_case`, until the release that it names stops reading such names. The codes file has the new notice `variable_name_case`.
- The codes file has three new notices for rule L3.1, which a tool prints until it applies the lookup order. No case tests them.
  - `config_file_not_read` is for a file given with `--config` that the tool does not read, because the environment variables win.
  - `dotenv_in_parent_folder` is for a credential that comes from a `.env` file in a parent folder of the working folder.
  - `dotenv_sets_profile_variable` is for a `.env` file that sets the profile variable, when the tool uses that profile.
- [`cases/README.md`](cases/README.md) now advises an adapter to check why a listed case fails.

### 2026-11-29, second round

These changes settle the points that the first round left open, and the points that the tool repos found when they met the first round. No tool had made a release against version 1 yet. Version 1 now has 89 cases.

#### Changes that cannot make a tool fail

- Rule L2.1 now says that its key rules are for JSON files. In `.env`, a tool reads the four variable names and does not need to log the other names. A key in upper case is a key that the tool does not know.
- Rule L2.1 now lets a tool print a warning for an unknown key in a file that also holds settings of the tool.
- Rule L2.3 now lets a tool read `AA_HOME` or `CJA_HOME` to move the profiles folder.
- Rule L2.4 now lets a tool print warnings with codes of its own. The warning `upper_case_key` is no longer in the codes file. A tool may still print such a warning as a code of its own.
- Rule L2.5 now says that the live test may test only a named profile.
- Rule L3.1 now says that a command may read other settings from `.env` after the credential lookup.
- The section on Level 3 now says that a tool names the release that applies Level 3, and that this release does not have to be a new major version. It also says which commands print a notice.
- The meaning of `sign_in_failed`, `partial_source_skipped` and `unknown_key` in the codes file now matches the rules.
- An entry under `differences` in `known-differences.json` can have `decision` set to true, for a difference that the tool keeps on purpose.
- The made-up credential B now has the scope `additional_info.projectedProductContext`, as A has. Case check-003 expects the new scopes.
- [`cases/README.md`](cases/README.md) now explains the source key `file`, and it gives the line for `.gitattributes` in a form that a tool repo can copy.

#### Changes that can make a tool fail

A tool repo acts on these changes when it copies the cases again.

- Level 2. At sign-in, HTTP 429 or a 5xx status that is still there after the tool's tries is `sign_in_failed`, and the message names the status. The cases signin-015 and signin-016 test it.
- Level 2. The new error code `file_unreadable` is for a `--config` file that does not exist, and for a file that is not valid JSON or does not hold one JSON object. The cases check-012, check-013, check-014 and check-015 test it. They use the new source key `file`.
- Level 2. Every message that a tool takes from Adobe is cut to 200 characters after secrets are removed. Before, this held only at sign-in. No new case tests the product step.
- Level 2. When a tool signs in again during the product step and that sign-in fails, the product step reports `unreachable` or `product_check_failed`, as rule L2.5 says. No case tests it, because a case cannot yet give two answers from the sign-in service.
- Level 2. A name in an option, e.g., `--rsid`, that matches no thing or more than one thing is a usage error, not a code of the live test. No case tests it.
- Level 2. Case check-007 now puts the unknown key in a profile, which holds only a credential.
- Level 2. Until a tool applies rule L3.2, a source without `scopes` gives the notice `partial_source_skipped`. Case partial-009 tests it. A tool that meets L3.2 skips the case.
- Level 3. Rule L3.2 now says that `scopes` counts like the other three fields.
- The shape of `known-differences.json`, at no level. The rule of an entry under `not_applicable` must now be a rule ID alone, e.g., `L2.2`, as `cases/README.md` already said.

### 2026-11-29

These changes fix faults that the tool repos found when they first met the standard. No tool had made a release against version 1 yet.

#### Changes that cannot make a tool fail

- The made-up secrets in `fixtures.json` and in case mask-005 no longer hold words such as "secret" and "credential". The old secrets shared runs of 4 characters with labels that every tool prints, so a tool could not test rule L1.1 without a workaround.
- The cases lookup-012, partial-007, partial-008 and forms-003 have the new key `until_rule`. A tool that already meets the named Level 3 rule skips the case.
- Rule L2.4 now applies to each tool that looks up a credential.
- Rule L2.5 now says that the product access result can cover more than one call.
- Rule L2.6 now says that an empty list from CJA does not mean that access is missing.
- The config check shape has an optional `warnings` list, and `missing` in each problem and notice. The live test shape has an optional `problems` list. An entry under `not_applicable` in `known-differences.json` can name its `cases`.
- Rule L1.4 now says that the letters in a profile name are the letters a to z and A to Z. No case has a letter outside that range, and every tool already allows only these letters.
- [`cases/README.md`](cases/README.md) now explains every word that the cases use, and what a tool lists when it has no config check or no live test.

#### Changes that can make a tool fail

A tool repo acts on these changes when it copies the cases again.

- Level 2. The new code `product_check_failed` is for a product check that fails for a reason other than missing access. `unreachable` now means that no answer came, and at sign-in also an answer that did not come from Adobe. Rule L2.5 says when a tool reports each code. The cases signin-011, signin-012 and signin-013 test it. A tool with a live test meets this in its next release.
- Level 2. Rule L2.6 now says which answers mean that access is missing. HTTP 401 and 403 from the product are `no_product_access` for both products. Case signin-014 tests it. A tool with a live test meets this in its next release.
- Level 2. The live test shape now lists the codes that each step allows.
- Level 2. A tool that does not meet rule L3.4 yet prints the new notice `dotenv_value_replaced` in its next release. Case lookup-015 tests it. A tool that meets L3.4 skips the case.
- Level 3. The new rule L3.4 says that a tool reads a value in `.env` as written. The cases lookup-013 and lookup-014 test it. A tool that does not meet it yet lists it in `known-differences.json` and applies it in its next breaking release.
- The cases now use the key `variables`, which sets environment variables that are not credential fields, and the product answers `forbidden`, `rate_limited`, `server_error` and `unreadable`. A tool's adapter learns these words.
