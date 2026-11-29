#!/usr/bin/env python3
"""Copy the shared cases, the JSON shapes and the codes into a tool repo.

Usage: python3 standards/sync_cases.py <destination folder> [--version 1|2] [--check]

The script copies the files of one version of the standard and writes SOURCE.json
beside them. With no --version it copies version 1. SOURCE.json records the
version, the commit of this repo and a SHA-256 for each file, so a tool can see
which revision of the cases it has. With --check the script copies nothing. It
exits 1 when the destination differs from this folder. It uses the standard
library only.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

# The files of each version. A shape that did not change keeps its old name.
VERSIONS = {
    "1": {
        "spec": "adobe-credentials/v1",
        "cases": "adobe-credentials-v1",
        "schemas": ["config-check-v1", "known-differences-v1", "live-test-v1"],
        "codes": "codes-v1.json",
    },
    "2": {
        "spec": "adobe-credentials/v2",
        "cases": "adobe-credentials-v2",
        "schemas": ["config-check-v1", "known-differences-v2", "live-test-v2"],
        "codes": "codes-v2.json",
    },
}
DEFAULT_VERSION = "1"


def sources(version: str) -> list[Path]:
    info = VERSIONS[version]
    files = sorted((HERE / "cases" / info["cases"]).glob("*.json"))
    files += [HERE / "schemas" / f"{name}.schema.json" for name in info["schemas"]]
    files.append(HERE / info["codes"])
    return files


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
    return out.stdout.strip()


def parse(argv: list[str]) -> tuple[list[str], str, bool] | None:
    args: list[str] = []
    version = DEFAULT_VERSION
    check = False
    rest = list(argv)
    while rest:
        arg = rest.pop(0)
        if arg == "--check":
            check = True
        elif arg == "--version":
            if not rest:
                return None
            version = rest.pop(0)
        elif arg.startswith("--version="):
            version = arg.split("=", 1)[1]
        else:
            args.append(arg)
    version = version.removeprefix("v")
    if version not in VERSIONS or len(args) != 1:
        return None
    return args, version, check


def main(argv: list[str]) -> int:
    parsed = parse(argv)
    if parsed is None:
        print(__doc__, file=sys.stderr)
        return 2
    args, version, check = parsed
    dest = Path(args[0])
    files = {p.name: digest(p) for p in sources(version)}

    if check:
        wrong = [n for n, d in files.items() if not (dest / n).is_file() or digest(dest / n) != d]
        extra = sorted(
            p.name for p in dest.glob("*.json") if p.name not in files and p.name != "SOURCE.json"
        )
        for name in wrong:
            print(f"differs or is missing: {name}", file=sys.stderr)
        for name in extra:
            print(f"not in the standard: {name}", file=sys.stderr)
        return 1 if wrong or extra else 0

    dest.mkdir(parents=True, exist_ok=True)
    for path in sources(version):
        shutil.copyfile(path, dest / path.name)
    record = {"spec": VERSIONS[version]["spec"], "commit": commit(), "files": files}
    (dest / "SOURCE.json").write_text(json.dumps(record, indent=2) + "\n", encoding="utf-8")
    print(f"Copied {len(files)} files of version {version} to {dest}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
