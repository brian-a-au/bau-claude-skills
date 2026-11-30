#!/usr/bin/env python3
"""Check the standard with a JSON Schema validator, draft 2020-12.

scripts/validate_skills.py uses the standard library only, so it cannot check a
document against a JSON shape. This script can, and CI runs it after it installs
the pinned packages in requirements-ci.txt. It checks these things:

- Every shape under standards/schemas is a valid draft 2020-12 schema.
- For each case that runs the config check or the live test, the script builds the
  JSON document that the case expects, from a worked example and the values that
  the case expects. The document must match the shape. A case with
  has_no_secret_field must make the same document with a secret field fail.
- Every code that a case expects is in the codes file, in the right group.
- Every worked example under tests/fixtures/schemas/valid matches its shape and
  uses codes from the right group. Every planted bad document under
  tests/fixtures/schemas/invalid fails, which shows that the check catches faults.

Usage: python3 scripts/check_schemas.py
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator
from jsonschema.exceptions import SchemaError

ROOT = Path(__file__).resolve().parent.parent
STANDARDS_DIR = ROOT / "standards"
EXAMPLES_DIR = ROOT / "tests" / "fixtures" / "schemas"
VERSION = "adobe-credentials-v1"
CODES_FILE = "codes-v1.json"
CONFIG_CHECK = "config-check-v1"
LIVE_TEST = "live-test-v1"
# The worked example that each expected document starts from.
BASES = {CONFIG_CHECK: "ok.json", LIVE_TEST: "ok.json"}
FIELDS = ["org_id", "client_id", "secret", "scopes"]
# The group of the codes file that each key of a case's expect names.
EXPECT_GROUPS = {"error": "errors", "problem": "errors", "notice": "notices", "warning": "warnings", "debug": "warnings"}
STEP_RESULTS = {"sign_in": {"sign_in", "either"}, "product_access": {"product_access", "either"}}

# Known faults of version 1 that this check finds, by case ID. Each one is under
# "Known faults of version 1" in standards/adobe-credentials-v1.md. A change to the
# case could make a passing tool fail, so the check skips it until a later version.
KNOWN_FAULTS: dict[str, str] = {}


def load(path: Path) -> Any:
    return json.loads(path.read_text(encoding="utf-8"))


class Checker:
    def __init__(self, standards: Path, examples: Path) -> None:
        self.standards = standards
        self.examples = examples
        self.errors: list[str] = []
        self.validators: dict[str, Draft202012Validator] = {}
        # Shapes that are not valid schemas. They are reported once and not used.
        self.broken: set[str] = set()
        self.codes: dict[str, Any] = {}

    def err(self, msg: str) -> None:
        self.errors.append(msg)

    def load_schemas(self) -> None:
        for path in sorted((self.standards / "schemas").glob("*.schema.json")):
            name = path.name.removesuffix(".schema.json")
            schema = load(path)
            try:
                Draft202012Validator.check_schema(schema)
            except SchemaError as exc:
                self.err(f"schemas/{path.name}: not a valid draft 2020-12 schema: {exc.message}")
                self.broken.add(name)
                continue
            if schema.get("$schema") != "https://json-schema.org/draft/2020-12/schema":
                self.err(f"schemas/{path.name}: '$schema' must name draft 2020-12")
            self.validators[name] = Draft202012Validator(schema)

    def code_errors(self, schema: str, doc: Any) -> list[str]:
        """Codes in a document that are not in the right group of the codes file."""
        found: list[str] = []
        if not isinstance(doc, dict):
            return found
        lists = {CONFIG_CHECK: (("problems", "errors"), ("notices", "notices"), ("warnings", "warnings")),
                 LIVE_TEST: (("problems", "errors"),)}.get(schema, ())
        for key, group in lists:
            items = doc.get(key)
            if not isinstance(items, list):
                continue  # The shape reports a value that is not a list.
            for item in items:
                code = item.get("code") if isinstance(item, dict) else None
                if not self.has_code(group, code):
                    found.append(f"{key} code '{code}' is not in {CODES_FILE} under '{group}'")
        return found

    def has_code(self, group: str, code: Any) -> bool:
        """True when code is text and is in the group of the codes file."""
        return isinstance(code, str) and code in self.codes.get(group, {})

    def doc_errors(self, schema: str, doc: Any) -> list[str]:
        validator = self.validators.get(schema)
        if validator is None:
            return [f"no shape named '{schema}'"]
        found = [f"{'/'.join(map(str, e.absolute_path)) or '(top)'}: {e.message}" for e in validator.iter_errors(doc)]
        return found + self.code_errors(schema, doc)

    def known_folder(self, path: Path) -> bool:
        """True when the folder of an example names a shape that can be used."""
        return path.parent.name in self.validators

    def check_examples(self) -> dict[str, Any]:
        bases: dict[str, Any] = {}
        for kind in ("valid", "invalid"):
            for folder in sorted(p for p in (self.examples / kind).glob("*") if p.is_dir()):
                if folder.name not in self.validators and folder.name not in self.broken:
                    self.err(f"{kind}/{folder.name}: the folder names no shape in standards/schemas")
        for path in sorted((self.examples / "valid").glob("*/*.json")):
            schema, where = path.parent.name, path.relative_to(self.examples)
            if not self.known_folder(path):
                continue
            doc = load(path)
            for problem in self.doc_errors(schema, doc):
                self.err(f"{where}: a worked example must pass, but {problem}")
            if BASES.get(schema) == path.name:
                bases[schema] = doc
        for schema in self.validators:
            if not list((self.examples / "valid" / schema).glob("*.json")):
                self.err(f"{schema}: has no worked example under valid/")
            if not list((self.examples / "invalid" / schema).glob("*.json")):
                self.err(f"{schema}: has no planted bad document under invalid/")
        for path in sorted((self.examples / "invalid").glob("*/*.json")):
            if not self.known_folder(path):
                continue
            if not self.doc_errors(path.parent.name, load(path)):
                self.err(f"{path.relative_to(self.examples)}: a planted bad document must fail, but it passes")
        for schema in BASES:
            if schema not in bases and schema not in self.broken:
                self.err(f"valid/{schema}/{BASES[schema]}: missing")
        return bases

    def check_codes(self, where: str, expect: dict) -> None:
        for key, group in EXPECT_GROUPS.items():
            value = expect.get(key)
            if value is not None and not self.has_code(group, value):
                self.err(f"{where}: expect.{key} '{value}' is not in {CODES_FILE} under '{group}'")
        one_of = expect.get("notice_one_of", [])
        if not isinstance(one_of, list):
            self.err(f"{where}: expect.notice_one_of must be a list")
            one_of = []
        for value in one_of:
            if not self.has_code("notices", value):
                self.err(f"{where}: notice '{value}' is not in {CODES_FILE} under 'notices'")
        count = expect.get("warning_count")
        if count is not None and (not isinstance(count, int) or isinstance(count, bool)):
            self.err(f"{where}: expect.warning_count must be a whole number")
        for step, results in STEP_RESULTS.items():
            result = expect.get(step)
            if result is None:
                continue
            if not isinstance(result, dict):
                self.err(f"{where}: expect.{step} must be an object")
                continue
            code = result.get("code")
            if code is None:
                continue
            entry = self.codes.get("codes", {}).get(code) if isinstance(code, str) else None
            if entry is None:
                self.err(f"{where}: {step} code '{code}' is not in {CODES_FILE} under 'codes'")
            elif entry.get("result") not in results:
                self.err(f"{where}: {step} code '{code}' belongs to the step '{entry.get('result')}'")

    @staticmethod
    def expected_config_check(base: dict, expect: dict) -> list[dict]:
        doc = copy.deepcopy(base)
        if "ok" in expect:
            doc["ok"] = expect["ok"]
        if "profile" in expect:
            doc["profile"] = expect["profile"]
        for key in ("client_id", "secret_set", "scopes"):
            if key in expect:
                doc["credential"][key] = expect[key]
        missing = expect.get("missing")
        missing_list = missing if isinstance(missing, list) else []
        sources = []
        if "source" in expect:
            sources.append({"kind": expect["source"], "used": True, "fields": list(FIELDS)})
        if "skipped_source" in expect:
            skipped = {"kind": expect["skipped_source"], "used": False, "skipped": "partial"}
            skipped["fields"] = [f for f in FIELDS if f not in missing_list]
            if missing is not None:
                skipped["missing"] = missing
            sources.append(skipped)
        if sources:
            doc["sources"] = sources
        on_item = missing if "skipped_source" not in expect else None

        def item(code: str) -> dict:
            entry = {"code": code, "message": f"A message for {code}."}
            if on_item is not None:
                entry["missing"] = on_item
            return entry

        for key in ("problem", "error"):
            if key in expect:
                doc["problems"] = [item(expect[key])]
        if "warning" in expect:
            count = expect.get("warning_count", 1)
            count = count if isinstance(count, int) and not isinstance(count, bool) else 1
            doc["warnings"] = [{"code": expect["warning"], "message": "A warning."}] * count
        one_of = expect.get("notice_one_of", [])
        notices = [expect["notice"]] if expect.get("notice") is not None else one_of if isinstance(one_of, list) else []
        if not notices:
            return [doc]
        docs = []
        for code in notices:
            one = copy.deepcopy(doc)
            one["notices"] = [item(code)]
            docs.append(one)
        return docs

    @staticmethod
    def expected_live_test(base: dict, expect: dict) -> list[dict]:
        doc = copy.deepcopy(base)
        for step in STEP_RESULTS:
            if isinstance(expect.get(step), dict):
                result = {k: v for k, v in expect[step].items() if k in ("ok", "code")}
                doc[step].update(result)
                if doc[step].get("code") is not None:
                    doc[step]["message"] = f"A message for {doc[step]['code']}."
        if doc["sign_in"].get("ok") is False and "product_access" not in expect:
            doc["product_access"] = {"ok": None, "code": None, "message": None}
        doc["ok"] = bool(doc["sign_in"].get("ok")) and bool(doc["product_access"].get("ok"))
        return [doc]

    def check_cases(self, bases: dict[str, Any]) -> int:
        count = 0
        for path in sorted((self.standards / "cases" / VERSION).glob("*.json")):
            if path.name == "fixtures.json":
                continue
            for case in load(path).get("cases", []):
                count += 1
                case_id = case.get("id")
                where = f"cases/{VERSION}/{path.name}: {case_id}"
                expect = case.get("expect") or {}
                self.check_codes(where, expect)
                command = (case.get("given") or {}).get("command")
                schema = {"config_check": CONFIG_CHECK, "live_test": LIVE_TEST}.get(command)
                named = expect.get("json_schema")
                if named is not None and named != schema:
                    self.err(f"{where}: expect.json_schema '{named}' does not fit the command '{command}'")
                if schema is None or schema not in bases or case_id in KNOWN_FAULTS:
                    continue
                build = self.expected_config_check if schema == CONFIG_CHECK else self.expected_live_test
                for doc in build(bases[schema], expect):
                    for problem in self.doc_errors(schema, doc):
                        self.err(f"{where}: the expected {schema} document does not match the shape: {problem}")
                    if expect.get("has_no_secret_field"):
                        with_secret = copy.deepcopy(doc)
                        with_secret["credential"]["secret"] = "****"
                        if not self.doc_errors(schema, with_secret):
                            self.err(f"{where}: a {schema} document with a secret field must fail the shape")
        return count

    def run(self) -> int:
        self.codes = load(self.standards / CODES_FILE)
        self.load_schemas()
        bases = self.check_examples()
        return self.check_cases(bases)


def check(standards: Path = STANDARDS_DIR, examples: Path = EXAMPLES_DIR) -> tuple[list[str], int]:
    """Return the problems found and the number of cases checked."""
    checker = Checker(standards, examples)
    count = checker.run()
    return checker.errors, count


def main() -> int:
    errors, count = check()
    if errors:
        print(f"FAIL: {len(errors)} problem(s) found\n", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1
    print(f"OK: the shapes, the worked examples and {count} standard cases agree")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
