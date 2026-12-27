#!/usr/bin/env python3
"""Build the unlinked browser/service Microkit worker-mailbox candidates."""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import BASE, HERE, ROOT, STAGE, manifest_tool_from


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    manifest = json.loads((BASE / "build.json").read_text())
    clang = manifest_tool_from((STAGE / "build.json", BASE / "build.json"), "clang")
    sdk_tool = next(Path(path) for path in manifest["inputs"] if path.endswith("/bin/microkit"))
    microkit_include = sdk_tool.parent.parent / "board/qemu_virt_aarch64_el1/smp-debug/include"
    if not (microkit_include / "microkit.h").is_file():
        raise FileNotFoundError(microkit_include / "microkit.h")

    source = HERE / "worker_agent_microkit_transport.c"
    header = HERE / "worker_agent_microkit_transport.h"
    wire = HERE / "worker_agent_wire.h"
    digest = hashlib.sha256()
    for path in (source, header, wire):
        digest.update(path.read_bytes())
    source_hash = digest.hexdigest()

    records = {}
    for role, defines in (("browser", ()), ("service", ("-DLADYBIRD_WORKER_SERVICE=1",))):
        output = STAGE / f"worker-agent-transport-{role}.o"
        command = [
            str(clang), "--target=aarch64-none-elf", "-mcpu=cortex-a53", "-O2", "-g",
            "-ffreestanding", "-fno-stack-protector", "-ffunction-sections", "-fdata-sections",
            *defines, "-I", str(HERE), "-I", str(microkit_include), "-c", str(source),
            "-o", str(output),
        ]
        (STAGE / f"worker-agent-transport-{role}.command.json").write_text(
            json.dumps(command, indent=2) + "\n"
        )
        stamp = STAGE / f"worker-agent-transport-{role}.json"
        previous_hash = json.loads(stamp.read_text()).get("source_sha256") if stamp.is_file() else None
        if not output.is_file() or previous_hash != source_hash:
            subprocess.run(command, check=True)
            stamp.write_text(json.dumps({"source_sha256": source_hash}, indent=2) + "\n")
        records[role] = {
            "object": str(output),
            "sha256": sha(output),
            "compile_source_sha256": source_hash,
            "wire_version": 3,
            "linked": False,
        }

    candidates = STAGE / "worker-agent-transport-candidates.json"
    candidates.write_text(json.dumps(records, indent=2) + "\n")
    return records


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
