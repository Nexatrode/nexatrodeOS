#!/usr/bin/env python3
"""Cold-boot encrypted browser storage on a fresh disposable UTM disk."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import plistlib
import re
import shutil
import subprocess
import sys
import tempfile
import time
import uuid

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-fragments"))
from utm_vault_key_storage import QmpPipe, checked, ctl
from driver import Driver
from net_fixture_server import serving


class DisposableUtmBundle:
    """Temporary UTM bundle that survives if UTM cannot unregister it."""

    def __init__(self, work: Path):
        self.path = Path(
            tempfile.mkdtemp(prefix="storage-reboot-", dir=work, suffix=".utm")
        )
        self.preserve = False

    def __enter__(self) -> Path:
        return self.path

    def retain(self) -> None:
        self.preserve = True

    def __exit__(self, exc_type, exc, traceback) -> None:
        if not self.preserve:
            shutil.rmtree(self.path, ignore_errors=True)


def wait_marker(trace: Path, marker: str, timeout: int = 150, *, reject_js_failure: bool = True) -> str:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        output = trace.read_text(errors="replace") if trace.exists() else ""
        if any(fault in output for fault in ("MON|ERROR", "Kernel panic", "panicked at", "Data Abort")):
            raise RuntimeError("guest fault: " + output[-4000:])
        if reject_js_failure and "BROWSER_STORAGE|JS-FAIL|" in output:
            raise RuntimeError("JavaScript storage probe failed: " + output[-4000:])
        if "BROWSER_STORAGE|COOKIE-ONLY|ok=0" in output or "BROWSER_STORAGE|COOKIE-ONLY|JS-ERROR" in output:
            raise RuntimeError("cookie-only startup probe failed: " + output[-4000:])
        if marker in output:
            return output
        time.sleep(.2)
    output = trace.read_text(errors="replace") if trace.exists() else ""
    raise RuntimeError(f"missing {marker}: {output[-4000:]}")


def browser_extra_bank_first_block(first_sector: int, last_sector: int) -> int:
    """Map the new browser bank-zero start to the raw-image block address."""
    sectors_per_block = 4096 // 512
    if first_sector % sectors_per_block:
        raise RuntimeError("vault partition is not block aligned")
    partition_blocks = (last_sector - first_sector + 1) // sectors_per_block
    first_partition_block = first_sector // sectors_per_block
    first_record_block = (
        first_partition_block + partition_blocks - (2 * 1280 + 2)
    )
    if first_record_block <= first_partition_block:
        raise RuntimeError("invalid disposable browser-storage geometry")
    return first_record_block


def disposable_browser_extra_bank_first_block(disk: Path) -> int:
    partition = subprocess.run(
        ["sgdisk", "--info=1", str(disk)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    first_match = re.search(r"First sector:\s*(\d+)", partition)
    last_match = re.search(r"Last sector:\s*(\d+)", partition)
    if not first_match or not last_match:
        raise RuntimeError("could not locate the disposable vault partition")
    return browser_extra_bank_first_block(
        int(first_match.group(1)), int(last_match.group(1))
    )


def browser_legacy_bank_first_block(first_sector: int, last_sector: int) -> int:
    return browser_extra_bank_first_block(first_sector, last_sector) + 1280


def configure_disposable_vault_disk(config: dict, drive_id: str) -> None:
    """Attach the storage-test disk to the current diskless browser template.

    The native-sites UTM templates intentionally have no writable disk. The
    vault composition adds its own virtio block device at MMIO slot 1, matching
    the sDDF storage contract rather than expecting a preconfigured template
    disk from older UTM bundles.
    """
    if config.get("Drive") != []:
        raise RuntimeError("storage test requires the diskless native-sites template")
    options = config["QEMU"]["AdditionalArguments"]
    if any(option.startswith("-device virtio-blk-device,") for option in options):
        raise RuntimeError("diskless template already includes a virtio block device")
    config["Drive"].append({
        "Identifier": drive_id,
        "ImageName": "blank.img",
        "ImageType": "Disk",
        "Interface": "None",
        "InterfaceVersion": 1,
        "ReadOnly": False,
    })
    options.append(
        "-device virtio-blk-device,drive=drive" + drive_id
        + ",bus=virtio-mmio-bus.1,indirect_desc=off,event_idx=off"
    )


def macos_console_locked() -> bool:
    """Return the active console lock state used by UTM's GUI launch path."""
    if sys.platform != "darwin":
        return False
    result = subprocess.run(
        ["ioreg", "-n", "Root", "-d", "1", "-a"],
        check=True,
        capture_output=True,
        timeout=10,
    )
    rows = plistlib.loads(result.stdout)
    if isinstance(rows, dict):
        rows = [rows]
    return any(
        user.get("CGSSessionScreenIsLocked", False)
        for row in rows
        for user in row.get("IOConsoleUsers", [])
    )


