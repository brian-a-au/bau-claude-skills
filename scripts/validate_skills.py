#!/usr/bin/env python3
"""Validate the skills in this repo, the plugin manifests and the standards.

Runs with the standard library only, so it works anywhere Python 3 is present.
It checks each skills/<name>/SKILL.md, the .claude-plugin manifests and the
files under standards/, then exits non-zero if anything is wrong. Run it locally
or in CI.
"""

from __future__ import annotations

import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = ROOT / "skills"
PLUGIN_DIR = ROOT / ".claude-plugin"
STANDARDS_DIR = ROOT / "standards"

CASE_SOURCES = {
    "flag_profile",
    "flag_config",
    "profile_variable",
    "profile_variable_target",
    "environment",
    "environment_plain",
    "dotenv",
    "default_config",
}
CASE_COMMANDS = {"config_check", "live_test", "run_child"}
# The sources that are a JSON file, and the words for a file that a tool cannot use.
FILE_SOURCES = {"flag_profile", "flag_config", "profile_variable", "profile_variable_target", "default_config"}
FILE_PROBLEMS = {"missing", "not_json", "not_an_object"}
CREDENTIAL_FIELDS = {"org_id", "client_id", "secret", "scopes"}

errors: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def frontmatter(text: str) -> str | None:
    """Return the YAML frontmatter block, or None if it is missing."""
    if not text.startswith("---\n"):
        return None
    parts = text.split("---\n", 2)
    if len(parts) < 3:
        return None
    return parts[1]


def field(fm: str, key: str) -> str | None:
    m = re.search(rf"^{key}:\s*(.+)$", fm, re.M)
    return m.group(1).strip() if m else None


def check_skill(skill_dir: Path) -> None:
    name = skill_dir.name
    skill_file = skill_dir / "SKILL.md"
    if not skill_file.is_file():
        err(f"{name}: missing SKILL.md")
        return

    text = skill_file.read_text(encoding="utf-8")
    fm = frontmatter(text)
    if fm is None:
        err(f"{name}: SKILL.md has no YAML frontmatter")
        return

    fm_name = field(fm, "name")
    if fm_name is None:
        err(f"{name}: frontmatter is missing 'name'")
    elif fm_name != name:
        err(f"{name}: frontmatter name '{fm_name}' does not match folder '{name}'")

    desc = field(fm, "description")
    if desc is None:
        err(f"{name}: frontmatter is missing 'description'")
    else:
        if len(desc) < 10:
            err(f"{name}: description is too short ({len(desc)} chars)")
        if len(desc) > 500:
            err(f"{name}: description is too long ({len(desc)} chars)")

    # Relative markdown links (e.g. reference.md) must resolve inside the folder.
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        rel = target.split("#", 1)[0]
        if not rel:
            continue
        if not (skill_dir / rel).exists():
            err(f"{name}: broken link to '{target}'")


def check_json(path: Path) -> dict | None:
    if not path.is_file():
        err(f"{path.relative_to(ROOT)}: missing")
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        err(f"{path.relative_to(ROOT)}: invalid JSON ({exc})")
        return None


def check_plugin() -> None:
    plugin = check_json(PLUGIN_DIR / "plugin.json")
    if plugin is not None:
        if not plugin.get("name"):
            err("plugin.json: missing 'name'")
        if not plugin.get("version"):
            err("plugin.json: missing 'version'")

    market = check_json(PLUGIN_DIR / "marketplace.json")
    if market is not None:
        if not market.get("name"):
            err("marketplace.json: missing 'name'")
        plugins = market.get("plugins")
        if not isinstance(plugins, list) or not plugins:
            err("marketplace.json: 'plugins' must be a non-empty list")
        else:
            for i, entry in enumerate(plugins):
                if not entry.get("name"):
                    err(f"marketplace.json: plugins[{i}] missing 'name'")
                if not entry.get("source"):
                    err(f"marketplace.json: plugins[{i}] missing 'source'")


