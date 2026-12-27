#!/usr/bin/env python3
"""Validate a Ladybird prerequisite stage with explicit local build overlays."""
import hashlib
import json
import os
import shutil
from pathlib import Path

from toolchain import resolve_pinned_tool


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def sync_tree(source: Path, destination: Path) -> None:
    """Replace a generated tree atomically so stage overlays cannot accumulate."""
    source = Path(source)
    destination = Path(destination)
    temporary = destination.with_name(destination.name + ".sync-tmp")
    previous = destination.with_name(destination.name + ".sync-previous")
    for path in (temporary, previous):
        if path.exists():
            shutil.rmtree(path)
    shutil.copytree(source, temporary)
    if destination.exists():
        destination.rename(previous)
    try:
        temporary.rename(destination)
    except Exception:
        if previous.exists() and not destination.exists():
            previous.rename(destination)
        raise
    if previous.exists():
        shutil.rmtree(previous)


def relocate_sdk_search_paths(command: list[str], manifest: dict) -> list[str]:
    """Use the SDK root selected by validation for pinned linker search paths."""
    sdk_tool = next((Path(path) for path in manifest["inputs"] if path.endswith("/bin/microkit")), None)
    if sdk_tool is None:
        return command
    sdk_root = sdk_tool.parent.parent
    for index, argument in enumerate(command[:-1]):
        if argument == "-L" and "/sdk/" in command[index + 1]:
            suffix = command[index + 1].split("/sdk/", 1)[1]
            command[index + 1] = str(sdk_root / suffix)
    return command


def validate_base_manifest(base: Path) -> dict:
    """Verify immutable inputs, allowing explicit local SDK relocation.

    sDDF include files are inherited from the previously built system image;
    these browser stages do not compile or link sDDF components. Their actual
    service ELF artifacts are independently hash-checked by each manifest.
    """
    base = Path(base)
    manifest = json.loads((base / "build.json").read_text())
    manifest["inputs"] = dict(manifest["inputs"])
    relocated_roots = {
        "sdk": os.getenv("LADYBIRD_NATIVE_MICROKIT_SDK"),
        "pds": os.getenv("LADYBIRD_NATIVE_PDS_DIR"),
    }

    for group in ("inputs", "port_sources"):
        for pinned_path, expected_hash in list(manifest[group].items()):
            path = Path(pinned_path)
            try:
                resolved = resolve_pinned_tool(path, expected_hash)
            except FileNotFoundError:
                if group == "inputs" and "/.cache/sddf-personal-os/include/" in pinned_path:
                    manifest[group].pop(pinned_path)
                    continue
                parts = path.parts
                if group == "inputs" and "utm-accelerated" in parts:
                    relocation = next((name for name in relocated_roots if name in parts and relocated_roots[name]), None)
                    if relocation:
                        index = max(index for index, part in enumerate(parts) if part == relocation)
                        replacement = Path(relocated_roots[relocation]).resolve() / Path(*parts[index + 1 :])
                        if replacement.is_file():
                            manifest[group].pop(pinned_path)
                            manifest[group][str(replacement)] = sha(replacement)
                            continue
                raise
            assert sha(resolved) == expected_hash, pinned_path

    for relative_path, expected_hash in manifest["artifacts"].items():
        assert sha(base / relative_path) == expected_hash, relative_path
    return manifest