def resolve_candidate_paths(
    candidate_manifest: Path | None,
    template_argument: Path | None,
    loader_argument: Path | None,
) -> tuple[Path, Path]:
    """Resolve and validate either a build manifest or explicit test artifacts."""
    if candidate_manifest is None:
        if template_argument is None or loader_argument is None:
            raise RuntimeError("provide --candidate-manifest or both --template and --loader")
        return template_argument.resolve(), loader_argument.resolve()
    if template_argument is not None or loader_argument is not None:
        raise RuntimeError("--candidate-manifest cannot be combined with --template or --loader")
    manifest_path = candidate_manifest.resolve()
    manifest = json.loads(manifest_path.read_text())
    if manifest.get("profile") != "ladybird-vault-backed-browser-storage-candidate":
        raise RuntimeError("manifest is not a Ladybird browser-storage candidate")
    for key in ("saved_data_used", "regular_vm_touched", "pixel_wifi_touched"):
        if manifest.get(key) is not False:
            raise RuntimeError(f"candidate manifest must declare {key}=false")
    artifacts = manifest.get("artifacts", {})
    relative_loader = manifest.get("disposable_utm", {}).get("loader")
    template = manifest.get("disposable_utm", {}).get("template")
    if not relative_loader or not template or "utm/loader.img" not in artifacts:
        raise RuntimeError("candidate manifest is missing its disposable UTM artifacts")
    loader = Path(relative_loader).resolve()
    if hashlib.sha256(loader.read_bytes()).hexdigest() != artifacts["utm/loader.img"]:
        raise RuntimeError("candidate loader digest does not match its manifest")
    return Path(template).resolve(), loader


def seed_legacy_fixture(disk: Path, work: Path, mode: str) -> tuple[int, str]:
    """Seed an authenticated V1 profile directly into a marked disposable disk."""
    if mode not in ("clear", "occupied", "history-occupied"):
        raise RuntimeError(f"invalid legacy fixture mode={mode}")
    partition = subprocess.run(
        ["sgdisk", "--info=1", str(disk)], check=True, capture_output=True, text=True
    ).stdout
    first_match = re.search(r"First sector:\s*(\d+)", partition)
    last_match = re.search(r"Last sector:\s*(\d+)", partition)
    if not first_match or not last_match:
        raise RuntimeError("could not locate the disposable vault partition")
    first_sector, last_sector = int(first_match.group(1)), int(last_match.group(1))
    bank_zero = browser_extra_bank_first_block(first_sector, last_sector)
    bank_one = browser_legacy_bank_first_block(first_sector, last_sector)
    metadata_block = bank_zero + 2560

    fixture = work / "legacy-browser-profile-fixture.bin"
    subprocess.run(
        [
            "cargo", "run", "--quiet", "--manifest-path", str(ROOT / "rust/Cargo.toml"),
            "--features", "development-crypto,utm-browser-storage",
            "--example", "browser_storage_legacy_fixture", "--", "legacy", str(fixture),
        ],
        cwd=ROOT,
        check=True,
    )
    encoded = fixture.read_bytes()
    if len(encoded) != 3 * 4096:
        raise RuntimeError(f"legacy fixture generator returned {len(encoded)} bytes, expected 12288")
    with disk.open("r+b", buffering=0) as storage:
        storage.seek(metadata_block * 4096)
        storage.write(encoded[:4096])
        storage.seek(bank_one * 4096)
        storage.write(encoded[4096:])
        if mode == "occupied":
            storage.seek(bank_zero * 4096)
            storage.write(b"\xa5")
        elif mode == "history-occupied":
            storage.seek((bank_zero - 2) * 4096)
            storage.write(b"\xa5")
        storage.flush()
        os.fsync(storage.fileno())
    return metadata_block, hashlib.sha256(disk.read_bytes()).hexdigest()