def check_links(path: Path) -> None:
    """Relative markdown links in a standards file must resolve."""
    text = path.read_text(encoding="utf-8")
    rel_path = path.relative_to(ROOT)
    for target in re.findall(r"\]\(([^)]+)\)", text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        rel = target.split("#", 1)[0]
        if rel and not (path.parent / rel).exists():
            err(f"{rel_path}: broken link to '{target}'")


# The words a case may use for the answer of the stubbed product.
PRODUCT_ANSWERS = {"has_access", "no_access", "connection_error", "forbidden", "rate_limited", "server_error", "unreadable"}
# The step of the live test that each code result belongs to.
STEP_RESULTS = {"sign_in": {"sign_in", "either"}, "product_access": {"product_access", "either"}}


class Version:
    """The files of the standard, as sync_cases.py names them."""

    def __init__(self, sync: object) -> None:
        self.spec = "adobe-credentials/" + sync.VERSION.rsplit("-", 1)[1]
        self.spec_file = STANDARDS_DIR / f"{sync.VERSION}.md"
        self.cases_dir = STANDARDS_DIR / "cases" / sync.VERSION
        files = sync.sources()
        self.codes_file = next(p for p in files if p.name.startswith("codes-"))
        self.schemas = [p.name.removesuffix(".schema.json") for p in files if p.name.endswith(".schema.json")]
        self.rules: set[str] = set()
        self.level_3: set[str] = set()
        self.codes: dict = {}


def load_version() -> Version | None:
    """Read the files of the standard from sync_cases.py, so the two scripts agree."""
    path = STANDARDS_DIR / "sync_cases.py"
    spec = importlib.util.spec_from_file_location("sync_cases", path)
    if spec is None or spec.loader is None:
        err("standards/sync_cases.py: cannot be loaded")
        return None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return Version(module)


def check_answer(where: str, given: dict, version: Version) -> None:
    answer = given.get("sign_in_answer")
    well_formed = isinstance(answer, dict) and isinstance(answer.get("status"), int) and "body" in answer
    if answer is not None and answer != "connection_error" and not well_formed:
        err(f"{where}: 'sign_in_answer' must be 'connection_error' or an object with 'status' and 'body'")
    product = given.get("product_answer")
    if product is not None and product not in PRODUCT_ANSWERS:
        err(f"{where}: product answer '{product}' is not a word that cases/README.md explains")
    if product is not None and given.get("command") != "live_test":
        err(f"{where}: 'product_answer' needs the command live_test")


def check_case(where: str, case: dict, version: Version, creds: dict, seen: set[str]) -> None:
    rules, codes, codes_name = version.rules, version.codes, version.codes_file.name
    case_id = case.get("id")
    if not isinstance(case_id, str) or not case_id:
        err(f"{where}: a case has no 'id'")
        return
    where = f"{where}: {case_id}"
    if case_id in seen:
        err(f"{where}: the id is used twice")
    seen.add(case_id)
    if case.get("level") not in (1, 2, 3):
        err(f"{where}: 'level' must be 1, 2 or 3")
    rule = case.get("rule")
    if rule not in rules:
        err(f"{where}: rule '{rule}' is not in the standard")
    elif isinstance(case.get("level"), int) and not rule.startswith(f"L{case['level']}."):
        # A Level 2 case may test the notice for a Level 3 rule, and never the reverse.
        err(f"{where}: rule '{rule}' is not a Level {case['level']} rule")
    if "until_rule" in case:
        # The case tests a notice that a tool prints before it applies a Level 3 rule.
        if case.get("level") != 2:
            err(f"{where}: only a Level 2 case can have 'until_rule'")
        if case["until_rule"] not in version.level_3:
            err(f"{where}: 'until_rule' must be a Level 3 rule, not '{case['until_rule']}'")
    if not isinstance(case.get("title"), str) or not case["title"]:
        err(f"{where}: missing 'title'")
    given, expect = case.get("given"), case.get("expect")
    if not isinstance(given, dict):
        err(f"{where}: 'given' must be an object")
        given = {}
    if not isinstance(expect, dict) or not expect:
        err(f"{where}: 'expect' must be a non-empty object")
        expect = {}
    for product in case.get("products", []):
        if product not in ("aa", "cja"):
            err(f"{where}: unknown product '{product}'")
    command = given.get("command")
    if command is not None and command not in CASE_COMMANDS:
        err(f"{where}: unknown command '{command}'")
    variables = given.get("variables", {})
    if not isinstance(variables, dict) or not all(
        isinstance(k, str) and isinstance(v, str) for k, v in variables.items()
    ):
        err(f"{where}: 'given.variables' must map names to text")
    elif {k.lower() for k in variables} & CREDENTIAL_FIELDS:
        err(f"{where}: 'given.variables' must not set a credential field, which a source sets")
    check_answer(where, given, version)
    sources = given.get("sources", {})
    if not isinstance(sources, dict):
        err(f"{where}: 'given.sources' must be an object")
        sources = {}
    for name, source in sources.items():
        if name not in CASE_SOURCES:
            err(f"{where}: unknown source '{name}'")
        if not isinstance(source, dict):
            err(f"{where}: source '{name}' must be an object")
            continue
        if "credential" in source and source["credential"] not in creds:
            err(f"{where}: source '{name}' names credential '{source['credential']}', which is not a fixture")
        for field_name in list(source.get("omit", [])) + list(source.get("override", {})):
            if field_name not in CREDENTIAL_FIELDS:
                err(f"{where}: source '{name}' names field '{field_name}'")
        if "file" in source:
            # A file that the tool cannot use, as cases/README.md explains.
            if name not in FILE_SOURCES:
                err(f"{where}: source '{name}' is not a file, so it cannot have 'file'")
            if source["file"] not in FILE_PROBLEMS:
                err(f"{where}: source '{name}' has file '{source['file']}', which is not a word that cases/README.md explains")
            elif source["file"] == "missing" and "credential" in source:
                err(f"{where}: source '{name}' is a missing file, so it cannot have a credential")
    for key in ("credential",):
        if key in given and given[key] not in creds:
            err(f"{where}: 'given.{key}' is not a fixture")
    if "credential" in expect and expect["credential"] not in creds:
        err(f"{where}: 'expect.credential' is not a fixture")
    if "source" in expect and expect["source"] not in CASE_SOURCES:
        err(f"{where}: 'expect.source' is not a source name")
    for key, group in (("error", "errors"), ("problem", "errors"), ("notice", "notices"), ("warning", "warnings")):
        value = expect.get(key)
        if value is not None and value not in codes.get(group, {}):
            err(f"{where}: 'expect.{key}' is '{value}', which is not in {codes_name} under '{group}'")
    for value in expect.get("notice_one_of", []):
        if value not in codes.get("notices", {}):
            err(f"{where}: notice '{value}' is not in {codes_name}")
    for step, results in STEP_RESULTS.items():
        code = (expect.get(step) or {}).get("code")
        if code is None:
            continue
        if code not in codes.get("codes", {}):
            err(f"{where}: {step} code '{code}' is not in {codes_name}")
        elif codes["codes"][code].get("result") not in results:
            err(f"{where}: {step} code '{code}' belongs to the step '{codes['codes'][code].get('result')}'")
    schema = expect.get("json_schema")
    if schema is not None and schema not in version.schemas:
        err(f"{where}: shape '{schema}' is not a shape that sync_cases.py copies")


def strings_in(value: object) -> list[str]:
    """Every key and string value in a JSON value."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for k, v in value.items() for s in [k, *strings_in(v)]]
    if isinstance(value, list):
        return [s for v in value for s in strings_in(v)]
    return []


def case_secrets(value: object) -> list[str]:
    """Every value of a 'secret' key in a case, when it is long enough to test."""
    found: list[str] = []
    if isinstance(value, dict):
        for key, item in value.items():
            if key == "secret" and isinstance(item, str) and len(item) >= 4:
                found.append(item)
            else:
                found += case_secrets(item)
    elif isinstance(value, list):
        for item in value:
            found += case_secrets(item)
    return found


def runs_of_4(text: str) -> set[str]:
    return {text[i : i + 4].lower() for i in range(len(text) - 3)}


def check_fake_secrets(secrets: dict[str, str], printed: list[str]) -> None:
    """A fake secret must not look real or share 4 characters in a row with printed text.

    A tool tests rule L1.1 by checking that no 4 characters in a row from the secret
    appear in its output. That test can only work when the secret shares no 4
    characters in a row with a label, key, code, message or other value that a tool
    prints, or with another fake secret. The check ignores case.
    """
    secret_values = set(secrets.values())
    text = "\n".join(s for s in printed if s not in secret_values).lower()
    for where, secret in secrets.items():
        if secret.lower().startswith("p8e-"):
            err(f"{where}: a fake secret must not start with 'p8e-', because real Adobe secrets do")
        shared = sorted(run for run in runs_of_4(secret) if run in text)
        if shared:
            err(f"{where}: the fake secret shares 4 characters in a row with printed text: {', '.join(shared)}")
        for other in secret_values - {secret}:
            common = sorted(runs_of_4(secret) & runs_of_4(other))
            if common:
                err(f"{where}: the fake secret shares 4 characters in a row with another fake secret: {', '.join(common)}")


def check_live_test_schema(path: Path, data: dict, version: Version) -> None:
    """When a live test shape lists the codes of a step, the list must match the codes file."""
    for step, results in STEP_RESULTS.items():
        code = data.get("properties", {}).get(step, {}).get("properties", {}).get("code", {})
        if "enum" not in code:
            continue
        want = {k for k, v in version.codes.get("codes", {}).items() if v.get("result") in results} | {None}
        if set(code["enum"]) != want:
            err(f"{path.relative_to(ROOT)}: the codes of '{step}' must be {sorted(want, key=str)}")


def check_version(version: Version) -> int:
    """Check the files of one version. Returns the number of cases."""
    if not version.spec_file.is_file():
        err(f"{version.spec_file.relative_to(ROOT)}: missing")
        return 0
    spec_text = version.spec_file.read_text(encoding="utf-8")
    version.rules = set(re.findall(r"^### (L[123]\.[0-9]+) ", spec_text, re.M))
    version.level_3 = {rule for rule in version.rules if rule.startswith("L3.")}
    if not version.rules:
        err(f"{version.spec_file.relative_to(ROOT)}: no rule headings found")

    version.codes = check_json(version.codes_file) or {}
    if version.codes.get("spec") != version.spec:
        err(f"{version.codes_file.relative_to(ROOT)}: 'spec' must be '{version.spec}'")
    for group in ("codes", "errors", "notices", "warnings"):
        if not isinstance(version.codes.get(group), dict) or not version.codes[group]:
            err(f"{version.codes_file.relative_to(ROOT)}: '{group}' must be a non-empty object")
    for name, code in (version.codes.get("codes") or {}).items():
        if code.get("result") not in ("sign_in", "product_access", "either"):
            err(f"{version.codes_file.relative_to(ROOT)}: code '{name}' needs a result of sign_in, product_access or either")

    # Text a tool may print, for the check on the fake secrets.
    printed = [spec_text, *strings_in(version.codes)]
    for name in version.schemas:
        path = STANDARDS_DIR / "schemas" / f"{name}.schema.json"
        data = check_json(path)
        if data is None:
            continue
        printed += strings_in(data)
        if name.startswith("live-test"):
            check_live_test_schema(path, data, version)
        if name.startswith("known-differences"):
            if data.get("properties", {}).get("spec", {}).get("const") != version.spec:
                err(f"{path.relative_to(ROOT)}: 'spec' must be '{version.spec}'")
            # Both lists name a rule by its ID alone, e.g., L2.2, as cases/README.md says.
            items = {key: data.get("properties", {}).get(key, {}).get("items", {}) for key in ("not_applicable", "differences")}
            patterns = {key: item.get("properties", {}).get("rule", {}).get("pattern") for key, item in items.items()}
            if patterns["not_applicable"] is None or patterns["not_applicable"] != patterns["differences"]:
                err(f"{path.relative_to(ROOT)}: the rule of 'not_applicable' and of 'differences' must have the same pattern")

    fixtures = check_json(version.cases_dir / "fixtures.json") or {}
    creds = fixtures.get("credentials", {})
    secrets: dict[str, str] = {}
    for name, cred in creds.items():
        if set(cred) != CREDENTIAL_FIELDS:
            err(f"fixtures.json: credential '{name}' must hold exactly the four fields")
        secrets[f"{version.cases_dir.name}/fixtures.json: credential '{name}'"] = str(cred.get("secret", ""))
        printed += [str(v) for k, v in cred.items() if k != "secret"]
    printed += strings_in(fixtures.get("masked_client_id", {}))

    seen: set[str] = set()
    tested: set[str] = set()
    for path in sorted(version.cases_dir.glob("*.json")):
        if path.name == "fixtures.json":
            continue
        data = check_json(path)
        if data is None:
            continue
        where = str(path.relative_to(ROOT))
        if data.get("spec") != version.spec:
            err(f"{where}: 'spec' must be '{version.spec}'")
        if data.get("area") != path.stem:
            err(f"{where}: 'area' must be '{path.stem}'")
        cases = data.get("cases")
        if not isinstance(cases, list) or not cases:
            err(f"{where}: 'cases' must be a non-empty list")
            continue
        for case in cases:
            if not isinstance(case, dict):
                err(f"{where}: a case is not an object")
                continue
            check_case(where, case, version, creds, seen)
            tested.add(case.get("rule"))
            printed += strings_in({k: v for k, v in case.items() if k != "title"})
            for secret in case_secrets(case.get("given")):
                secrets[f"{where}: {case.get('id')}"] = secret
    for rule in sorted(version.rules - tested):
        err(f"{version.spec_file.relative_to(ROOT)}: rule {rule} has no case")
    check_fake_secrets(secrets, printed)
    return len(seen)


def check_standards() -> int:
    """Check the standards folder. Returns the number of cases."""
    if not STANDARDS_DIR.is_dir():
        return 0
    for md in sorted(STANDARDS_DIR.rglob("*.md")):
        check_links(md)
    version = load_version()
    for schema in sorted((STANDARDS_DIR / "schemas").glob("*.json")):
        data = check_json(schema)
        number = re.search(r"-v([0-9]+)\.schema\.json$", schema.name)
        if data is None or number is None:
            err(f"{schema.relative_to(ROOT)}: the name must end in -v<number>.schema.json")
            continue
        prefix = f"adobe-credentials/v{number.group(1)}/"
        if not data.get("$id", "").startswith(prefix):
            err(f"{schema.relative_to(ROOT)}: '$id' must start with '{prefix}'")
    return check_version(version) if version is not None else 0


def main() -> int:
    if not SKILLS_DIR.is_dir():
        print("No skills/ directory found", file=sys.stderr)
        return 1

    skill_dirs = sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir())
    for skill_dir in skill_dirs:
        check_skill(skill_dir)
    check_plugin()
    case_count = check_standards()

    if errors:
        print(f"FAIL: {len(errors)} problem(s) found\n", file=sys.stderr)
        for e in errors:
            print(f"  - {e}", file=sys.stderr)
        return 1

    print(f"OK: {len(skill_dirs)} skills, the plugin manifests and {case_count} standard cases are valid")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
