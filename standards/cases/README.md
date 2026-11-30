# Shared test cases

Each file in [`adobe-credentials-v1/`](adobe-credentials-v1/) holds the cases for one area of the [standard](../adobe-credentials-v1.md). Every tool that looks up a credential runs the cases that apply to it. No case calls Adobe.

## How a tool uses the cases

1. Copy the files into the tool repo with `python3 standards/sync_cases.py <folder in the tool repo>`. The script also writes `SOURCE.json`, which records the version, the commit of this repo and a checksum for each file. A tool can see from `SOURCE.json` which revision of the cases it has. A later sync removes each `*.json` file in the folder that the standard no longer has, and it refuses a folder that holds `*.json` files but no `SOURCE.json`.
2. Keep the line endings of the copied files as LF. The checksums are of the files with LF line endings, so a checkout on Windows that changes them makes the checksums differ. Add this line to `.gitattributes` at the root of the tool repo:

   ```
   tests/standard_cases/*.json text eol=lf
   ```

   When the copy is in another folder, put that folder in the line.
3. Write one test module that reads the files and builds each case in a temporary home and working folder. This module is the tool's adapter. It maps the abstract words in a case to the tool, e.g., `profile_variable` is `AA_PROFILE` in an Analytics tool.
4. List every case the tool cannot pass yet in the repo's `known-differences.json`. The adapter expects those cases to fail and every other case that it runs to pass. A listed case that starts to pass fails the run, so the list can only get shorter.

   Check how a listed case fails, too. An adapter that counts any failed check of a listed case as the expected failure hides a new fault, e.g., a crash or a wrong source, because the run still passes. Have the adapter check that the case fails in the way that its entry describes, e.g., that the tool gives the result that the summary names, and fail the run when it fails in another way.

## When a tool skips a case

A tool skips a case in these situations:

- The case has `products` and the tool's product is not in it.
- The case has `tools` and the tool is not in it.
- The case has `until_rule` and the tool already meets that Level 3 rule. Such a case tests the notice that a tool prints before it applies the rule. A tool that applies the rule has no notice to print, so it lists nothing for the case.
- The case needs a command or an action that the tool does not have. The commands are `config_check`, `live_test` and `run_child`, and the action is `create_profile`. The tool skips the case whatever rule the case names, and it lists the rule of the missing command as the next section says.
- The case is in `permissions.json` and the test runs on Windows.

## What a tool lists in known-differences.json

The file has two lists:

- `differences` holds the rules that apply to the tool and that it does not meet yet. An entry names the failing `cases` when there are any. An entry for a difference that the tool keeps on purpose has `decision` set to true and no `planned`, and its summary gives the reason.
- `not_applicable` holds the rules that do not apply to the tool, each with a reason.

When only part of a rule does not apply, the tool lists the rule ID alone, e.g., `L1.1`, under `not_applicable`. The reason says which part does not apply, and `cases` names the cases that the tool skips for that part. A tool with no child process does this for the part of L1.1 about a child process, with the case `mask-009`.

### A tool with no config check or no live test

Three rules are about commands that a tool may not have:

- L2.4 is the config check.
- L2.5 is the live test.
- L2.6 is the "no access" message, which the live test prints.

What a tool lists depends on what it does:

- **A tool that looks up a credential or calls Adobe.** The rules apply to it. When it lacks the config check or the live test, it has not met the rule yet. It lists L2.4, L2.5 and L2.6 under `differences`, with a summary of what it does instead and with no `cases`. Its adapter skips every case that needs the missing command. sdr-visualizer does this, because it looks up a credential and calls Adobe for Workspace usage.
- **A tool that never looks up a credential and never signs in.** The rules do not apply to it. It lists L2.4, L2.5 and L2.6 under `not_applicable`, with a reason that names the tool that does the lookup. Its adapter skips every case that needs a config check or a live test. sdr-grader does this, because the generator that it starts looks up the credential.

## The format of a case

```json
{
  "id": "lookup-005",
  "level": 3,
  "rule": "L3.1",
  "title": "The environment variables beat .env",
  "given": {
    "sources": {
      "environment": {"credential": "A"},
      "dotenv": {"credential": "B"},
      "default_config": {"credential": "B"}
    }
  },
  "expect": {"source": "environment", "credential": "A"}
}
```

These keys are at the top of a case:

- `id` is unique across all files.
- `level` is 1, 2 or 3, and `rule` is a rule of that level in the standard.
- `title` says what the case tests.
- `products` and `tools`, when present, limit the tools that run the case.
- `until_rule`, when present, names the Level 3 rule whose notice the case tests.

### What a case gives

`given.sources` names each source that exists in the case. A source that is not named is absent. These are the source names:

