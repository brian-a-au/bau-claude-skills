"""Tests for standards/sync_cases.py. Run with: python3 -m unittest discover -s tests"""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "standards" / "sync_cases.py"


def run(*args: str, cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd, capture_output=True, text=True, check=False
    )


class SyncCasesTest(unittest.TestCase):
    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_help_prints_usage_and_creates_nothing(self) -> None:
        for flag in ("--help", "-h"):
            with self.subTest(flag=flag):
                result = run(flag, cwd=self.tmp)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertIn("Usage:", result.stdout)
                self.assertEqual(list(self.tmp.iterdir()), [])

    def test_unknown_option_is_an_error_and_creates_nothing(self) -> None:
        for args in (("--hlep",), ("-x",), ("dest", "--force")):
            with self.subTest(args=args):
                result = run(*args, cwd=self.tmp)
                self.assertEqual(result.returncode, 2)
                self.assertIn("Usage:", result.stderr)
                self.assertEqual(list(self.tmp.iterdir()), [])

    def test_sync_into_a_new_folder_then_check_passes(self) -> None:
        dest = self.tmp / "new" / "cases"
        self.assertEqual(run(str(dest), cwd=self.tmp).returncode, 0)
        self.assertTrue((dest / "SOURCE.json").is_file())
        result = run(str(dest), "--check", cwd=self.tmp)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_sync_into_an_empty_folder(self) -> None:
        dest = self.tmp / "cases"
        dest.mkdir()
        self.assertEqual(run(str(dest), cwd=self.tmp).returncode, 0)

    def test_sync_removes_stale_json_files_only(self) -> None:
        dest = self.tmp / "cases"
        self.assertEqual(run(str(dest), cwd=self.tmp).returncode, 0)
        (dest / "old-area.json").write_text("{}", encoding="utf-8")
        (dest / "notes.txt").write_text("keep", encoding="utf-8")
        (dest / "sub").mkdir()
        (dest / "sub" / "deep.json").write_text("{}", encoding="utf-8")
        (dest / "folder.json").mkdir()

        result = run(str(dest), cwd=self.tmp)

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertFalse((dest / "old-area.json").exists())
        self.assertIn("old-area.json", result.stdout)
        self.assertTrue((dest / "notes.txt").is_file())
        self.assertTrue((dest / "sub" / "deep.json").is_file())
        self.assertTrue((dest / "folder.json").is_dir())
        self.assertTrue((dest / "SOURCE.json").is_file())
        self.assertEqual(run(str(dest), "--check", cwd=self.tmp).returncode, 0)

    def test_refuses_a_folder_with_json_files_and_no_source_json(self) -> None:
        dest = self.tmp / "other"
        dest.mkdir()
        (dest / "package.json").write_text(json.dumps({"name": "x"}), encoding="utf-8")

        result = run(str(dest), cwd=self.tmp)

        self.assertNotEqual(result.returncode, 0)
        self.assertIn("SOURCE.json", result.stderr)
        self.assertEqual(sorted(p.name for p in dest.iterdir()), ["package.json"])


if __name__ == "__main__":
    unittest.main()
