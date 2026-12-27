#!/usr/bin/env python3
"""Exercise native dedicated-worker fetch, messages, and terminate in a disposable QEMU VM."""

import json
import os
import shutil
import subprocess
import sys
import time
import uuid
from pathlib import Path

from prepare import HERE, ROOT, STAGE

sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / "tests"))

import direct_runtime_utm as runtime
from fixture_server import serving
from input_keys import keys_for_character
from utm_vault_key_storage import QmpPipe


def run() -> dict:
    manifest_path = STAGE / "worker-agent-two-domain-probe.json"
    manifest = json.loads(manifest_path.read_text())
    image = Path(manifest["image"])
    if runtime.sha(image) != manifest["image_sha256"]:
        raise RuntimeError("stale composed worker probe image")

    tag = str(uuid.uuid4()).upper()
    bundle = STAGE / f"Runtime-{tag}"
    bundle.mkdir()
    shutil.copy2(image, bundle / "loader.img")
    data = bundle / "boot-1"
    data.mkdir()
    for suffix in (".in", ".out"):
        os.mkfifo(str(data / "monitor") + suffix, 0o600)

    launcher = runtime.prepare_launcher()
    env = dict(os.environ, DYLD_FRAMEWORK_PATH=str(runtime.FRAMEWORKS))
    log_path = STAGE / "worker-agent-runtime-probe.log"
    result = {
        "passed": False,
        "runtime_only": True,
        "utm_registered": False,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "image_sha256": runtime.sha(image),
    }
    process = None
    qmp = None
    trace = data / "trace.log"
    output = ""

    def read_trace() -> str:
        return trace.read_text(errors="replace") if trace.exists() else ""

    def send_key(name: str) -> None:
        qmp.send("input-send-event", {"events": [
            {"type": "key", "data": {"down": down,
             "key": {"type": "qcode", "data": name}}}
            for down in (True, False)
        ]})

    def send_combo(*names: str) -> None:
        for name in names:
            qmp.send("input-send-event", {"events": [
                {"type": "key", "data": {"down": True,
                 "key": {"type": "qcode", "data": name}}}
            ]})
        for name in reversed(names):
            qmp.send("input-send-event", {"events": [
                {"type": "key", "data": {"down": False,
                 "key": {"type": "qcode", "data": name}}}
            ]})

    try:
        (STAGE / "requests.jsonl").write_text("")
        with serving(STAGE):
            with log_path.open("w") as log:
                process = subprocess.Popen(
                    runtime.command(launcher, bundle, tag, 1),
                    env=env,
                    stdout=log,
                    stderr=subprocess.STDOUT,
                )
                qmp = QmpPipe(data / "monitor")
                qmp.connect()

                deadline = time.monotonic() + 90
                while time.monotonic() < deadline:
                    output = read_trace()
                    if "BROWSER|READY|" in output:
                        break
                    time.sleep(0.2)
                if "BROWSER|READY|" not in output:
                    raise TimeoutError("worker browser did not reach ready")

                # The native shell finishes its initial resources after the
                # browser becomes interactive. Wait for that first paint/load
                # cycle before injecting the navigation shortcut; otherwise
                # QMP can race the guest's startup work and lose the input.
                settle_deadline = time.monotonic() + 30
                while time.monotonic() < settle_deadline:
                    output = read_trace()
                    if ("SCRIPT|DOCUMENT-COMPLETE|" in output
                            or "RES|READY|" in output):
                        break
                    time.sleep(0.2)

                config = json.loads((STAGE / "fixture.json").read_text())
                url = f"https://10.0.2.2:{config['good_port']}/native-worker.html"

                # QMP can deliver the shortcut before the first interactive
                # frame. Retry until the guest acknowledges address focus.
                focus_deadline = time.monotonic() + 12
                while time.monotonic() < focus_deadline:
                    send_combo("ctrl", "l")
                    reply_deadline = time.monotonic() + 1
                    while time.monotonic() < reply_deadline:
                        output = read_trace()
                        if "BROWSER|ADDRESS-FOCUS" in output:
                            break
                        time.sleep(0.05)
                    if "BROWSER|ADDRESS-FOCUS" in output:
                        break
                if "BROWSER|ADDRESS-FOCUS" not in output:
                    raise TimeoutError("address bar did not focus")

                # Serialize individual guest key events. The browser performs
                # a full document redraw while editing the URL, so bursts drop
                # characters in this emulated input path.
                for character in url:
                    names = keys_for_character(character)
                    if len(names) > 1:
                        send_combo(*names)
                    else:
                        send_key(names[0])
                    time.sleep(0.25)
                send_key("ret")

                roundtrip_deadline = time.monotonic() + 60
                while time.monotonic() < roundtrip_deadline:
                    output = read_trace()
                    if "native-worker-message-roundtrip" in output:
                        break
                    time.sleep(0.2)
                if "native-worker-message-roundtrip" not in output:
                    raise TimeoutError("worker message roundtrip did not finish")

                second_deadline = time.monotonic() + 40
                while time.monotonic() < second_deadline:
                    output = read_trace()
                    if "native-worker-second-message-roundtrip" in output:
                        break
                    time.sleep(0.1)

                close_deadline = time.monotonic() + 8
                while time.monotonic() < close_deadline:
                    output = read_trace()
                    if output.count("NEXA-WORKER|BROWSER|CLOSED|") >= 2:
                        break
                    time.sleep(0.1)

                request_log = STAGE / "requests.jsonl"
                requests = [
                    json.loads(line)["path"]
                    for line in request_log.read_text().splitlines()
                    if line.strip()
                ] if request_log.exists() else []
                result.update({
                    "url": url,
                    "page_loaded": f"NHTTPS|PAGE|url={url}" in output,
                    "worker_script_requested": any(
                        "/native-worker.js" in path for path in requests),
                    "worker_script_requested_twice": sum(
                        "/native-worker.js" in path for path in requests) >= 2,
                    "worker_script_executed":
                        "NHTTPS|CHECK|native-worker-script-executed|ok=1" in output,
                    "message_roundtrip":
                        "NHTTPS|CHECK|native-worker-message-roundtrip|ok=1" in output,
                    "second_worker_script_executed":
                        "NHTTPS|CHECK|native-worker-second-script-executed|ok=1" in output,
                    "second_message_roundtrip":
                        "NHTTPS|CHECK|native-worker-second-message-roundtrip|ok=1" in output,
                    "service_terminated_twice": output.count("NEXA-WORKER|SERVICE|TERMINATE|") >= 2,
                    "service_closed_twice": output.count("NEXA-WORKER|SERVICE|CLOSED|") >= 2,
                    "browser_closed_twice": output.count("NEXA-WORKER|BROWSER|CLOSED|") >= 2,
                    "service_slot_reclaimed": output.count("NEXA-WORKER|SERVICE|SLOT-RECLAIMED") >= 1,
                    "requests": requests,
                    "trace_tail": output[-12000:],
                })
                result["passed"] = all(result[key] for key in (
                    "page_loaded", "worker_script_requested",
                    "worker_script_requested_twice", "worker_script_executed",
                    "message_roundtrip", "second_worker_script_executed",
                    "second_message_roundtrip", "service_terminated_twice",
                    "service_closed_twice", "browser_closed_twice",
                    "service_slot_reclaimed",
                ))

    finally:
        if process and process.poll() is None:
            try:
                qmp.send("quit")
            except Exception:
                pass
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if qmp:
            qmp.close()
        if trace.is_file():
            shutil.copy2(trace, STAGE / "worker-agent-latest-boot.trace")
        shutil.rmtree(bundle, ignore_errors=True)

    result_path = STAGE / "worker-agent-runtime-probe.json"
    result_path.write_text(json.dumps(result, indent=2) + "\n")
    if result["passed"]:
        manifest["runtime_tested"] = True
        manifest["runtime_check"] = str(result_path)
        manifest["runtime_checks"] = [
            "HTTPS dedicated-worker classic-script load",
            "worker script execution",
            "browser-to-worker and worker-to-browser MessagePort roundtrip",
            "Worker.terminate() request and service-side close",
            "browser-side close event and worker slot release",
            "sequential second worker start and message roundtrip without service restart",
        ]
        manifest["limits"] = [
            "one dedicated worker at a time; concurrent workers are not connected",
            "module-worker dependency fetching is not connected",
        ]
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n")

        browser_manifest_path = STAGE / "worker-agent-browser-candidate.json"
        browser_manifest = json.loads(browser_manifest_path.read_text())
        browser_manifest["runtime_tested"] = True
        browser_manifest["runtime_check"] = str(result_path)
        browser_manifest["runtime_system"] = str(manifest_path)
        browser_manifest["runtime_checks"] = manifest["runtime_checks"]
        browser_manifest["worker_limit"] = (
            "one dedicated worker at a time; sequential slot reuse passed in the "
            "composed disposable runtime; concurrent workers are not connected"
        )
        browser_manifest["remaining"] = (
            "integrate the worker-enabled browser and service domain into the "
            "desktop and mobile product compositions"
        )
        browser_manifest_path.write_text(json.dumps(browser_manifest, indent=2) + "\n")

    print(json.dumps({key: value for key, value in result.items()
        if key != "trace_tail"}, indent=2))
    return result


if __name__ == "__main__":
    raise SystemExit(0 if run()["passed"] else 1)
