#!/usr/bin/env python3
"""Copy the shared Dependabot review script into a repo.

Usage: python3 standards/sync_dependabot.py <repo folder> [--check]
       python3 standards/sync_dependabot.py --help

The script copies standards/dependabot/dependabot_review.py to
<repo>/scripts/dependabot_review.py. It writes
<repo>/scripts/dependabot_review.SOURCE.json beside it. SOURCE.json records the
commit of this repo and the SHA-256 of the copy, so a repo can see which
revision of the script it has. The repo folder must exist. The scripts folder
is made when it is missing.

With --check the script copies and writes nothing. It exits 1 when the copy is
missing or differs from the shared script, or when SOURCE.json is missing or
does not record the SHA-256 of the shared script. It does not compare the
commit, because the commit changes with every change of this repo. Any other
option is an error with exit 2. It uses the standard library only.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SHARED = HERE / "dependabot" / "dependabot_review.py"
NAME = "dependabot_review.py"
SOURCE_NAME = "dependabot_review.SOURCE.json"


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def commit() -> str:
    try:
        out = subprocess.run(
            ["git", "-C", str(HERE), "rev-parse", "HEAD"],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    sha = out.stdout.strip()
    try:
        status = subprocess.run(
            ["git", "-C", str(HERE), "status", "--porcelain", "--", str(SHARED)],
            capture_output=True,
            text=True,
            check=True,
        )
    except (OSError, subprocess.CalledProcessError):
        return "unknown"
    return f"{sha}-dirty" if status.stdout.strip() else sha


def readable(path: Path) -> bool:
    try:
        path.read_bytes()
    except OSError:
        return False
    return True


def problems(dest: Path, want: str) -> list[str]:
    scripts = dest / "scripts"
    found = []
    copy = scripts / NAME
    if not copy.is_file():
        found.append(f"missing: scripts/{NAME}")
    elif not readable(copy) or digest(copy) != want:
        found.append(f"differs from the standard: scripts/{NAME}")
    source = scripts / SOURCE_NAME
    if not source.is_file():
        found.append(f"missing: scripts/{SOURCE_NAME}")
    else:
        try:
            recorded = json.loads(source.read_text(encoding="utf-8")).get("sha256")
        except (OSError, ValueError, AttributeError):
            recorded = None
        if recorded != want:
            found.append(f"scripts/{SOURCE_NAME} does not record the SHA-256 of the standard")
    return found


def main(argv: list[str]) -> int:
    if "--help" in argv or "-h" in argv:
        print(__doc__)
        return 0
    args = [a for a in argv if a != "--check"]
    check = "--check" in argv
    if len(args) != 1 or args[0].startswith("-"):
        print(__doc__, file=sys.stderr)
        return 2
    dest = Path(args[0])
    if not dest.is_dir():
        print(f"{dest} is not a folder. Nothing was changed.", file=sys.stderr)
        return 1
    want = digest(SHARED)

    if check:
        found = problems(dest, want)
        for line in found:
            print(line, file=sys.stderr)
        return 1 if found else 0

    scripts = dest / "scripts"
    if scripts.exists() and not scripts.is_dir():
        print(f"{scripts} is not a folder. Nothing was changed.", file=sys.stderr)
        return 1
    record = {"file": NAME, "commit": commit(), "sha256": want}
    try:
        scripts.mkdir(exist_ok=True)
        shutil.copy2(SHARED, scripts / NAME)
        (scripts / SOURCE_NAME).write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    except OSError as error:
        print(f"Could not write to {scripts}: {error}", file=sys.stderr)
        return 1
    print(f"Copied {NAME} to {scripts}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
