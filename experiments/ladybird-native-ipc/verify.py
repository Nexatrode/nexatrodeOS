#!/usr/bin/env python3
"""Build and boot a two-PD typed LibIPC request/reply fixture in local QEMU."""

import argparse
import os
from pathlib import Path
import selectors
import subprocess
import sys
import time
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
BOARD = "qemu_virt_aarch64_el1"
CONFIG = "smp-debug"
SDK_DEFAULT = ROOT / "build/mobile-browser/ladybird-sdk-cnode18-4e/microkit/release/microkit-sdk-2.3.1"


def command(argv, *, env=None, cwd=ROOT):
    print("+", " ".join(map(str, argv)), flush=True)
    subprocess.run(argv, cwd=cwd, env=env, check=True)


def compose(output: Path, sdk: Path) -> Path:
    system = ET.Element("system")
    ET.SubElement(system, "memory_region", name="ladybird_ipc_shared", size="0x9000", page_size="0x1000")
    ET.SubElement(system, "memory_region", name="ladybird_async_mailbox", size="0x11000", page_size="0x1000")
    ET.SubElement(system, "memory_region", name="ladybird_async_reply_mailbox", size="0x11000", page_size="0x1000")
    ET.SubElement(system, "memory_region", name="ladybird_client_heap", size="0x200000", page_size="0x200000")
    ET.SubElement(system, "memory_region", name="ladybird_server_heap", size="0x200000", page_size="0x200000")

    for name, image, priority, heap, address in (
        ("server", "ladybird_ipc_server.elf", 101, "ladybird_server_heap", "0x60200000"),
        ("client", "ladybird_ipc_client.elf", 100, "ladybird_client_heap", "0x60000000"),
    ):
        pd = ET.SubElement(system, "protection_domain", name=name, priority=str(priority),
                           budget="10000", period="10000", stack_size="0x20000")
        ET.SubElement(pd, "program_image", path=image)
        ET.SubElement(pd, "map", mr="ladybird_ipc_shared", vaddr="0x50000000", perms="rw",
                      setvar_vaddr="ladybird_ipc_shared")
        ET.SubElement(pd, "map", mr="ladybird_async_mailbox", vaddr="0x51000000", perms="rw",
                      setvar_vaddr="ladybird_async_mailbox")
        ET.SubElement(pd, "map", mr="ladybird_async_reply_mailbox", vaddr="0x52000000", perms="rw",
                      setvar_vaddr="ladybird_async_reply_mailbox")
        ET.SubElement(pd, "map", mr=heap, vaddr=address, perms="rw", setvar_vaddr=heap)

    channel = ET.SubElement(system, "channel")
    ET.SubElement(channel, "end", pd="server", id="0", notify="false")
    ET.SubElement(channel, "end", pd="client", id="0", pp="true", notify="false")
    notify_channel = ET.SubElement(system, "channel")
    ET.SubElement(notify_channel, "end", pd="server", id="1", notify="true")
    ET.SubElement(notify_channel, "end", pd="client", id="1", notify="true")
    ET.indent(system)
    sdf = output / "typed-ipc.system"
    ET.ElementTree(system).write(sdf, encoding="utf-8", xml_declaration=True)
    env = dict(os.environ, MICROKIT_SDK=str(sdk))
    command([sdk / "bin/microkit", sdf, "--board", BOARD, "--config", CONFIG,
             "--search-path", output, "-o", output / "loader.img", "-r", output / "report.txt"], env=env)
    return output / "loader.img"