- `flag_profile` is `--profile <name>`, and `flag_config` is `--config <path>`.
- `profile_variable` is `AA_PROFILE` or `CJA_PROFILE`, set to a profile that exists.
- `profile_variable_target` is a profile that exists while the profile variable is not set. Case lookup-009 uses it to check that `.env` cannot set the profile variable.
- `environment` is the four environment variables. In aa-health-duckdb, `form` says which names to use. `AHD` means the `AHD_` names, and `plain` means the plain names. With no `form`, the tool uses the plain names.
- `environment_plain` is the plain names in aa-health-duckdb, set beside the `AHD_` names.
- `dotenv` is `.env` in the working folder.
- `default_config` is the file that the tool reads when no other source is given. A tool with no such file lists the cases that need it as differences.

A source can have these keys:

- `credential` is the name of a made-up credential in `fixtures.json`.
- `name` is the profile name, for a profile source.
- `omit` lists the fields to leave out.
- `override` replaces fields with the values given.
- `extra_keys` adds keys to the file. The key `PROFILE_VARIABLE` stands for `AA_PROFILE` or `CJA_PROFILE`.
- `location` is `parent_folder` for a `.env` file in the parent of the working folder.
- `file_mode` is the mode of the file, e.g., `0644`.
- `through_symlink` is true when the tool reads the file through a symlink.
- `other_settings` is true when the source holds a setting of the tool that is not a credential field.
- `file` says that a file source cannot be used. It is one of these words:
  - `missing` means that the tool is given the path, but no file is there. A source with `missing` has no `credential`.
  - `not_json` means that the file holds the text `{"org_id": `, which is not valid JSON or YAML.
  - `not_an_object` means that the file holds the text `[]`, which is JSON but not an object.

Other keys of `given`:

- `command` is `config_check`, `live_test` or `run_child`. A case with no command tests the lookup alone.
- `action` is `create_profile` for the cases that create a profile. `profile_name` and `existing_folder_mode` go with it. `existing_folder_mode` applies to every folder above the profile folder that exists before the tool runs, e.g., `~/.aa` and `~/.aa/orgs`.
- `profile_name` alone tests whether the tool accepts the name.
- `client_id` alone tests how the tool masks it.
- `secret` alone tests how the tool shows the secret, e.g., in its text config check. The adapter puts the secret in credential A.
- `network` is `blocked` when the test must fail if the tool opens any network connection.
- `sign_in_answer` is the answer of the stubbed sign-in service. It is `connection_error`, or an HTTP status with a JSON body.
- `product_answer` is the answer of the stubbed product. The adapter turns the abstract word into the product's own answer. The words are listed below.
- `variables` sets environment variables that are not credential fields.

A `live_test` case with no `sources` uses credential A. A `sign_in_answer` with an HTTP status is the answer on every try, so the tool's retries do not help. A tool whose live test takes only a profile puts the credential of the case in a profile.

### The product answers

These are the words:

- `has_access` is an answer that shows access, e.g., one Analytics company, or a list of data views.
- `no_access` is the answer that a product gives a credential without access. For Analytics, it is a discovery answer with no company. For CJA, it is HTTP 403.
- `connection_error` is no answer, because the connection failed.
- `forbidden` is HTTP 403 from the product, for Analytics as well as for CJA.
- `rate_limited` is HTTP 429 on every try, so the tool's retries do not help.
- `server_error` is HTTP 503 on every try.
- `unreadable` is HTTP 200 with a body that is not JSON.

### What a case expects

- `source` is the source that must win, and `credential` is the fixture whose values the tool must use.
- `error` is the code of the error that stops the lookup or the command. `problem` is the code of an entry in the `problems` list of the config check. Both codes are in the `errors` list of the codes file.
- `notice` is a code from the `notices` list. A notice of null means that the tool prints no notice. `notice_one_of` accepts any of the codes it lists.
- `warning` is a code from the `warnings` list, and `warning_count` is the number of warnings.
- `debug` is a code that the tool logs as a debug line.
- `missing` lists the fields that the error, the notice or the skipped source names.
- `skipped_source` is a source that the config check reports as skipped.
- `ok`, `profile`, `client_id`, `secret_set` and `scopes` are values in the JSON of the config check. `has_no_secret_field` is true when the JSON has no field named `secret`.
- `profile_folder` is the folder that the profile is read from.
- `json_schema` names the shape in `schemas/` that the JSON output must match.
- `sign_in` and `product_access` hold the expected result of each step of the live test. `message_contains` and `message_excludes` test the message. `message_contains_by_product` gives the text to look for in each product.
- `masked` is the text that the tool shows for the client ID or the secret that the case gives.
- `valid` says whether the tool accepts the profile name.
- `folder_mode`, `file_mode` and `existing_folder_mode` are the modes after the tool creates a profile.

### The checks for a secret

`output_excludes_secret` and `child_arguments_exclude_secret` use the same check. No 4 characters in a row from any secret of the case may appear in the output, or in any argument of the child process. The output is the text and the JSON of the command, on stdout and on stderr, and the log lines of the run. The made-up secrets share no 4 characters in a row with any label, key, code or message that a tool prints, so the check needs no list of words to ignore. `scripts/validate_skills.py` checks this for every made-up secret.

## Same credential as before

Each tool also runs its lookup cases against its previous release. The test fails when the winning source differs in a case that the changelog does not name. This check belongs to each tool repo, because it needs the previous release installed.
