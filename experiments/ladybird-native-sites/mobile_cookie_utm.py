#!/usr/bin/env python3
"""Run the native CookieJar candidate through the disposable phone browser."""

import datetime
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "tests"))
import mobile_browser_utm as runner  # noqa: E402

BASE = ROOT / "build/mobile-browser/ladybird-mobile-current-20261219"
COOKIE = ROOT / "build/ladybird-native-cookie-profile"
STAGE = ROOT / "build/mobile-browser/ladybird-cookie-phone"
TEMPLATE_SOURCE = ROOT / "build/mobile-browser/ladybird-allapps-current/Mobile-Browser-648046B4.utm/config.plist"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    subprocess.run([sys.executable, str(ROOT / "experiments/ladybird-native-sites/cookie_profile.py")], check=True)
    if not BASE.is_dir() or not TEMPLATE_SOURCE.is_file():
        raise SystemExit("build the phone media profile and all-app UTM template first")
    if STAGE.exists():
        session = STAGE / "session.json"
        previous = json.loads(session.read_text()) if session.is_file() else {}
        bundle = Path(previous.get("bundle", "/missing"))
        if previous.get("disposable_fixture_deleted") is not True or bundle.exists():
            raise SystemExit(f"refusing to replace unverified or live candidate stage: {STAGE}")
        shutil.rmtree(STAGE)

    shutil.copytree(BASE, STAGE, copy_function=os.link)
    for name in ("browser.elf", "https-worker.elf", "loader.img", "report.txt", "build.json", "session.json"):
        (STAGE / name).unlink(missing_ok=True)
    for name in ("interaction", "input-build"):
        path = STAGE / name
        if path.is_dir():
            shutil.rmtree(path)
        elif path.exists():
            path.unlink()
    shutil.copy2(COOKIE / "ladybird_mobile.elf", STAGE / "browser.elf")
    shutil.copy2(COOKIE / "https-worker-mobile.elf", STAGE / "https-worker.elf")

    manifest = json.loads((BASE / "build.json").read_text())
    manifest["artifacts"]["browser.elf"] = sha(STAGE / "browser.elf")
    manifest["artifacts"]["https-worker.elf"] = sha(STAGE / "https-worker.elf")
    manifest["cookie_profile"] = json.loads((COOKIE / "build.json").read_text())["cookie_profile"]
    manifest["upstream_displaylist_candidate"] = json.loads((COOKIE / "build.json").read_text()).get(
        "upstream_displaylist_candidate", False
    )
    manifest["artifacts"].pop("loader.img", None)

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

    template = ROOT / "build/mobile-browser/ladybird-cookie-phone-template.plist"
    config = plistlib.loads(TEMPLATE_SOURCE.read_bytes())
    config["QEMU"]["AdditionalArguments"] = [
        arg for arg in config["QEMU"]["AdditionalArguments"]
        if not arg.startswith(("-serial", "-qmp", "-spice agent-mouse=off"))
    ]
    template.write_bytes(plistlib.dumps(config))
    original_stage = runner.stage

    def verified_stage(path):
        path = Path(path).resolve()
        current = json.loads((path / "build.json").read_text())
        assert path == STAGE.resolve() and current.get("saved_data_used") is False and current.get("ladybird") is True
        assert sha(path / "browser.elf") == sha(COOKIE / "ladybird_mobile.elf")
        assert sha(path / "https-worker.elf") == sha(COOKIE / "https-worker-mobile.elf")
        assert current.get("upstream_displaylist_candidate") == json.loads((COOKIE / "build.json").read_text()).get(
            "upstream_displaylist_candidate", False
        )
        assert sha(path / "loader.img") == current["loader_sha256"]
        return path, current

    runner.stage = verified_stage
    old_cookie_only = os.environ.get("LADYBIRD_MOBILE_COOKIE_ONLY")
    try:
        runner.main.__globals__["__name__"] = "__main__"
        os.environ["LADYBIRD_MOBILE_COOKIE_ONLY"] = "1"
        sys.argv = [str(ROOT / "tests/mobile_browser_utm.py"), "--guest", str(STAGE), "--template", str(template), "--qmp-only"]
        runner.main()
    finally:
        runner.stage = original_stage
        template.unlink(missing_ok=True)
        if old_cookie_only is None:
            os.environ.pop("LADYBIRD_MOBILE_COOKIE_ONLY", None)
        else:
            os.environ["LADYBIRD_MOBILE_COOKIE_ONLY"] = old_cookie_only

    state = json.loads((STAGE / "session.json").read_text())
    assert state.get("test_passed") and state.get("disposable_fixture_deleted")
    display_list_candidate = json.loads((STAGE / "build.json").read_text()).get("upstream_displaylist_candidate", False)
    interaction_result = json.loads((STAGE / "interaction/validation.json").read_text())
    if display_list_candidate:
        assert any("upstream display-list renderer queued" in check for check in interaction_result.get("checks", []))
    evidence = {
        "scope": "Native Ladybird CookieJar candidate in the mobile browser window adapter",
        "tested_at": datetime.datetime.now().astimezone().isoformat(),
        "passed": True,
        "profile": "mobile-ladybird",
        "resolution": [1080, 2340],
        "browser_css_width": 360,
        "sdk_root_cnode_size_bits": 18,
        "sdk_max_num_nodes": 4,
        "checks": [
            "HTTPS Set-Cookie and document.cookie round trip",
            "same-origin credentialed external script receives matching cookies",
            "external script Set-Cookie is sent on the next same-origin navigation",
            "HttpOnly cookie is hidden from JavaScript but sent on HTTPS requests",
            "Blob URL creation, same-realm fetch and response text, then rejection after revocation",
            "mobile browser is launched from the phone home screen and URLs are entered through the browser address field",
            "final Blob URL page is visible in mobile scanout",
        ],
        "upstream_displaylist_candidate": display_list_candidate,
        "fixture_requests": {
            "/cookie-resource.js": ["server=visible", "script=written", "secret=hidden"],
            "/cookie-return.html": ["resource=returned", "server=visible", "script=written", "secret=hidden"],
        },
        "disposable_vm_uuid": state["uuid"],
        "disposable_fixture_deleted": True,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "artifacts": {
            "mobile_browser_elf_sha256": sha(COOKIE / "ladybird_mobile.elf"),
            "mobile_https_worker_elf_sha256": sha(COOKIE / "https-worker-mobile.elf"),
            "loader_sha256": state["loader_sha256"],
        },
        "limitations": [
            "Candidate remains opt-in and is not integrated in the normal mobile browser build.",
            "Cookies are session-only and capped at 64 entries; there is no encrypted persistence or cross-view notification.",
            "Credentialed cross-origin CORS requests require exact ACAO and ACAC true; cookie delivery also follows SameSite and Secure rules.",
            "This controlled fixture does not establish compatibility across public websites.",
            "The mobile runtime used the CNode-18/four-core disposable SDK overlay; the public phone SDK remains CNode-17.",
        ],
    }
    if display_list_candidate:
        evidence["checks"].append("upstream display-list renderer queued paint commands during the mobile HTTPS fixture")
    evidence_path = ROOT / "docs/ladybird-native-cookie-mobile-verification.json"
    evidence_path.write_text(json.dumps(evidence, indent=2) + "\n")
    desktop_evidence = json.loads((ROOT / "docs/ladybird-native-cookie-candidate-verification.json").read_text())
    profile_manifest_path = COOKIE / "build.json"
    profile_manifest = json.loads(profile_manifest_path.read_text())
    profile = profile_manifest["cookie_profile"]
    current_hashes = profile_manifest["artifacts"]
    desktop_is_current = (
        desktop_evidence.get("passed") is True
        and desktop_evidence.get("disposable_fixture_deleted") is True
        and desktop_evidence.get("artifacts", {}).get("libweb_probe.elf") == current_hashes.get("libweb_probe.elf")
        and desktop_evidence.get("artifacts", {}).get("ladybird_desktop.elf") == current_hashes.get("ladybird_desktop.elf")
    )
    profile["runtime_verified"] = desktop_is_current
    profile["mobile_runtime_verified"] = True
    profile["release_ready"] = False
    profile["runtime_verification"] = {
        "desktop_probe_passed": desktop_is_current,
        "mobile_window_passed": True,
        "mobile_vm_uuid": state["uuid"],
        "mobile_build_sha256": evidence["artifacts"]["mobile_browser_elf_sha256"],
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
    }
    profile_manifest_path.write_text(json.dumps(profile_manifest, indent=2) + "\n")
    print(f"PASS disposable mobile CookieJar browser; evidence: {evidence_path}")


if __name__ == "__main__":
    main()
