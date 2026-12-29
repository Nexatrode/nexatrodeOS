#!/usr/bin/env python3
"""Link a standalone Ladybird dedicated-worker ELF from the native-sites closure."""

import hashlib
import json
import shutil
import subprocess
from pathlib import Path

from prepare import HERE, ROOT, STAGE
import worker_agent_support_build
import worker_agent_service_build
import worker_agent_runtime_build
import worker_agent_dispatch_build
import worker_agent_fetch_build
import worker_agent_transport_build


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def candidate_object(manifest_name: str, key: str = "object", hash_key: str = "sha256") -> Path:
    manifest_path = STAGE / manifest_name
    manifest = json.loads(manifest_path.read_text())
    path = Path(manifest[key])
    if not path.is_file() or sha(path) != manifest[hash_key]:
        raise RuntimeError(f"stale worker link input: {manifest_path.name}")
    return path


def build() -> dict:
    base_command_path = STAGE / "desktop-link-command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build the native desktop browser before the worker image")
    command = json.loads(base_command_path.read_text())
    probe = STAGE / "BrowserRuntimeProbe.o"
    raster = STAGE / "desktop_raster.o"
    message_port = STAGE / "HTML_MessagePort.o"
    window = ROOT / "build/ladybird-native-window"
    window_timers = window / "WindowTimers.o"
    if str(probe) not in command or str(raster) not in command or str(message_port) not in command:
        raise RuntimeError("desktop link command no longer has the expected runtime entry objects")

    replaced = [probe, raster, message_port, STAGE / "HTTPS.o", STAGE / "ResourceLoader.o", window_timers]
    for path in replaced:
        command.remove(str(path))
    # A dedicated worker uses the worker runtime's channels. The Window
    # realtime adapter calls the page broker's protected endpoint instead.
    window_only = {"--wrap=clock_gettime", "--wrap=gettimeofday",
                   str(STAGE / "desktop_wall_clock.o"), str(STAGE / "NativeNavigatorID.o"),
                   str(STAGE / "NavigatorPrivacyControl.o")}
    command = [argument for argument in command if argument not in window_only]

    worker_agent_service_build.build()
    worker_agent_runtime_build.build()
    worker_agent_dispatch_build.build()
    # The service bootstrap directly queries the event lane before reclaiming
    # a worker slot. Rebuild the per-domain transport object from its source
    # digest before linking, rather than relying on a previous manual build.
    worker_agent_transport_build.build()
    worker_fetch = worker_agent_fetch_build.build()
    # Keep worker policy out of the ordinary browser transport profile.
    worker_broker = STAGE / "worker-agent-native-https.o"
    broker_command = json.loads((STAGE / "HTTPS.command.json").read_text())
    broker_command[1:1] = ["-DNATIVE_WORKER_BROKER=1"]
    broker_command[broker_command.index("-c") + 1] = str(HERE / "broker.cpp")
    broker_command[-1] = str(worker_broker)
    subprocess.run(broker_command, check=True)
    worker_loader = STAGE / "worker-agent-resource-loader.o"
    loader_command = json.loads((STAGE / "ResourceLoader.command.json").read_text())
    loader_command[loader_command.index("-c") + 1] = str(HERE / "native_worker_resource_loader.cpp")
    loader_command[-1] = str(worker_loader)
    subprocess.run(loader_command, check=True)
    # The window profile binds timer callbacks to WindowProxy. Workers use
    # their own global as thisArg, as in upstream WindowOrWorkerGlobalScope.
    timer_source = window / "profile/WindowTimers.cpp"
    timer_text = timer_source.read_text()
    window_this = "as<Window>(this_impl()).window().ptr()"
    if timer_text.count(window_this) != 1:
        raise RuntimeError("native timer callback receiver changed upstream")
    worker_timer_source = STAGE / "profile/NativeWorkerTimers.cpp"
    worker_timer_source.write_text(timer_text.replace(window_this, "&this_impl()"))
    worker_timers = STAGE / "worker-agent-timers.o"
    timer_command = json.loads((STAGE / "HTML_WorkerAgentParent.command.json").read_text())
    timer_command[timer_command.index("-c") + 1] = str(worker_timer_source)
    timer_command[-1] = str(worker_timers)
    subprocess.run(timer_command, check=True)
    support = worker_agent_support_build.build()
    raster_source = STAGE / "raster.o"
    if not raster_source.is_file():
        raise FileNotFoundError("build the native raster object before the worker image")
    objcopy = shutil.which("llvm-objcopy") or "/opt/homebrew/opt/llvm/bin/llvm-objcopy"
    raster = STAGE / "worker-agent-raster.o"
    subprocess.run([
        objcopy,
        "--localize-symbol=notified",
        "--localize-symbol=https_notify",
        str(raster_source),
        str(raster),
    ], check=True)
    worker_inputs = [
        raster,
        candidate_object("worker-agent-service-host-candidate.json"),
        candidate_object("worker-agent-service-bootstrap-candidate.json"),
        candidate_object("worker-agent-start-request-codec-candidate.json"),
        candidate_object("worker-agent-service-dispatch-candidate.json"),
        Path(worker_fetch["object"]),
        worker_broker,
        worker_loader,
        worker_timers,
        STAGE / "worker-agent-transport-service.o",
        candidate_object("https-worker-multiclient-candidate.json",
            "client_notify_object", "client_notify_sha256"),
    ]
    for record in support["objects"].values():
        path = Path(record["object"])
        if not path.is_file() or sha(path) != record["sha256"]:
            raise RuntimeError(f"stale worker support input: {path.name}")
        worker_inputs.append(path)
    for path in worker_inputs:
        if not path.is_file():
            raise FileNotFoundError(path)

    output = STAGE / "ladybird_worker_candidate.elf"
    command[command.index("-o") + 1] = str(output)
    command[command.index("-o") + 2:command.index("-o") + 2] = [str(path) for path in worker_inputs]
    command_path = STAGE / "worker-agent-image-candidate.command.json"
    command_path.write_text(json.dumps(command, indent=2) + "\n")
    subprocess.run(command, check=True)
    strip = shutil.which("llvm-strip") or "/opt/homebrew/opt/llvm/bin/llvm-strip"
    subprocess.run([strip, "--strip-debug", output], check=True)

    record = {
        "artifact": str(output),
        "sha256": sha(output),
        "command_sha256": sha(command_path),
        "linked_standalone": True,
        "system_composed": False,
        "replaced_objects": [str(path) for path in replaced],
        "worker_inputs": [str(path) for path in worker_inputs],
        "raster_source": str(raster_source),
        "raster_source_sha256": sha(raster_source),
        "raster_adapter": str(raster),
        "raster_adapter_sha256": sha(raster),
        "support_manifest": str(STAGE / "worker-agent-support-candidates.json"),
        "timer_source": str(timer_source),
        "timer_source_sha256": sha(timer_source),
        "scope": "standalone Ladybird worker service image; not yet admitted by a composed SDF",
    }
    (STAGE / "worker-agent-image-candidate.json").write_text(
        json.dumps(record, indent=2) + "\n"
    )
    return record


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
