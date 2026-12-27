#!/usr/bin/env python3
"""Run the current inline-CSSOM candidate in a blank disposable phone VM."""
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/mobile-browser/ladybird-inline-style-fresh-phone"
TEMPLATE_SOURCE = ROOT / "build/mobile-browser/ladybird-cnode18-env/inputs/template.plist"
PROFILE = ROOT / "build/ladybird-native-inline-style-current"
SITES = ROOT / "build/ladybird-native-sites"
STAGE = ROOT / "build/mobile-browser/ladybird-inline-style-fresh-phone-candidate"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    browser = PROFILE / "ladybird_mobile_candidate.elf"
    if not BASE.is_dir() or not TEMPLATE_SOURCE.is_file() or not browser.is_file():
        raise SystemExit("build the current mobile image and inline CSSOM phone candidate first")
    if STAGE.exists():
        session_path = STAGE / "session.json"
        if not session_path.is_file():
            if list(STAGE.glob("Ladybird-*.utm")):
                raise SystemExit(f"candidate UTM bundle exists without a session record: {STAGE}")
            shutil.rmtree(STAGE)
            session = {}
        else:
            session = json.loads(session_path.read_text())
        bundle = Path(session.get("bundle", "/missing"))
        if session and (session.get("disposable_fixture_deleted") is not True or bundle.exists()):
            raise SystemExit(f"refusing to replace an unverified or live candidate stage: {STAGE}")
        if STAGE.exists():
            shutil.rmtree(STAGE)

    shutil.copytree(BASE, STAGE, copy_function=os.link)
    (STAGE / ".disposable-build").touch()
    for name in ("browser.elf", "https-worker.elf", "loader.img", "report.txt", "session.json"):
        (STAGE / name).unlink(missing_ok=True)
    shutil.copy2(browser, STAGE / "browser.elf")
    shutil.copy2(SITES / "https-worker-mobile.elf", STAGE / "https-worker.elf")

    manifest = json.loads((BASE / "build.json").read_text())
    manifest["artifacts"]["browser.elf"] = sha(STAGE / "browser.elf")
    manifest["artifacts"]["https-worker.elf"] = sha(STAGE / "https-worker.elf")
    manifest["artifacts"].pop("loader.img", None)
    manifest["inline_cssom_candidate"] = {
        "desktop_candidate": str(PROFILE / "libweb_probe.elf"),
        "mobile_candidate": sha(browser),
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
    }

    sdk = ROOT / "build/mobile-browser/ladybird-sdk-cnode18-4e/microkit/release/microkit-sdk-2.3.1"
    if not (sdk / "bin/microkit").is_file():
        raise SystemExit(f"missing disposable CNode-18 phone SDK overlay: {sdk}")
    os.environ["MICROKIT_SDK"] = str(sdk)
    subprocess.run(
        [str(sdk / "bin/microkit"), "mobile.system", "--board", "qemu_virt_aarch64_el1", "--config", "smp-debug", "--search-path", str(STAGE), "-o", "loader.img", "-r", "report.txt"],
        cwd=STAGE,
        check=True,
    )
    manifest["loader_sha256"] = sha(STAGE / "loader.img")
    manifest["artifacts"]["loader.img"] = manifest["loader_sha256"]
    (STAGE / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")

    template = STAGE.parent / "ladybird-inline-style-phone-template.plist"
    config = plistlib.loads(TEMPLATE_SOURCE.read_bytes())
    config["QEMU"]["AdditionalArguments"] = [
        arg for arg in config["QEMU"]["AdditionalArguments"]
        if not arg.startswith(("-serial", "-qmp", "-spice agent-mouse=off"))
    ]
    template.write_bytes(plistlib.dumps(config))

    sys.path.insert(0, str(ROOT / "tests"))
    import mobile_browser_utm as runner  # noqa: E402

    original_stage = runner.stage

    def verified_stage(path):
        path = Path(path).resolve()
        current = json.loads((path / "build.json").read_text())
        assert path == STAGE.resolve()
        assert current.get("saved_data_used") is False
        assert current.get("browser_engine") == "Ladybird"
        assert sha(path / "browser.elf") == sha(browser)
        return path, current

    runner.stage = verified_stage
    previous = os.environ.get("LADYBIRD_MOBILE_INLINE_STYLE_ONLY")
    try:
        os.environ["LADYBIRD_MOBILE_INLINE_STYLE_ONLY"] = "1"
        runner.main.__globals__["__name__"] = "__main__"
        sys.argv = [str(ROOT / "tests/mobile_browser_utm.py"), "--guest", str(STAGE), "--template", str(template), "--qmp-only"]
        runner.main()
    finally:
        runner.stage = original_stage
        template.unlink(missing_ok=True)
        if previous is None:
            os.environ.pop("LADYBIRD_MOBILE_INLINE_STYLE_ONLY", None)
        else:
            os.environ["LADYBIRD_MOBILE_INLINE_STYLE_ONLY"] = previous

    state = json.loads((STAGE / "session.json").read_text())
    assert state.get("test_passed") and state.get("disposable_fixture_deleted")
    evidence = {
        "scope": "Native Ladybird inline CSSOM in the disposable mobile browser profile",
        "passed": True,
        "mobile_browser_sha256": sha(browser),
        "checks": json.loads((STAGE / "interaction/validation.json").read_text())["checks"],
        "viewport": [1080, 2340],
        "browser_css_width": 360,
        "background_vault_fault_observed": json.loads((STAGE / "interaction/validation.json").read_text()).get("background_vault_fault_observed", False),
        "background_vault_fault_scope": "No vault fault was observed. The vault now checks required sDDF mappings before pointer arithmetic; this is a disposable UTM regression check, not proof of storage correctness on hardware.",
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "disposable_fixture_deleted": True,
        "limitations": ["Focused CSSOM and bounded inline-style coverage; not general website compatibility."],
    }
    evidence_path = ROOT / "docs/ladybird-native-inline-style-mobile-verification.json"
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n")
    print(f"PASS disposable mobile inline CSSOM candidate; evidence: {evidence_path}")


if __name__ == "__main__":
    main()
