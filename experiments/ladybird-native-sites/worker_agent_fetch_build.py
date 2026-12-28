#!/usr/bin/env python3
"""Compile the worker's upstream Fetch callback into the native HTTPS broker."""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import HERE, STAGE


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    source = HERE / "native_worker_fetch.cpp"
    output = STAGE / "worker-agent-fetch-broker-candidate.o"
    command = json.loads((STAGE / "HTML_WorkerAgentParent.command.json").read_text())
    command[command.index("-c") + 1] = str(source)
    command[-1] = str(output)
    command_path = STAGE / "worker-agent-fetch-broker-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)

    digest = hashlib.sha256()
    for path in (
        source,
        HERE / "native_worker_fetch.h",
        HERE / "broker.h",
        HERE / "worker_agent_fetch_build.py",
        HERE / "worker_service_adapter.py",
    ):
        digest.update(path.read_bytes())
    record = {
        "object": str(output),
        "sha256": sha(output),
        "source_sha256": digest.hexdigest(),
        "linked": False,
        "scope": "upstream WorkerHost script-fetch callback uses the existing supervised HTTPS broker and preserves Fetch response processing",
        "supported": ["HTTPS GET classic worker script", "HTTPS GET static worker module graph"],
        "not_supported": ["cross-origin modules", "dynamic worker imports", "non-GET worker requests", "worker-origin cookie/auth forwarding"],
    }
    (STAGE / "worker-agent-fetch-broker-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
