#!/usr/bin/env python3
"""Compile the byte-only upstream WorkerAgentStartRequest codec candidate."""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import HERE, STAGE


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    source = HERE / "native_worker_start_request_codec.cpp"
    output = STAGE / "worker-agent-start-request-codec-candidate.o"
    base_command_path = STAGE / "HTML_WorkerAgentParent.command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build the native worker lifecycle units before this candidate")
    command = json.loads(base_command_path.read_text())
    command[command.index("-c") + 1] = str(source)
    command[-1] = str(output)
    command_path = STAGE / "worker-agent-start-request-codec-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)

    digest = hashlib.sha256()
    for path in (
        source,
        HERE / "worker_agent_wire.h",
        STAGE / "source/Libraries/LibWeb/HTML/WorkerAgentTypes.h",
        STAGE / "source/Libraries/LibWeb/HTML/WorkerAgentTypes.cpp",
        STAGE / "source/Libraries/LibWeb/HTML/StructuredSerialize.h",
        STAGE / "source/Libraries/LibWeb/HTML/Scripting/SerializedEnvironmentSettingsObject.h",
    ):
        digest.update(path.read_bytes())
    record = {
        "object": str(output),
        "sha256": sha(output),
        "source_sha256": digest.hexdigest(),
        "linked": False,
        "scope": "upstream WorkerAgentStartRequest encoded into a bounded attachment-free mailbox payload",
        "requires_native_port_descriptor": True,
    }
    (STAGE / "worker-agent-start-request-codec-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
