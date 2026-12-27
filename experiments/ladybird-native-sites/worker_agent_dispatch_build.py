#!/usr/bin/env python3
"""Compile an unlinked Microkit worker admission and event-pump dispatcher."""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import HERE, STAGE


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    source = HERE / "native_worker_service_dispatch.cpp"
    output = STAGE / "worker-agent-service-dispatch-candidate.o"
    base_command_path = STAGE / "HTML_WorkerAgentParent.command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build the native worker lifecycle units before this candidate")
    command = json.loads(base_command_path.read_text())
    command[command.index("-c") + 1] = str(source)
    command[-1] = str(output)
    command_path = STAGE / "worker-agent-service-dispatch-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)

    digest = hashlib.sha256()
    for path in (
        source,
        HERE / "worker_agent_wire.h",
        HERE / "worker_agent_microkit_transport.h",
        HERE / "native_worker_start_request_codec.cpp",
        HERE / "native_worker_service_bootstrap.cpp",
        HERE / "worker_agent_dispatch_build.py",
    ):
        digest.update(path.read_bytes())
    record = {
        "object": str(output),
        "sha256": sha(output),
        "source_sha256": digest.hexdigest(),
        "linked": False,
        "scope": "dedicated-worker Start admission and bounded event-loop pumping",
        "worker_agent_channel": 0,
        "worker_https_completion_channel": 6,
        "message_port_delivery": "not implemented by this candidate",
        "worker_resource_loader": "classic worker script and importScripts GETs route through NativeHTTPS in the worker runtime candidate",
    }
    (STAGE / "worker-agent-service-dispatch-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
