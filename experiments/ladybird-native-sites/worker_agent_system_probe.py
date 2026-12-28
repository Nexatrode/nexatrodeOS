#!/usr/bin/env python3
"""Compose, but do not boot, the two-domain dedicated-worker probe system."""

import hashlib
import importlib.util
import json
import os
import subprocess
from pathlib import Path
import xml.etree.ElementTree as ET

from prepare import ROOT, HERE, STAGE


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(module)
    return module


def build() -> dict:
    browser_manifest = json.loads((STAGE / "worker-agent-browser-candidate.json").read_text())
    browser_image = Path(browser_manifest["artifact"])
    assert sha(browser_image) == browser_manifest["sha256"]
    worker_manifest = json.loads((STAGE / "worker-agent-image-candidate.json").read_text())
    worker_image = Path(worker_manifest["artifact"])
    assert sha(worker_image) == worker_manifest["sha256"]

    base_contract = load_module(
        "ladybird_worker_probe_contract",
        ROOT / "experiments/ladybird-native-images/contract.py",
    )
    network = load_module("ladybird_worker_probe_network", HERE / "network.py")
    root = ET.fromstring(base_contract.SYSTEM)
    browser = root.find("protection_domain[@name='ladybird_web']")
    if browser is None:
        raise RuntimeError("base system has no Ladybird browser domain")
    browser.find("program_image").set("path", str(browser_image))

    for name, size in (
        ("worker_heap", "0x4000000"),
        ("worker_gc_pool", "0x4000000"),
        ("worker_vm_stack", "0x800000"),
        ("worker_agent_page", "0x200000"),
    ):
        if root.find(f"memory_region[@name='{name}']") is not None:
            raise RuntimeError(f"base system unexpectedly already contains {name}")
        ET.SubElement(root, "memory_region", name=name, size=size, page_size="0x200000")
    ET.SubElement(browser, "map", mr="worker_agent_page", vaddr="0x60000000",
        perms="rw", setvar_vaddr="browser_worker_agent_page")
    worker = ET.SubElement(root, "protection_domain", name="ladybird_worker",
        priority="90", budget="900000", period="1000000", stack_size="0x100000")
    ET.SubElement(worker, "program_image", path=str(worker_image))
    for mr, vaddr, symbol in (
        ("worker_heap", "0x40000000", "native_heap"),
        ("worker_gc_pool", "0x48000000", "native_gc_pool"),
        ("worker_vm_stack", "0x4c000000", "native_vm_stack"),
        ("worker_agent_page", "0x60000000", "browser_worker_agent_page"),
    ):
        ET.SubElement(worker, "map", mr=mr, vaddr=vaddr, perms="rw", setvar_vaddr=symbol)

    root = network.attach(root, report_post=True, fetch_body=True)
    network_inputs = Path(os.getenv("LADYBIRD_NATIVE_NETWORK_INPUTS",
        "/Volumes/untitled/sel4-personal-os/.cache/utm-accelerated"))
    network.build_desktop_dhcp(STAGE, network_inputs, worker_clients=True)
    dhcp = root.find("protection_domain[@name='dhcp_client']")
    dhcp.find("program_image").set("path", "dhcp-client-worker-probe.elf")
    worker_https_manifest_path = STAGE / "https-worker-multiclient-candidate.json"
    worker_https_manifest = json.loads(worker_https_manifest_path.read_text())
    worker_https_image = Path(worker_https_manifest["artifact"])
    if sha(worker_https_image) != worker_https_manifest["sha256"]:
        raise RuntimeError("stale worker HTTPS broker candidate")
    browser_https = root.find("protection_domain[@name='browser_https']")
    if browser_https is None:
        raise RuntimeError("network attachment omitted browser HTTPS broker")
    worker_https_channel = next((c for c in root.findall("channel") if {
        (e.get("pd"), int(e.get("id", "-1"))) for e in c.findall("end")
    } == {("ladybird_worker", 6), ("browser_https", 6)}), None)
    if worker_https_channel is None:
        raise RuntimeError("network attachment omitted worker HTTPS channel 6")
    for endpoint in worker_https_channel.findall("end"):
        endpoint.set("notify", "true")
    browser_https.find("program_image").set("path", str(worker_https_image))
    # Both mailbox doorbells must be notifications (not PPCs); the transport
    # uses microkit_notify on these paired channels.
    for browser_id, worker_id in ((8, 0), (9, 1)):
        channel = next((c for c in root.findall("channel") if {
            (e.get("pd"), int(e.get("id", "-1"))) for e in c.findall("end")
        } == {("ladybird_web", browser_id), ("ladybird_worker", worker_id)}), None)
        if channel is None:
            raise RuntimeError(f"missing worker mailbox channel pair {browser_id}/{worker_id}")
        for endpoint in channel.findall("end"):
            endpoint.set("notify", "true")

    system = STAGE / "worker-agent-two-domain-probe.system"
    ET.ElementTree(root).write(system, encoding="unicode", xml_declaration=True)
    base_manifest = json.loads((STAGE / "build.json").read_text())
    sdk = next(Path(path).parent.parent for path in base_manifest["inputs"]
        if path.endswith("/bin/microkit"))
    sdk = Path(os.getenv("LADYBIRD_NATIVE_MICROKIT_SDK", str(sdk))).resolve()
    image = STAGE / "worker-agent-two-domain-probe.img"
    report = STAGE / "worker-agent-two-domain-probe.report.txt"
    log = STAGE / "worker-agent-two-domain-probe.compose.log"
    command = [str(sdk / "bin/microkit"), str(system), "--board",
        "qemu_virt_aarch64_el1", "--config", "smp-debug", "--search-path",
        str(STAGE), "-o", str(image), "-r", str(report)]
    with log.open("w") as output:
        subprocess.run(command, stdout=output, stderr=subprocess.STDOUT, check=True,
            env=dict(os.environ, MICROKIT_SDK=str(sdk)))
    result = {
        "system": str(system),
        "system_sha256": sha(system),
        "image": str(image),
        "image_sha256": sha(image),
        "report": str(report),
        "report_sha256": sha(report),
        "compose_log": str(log),
        "composed": True,
        "runtime_tested": False,
        "scope": "two-domain browser/worker SDF with one shared mailbox page, worker VM pools, and Microkit notification channels 8/9",
        "limits": [
            "runtime verification has not yet run for this composed image",
            "one dedicated worker at a time; concurrent workers are not connected",
            "module-worker dependency fetching is not connected",
        ],
    }
    (STAGE / "worker-agent-two-domain-probe.json").write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