def seed_staged_bootstrap_fixture(disk: Path, work: Path) -> tuple[int, str]:
    """Place authenticated but uncommitted empty V2 metadata on a blank disk."""
    partition = subprocess.run(
        ["sgdisk", "--info=1", str(disk)], check=True, capture_output=True, text=True
    ).stdout
    first_match = re.search(r"First sector:\s*(\d+)", partition)
    last_match = re.search(r"Last sector:\s*(\d+)", partition)
    if not first_match or not last_match:
        raise RuntimeError("could not locate the disposable vault partition")
    bank_zero = browser_extra_bank_first_block(int(first_match.group(1)), int(last_match.group(1)))
    metadata_block = bank_zero + 2560
    fixture = work / "staged-browser-bootstrap-fixture.bin"
    subprocess.run(
        [
            "cargo", "run", "--quiet", "--manifest-path", str(ROOT / "rust/Cargo.toml"),
            "--features", "development-crypto,utm-browser-storage",
            "--example", "browser_storage_legacy_fixture", "--", "staged-bootstrap", str(fixture),
        ],
        cwd=ROOT,
        check=True,
    )
    encoded = fixture.read_bytes()
    if len(encoded) != 4096:
        raise RuntimeError(f"staged bootstrap generator returned {len(encoded)} bytes, expected 4096")
    with disk.open("r+b", buffering=0) as storage:
        storage.seek(metadata_block * 4096)
        if storage.read(4096) != bytes(4096):
            raise RuntimeError("staged bootstrap fixture requires blank metadata slots")
        storage.seek(metadata_block * 4096)
        storage.write(encoded)
        storage.flush()
        os.fsync(storage.fileno())
    return metadata_block, hashlib.sha256(disk.read_bytes()).hexdigest()


def interruption_state(trace: str, phase: int) -> tuple[str, str, str]:
    """Require a COW interruption, old-profile recovery, then successful retry."""
    if phase not in (1, 2, 3):
        raise RuntimeError(f"invalid COW interruption phase={phase}")
    if f"BROWSER_STORAGE|COW-INTERRUPT-RETURNED|phase={phase}" in trace:
        raise RuntimeError(f"vault returned instead of resetting at phase={phase}")
    if f"BROWSER_STORAGE|COW-OLD-SNAPSHOT-LOST|phase={phase}" in trace:
        raise RuntimeError(f"previous profile was lost at phase={phase}")
    if f"BROWSER_STORAGE|COW-ARM-FAILED|phase={phase}" in trace:
        raise RuntimeError(f"vault did not arm phase={phase}")
    markers = (
        f"BROWSER_STORAGE|COW-INTERRUPTED|phase={phase}",
        f"BROWSER_STORAGE|COW-OLD-SNAPSHOT-RECOVERED|phase={phase}",
        f"BROWSER_STORAGE|COW-RETRY-RECOVERED|phase={phase}",
    )
    if any(marker not in trace for marker in markers):
        raise RuntimeError(f"incomplete COW recovery evidence for phase={phase}")
    return ("interrupted", "old_snapshot", "retry_recovered")


def legacy_activation_state(
    trace: str, mode: str, *, fixture_seeded: bool = False, disk_unchanged: bool = False
) -> str:
    """Validate live-V1 activation and the selected safe write behavior."""
    if mode not in ("clear", "occupied", "history-occupied"):
        raise RuntimeError(f"invalid legacy activation mode={mode}")
    if not fixture_seeded:
        raise RuntimeError("legacy activation fixture was not seeded on disk")
    if "BROWSER_STORAGE|LEGACY-READ|ok=1" not in trace:
        raise RuntimeError("legacy browser records were not recovered")
    if mode == "clear":
        if "BROWSER_STORAGE|LEGACY-UPGRADED|ok=1" not in trace:
            raise RuntimeError("clear legacy profile did not upgrade through a successful write")
        if "BROWSER_STORAGE|LEGACY-REOPENED|ok=1" not in trace:
            raise RuntimeError("upgraded legacy profile did not survive a cold restart")
        return "upgraded"
    if "BROWSER_STORAGE|LEGACY-WRITE-OK|ok=1" in trace:
        raise RuntimeError("legacy write unexpectedly succeeded into an occupied extent")
    if "BROWSER_STORAGE|LEGACY-WRITE-DENIED|ok=1" not in trace:
        raise RuntimeError("occupied legacy extent did not reject a write without changing memory")
    if not disk_unchanged:
        raise RuntimeError("occupied legacy extent changed on disk")
    return "denied"


