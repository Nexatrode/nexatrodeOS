#!/usr/bin/env python3
"""Compile the unlinked MessagePort-to-Microkit mailbox candidate.

This object is intentionally not added to either browser ELF. It provides a
compile-checked sender for the bounded dedicated-worker message lane while the
worker protection domain and receive/event-loop path are still being ported.
"""

import hashlib
import json
import sys
import subprocess
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ladybird-native-network-next"))
import message_port_adapter
from prepare import HERE, STAGE


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    upstream_root = STAGE / "source/Libraries/LibWeb"
    include_root = STAGE / "profile/native-message-port-worker-candidate"
    source = STAGE / "profile/NativeWorkerMessagePortCandidate.cpp"
    output = STAGE / "worker-agent-message-port-candidate.o"
    message_port_adapter.write_overlay(
        upstream_root,
        include_root,
        source,
        native_worker_mailbox_candidate=True,
    )

    base_command_path = STAGE / "HTML_MessagePort.command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build HTML_MessagePort once before the mailbox candidate")
    command = json.loads(base_command_path.read_text())
    source_index = command.index("-c") + 1
    command[source_index] = str(source)
    command[-1] = str(output)
    include_flag = ["-I", str(include_root)]
    if include_flag[0] not in command or include_flag[1] not in command:
        command[1:1] = include_flag
    command_path = STAGE / "worker-agent-message-port-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)

    digest = hashlib.sha256()
    for path in (
        HERE / "worker_agent_wire.h",
        HERE / "worker_agent_microkit_transport.h",
        HERE / "worker_agent_microkit_transport.c",
        HERE / "worker_agent_message_port_build.py",
        HERE.parent / "ladybird-native-network-next/message_port_adapter.py",
        source,
        include_root / "LibWeb/HTML/MessagePort.h",
    ):
        digest.update(path.read_bytes())
    record = {
        "object": str(output),
        "sha256": sha(output),
        "source_sha256": digest.hexdigest(),
        "linked": False,
        "scope": "attachment-free MessagePort record send and receive methods",
        "receive_pump": "candidate not linked; live browser hook is a no-op",
        "max_queued_records": 32,
    }
    (STAGE / "worker-agent-message-port-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
