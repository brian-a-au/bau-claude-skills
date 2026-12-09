"""Tests for standards/sync_dependabot.py and the Dependabot templates.

Run with: python3 -m unittest discover -s tests
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "standards" / "sync_dependabot.py"
SHARED = ROOT / "standards" / "dependabot" / "dependabot_review.py"
TEMPLATES = ROOT / "standards" / "dependabot"


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, check=False
    )


class SyncDependabotTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.copy = self.tmp / "scripts" / "dependabot_review.py"
        self.source = self.tmp / "scripts" / "dependabot_review.SOURCE.json"

    def test_sync_copies_and_writes_source(self) -> None:
        result = run(str(self.tmp), cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.copy.read_bytes(), SHARED.read_bytes())
        record = json.loads(self.source.read_text(encoding="utf-8"))
        self.assertEqual(record["sha256"], hashlib.sha256(SHARED.read_bytes()).hexdigest())
        self.assertEqual(record["file"], "dependabot_review.py")
        self.assertIn("commit", record)

    def test_check_passes_on_a_fresh_copy(self) -> None:
        self.assertEqual(run(str(self.tmp), cwd=self.tmp).returncode, 0)
        result = run(str(self.tmp), "--check", cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_check_reports_a_changed_copy(self) -> None:
        self.assertEqual(run(str(self.tmp), cwd=self.tmp).returncode, 0)
        self.copy.write_text(self.copy.read_text(encoding="utf-8") + "\n# local edit\n", encoding="utf-8")
        before = self.copy.read_bytes()
        result = run(str(self.tmp), "--check", cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(self.copy.read_bytes(), before)

    def test_check_reports_a_missing_copy_and_writes_nothing(self) -> None:
        result = run(str(self.tmp), "--check", cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.tmp / "scripts").exists())

    def test_check_reports_a_changed_source_record(self) -> None:
        self.assertEqual(run(str(self.tmp), cwd=self.tmp).returncode, 0)
        record = json.loads(self.source.read_text(encoding="utf-8"))
        record["sha256"] = "0" * 64
        self.source.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(run(str(self.tmp), "--check", cwd=self.tmp).returncode, 1)

    def test_check_ignores_a_different_commit(self) -> None:
        self.assertEqual(run(str(self.tmp), cwd=self.tmp).returncode, 0)
        record = json.loads(self.source.read_text(encoding="utf-8"))
        record["commit"] = "0" * 40
        self.source.write_text(json.dumps(record), encoding="utf-8")
        self.assertEqual(run(str(self.tmp), "--check", cwd=self.tmp).returncode, 0)

    def test_check_reports_a_missing_or_invalid_source_record(self) -> None:
        self.assertEqual(run(str(self.tmp), cwd=self.tmp).returncode, 0)
        for content in (None, "not json", "[1, 2]"):
            with self.subTest(content=content):
                if content is None:
                    self.source.unlink(missing_ok=True)
                else:
                    self.source.write_text(content, encoding="utf-8")
                self.assertEqual(run(str(self.tmp), "--check", cwd=self.tmp).returncode, 1)

    def test_scripts_that_is_a_file_is_an_error(self) -> None:
        (self.tmp / "scripts").write_text("x", encoding="utf-8")
        result = run(str(self.tmp), cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_source_record_that_is_a_folder_is_an_error(self) -> None:
        (self.tmp / "scripts" / "dependabot_review.SOURCE.json").mkdir(parents=True)
        result = run(str(self.tmp), cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_help_and_bad_arguments(self) -> None:
        result = run("--help", cwd=self.tmp)
        self.assertEqual(result.returncode, 0)
        self.assertIn("Usage:", result.stdout)
        for args in ((), ("--nope",), ("a", "b"), ("--check",)):
            with self.subTest(args=args):
                self.assertEqual(run(*args, cwd=self.tmp).returncode, 2)

    def test_missing_destination_folder_is_an_error(self) -> None:
        result = run(str(self.tmp / "nope"), cwd=self.tmp)
        self.assertEqual(result.returncode, 1)
        self.assertFalse((self.tmp / "nope").exists())


class TemplatesTest(unittest.TestCase):
    def test_templates_parse_and_have_job_level_concurrency(self) -> None:
        text = (TEMPLATES / "dependabot-auto-merge.yml").read_text(encoding="utf-8")
        try:
            import yaml  # type: ignore[import-not-found]
        except ImportError:
            yaml = None
        if yaml is not None:
            for path in [TEMPLATES / n for n in ("dependabot-policy.yml", "dependabot-auto-merge.yml", "dependabot.yml")] + [
                ROOT / ".github" / "dependabot.yml"
            ]:
                self.assertIsInstance(yaml.safe_load(path.read_text(encoding="utf-8")), dict, path)
            data = yaml.safe_load(text)
            job = data["jobs"]["review-and-merge"]
            self.assertIn("concurrency", job)
            self.assertNotIn("concurrency", data)
            self.assertEqual(data[True]["workflow_run"]["branches"], ["dependabot/uv/**"])
        top, _, jobs = text.partition("\njobs:\n")
        self.assertNotRegex(top, r"(?m)^concurrency:")
        self.assertRegex(jobs, r"(?m)^    concurrency:\n      group: dependabot-auto-merge-")
        self.assertIn('branches: ["dependabot/uv/**"]', text)
        self.assertIn("startsWith(github.event.workflow_run.head_branch, 'dependabot/uv/')", text)
        self.assertIn("ref: main", text)
        self.assertEqual(text.count("persist-credentials: false"), 1)
        self.assertIn("version: 0.13.6", text)
        self.assertIn("enable-cache: false", text)
        for permission in ("contents: write", "pull-requests: write", "checks: read", "actions: read"):
            self.assertRegex(jobs, rf"(?m)^      {permission}$")
        self.assertNotIn("--auto", text)
        self.assertNotIn("APPROVE", text)

    def test_policy_template_uses_the_base_sha_and_the_shared_script(self) -> None:
        text = (TEMPLATES / "dependabot-policy.yml").read_text(encoding="utf-8")
        self.assertIn("ref: ${{ github.event.pull_request.base.sha }}", text)
        self.assertIn("persist-credentials: false", text)
        self.assertIn("version: 0.13.6", text)
        self.assertIn("enable-cache: false", text)
        self.assertIn("dependabot[bot]", text)
        self.assertIn('--repo "${{ github.repository }}"', text)
        self.assertNotIn("--apply", text)

    def test_edit_markers_cover_the_per_repo_values(self) -> None:
        for name, flags in (
            ("dependabot-policy.yml", ("--package", "--trusted", "--required-check")),
            ("dependabot-auto-merge.yml", ("--package", "--trusted", "--required-check", "workflows:")),
        ):
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            for flag in flags:
                lines = [line for line in text.splitlines() if flag in line and not line.lstrip().startswith("#")]
                self.assertTrue(lines, f"{name} has no {flag}")
                for line in lines:
                    self.assertIn("# EDIT:", line, f"{name}: {line}")

    def test_dependabot_template_follows_the_standard(self) -> None:
        for path in (TEMPLATES / "dependabot.yml", ROOT / ".github" / "dependabot.yml"):
            text = path.read_text(encoding="utf-8")
            active = "\n".join(line for line in text.splitlines() if not line.lstrip().startswith("#"))
            self.assertIn("default-days: 4", active, path)
            self.assertIn("default-days: 7", active, path)
            self.assertIn("day: monday", active, path)
            self.assertIn("day: wednesday", active, path)
            self.assertRegex(active, r"(?s)actions-minor-and-patch:.*minor.*patch", path)
            self.assertNotRegex(active, r"semver-", path)
            self.assertNotRegex(active, r"applies-to:\s*security", path)

    def test_trusted_tools_agree_across_the_templates(self) -> None:
        config = (TEMPLATES / "dependabot.yml").read_text(encoding="utf-8")
        group = config.split("dev-minor-and-patch:", 1)[1].split("update-types:", 1)[0]
        names = re.findall(r"(?m)^\s+- (\S+)$", group)
        self.assertTrue(names)
        self.assertNotIn("*", "".join(names))
        self.assertLess(config.index("dev-minor-and-patch:"), config.index("runtime-minor-and-patch:"))
        for name in ("dependabot-policy.yml", "dependabot-auto-merge.yml"):
            text = (TEMPLATES / name).read_text(encoding="utf-8")
            self.assertEqual(re.findall(r'--trusted "([^"]+)"', text), names, name)

    def test_template_has_a_commented_optional_pip_entry(self) -> None:
        text = (TEMPLATES / "dependabot.yml").read_text(encoding="utf-8")
        self.assertRegex(text, r"(?m)^  # +- package-ecosystem: pip$")
        self.assertIn("/requirements", text)
        self.assertRegex(text, r"(?i)owner merges")

    def test_own_config_groups_are_limited_to_minor_and_patch(self) -> None:
        text = (ROOT / ".github" / "dependabot.yml").read_text(encoding="utf-8")
        self.assertEqual(len(re.findall(r"(?m)^\s+- minor$", text)), 2)
        self.assertEqual(len(re.findall(r"(?m)^\s+- patch$", text)), 2)


if __name__ == "__main__":
    unittest.main()