def browser_bootstrap_state(trace: str, *, fixture_seeded: bool) -> str:
    """Require recovery after promoting an authenticated staged empty selector."""
    if not fixture_seeded:
        raise RuntimeError("staged bootstrap fixture was not seeded")
    if "BROWSER_STORAGE|JS-STORED|localStorage" not in trace:
        raise RuntimeError("staged bootstrap did not accept the first browser write")
    if "BROWSER_STORAGE|JS-RECOVERED|localStorage" not in trace:
        raise RuntimeError("staged bootstrap did not survive cold recovery")
    return "recovered"


def corrupt_first_browser_record(disk: Path) -> int:
    block_size = 4096
    bank_blocks = 1280
    disk_size = disk.stat().st_size
    if disk_size % block_size:
        raise RuntimeError("disposable disk size is not block aligned")
    if block_size % 512:
        raise RuntimeError("unsupported disposable disk sector geometry")
    partition = subprocess.run(
        ["sgdisk", "--info=1", str(disk)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout
    first_match = re.search(r"First sector:\s*(\d+)", partition)
    last_match = re.search(r"Last sector:\s*(\d+)", partition)
    if not first_match or not last_match:
        raise RuntimeError("could not locate the disposable vault partition")
    first_sector, last_sector = int(first_match.group(1)), int(last_match.group(1))
    first_record_block = browser_extra_bank_first_block(first_sector, last_sector)
    corrupted = []
    with disk.open("r+b", buffering=0) as storage:
        for bank in range(2):
            block = first_record_block + bank * bank_blocks
            offset = block * block_size
            storage.seek(offset)
            record = bytearray(storage.read(block_size))
            if len(record) != block_size or record[:8] != b"PVLTBLB1":
                continue
            record[36] ^= 0x80  # Flip authenticated ciphertext in either bank.
            storage.seek(offset)
            storage.write(record)
            corrupted.append(block)
        storage.flush()
        os.fsync(storage.fileno())
    if not corrupted:
        raise RuntimeError("no browser snapshot record was found in either bank")
    return corrupted[0]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--candidate-manifest", type=Path,
        help="use and verify the exact disposable artifacts recorded by storage_profile.py")
    parser.add_argument("--template", type=Path)
    parser.add_argument("--loader", type=Path)
    parser.add_argument("--work", type=Path, required=True)
    parser.add_argument("--cow-interruption-phase", type=int, choices=(1, 2, 3))
    parser.add_argument("--seed-occupied-extra-bank", action="store_true")
    parser.add_argument(
        "--seed-legacy-layout", choices=("clear", "occupied", "history-occupied")
    )
    parser.add_argument("--seed-staged-bootstrap", action="store_true")
    parser.add_argument(
        "--localstorage-only", action="store_true",
        help="check the browser-origin localStorage startup probe over two cold boots",
    )
    parser.add_argument(
        "--cookie-only", action="store_true",
        help="check persistent cookies load and send after restart without using localStorage",
    )
    args = parser.parse_args()
    if args.localstorage_only and args.cookie_only:
        parser.error("localStorage-only and cookie-only modes are mutually exclusive")
    if sum((args.seed_occupied_extra_bank, bool(args.seed_legacy_layout), args.seed_staged_bootstrap)) > 1:
        parser.error("fresh, legacy, and staged-bootstrap activation fixtures are mutually exclusive")
    if macos_console_locked():
        raise RuntimeError("macOS is locked; UTM cannot start the disposable runtime test")
    template, loader = resolve_candidate_paths(
        args.candidate_manifest, args.template, args.loader
    )
    work = args.work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    if not (work / ".disposable-fixture").is_file():
        raise RuntimeError("refusing to run without the disposable-storage marker")
    os.umask(0o077)

    bundle_guard = DisposableUtmBundle(work)
    with bundle_guard as bundle:
        data = bundle / "Data"
        data.mkdir()
        config = plistlib.loads(template.read_bytes())
        if config["System"]["CPUCount"] != 4:
            raise RuntimeError("unexpected UTM template geometry")
        tag, drive = str(uuid.uuid4()).upper(), str(uuid.uuid4()).upper()
        config["Information"].update(UUID=tag, Name="Disposable Ladybird Storage Reboot")
        config["Serial"] = []
        config["Sharing"].update(ClipboardSharing=False, DirectoryShareMode="None")
        config["QEMU"]["DebugLog"] = False
        options = config["QEMU"]["AdditionalArguments"]
        if sum(o.startswith("-device loader,") for o in options) != 1:
            raise RuntimeError("template must have exactly one loader")
        for i, option in enumerate(options):
            if option.startswith("-device loader,"):
                options[i] = f"-device loader,file={data}/loader.img,addr=0x70000000,cpu-num=0"
        configure_disposable_vault_disk(config, drive)
        trace, qmp_path = data / "trace.log", data / "monitor"
        for suffix in (".in", ".out"):
            os.mkfifo(str(qmp_path) + suffix, 0o600)
        options.extend([f"-serial file:{trace}", f"-qmp pipe:{qmp_path}"])
        (bundle / "config.plist").write_bytes(plistlib.dumps(config))
        shutil.copyfile(loader, data / "loader.img")
        disk = data / "blank.img"
        with disk.open("wb") as output:
            output.truncate(64 * 1024 * 1024)
        checked("sgdisk", "--clear", "--new=1:2048:0", "--typecode=1:0700", disk)
        occupied_extra_bank_block = None
        occupied_extra_bank_hash = None
        legacy_fixture_metadata_block = None
        legacy_fixture_hash = None
        staged_fixture_metadata_block = None
        staged_fixture_hash = None
        if args.seed_occupied_extra_bank:
            occupied_extra_bank_block = disposable_browser_extra_bank_first_block(disk)
            with disk.open("r+b", buffering=0) as storage:
                storage.seek(occupied_extra_bank_block * 4096)
                storage.write(b"\xa5")
                storage.flush()
                os.fsync(storage.fileno())
            occupied_extra_bank_hash = hashlib.sha256(disk.read_bytes()).hexdigest()
        if args.seed_legacy_layout:
            legacy_fixture_metadata_block, legacy_fixture_hash = seed_legacy_fixture(
                disk, work, args.seed_legacy_layout
            )
        if args.seed_staged_bootstrap:
            staged_fixture_metadata_block, staged_fixture_hash = seed_staged_bootstrap_fixture(
                disk, work
            )

        monitor = None
        registered = started = False
        fixture_started = False
        fixture_server = serving(loader.parent)

        def start() -> None:
            nonlocal monitor, started
            trace.unlink(missing_ok=True)
            monitor = QmpPipe(qmp_path)
            result = ctl("start", "--hide", tag)
            if result.returncode:
                raise RuntimeError("UTM start failed: " + result.stderr)
            started = True
            monitor.connect()

        def stop() -> None:
            nonlocal monitor, started
            if monitor:
                monitor.close()
                monitor = None
            result = ctl("stop", tag, "--force")
            if result.returncode:
                raise RuntimeError("UTM stop failed: " + result.stderr)
            for _ in range(100):
                if ctl("status", tag).stdout.strip() == "stopped":
                    started = False
                    return
                time.sleep(.2)
            raise RuntimeError("disposable VM did not stop")

        try:
            fixture_server.__enter__()
            fixture_started = True
            request_log = loader.parent / "requests.jsonl"
            request_log_offset = request_log.stat().st_size if request_log.exists() else 0
            checked("open", "-g", "-a", "UTM", bundle)
            deadline = time.monotonic() + 45
            while time.monotonic() < deadline:
                if any(tag in line and "stopped" in line for line in ctl("list").stdout.splitlines()):
                    registered = True
                    break
                time.sleep(.25)
            if not registered:
                raise RuntimeError("disposable UTM fixture was not registered")

            if args.seed_occupied_extra_bank:
                start()
                output = wait_marker(
                    trace,
                    "BROWSER_STORAGE|RPC-FAIL|request=1124|call=1|reply=772",
                    reject_js_failure=False,
                )
                if "BROWSER_STORAGE|JS-STORED|localStorage" in output:
                    raise RuntimeError("browser storage activated despite occupied extra bank")
                shutil.copyfile(trace, work / "occupied-extra-bank-runtime-trace.log")
                stop()
                if hashlib.sha256(disk.read_bytes()).hexdigest() != occupied_extra_bank_hash:
                    raise RuntimeError("activation changed disk despite occupied extra bank")
                print(
                    "PASS: occupied extra bank denied browser storage without disk writes "
                    f"(raw block {occupied_extra_bank_block})",
                    flush=True,
                )
                return

            if args.seed_legacy_layout:
                mode = args.seed_legacy_layout
                start()
                if mode == "clear":
                    output = wait_marker(trace, "BROWSER_STORAGE|LEGACY-UPGRADED|ok=1")
                    shutil.copyfile(trace, work / "legacy-upgrade-runtime-trace.log")
                    stop()
                    start()
                    output = wait_marker(trace, "BROWSER_STORAGE|LEGACY-REOPENED|ok=1")
                    shutil.copyfile(trace, work / "legacy-reopen-runtime-trace.log")
                    stop()
                    traces = "\n".join((
                        (work / "legacy-upgrade-runtime-trace.log").read_text(errors="replace"),
                        (work / "legacy-reopen-runtime-trace.log").read_text(errors="replace"),
                    ))
                    legacy_activation_state(traces, mode, fixture_seeded=True)
                    print(
                        "PASS: host-authenticated V1 profile read, upgraded, and reopened after cold boot "
                        f"(metadata raw block {legacy_fixture_metadata_block}, disk {legacy_fixture_hash})",
                        flush=True,
                    )
                else:
                    output = wait_marker(trace, "BROWSER_STORAGE|LEGACY-WRITE-DENIED|ok=1")
                    shutil.copyfile(trace, work / "legacy-occupied-runtime-trace.log")
                    stop()
                    disk_unchanged = hashlib.sha256(disk.read_bytes()).hexdigest() == legacy_fixture_hash
                    if not disk_unchanged:
                        raise RuntimeError("occupied legacy extra bank changed the disk")
                    traces = (work / "legacy-occupied-runtime-trace.log").read_text(errors="replace")
                    legacy_activation_state(
                        traces, mode, fixture_seeded=True, disk_unchanged=disk_unchanged
                    )
                    print(
                        "PASS: host-authenticated V1 profile remained readable; occupied new bank "
                        "denied writes without disk changes "
                        f"(metadata raw block {legacy_fixture_metadata_block}, disk {legacy_fixture_hash})",
                        flush=True,
                    )
                return

            if args.seed_staged_bootstrap:
                start()
                first = wait_marker(trace, "BROWSER_STORAGE|JS-STORED|localStorage")
                if "BROWSER_STORAGE|JS-ISOLATED|localStorage" not in first:
                    raise RuntimeError("staged bootstrap first boot did not complete storage checks")
                shutil.copyfile(trace, work / "staged-bootstrap-first-runtime-trace.log")
                stop()
                start()
                second = wait_marker(trace, "BROWSER_STORAGE|JS-RECOVERED|localStorage")
                if "BROWSER_STORAGE|JS-STORED|localStorage" in second:
                    raise RuntimeError("staged bootstrap cold boot replaced the stored profile")
                shutil.copyfile(trace, work / "staged-bootstrap-reopen-runtime-trace.log")
                stop()
                traces = "\n".join((first, second))
                browser_bootstrap_state(traces, fixture_seeded=True)
                if hashlib.sha256(disk.read_bytes()).hexdigest() == staged_fixture_hash:
                    raise RuntimeError("staged bootstrap profile writes did not change the disk")
                print(
                    "PASS: interrupted empty metadata bootstrap was promoted, written, and "
                    "recovered after cold boot "
                    f"(metadata raw block {staged_fixture_metadata_block}, initial disk {staged_fixture_hash})",
                    flush=True,
                )
                return

            if args.cow_interruption_phase is not None:
                phase = args.cow_interruption_phase
                start()
                wait_marker(trace, f"BROWSER_STORAGE|COW-INTERRUPTED|phase={phase}")
                shutil.copyfile(trace, work / "cow-interrupted-runtime-trace.log")
                stop()

                start()
                output = wait_marker(
                    trace, f"BROWSER_STORAGE|COW-OLD-SNAPSHOT-RECOVERED|phase={phase}"
                )
                if f"BROWSER_STORAGE|COW-RETRY-WRITE-FAILED|phase={phase}" in output:
                    raise RuntimeError(f"successful retry write failed after phase={phase}")
                output = wait_marker(
                    trace, f"BROWSER_STORAGE|COW-RETRY-WRITTEN|phase={phase}"
                )
                shutil.copyfile(trace, work / "cow-old-snapshot-runtime-trace.log")
                stop()

                start()
                output = wait_marker(
                    trace, f"BROWSER_STORAGE|COW-RETRY-RECOVERED|phase={phase}"
                )
                if f"BROWSER_STORAGE|COW-OLD-SNAPSHOT-LOST|phase={phase}" in output:
                    raise RuntimeError(f"old snapshot was not preserved after phase={phase}")
                shutil.copyfile(trace, work / "cow-retry-runtime-trace.log")
                stop()
                traces = "\n".join(
                    (work / name).read_text(errors="replace")
                    for name in (
                        "cow-interrupted-runtime-trace.log",
                        "cow-old-snapshot-runtime-trace.log",
                        "cow-retry-runtime-trace.log",
                    )
                )
                interruption_state(traces, phase)
                print(
                    f"PASS: COW phase {phase} reset recovered the old snapshot and a later retry",
                    flush=True,
                )
                return

            start()
            if args.cookie_only:
                first = wait_marker(trace, "BROWSER_STORAGE|COOKIE-ONLY|ok=1")
                shutil.copyfile(trace, work / "cookie-only-first-runtime-trace.log")
                stop()
                start()
                second = wait_marker(trace, "BROWSER_STORAGE|COOKIE-ONLY|ok=1")
                if "BROWSER_STORAGE|COOKIE-ONLY|ok=0" in second:
                    raise RuntimeError("cookie-only probe did not expose recovered cookies")
                rows = [json.loads(row) for row in request_log.read_bytes()[request_log_offset:].decode().splitlines()]
                first_requests = [row for row in rows if row.get("path") == "/cookie-vault-persist-first.html"]
                if len(first_requests) != 2:
                    raise RuntimeError(f"expected one cookie-only request per boot, observed {len(first_requests)}")
                second_request = first_requests[1]
                if not second_request["vault_persistent"] or not second_request["vault_hidden"] or second_request["vault_session"]:
                    raise RuntimeError("cookie-only cold boot did not send only the recovered persistent cookies")
                shutil.copyfile(trace, work / "cookie-only-reopen-runtime-trace.log")
                stop()
                print("PASS: persistent cookies load and send after cold boot without localStorage access; session cookies are discarded", flush=True)
                return
            if args.localstorage_only:
                first = wait_marker(trace, "BROWSER_STORAGE|JS-STORED|localStorage")
                if "BROWSER_STORAGE|JS-ISOLATED|localStorage" not in first:
                    raise RuntimeError("first boot did not verify origin isolation")
                if "BROWSER_STORAGE|JS-QUOTA-ATOMIC" not in first:
                    raise RuntimeError("first boot did not verify atomic quota rejection")
                shutil.copyfile(trace, work / "localstorage-first-runtime-trace.log")
                stop()
                start()
                second = wait_marker(trace, "BROWSER_STORAGE|JS-RECOVERED|localStorage")
                if "BROWSER_STORAGE|JS-STORED|localStorage" in second:
                    raise RuntimeError("cold boot replaced the persisted localStorage value")
                if "BROWSER_STORAGE|JS-ISOLATED|localStorage" not in second:
                    raise RuntimeError("cold boot did not recheck origin isolation")
                if "BROWSER_STORAGE|JS-QUOTA-ATOMIC" not in second:
                    raise RuntimeError("cold boot did not preserve quota atomicity")
                shutil.copyfile(trace, work / "localstorage-reopen-runtime-trace.log")
                stop()
                print("PASS: encrypted localStorage is origin-isolated, quota-bounded, and recovered after a cold UTM boot", flush=True)
                return
            output = wait_marker(trace, "BROWSER_STORAGE|JS-STORED|localStorage")
            if "BROWSER_STORAGE|JS-ISOLATED|localStorage" not in output:
                raise RuntimeError("first boot did not verify origin isolation")
            if "BROWSER_STORAGE|JS-QUOTA-ATOMIC" not in output:
                raise RuntimeError("oversized localStorage write did not fail atomically with quota error")
            if "BROWSER_STORAGE|JS-COOKIE-STORED" not in output or "BROWSER_STORAGE|JS-COOKIE-ISOLATED|origin" not in output:
                raise RuntimeError("first boot did not store and isolate browser cookies")
            if "BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=javascript" not in output:
                raise RuntimeError("first boot did not surface the injected vault commit failure")
            d = Driver(monitor, trace, loader.parent, 1, {"checks": [], "scanout_sha256": {}})
            first_page = d.address("/cookie-vault-persist-first.html")
            d.wait(r"NHTTPS\|CHECK\|storage-cookie-first\|ok=1", first_page, 60)
            shutil.copyfile(trace, work / "first-runtime-trace.log")
            print("PASS: upstream JavaScript localStorage stored through the encrypted vault", flush=True)
            print("PASS: a second HTTPS origin has a separate storage value", flush=True)
            print("PASS: HTTPS response persisted regular and HttpOnly cookies; page sees only the regular cookie", flush=True)
            stop()

            start()
            output = wait_marker(trace, "BROWSER_STORAGE|JS-RECOVERED|localStorage")
            if "BROWSER_STORAGE|JS-STORED|localStorage" in output:
                raise RuntimeError("second boot replaced the expected recovered snapshot")
            if "BROWSER_STORAGE|JS-ISOLATED|localStorage" not in output:
                raise RuntimeError("second boot did not recover both isolated origins")
            if "BROWSER_STORAGE|JS-QUOTA-ATOMIC" not in output:
                raise RuntimeError("second-boot quota rejection changed recovered localStorage")
            if "BROWSER_STORAGE|JS-COOKIE-RECOVERED" not in output or "BROWSER_STORAGE|JS-SESSION-EVICTED" not in output:
                raise RuntimeError("second boot did not recover persistent cookies and discard session cookies")
            if "BROWSER_STORAGE|JS-FAILURE-WRITE-RECOVERED" not in output:
                raise RuntimeError("the cookie written during the diagnosed failed commit was not recovered")
            d = Driver(monitor, trace, loader.parent, 2, {"checks": [], "scanout_sha256": {}})
            origin_page = d.address("/cookie-vault-origin.html")
            d.wait(r"NHTTPS\|CHECK\|storage-cookie-origin\|ok=1", origin_page, 60)
            second_page = d.address("/cookie-vault-persist-second.html")
            d.wait(r"NHTTPS\|CHECK\|storage-cookie-second\|ok=1", second_page, 60)
            rows = [json.loads(row) for row in request_log.read_bytes()[request_log_offset:].decode().splitlines()]
            second_request = [row for row in rows if row.get("path") == "/cookie-vault-persist-second.html"]
            if len(second_request) != 1 or not second_request[0]["vault_persistent"] or not second_request[0]["vault_hidden"] or second_request[0]["vault_session"]:
                raise RuntimeError("cold-boot HTTPS request did not send only recovered persistent cookies")
            shutil.copyfile(trace, work / "second-runtime-trace.log")
            print("PASS: the same value recovered after a cold UTM restart", flush=True)
            print("PASS: persistent cookies recovered while session cookies were discarded", flush=True)
            print("PASS: the injected JavaScript cookie commit failure was diagnosed and its cookie recovered", flush=True)
            print("PASS: HTTPS server received recovered persistent HttpOnly cookie; session cookie was not sent", flush=True)
            stop()

            corrupt_block = corrupt_first_browser_record(disk)
            start()
            output = wait_marker(trace, "BROWSER_STORAGE|CORRUPTION-REJECTED|visible-log")
            if "BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault" not in output:
                raise RuntimeError("corrupt visible browser log was not reported as a vault load failure")
            if "BROWSER_STORAGE|JS-RECOVERED|localStorage" in output or "BROWSER_STORAGE|JS-COOKIE-RECOVERED" in output:
                raise RuntimeError("corrupt browser data was exposed as successfully recovered")
            shutil.copyfile(trace, work / "corrupt-runtime-trace.log")
            print(f"PASS: byte corruption in visible browser record block {corrupt_block} failed closed after cold boot", flush=True)
            stop()
        finally:
            cleanup_errors = []
            original_exc_info = sys.exc_info()
            original_error = original_exc_info[0] is not None
            can_unregister = True
            if trace.exists():
                try:
                    shutil.copyfile(trace, work / "last-runtime-trace.log")
                except Exception as error:
                    cleanup_errors.append(f"trace copy: {error}")
            if started:
                try:
                    stop()
                except Exception as error:
                    can_unregister = False
                    bundle_guard.retain()
                    cleanup_errors.append(f"stop: {error}")
            if monitor:
                try:
                    monitor.close()
                except Exception as error:
                    cleanup_errors.append(f"monitor: {error}")
            if registered:
                if can_unregister:
                    try:
                        result = ctl("delete", tag)
                        if result.returncode:
                            raise RuntimeError(result.stderr or result.stdout)
                    except Exception as error:
                        bundle_guard.retain()
                        cleanup_errors.append(f"UTM registration retained at {bundle}: {error}")
                else:
                    bundle_guard.retain()
                    cleanup_errors.append(f"UTM registration retained at {bundle} because stop failed")
            if fixture_started:
                try:
                    fixture_server.__exit__(*original_exc_info)
                except Exception as error:
                    cleanup_errors.append(f"fixture server: {error}")
            if cleanup_errors:
                message = "disposable UTM cleanup incomplete: " + "; ".join(cleanup_errors)
                print(message, file=sys.stderr, flush=True)
                if not original_error:
                    raise RuntimeError(message)


if __name__ == "__main__":
    main()
