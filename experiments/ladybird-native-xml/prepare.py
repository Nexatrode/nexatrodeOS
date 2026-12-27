#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Fetch and configure the target libxml2 backend used by upstream Ladybird."""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "build/ladybird-native-xml"
VERSION = "2.15.4"
ARCHIVE_NAME = f"libxml2-{VERSION}.tar.xz"
ARCHIVE_URL = f"https://download.gnome.org/sources/libxml2/2.15/{ARCHIVE_NAME}"
ARCHIVE_SHA256 = "98087fd181d9070724f3fbc65c7377db03038eb92bd882374daff44940138821"


def sha(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def extract_verified(archive: Path, destination: Path) -> None:
    with tarfile.open(archive, "r:xz") as tar:
        base = destination.resolve()
        for member in tar.getmembers():
            target = (destination / member.name).resolve()
            if target != base and base not in target.parents:
                raise ValueError(f"archive path escapes extraction directory: {member.name}")
            if member.issym() or member.islnk() or member.isdev():
                raise ValueError(f"unsupported archive entry: {member.name}")
        tar.extractall(destination, filter="data")


def patch_entropy_backend(source: Path) -> None:
    path = source / "dict.c"
    text = path.read_text()
    marker = "/* NEXATRODEOS_STRONG_ENTROPY */"
    if marker in text:
        return
    include = '#include "browser_entropy.h"\n'
    include_anchor = '#include "libxml.h"\n'
    if include not in text:
        assert text.count(include_anchor) == 1
        text = text.replace(include_anchor, include_anchor + include, 1)
    start = text.index("#else\n        int var;", text.index("xmlInitRandom(void)"))
    end_marker = "HASH_ROL((unsigned) ((size_t) &var & 0xFFFFFFFF), 24);"
    end = text.index(end_marker, start) + len(end_marker)
    strong_entropy = """#else
        /* NEXATRODEOS_STRONG_ENTROPY */
        unsigned char entropy[16];
        if (!native_browser_entropy16(entropy))
            xmlAbort("libxml2: NexatrodeOS entropy service unavailable\\n");
        memcpy(globalRngState, entropy, sizeof(globalRngState));
        memset(entropy, 0, sizeof(entropy));
        return;
"""
    text = text[:start] + strong_entropy + text[end:]
    path.write_text(text)


def main() -> None:
    STAGE.mkdir(parents=True, exist_ok=True)
    (STAGE / ".disposable-build").touch()
    archive = STAGE / ARCHIVE_NAME
    if not archive.exists():
        request = urllib.request.Request(ARCHIVE_URL, headers={"User-Agent": "NexatrodeOS-build"})
        with urllib.request.urlopen(request, timeout=60) as response, archive.open("wb") as output:
            shutil.copyfileobj(response, output)
    actual = sha(archive)
    if actual != ARCHIVE_SHA256:
        raise ValueError(f"libxml2 archive digest mismatch: {actual}")

    source = STAGE / f"libxml2-{VERSION}"
    if not (source / "CMakeLists.txt").is_file():
        shutil.rmtree(source, ignore_errors=True)
        extract_verified(archive, STAGE)
    patch_entropy_backend(source)

    sys.path.insert(0, str(ROOT / "experiments/ladybird-native-layout"))
    from toolchain import manifest_tool

    clang = manifest_tool(ROOT / "build/ladybird-native-layout/build.json", "clang")
    sysroot = ROOT / "build/netsurf-native/sysroot"
    build = STAGE / "target-build"
    entropy_header = ROOT / "experiments/ladybird-native-sites"
    flags = f"-mcpu=cortex-a53 -O2 -ffreestanding -fno-stack-protector -ffunction-sections -fdata-sections -fno-builtin -DNEXATRODEOS=1 -I{sysroot / 'include'} -I{entropy_header}"
    configure = [
        "cmake", "-S", str(source), "-B", str(build),
        "-DCMAKE_SYSTEM_NAME=Generic",
        "-DCMAKE_TRY_COMPILE_TARGET_TYPE=STATIC_LIBRARY",
        f"-DCMAKE_C_COMPILER={clang}",
        "-DCMAKE_C_COMPILER_TARGET=aarch64-none-elf",
        f"-DCMAKE_C_FLAGS={flags}",
        "-DLIBXML2_WITH_PROGRAMS=OFF", "-DLIBXML2_WITH_TESTS=OFF",
        "-DLIBXML2_WITH_DOCS=OFF", "-DLIBXML2_WITH_PYTHON=OFF",
        "-DLIBXML2_WITH_DEBUG=OFF",
        "-DLIBXML2_WITH_ICONV=OFF", "-DLIBXML2_WITH_THREADS=OFF",
        "-DLIBXML2_WITH_MODULES=OFF", "-DLIBXML2_WITH_HTTP=OFF",
        "-DLIBXML2_WITH_ZLIB=OFF", "-DLIBXML2_WITH_ICU=OFF",
        "-DLIBXML2_WITH_READLINE=OFF", "-DLIBXML2_WITH_HTML=OFF",
        "-DLIBXML2_WITH_CATALOG=OFF", "-DLIBXML2_WITH_SCHEMAS=OFF",
        "-DLIBXML2_WITH_SCHEMATRON=OFF", "-DLIBXML2_WITH_XPATH=OFF",
        "-DLIBXML2_WITH_XPTR=OFF", "-DLIBXML2_WITH_XINCLUDE=OFF",
        "-DLIBXML2_WITH_RELAXNG=OFF", "-DLIBXML2_WITH_VALID=OFF",
        "-DLIBXML2_WITH_READER=OFF", "-DLIBXML2_WITH_WRITER=OFF",
        "-DLIBXML2_WITH_C14N=OFF", "-DLIBXML2_WITH_PATTERN=OFF",
        "-DLIBXML2_WITH_SAX1=OFF",
    ]
    (STAGE / "configure-command.json").write_text(json.dumps(configure, indent=2) + "\n")
    subprocess.run(configure, check=True)
    record = {
        "project": "GNOME libxml2",
        "version": VERSION,
        "url": ARCHIVE_URL,
        "archive_sha256": actual,
        "patched_entropy_backend": "native_browser_entropy16 fail-closed; time/address fallback removed",
        "target": "aarch64-none-elf",
        "network_enabled": False,
        "threads_enabled": False,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
    }
    (STAGE / "preparation.json").write_text(json.dumps(record, indent=2) + "\n")
    print("PASS pinned target libxml2 preparation")


if __name__ == "__main__":
    main()
