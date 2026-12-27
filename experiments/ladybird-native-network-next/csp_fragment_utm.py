#!/usr/bin/env python3
"""Focused diskless UTM check for upstream fragment insertion under CSP."""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "build/ladybird-cookie-js"
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-fragments"))
from runtime_utm import ENGINE, FRAMEWORKS, QmpPipe, clean_bundle, command, prepare_launcher, registry_has, validate_command
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-blocking-scripts"))
from driver import Driver
from csp_report_utm import start_fixture


def main():
    assert (STAGE / "loader.img").is_file(), "build the native CSP fragment candidate first"
    report_dir = ROOT / "build/ladybird-csp-fragment-utm"
    report_dir.mkdir(parents=True, exist_ok=True)
    tag = str(uuid.uuid4()).upper()
    assert not registry_has(tag)
    bundle = report_dir / ("Runtime-" + tag)
    bundle.mkdir()
    boot = bundle / "boot-1"
    boot.mkdir()
    for suffix in (".in", ".out"):
        os.mkfifo(str(boot / "monitor") + suffix, 0o600)
    shutil.copyfile(STAGE / "loader.img", bundle / "loader.img")
    launcher = prepare_launcher(report_dir)
    args = command(launcher, ENGINE, bundle, tag, 1)
    validate_command(args, launcher, ENGINE, bundle, tag, 1)
    cfg, records, lock, server, thread = start_fixture(STAGE)
    process = None
    qmp = None
    result = {"scope": "Native HTML fragment parsing under a response-header CSP",
              "passed": False, "disposable": True, "saved_data_used": False,
              "regular_vm_touched": False, "pixel_wifi_touched": False}
    try:
        with (report_dir / "runtime.log").open("w") as log:
            process = subprocess.Popen(args, env=dict(os.environ, DYLD_FRAMEWORK_PATH=str(FRAMEWORKS)), stdout=log, stderr=subprocess.STDOUT)
            qmp = QmpPipe(boot / "monitor")
            qmp.connect()
            driver = Driver(qmp, boot / "trace.log", STAGE, 1, {"checks": [], "scanout_sha256": {}})
            driver.wait(r"BROWSER\|READY\|interactive-local-forms", 0, 120)
            start = driver.load("/csp-fragment.html")
            driver.wait(r"NHTTPS\|CHECK\|fragment-inserted\|ok=1", start, 30)
            driver.wait(r"NHTTPS\|CHECK\|fragment-script-inert\|ok=1", start, 30)
            output = driver.output()[start:]
            assert "NHTTPS|COMPLETE" in output
            result.update(passed=True, checks=[
                "response-header CSP allowed upstream insertAdjacentHTML fragment parsing",
                "inserted text was attached to the live document",
                "script inserted through the HTML fragment parser remained inert",
            ])
            (report_dir / "trace.log").write_text(driver.output())
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        if process and process.poll() is None:
            if qmp:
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
        if (boot / "trace.log").exists():
            shutil.copyfile(boot / "trace.log", report_dir / "trace.log")
        clean_bundle(report_dir, bundle, tag, [process] if process else [])
        result["disposable_fixture_deleted"] = not bundle.exists()
        result["runtime_uuid"] = tag
        result["candidate_loader_sha256"] = hashlib.sha256((STAGE / "loader.img").read_bytes()).hexdigest()
        trace_path = report_dir / "trace.log"
        if trace_path.exists():
            result["trace_sha256"] = hashlib.sha256(trace_path.read_bytes()).hexdigest()
        (report_dir / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    assert result["passed"]
    (ROOT / "docs/ladybird-native-csp-fragment-utm-verification.json").write_text(json.dumps(result, indent=2) + "\n")
    print("PASS native CSP fragment UTM fixture")


if __name__ == "__main__":
    main()
