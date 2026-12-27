#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Build and fingerprint the freestanding Ladybird libxml2 backend."""
from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "build/ladybird-native-xml"
BUILD = STAGE / "target-build"
ARCHIVE = BUILD / "libxml2.a"


def sha(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def output(command: list[str]) -> str:
    return subprocess.run(command, check=True, text=True, stdout=subprocess.PIPE).stdout


def main() -> None:
    preparation = json.loads((STAGE / "preparation.json").read_text())
    assert preparation["target"] == "aarch64-none-elf"
    assert preparation["network_enabled"] is False
    assert preparation["threads_enabled"] is False
    assert preparation["patched_entropy_backend"].startswith("native_browser_entropy16")
    subprocess.run(["cmake", "--build", str(BUILD), "--parallel", "4"], check=True)
    assert ARCHIVE.is_file()

    import sys
    sys.path.insert(0, str(ROOT / "experiments/ladybird-native-layout"))
    from toolchain import manifest_tool
    clang = manifest_tool(ROOT / "build/ladybird-native-layout/build.json", "clang")
    nm = clang.with_name("llvm-nm")
    dictionary_object = BUILD / "CMakeFiles/LibXml2.dir/dict.c.obj"
    unresolved = output([str(nm), "-u", str(dictionary_object)])
    assert "native_browser_entropy16" in unresolved
    assert "getentropy" not in unresolved
    assert "time" not in unresolved
    assert "open" not in unresolved
    assert "fopen" not in unresolved
    archive_entries = output([str(clang.with_name("llvm-ar")), "t", str(ARCHIVE)])
    assert "parser.c.obj" in archive_entries
    assert "SAX2.c.obj" in archive_entries
    record = {
        **preparation,
        "artifact": str(ARCHIVE.relative_to(ROOT)),
        "artifact_sha256": sha(ARCHIVE),
        "dictionary_object_sha256": sha(dictionary_object),
        "random_source_verified": True,
        "weak_entropy_fallback": False,
    }
    (STAGE / "build.json").write_text(json.dumps(record, indent=2) + "\n")
    print("PASS target libxml2 static archive with OS entropy and no file entropy fallback")


if __name__ == "__main__":
    main()
