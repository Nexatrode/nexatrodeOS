#!/usr/bin/env python3
"""Canonical disposable UTM mobile builder, runner, and verifier.

Defaults to the unified 4-app + Files + passphrase-wrapped OS lock mobile
profile running the experimental bounded native Ladybird browser with
vault-backed origin storage on the 4-core CNode-18 SDK overlay. NetSurf remains
available behind --netsurf so legacy tests continue to work.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PLATFORM = ROOT / "platforms/utm-mobile.json"
DEFAULT_STAGE = ROOT / "build/mobile-browser/unified-mobile"


def run_cmd(cmd):
    subprocess.run([str(x) for x in cmd], check=True)


def default_inputs():
    for candidate in (
        ROOT / "build/mobile-browser/ladybird-cnode18-env-e/inputs",
        ROOT / "build/mobile-browser/ladybird-cnode18-env/inputs",
        Path("/Users/steve/sel4-utm"),
    ):
        if candidate.exists():
            return candidate
    return ROOT / "build/mobile-browser/ladybird-cnode18-env-e/inputs"


def default_template(inputs=None):
    base_inputs = Path(inputs) if inputs else default_inputs()
    for candidate in (
        base_inputs / "template.plist",
        ROOT / "build/mobile-browser/ladybird-import-map-candidate/template.plist",
        Path("/Users/steve/sel4-utm/template.plist"),
    ):
        if candidate is not None and candidate.is_file():
            return candidate
    raise SystemExit("no sanitized public UTM template.plist found; pass --template")


def cmd_build(args):
    if args.ladybird_workers and (args.netsurf or args.unlocked):
        raise ValueError("--ladybird-workers requires the wrapped Ladybird profile")
    platform = json.loads(PLATFORM.read_text())
    assert platform["schema"] == 1 and platform["root_cnode_size_bits"] == 18
    inputs = (args.inputs or default_inputs()).resolve()
    storage = (args.storage or (ROOT / "build/utm-vault-key-storage")).resolve()
    if args.composer:
        composer = args.composer.resolve()
    elif args.unlocked:
        composer = (ROOT / "build/desktop-graphical/composer/target/release/microkit").resolve()
    else:
        composer = (ROOT / "build/mobile-browser/composer-unified/target/release/microkit").resolve()
    out = args.output.resolve()
    cmd = [
        sys.executable,
        ROOT / "experiments/mobile-browser/build.py",
        "--inputs",
        inputs,
        "--storage",
        storage,
        "--composer",
        composer,
        "--output",
        out,
        "--maps",
        "--map-storage",
        "--map-private",
        "--map-import",
        "--map-files",
        "--map-files-fixture",
    ]
    if not args.netsurf:
        storage_stage = (args.browser_storage_stage or (ROOT / "build/ladybird-native-storage-profile")).resolve()
        cmd.extend(["--ladybird", "--browser-storage", "--browser-storage-stage", storage_stage])
    if args.ladybird_workers:
        cmd.append("--ladybird-workers")
    if not args.unlocked:
        gated_agent = (args.gated_agent or (ROOT / "build/mobile-browser/gated-agent/agentstore_probe.elf")).resolve()
        cmd.extend(["--maps-os-unlock", "--gated-agent", gated_agent])
    if args.observe:
        cmd.append("--observe")
    if args.resume:
        cmd.append("--resume")
    run_cmd(cmd)


def cmd_inspect(args):
    guest = args.guest.resolve()
    manifest = json.loads((guest / "build.json").read_text())
    loader_sha = hashlib.sha256((guest / "loader.img").read_bytes()).hexdigest()
    assert loader_sha == manifest["loader_sha256"], "loader.img hash mismatch"
    assert manifest["saved_data_used"] is False
    system = ET.parse(guest / "mobile.system").getroot()
    domains = sorted(p.get("name") for p in system.iter("protection_domain"))
    session_layout = None
    if (guest / "session-layout.json").is_file():
        session_layout = json.loads((guest / "session-layout.json").read_text())
    session = None
    if (guest / "session.json").is_file():
        session = json.loads((guest / "session.json").read_text())
    summary = {
        "guest": str(guest),
        "profile": manifest["profile"],
        "browser_engine": manifest["browser_engine"],
        "encrypted_browser_storage": manifest.get("encrypted_browser_storage", False),
        "maps_os_unlock": manifest.get("maps_os_unlock", False),
        "map_files": manifest.get("map_files", False),
        "sdk_root_cnode_size_bits": manifest.get("sdk_root_cnode_size_bits"),
        "sdk_max_num_nodes": manifest.get("sdk_max_num_nodes"),
        "loader_sha256": loader_sha,
        "domain_count": len(domains),
        "managed_lock_domains": session_layout["children"] if session_layout else [],
        "vm_uuid": session.get("uuid") if session else None,
        "saved_data_used": manifest["saved_data_used"],
    }
    print(json.dumps(summary, indent=2))


def cmd_run(args):
    guest = args.guest.resolve()
    manifest = json.loads((guest / "build.json").read_text())
    template = (args.template or default_template()).resolve()
    cmd = [
        sys.executable,
        ROOT / "tests/mobile_browser_utm.py",
        "--guest",
        guest,
        "--template",
        template,
    ]
    if manifest.get("maps_os_unlock") or args.boot_only:
        cmd.append("--boot-only")
    if args.keep_running:
        cmd.append("--leave-running")
    if args.background:
        cmd.append("--qmp-only")
    run_cmd(cmd)


def cmd_install(args):
    guest = args.guest.resolve()
    manifest = json.loads((guest / "build.json").read_text())
    template = (args.template or default_template()).resolve()
    cmd = [
        sys.executable,
        ROOT / "tests/mobile_browser_utm.py",
        "--guest",
        guest,
        "--template",
        template,
        "--reuse",
        "--leave-running",
    ]
    if manifest.get("maps_os_unlock") or args.boot_only:
        cmd.append("--boot-only")
    if args.reset_disk:
        cmd.append("--reset-disk")
    if args.background:
        cmd.append("--qmp-only")
    run_cmd(cmd)


def cmd_check(args):
    guest = args.guest.resolve()
    manifest = json.loads((guest / "build.json").read_text())
    if manifest.get("maps_os_unlock"):
        # The lifecycle test begins with passphrase enrollment. Reinitialize
        # only this stage's verified disposable VM so repeated checks start
        # from the same state instead of inheriting a prior test's enrolled
        # lock and encrypted vault records. mobile_browser_utm validates the
        # saved_data_used=False provenance and exact UUID before resetting.
        template = (args.template or default_template()).resolve()
        reset = [
            sys.executable,
            ROOT / "tests/mobile_browser_utm.py",
            "--guest", guest,
            "--template", template,
            "--reuse", "--reset-disk", "--leave-running", "--boot-only",
        ]
        if args.background:
            reset.append("--qmp-only")
        run_cmd(reset)
        cmd = [sys.executable, ROOT / "tests/mobile_maps_session_utm.py", "--guest", guest]
        if args.background:
            cmd.append("--qmp-only")
        run_cmd(cmd)
        return
    template = (args.template or default_template()).resolve()
    cmd = [
        sys.executable,
        ROOT / "tests/mobile_browser_utm.py",
        "--guest",
        guest,
        "--template",
        template,
        "--reuse",
        "--full-suite",
    ]
    if args.background:
        cmd.append("--qmp-only")
    run_cmd(cmd)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)

    b = sub.add_parser("build", help="build the unified CNode-18 mobile image")
    b.add_argument("--output", type=Path, default=DEFAULT_STAGE)
    b.add_argument("--inputs", type=Path)
    b.add_argument("--storage", type=Path)
    b.add_argument("--composer", type=Path)
    b.add_argument("--browser-storage-stage", type=Path)
    b.add_argument("--ladybird-workers", action="store_true", help="include the opt-in Ladybird dedicated-worker candidate")
    b.add_argument("--gated-agent", type=Path)
    b.add_argument("--netsurf", action="store_true", help="select legacy NetSurf fallback instead of Ladybird")
    b.add_argument("--unlocked", action="store_true", help="omit passphrase-wrapped OS lock supervision")
    b.add_argument("--observe", action="store_true", default=True, help="include disposable test observation pages")
    b.add_argument("--no-observe", dest="observe", action="store_false")
    b.add_argument("--resume", action="store_true")
    b.set_defaults(func=cmd_build)

    i = sub.add_parser("inspect", help="verify and summarize a built mobile stage")
    i.add_argument("--guest", type=Path, default=DEFAULT_STAGE)
    i.set_defaults(func=cmd_inspect)

    r = sub.add_parser("run", help="create and boot a fresh disposable UTM mobile VM")
    r.add_argument("--guest", type=Path, default=DEFAULT_STAGE)
    r.add_argument("--template", type=Path)
    r.add_argument("--boot-only", action="store_true")
    r.add_argument("--keep-running", action="store_true")
    r.add_argument("--background", action="store_true")
    r.set_defaults(func=cmd_run)

    u = sub.add_parser("install", help="update the stage's recorded disposable mobile VM in place")
    u.add_argument("--guest", type=Path, default=DEFAULT_STAGE)
    u.add_argument("--template", type=Path)
    u.add_argument("--boot-only", action="store_true")
    u.add_argument("--reset-disk", action="store_true")
    u.add_argument("--background", action="store_true")
    u.set_defaults(func=cmd_install)

    c = sub.add_parser("check", help="verify the unified mobile VM end to end")
    c.add_argument("--guest", type=Path, default=DEFAULT_STAGE)
    c.add_argument("--template", type=Path)
    c.add_argument("--background", action="store_true")
    c.set_defaults(func=cmd_check)

    args = parser.parse_args(argv)
    args.func(args)


if __name__ == "__main__":
    main()
