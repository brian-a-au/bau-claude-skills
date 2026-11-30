"""Tests for scripts/check_schemas.py. They need the packages in requirements-ci.txt.

Each test plants one fault in a copy of the standard or of the worked examples and
expects the check to find it.
"""

from __future__ import annotations

import importlib.util
import json
import shutil
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SPEC = importlib.util.spec_from_file_location("check_schemas", ROOT / "scripts" / "check_schemas.py")
assert SPEC is not None and SPEC.loader is not None
check_schemas = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(check_schemas)

CASES = "cases/adobe-credentials-v1"


def read(path: Path) -> object:
    return json.loads(path.read_text(encoding="utf-8"))


def write(path: Path, data: object) -> None:
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def find_case(data: dict, case_id: str) -> dict:
    return next(c for c in data["cases"] if c["id"] == case_id)


class CheckSchemasTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.standards = Path(tmp.name) / "standards"
        self.examples = Path(tmp.name) / "examples"
        shutil.copytree(check_schemas.STANDARDS_DIR, self.standards)
        shutil.copytree(check_schemas.EXAMPLES_DIR, self.examples)

    def errors(self) -> list[str]:
        return check_schemas.check(self.standards, self.examples)[0]

    def edit(self, path: Path, change: Callable[[dict], None]) -> None:
        data = read(path)
        change(data)
        write(path, data)

    def edit_case(self, area: str, case_id: str, change: Callable[[dict], None]) -> None:
        self.edit(self.standards / CASES / f"{area}.json", lambda d: change(find_case(d, case_id)))

    def assertFinds(self, text: str) -> None:
        errors = self.errors()
        self.assertTrue(any(text in e for e in errors), f"no problem names {text!r}: {errors}")

    def test_the_repository_passes(self) -> None:
        errors, count = check_schemas.check()
        self.assertEqual(errors, [])
        self.assertGreater(count, 0)

    # The shapes.

    def test_a_shape_that_is_not_a_valid_schema(self) -> None:
        self.edit(self.standards / "schemas/config-check-v1.schema.json", lambda d: d.__setitem__("type", "objekt"))
        self.assertFinds("config-check-v1.schema.json: not a valid draft 2020-12 schema")

    def test_a_shape_that_lets_a_secret_field_through(self) -> None:
        self.edit(self.standards / "schemas/config-check-v1.schema.json",
                  lambda d: d["properties"]["credential"].pop("not"))
        self.assertFinds("invalid/config-check-v1/secret-field.json: a planted bad document must fail")
        self.assertFinds("check-002: a config-check-v1 document with a secret field must fail")

    def test_a_shape_that_lets_any_sign_in_code_through(self) -> None:
        self.edit(self.standards / "schemas/live-test-v1.schema.json",
                  lambda d: d["properties"]["sign_in"]["properties"]["code"].pop("enum"))
        self.assertFinds("invalid/live-test-v1/product-code-at-sign-in.json: a planted bad document must fail")

    # The values that a case expects.

    def test_a_client_id_that_is_not_text(self) -> None:
        self.edit_case("config-check", "check-002", lambda c: c["expect"].__setitem__("client_id", 1234))
        self.assertFinds("check-002: the expected config-check-v1 document does not match the shape")

    def test_a_missing_field_that_is_not_a_credential_field(self) -> None:
        self.edit_case("partial-sources", "partial-009", lambda c: c["expect"].__setitem__("missing", ["password"]))
        self.assertFinds("partial-009: the expected config-check-v1 document does not match the shape")

    def test_a_skipped_source_that_the_shape_does_not_know(self) -> None:
        self.edit_case("config-check", "check-004",
                       lambda c: c["expect"].__setitem__("skipped_source", "environment_plain"))
        self.assertFinds("check-004: the expected config-check-v1 document does not match the shape")

    def test_ok_that_is_not_true_or_false(self) -> None:
        self.edit_case("config-check", "check-005", lambda c: c["expect"].__setitem__("ok", "no"))
        self.assertFinds("check-005: the expected config-check-v1 document does not match the shape")

    def test_a_shape_name_that_does_not_fit_the_command(self) -> None:
        self.edit_case("sign-in-codes", "signin-001", lambda c: c["expect"].__setitem__("json_schema", "config-check-v1"))
        self.assertFinds("signin-001: expect.json_schema 'config-check-v1' does not fit the command 'live_test'")

    def test_a_live_test_result_that_is_not_true_false_or_null(self) -> None:
        self.edit_case("sign-in-codes", "signin-010", lambda c: c["expect"]["product_access"].__setitem__("ok", "no"))
        self.assertFinds("signin-010: the expected live-test-v1 document does not match the shape")

    # The codes.

    def test_a_notice_that_is_not_in_the_codes_file(self) -> None:
        self.edit_case("partial-sources", "partial-007",
                       lambda c: c["expect"].__setitem__("notice", "partial_source_skiped"))
        self.assertFinds("partial-007: expect.notice 'partial_source_skiped' is not in codes-v1.json")

    def test_a_sign_in_code_in_the_product_step(self) -> None:
        self.edit_case("sign-in-codes", "signin-010", lambda c: c["expect"]["product_access"].__setitem__("code", "bad_secret"))
        self.assertFinds("signin-010: product_access code 'bad_secret' belongs to the step 'sign_in'")

    def test_a_code_removed_from_the_codes_file(self) -> None:
        self.edit(self.standards / "codes-v1.json", lambda d: d["notices"].pop("dotenv_value_replaced"))
        self.assertFinds("lookup-015: expect.notice 'dotenv_value_replaced' is not in codes-v1.json")

    def test_a_debug_code_that_is_not_a_warning(self) -> None:
        self.edit_case("config-check", "check-007", lambda c: c["expect"].__setitem__("debug", "unknown_keys"))
        self.assertFinds("check-007: expect.debug 'unknown_keys' is not in codes-v1.json under 'warnings'")

    # The worked examples.

    def test_a_worked_example_with_a_fault(self) -> None:
        self.edit(self.examples / "valid/known-differences-v1/example.json",
                  lambda d: d["differences"][0].__setitem__("rule", "L3"))
        self.assertFinds("valid/known-differences-v1/example.json: a worked example must pass")

    def test_a_planted_bad_document_that_passes(self) -> None:
        self.edit(self.examples / "invalid/config-check-v1/unknown-product.json",
                  lambda d: d.__setitem__("product", "aa"))
        self.assertFinds("invalid/config-check-v1/unknown-product.json: a planted bad document must fail")

    def test_a_shape_with_no_worked_example(self) -> None:
        shutil.rmtree(self.examples / "valid/live-test-v1")
        self.assertFinds("live-test-v1: has no worked example under valid/")

    def test_a_planted_bad_document_in_a_folder_with_an_unknown_shape(self) -> None:
        folder = self.examples / "invalid/config-chek-v1"
        folder.mkdir()
        shutil.copy(self.examples / "valid/config-check-v1/ok.json", folder / "ok.json")
        self.assertFinds("invalid/config-chek-v1: the folder names no shape")

    def test_a_worked_example_in_a_folder_with_an_unknown_shape(self) -> None:
        folder = self.examples / "valid/live-tset-v1"
        folder.mkdir()
        shutil.copy(self.examples / "valid/live-test-v1/ok.json", folder / "ok.json")
        self.assertFinds("valid/live-tset-v1: the folder names no shape")

    # Values of the wrong type are reported, not a crash.

    def test_a_document_whose_lists_are_not_lists(self) -> None:
        for key, value in (("problems", True), ("notices", 123), ("warnings", "x")):
            with self.subTest(key=key):
                path = self.examples / f"invalid/config-check-v1/{key}-not-a-list.json"
                write(path, {**read(self.examples / "valid/config-check-v1/ok.json"), key: value})
                self.assertNotIn(f"{path.name}: a planted bad document must fail", "\n".join(self.errors()))

    def test_a_code_that_is_not_text(self) -> None:
        path = self.examples / "invalid/config-check-v1/code-is-a-list.json"
        doc = read(self.examples / "valid/config-check-v1/partial-source.json")
        doc["notices"][0]["code"] = ["dotenv_value_replaced"]
        write(path, doc)
        self.assertNotIn(f"{path.name}: a planted bad document must fail", "\n".join(self.errors()))

    def test_an_expected_notice_that_is_a_list(self) -> None:
        self.edit_case("partial-sources", "partial-007", lambda c: c["expect"].__setitem__("notice", ["partial_source_skipped"]))
        self.assertFinds("partial-007: expect.notice")

    def test_an_expected_notice_one_of_that_is_text(self) -> None:
        self.edit_case("partial-sources", "partial-008", lambda c: c["expect"].__setitem__("notice_one_of", "mixed_sources"))
        self.assertFinds("partial-008: expect.notice_one_of must be a list")

    def test_an_expected_step_that_is_text(self) -> None:
        self.edit_case("sign-in-codes", "signin-007", lambda c: c["expect"].__setitem__("sign_in", "unreachable"))
        self.assertFinds("signin-007: expect.sign_in must be an object")

    def test_expected_missing_and_warning_count_of_the_wrong_type(self) -> None:
        self.edit_case("partial-sources", "partial-009", lambda c: c["expect"].__setitem__("missing", "scopes"))
        self.edit_case("permissions", "perm-004", lambda c: c["expect"].__setitem__("warning_count", "1"))
        self.assertFinds("partial-009: the expected config-check-v1 document does not match the shape")
        self.assertFinds("perm-004: expect.warning_count must be a whole number")


if __name__ == "__main__":
    unittest.main()
