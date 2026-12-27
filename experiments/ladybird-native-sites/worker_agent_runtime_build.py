#!/usr/bin/env python3
"""Compile the unlinked dedicated-worker service bootstrap candidate."""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import HERE, STAGE
import worker_service_adapter


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    service_root = STAGE / "profile/native-worker-service-candidate"
    service_root.mkdir(parents=True, exist_ok=True)
    worker_host = STAGE / "source/Services/WebWorker/WorkerHost.cpp"
    if not worker_host.is_file():
        worker_host = HERE / "upstream/Services/WebWorker/WorkerHost.cpp"
    worker_service_adapter.write_candidate(
        worker_host,
        STAGE / "headless_page.h",
        HERE / "native_worker_page_client.h.in",
        service_root,
        STAGE / "profile/NativeWorkerHostCandidate.cpp",
    )

    source = HERE / "native_worker_service_bootstrap.cpp"
    output = STAGE / "worker-agent-service-bootstrap-candidate.o"
    base_command_path = STAGE / "HTML_WorkerAgentParent.command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build the native worker lifecycle units before this candidate")
    command = json.loads(base_command_path.read_text())
    command[command.index("-c") + 1] = str(source)
    command[-1] = str(output)
    command[1:1] = ["-I", str(service_root), "-I", str(service_root / "overlay"), "-I", str(STAGE / "source/Services")]
    command_path = STAGE / "worker-agent-service-bootstrap-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)

    digest = hashlib.sha256()
    for path in (
        source,
        service_root / "NativeWorkerPageClient.h",
        HERE / "native_worker_page_client.h.in",
        HERE / "worker_agent_wire.h",
        HERE / "worker_service_adapter.py",
        HERE / "worker_agent_runtime_build.py",
        STAGE / "headless_page.h",
        STAGE / "source/Libraries/LibCore/EventLoop.h",
        STAGE / "source/Libraries/LibWeb/Platform/EventLoopPlugin.h",
        STAGE / "source/Services/WebWorker/WorkerHost.h",
    ):
        digest.update(path.read_bytes())
    record = {
        "object": str(output),
        "sha256": sha(output),
        "source_sha256": digest.hexdigest(),
        "linked": False,
        "scope": "private VM/Page bootstrap with an owned Core event loop calling upstream dedicated WorkerHost::run",
        "resource_loader": "worker classic-script HTTPS fetch uses NativeHTTPS broker candidate; module dependency fetching not supported",
        "event_loop_pump": "bounded PollForEvents pump polls NativeHTTPS and MessagePort; Microkit dispatcher is linked in worker image candidate",
    }
    (STAGE / "worker-agent-service-bootstrap-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