def boot(image: Path, output: Path, timeout: float) -> None:
    qemu = os.environ.get("QEMU_SYSTEM_AARCH64", "qemu-system-aarch64")
    argv = [qemu, "-machine", "virt,virtualization=off,secure=off,gic-version=3",
            "-accel", "tcg", "-cpu", "cortex-a57", "-smp", "4", "-m", "2048",
            "-nodefaults", "-display", "none", "-monitor", "none", "-nic", "none",
            "-serial", "stdio", "-device", f"loader,file={image},addr=0x70000000,cpu-num=0"]
    print("+", " ".join(argv), flush=True)
    process = subprocess.Popen(argv, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, bufsize=0)
    captured = bytearray()
    expected_markers = (
        b"LADYBIRDIPC|PASS|typed-protected-call",
        b"LADYBIRDIPC|PASS|bounded-serialization",
        b"LADYBIRDIPC|PASS|attachment-rejected",
        b"LADYBIRDIPC|PASS|bounded-async-mailbox",
        b"LADYBIRDIPC|PASS|typed-async-post-enqueued",
        b"LADYBIRDIPC|PASS|typed-async-delivery",
        b"LADYBIRDIPC|PASS|typed-async-reply-posted",
        b"LADYBIRDIPC|PASS|typed-async-response-correlated",
        b"LADYBIRDIPC|PASS|async-cancel-local",
        b"LADYBIRDIPC|PASS|async-cancel-notice-received",
        b"LADYBIRDIPC|PASS|late-cancelled-response-discarded",
        b"LADYBIRDIPC|PASS|cancel-table-bounded-no-overwrite",
        b"LADYBIRDIPC|PASS|cancel-post-failure-preserves-pending",
    )
    failures = (b"LADYBIRDIPC|FAIL|", b"microkit: error")
    try:
        deadline = time.monotonic() + timeout
        with selectors.DefaultSelector() as selector:
            selector.register(process.stdout, selectors.EVENT_READ)
            while time.monotonic() < deadline and process.poll() is None:
                if not selector.select(0.2):
                    continue
                chunk = process.stdout.read(4096)
                if not chunk:
                    break
                captured.extend(chunk)
                if any(marker in captured for marker in failures):
                    break
                if all(marker in captured for marker in expected_markers):
                    break
        (output / "serial.log").write_bytes(captured)
        log = captured.decode(errors="replace")
        if not all(marker.decode() in log for marker in expected_markers):
            raise RuntimeError(f"typed IPC checks did not complete; serial output:\n{log[-4000:]}")
        if any(marker.decode() in log for marker in failures):
            raise RuntimeError(f"guest reported failure:\n{log[-4000:]}")
        print("PASS: typed sync call, bounded async transport, correlated replies, cancellation bounds, and retry safety in separate Microkit domains", flush=True)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        if process.stdout:
            process.stdout.close()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--sdk", type=Path, default=SDK_DEFAULT)
    parser.add_argument("--output", type=Path, default=ROOT / "build/ladybird-native-ipc")
    parser.add_argument("--timeout", type=float, default=30)
    args = parser.parse_args()
    sdk = args.sdk.resolve()
    output = args.output.resolve()
    if any(path.suffix == ".utm" for path in (output, *output.parents)):
        parser.error("output must be a build directory, not a UTM bundle")
    if not (sdk / "bin/microkit").is_file():
        parser.error(f"Microkit SDK missing: {sdk}")
    output.mkdir(parents=True, exist_ok=True)

    command([sys.executable, ROOT / "experiments/ladybird-native-dom/stage_libipc_wire_nostd.py"])
    board = (sdk.parent.parent / "build" / BOARD / CONFIG / "sel4" / "install"
             / "libsel4" / "include")
    env = dict(os.environ, SEL4_INCLUDE_DIRS=str(board), MICROKIT_SDK=str(sdk),
               CARGO_TARGET_DIR=str(output / "target"), RUSTFLAGS='--cfg getrandom_backend="custom"')
    command(["cargo", "+nightly-2026-09-25", "build", "--release", "-Zjson-target-spec",
             "-Zbuild-std=core,alloc,compiler_builtins",
             "-Zbuild-std-features=compiler-builtins-mem",
             "--manifest-path", HERE / "Cargo.toml",
             "--target", ROOT / "rust/targets/aarch64-sel4-microkit.json"], env=env)
    release = output / "target/aarch64-sel4-microkit/release"
    for name in ("ladybird_ipc_client", "ladybird_ipc_server"):
        source = release / f"{name}.elf"
        if not source.is_file():
            raise RuntimeError(f"Cargo did not produce {source}")
        (output / source.name).write_bytes(source.read_bytes())
    image = compose(output, sdk)
    boot(image, output, args.timeout)


if __name__ == "__main__":
    main()
