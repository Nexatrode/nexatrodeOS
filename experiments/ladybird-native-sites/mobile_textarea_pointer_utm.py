#!/usr/bin/env python3
"""Verify native Ladybird mobile textarea pointer or Unicode text input."""
import hashlib
import json
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "build/mobile-browser/ladybird-mobile-current-20261218-effects"
SITE = ROOT / "build/ladybird-native-sites"
TEMPLATE_SOURCE = ROOT / "build/mobile-browser/ladybird-inline-style-candidate/Mobile-Browser-648046B4.utm/config.plist"
SDK = ROOT / "build/mobile-browser/ladybird-sdk-cnode18-4e/microkit/release/microkit-sdk-2.3.1"
sys.path.insert(0, str(ROOT / "tests"))


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    full_suite_only = "--full-suite" in sys.argv
    if full_suite_only:
        sys.argv.remove("--full-suite")
    unicode_only = "--unicode-only" in sys.argv
    blend_only = "--blend-only" in sys.argv
    inline_style_only = "--inline-style-only" in sys.argv
    fetch_api_only = "--fetch-api-only" in sys.argv
    pointer_capture_only = "--pointer-capture-only" in sys.argv
    select_only = "--select-only" in sys.argv
    number_only = "--number-only" in sys.argv
    range_only = "--range-only" in sys.argv
    toggle_only = "--toggle-only" in sys.argv
    shadow_only = "--declarative-shadow-only" in sys.argv
    custom_elements_only = "--custom-elements-only" in sys.argv
    get_form_only = "--get-form-only" in sys.argv
    for option in ("--unicode-only", "--blend-only", "--inline-style-only", "--fetch-api-only", "--pointer-capture-only", "--select-only", "--number-only", "--range-only", "--toggle-only", "--declarative-shadow-only", "--custom-elements-only", "--get-form-only"):
        if option in sys.argv:
            sys.argv.remove(option)
    if sum((full_suite_only, unicode_only, blend_only, inline_style_only, fetch_api_only, pointer_capture_only, select_only, number_only, range_only, toggle_only, shadow_only, custom_elements_only, get_form_only)) > 1:
        raise SystemExit("choose one focused mobile Ladybird probe")
    probe = "wasm" if os.getenv("LADYBIRD_MOBILE_WASM_ONLY") else "full-suite" if full_suite_only else "get-form" if get_form_only else "unicode-text" if unicode_only else "displaylist-blend" if blend_only else "inline-style" if inline_style_only else "fetch-api" if fetch_api_only else "pointer-capture" if pointer_capture_only else "select-controls" if select_only else "number-controls" if number_only else "range-controls" if range_only else "toggle-controls" if toggle_only else "declarative-shadow" if shadow_only else "custom-elements" if custom_elements_only else "textarea-pointer"
    stage = ROOT / f"build/mobile-browser/ladybird-mobile-{probe}"
    if not BASE.is_dir() or not TEMPLATE_SOURCE.is_file():
        raise SystemExit("missing current Ladybird mobile base image or all-app UTM template")
    if not (SITE / "ladybird_mobile.elf").is_file() or not (SITE / "https-worker-mobile.elf").is_file():
        raise SystemExit("build and compose the current native-sites desktop/mobile ELFs first")
    if not (SDK / "bin/microkit").is_file():
        raise SystemExit(f"missing disposable CNode-18 phone SDK overlay: {SDK}")
    if stage.exists():
        previous = stage / "session.json"
        state = json.loads(previous.read_text()) if previous.is_file() else {}
        bundle = Path(state.get("bundle", "/missing"))
        if state.get("disposable_fixture_deleted") is not True or bundle.exists():
            raise SystemExit(f"refusing to replace an unverified or live candidate stage: {stage}")
        shutil.rmtree(stage)

    shutil.copytree(BASE, stage, copy_function=os.link)
    shutil.rmtree(stage / "interaction", ignore_errors=True)
    test_ui = os.environ.get("LADYBIRD_MOBILE_TEST_UI_ELF")
    if unicode_only:
        if not test_ui or not Path(test_ui).is_file():
            raise SystemExit("Unicode UTM probe requires LADYBIRD_MOBILE_TEST_UI_ELF built with mobile-browser-test")
        shutil.copyfile(test_ui, stage / "slint_notes_utm.elf")
    elif pointer_capture_only and test_ui:
        if not Path(test_ui).is_file():
            raise SystemExit("pointer-capture UTM probe received a missing LADYBIRD_MOBILE_TEST_UI_ELF")
        shutil.copyfile(test_ui, stage / "slint_notes_utm.elf")
    for name in ("browser.elf", "https-worker.elf", "loader.img", "report.txt", "session.json"):
        (stage / name).unlink(missing_ok=True)
    shutil.copyfile(SITE / "ladybird_mobile.elf", stage / "browser.elf")
    shutil.copyfile(SITE / "https-worker-mobile.elf", stage / "https-worker.elf")

    manifest = json.loads((BASE / "build.json").read_text())
    manifest["artifacts"]["browser.elf"] = sha(stage / "browser.elf")
    manifest["artifacts"]["https-worker.elf"] = sha(stage / "https-worker.elf")
    if unicode_only or (pointer_capture_only and test_ui):
        manifest["artifacts"]["slint_notes_utm.elf"] = sha(stage / "slint_notes_utm.elf")
    manifest["artifacts"].pop("loader.img", None)
    manifest["native_sites_build_manifest_sha256"] = sha(SITE / "build.json")
    native_sites_manifest = json.loads((SITE / "build.json").read_text())
    manifest["native_wasm_candidate"] = bool(native_sites_manifest.get("native_webassembly_candidate"))
    if os.getenv("LADYBIRD_MOBILE_WASM_ONLY") and not manifest["native_wasm_candidate"]:
        raise SystemExit("native-sites manifest does not include upstream WebAssembly")
    manifest["native_sites_browser_sha256"] = sha(SITE / "ladybird_mobile.elf")
    manifest["native_sites_https_worker_sha256"] = sha(SITE / "https-worker-mobile.elf")
    tracked = (
        Path(__file__),
        ROOT / "experiments/ladybird-native-sites/prepare.py",
        ROOT / "experiments/ladybird-native-sites/build.py",
        ROOT / "experiments/ladybird-native-sites/compose.py",
        ROOT / "experiments/ladybird-native-sites/forms.inc",
        ROOT / "experiments/ladybird-native-sites/mobile_input_bridge.h",
        ROOT / "experiments/ladybird-native-sites/painter.cpp",
        ROOT / "experiments/ladybird-native-sites/fixture_server.py",
        ROOT / "experiments/ladybird-native-sites/layout_host.cpp",
        ROOT / "experiments/ladybird-native-sites/raster.c",
        ROOT / "experiments/ladybird-native-sites/native_css.cpp",
        ROOT / "experiments/ladybird-native-sites/flex_profile.py",
        ROOT / "experiments/ladybird-native-sites/inline_style_profile.py",
        ROOT / "experiments/slint-notes/src/mobile_browser_utm.rs",
        ROOT / "tests/mobile_browser_utm.py",
        ROOT / "tests/mobile_ladybird_input.py",
    )
    manifest["sources"] = {str(path.relative_to(ROOT)): sha(path) for path in tracked}
    os.environ["MICROKIT_SDK"] = str(SDK)
    subprocess.run(
        [str(SDK / "bin/microkit"), "mobile.system", "--board", "qemu_virt_aarch64_el1", "--config", "smp-debug", "--search-path", str(stage), "-o", "loader.img", "-r", "report.txt"],
        cwd=stage,
        check=True,
    )
    manifest["loader_sha256"] = sha(stage / "loader.img")
    manifest["artifacts"]["loader.img"] = manifest["loader_sha256"]
    (stage / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")

    template = ROOT / f"build/mobile-browser/ladybird-mobile-{probe}-template.plist"
    config = plistlib.loads(TEMPLATE_SOURCE.read_bytes())
    config["QEMU"]["AdditionalArguments"] = [
        arg for arg in config["QEMU"]["AdditionalArguments"]
        if not arg.startswith(("-serial", "-qmp", "-spice agent-mouse=off"))
    ]
    template.write_bytes(plistlib.dumps(config))

    import mobile_browser_utm as runner

    original_stage = runner.stage

    def verify_candidate(path):
        path = Path(path).resolve()
        current = json.loads((path / "build.json").read_text())
        assert path == stage.resolve() and current.get("saved_data_used") is False
        assert current.get("ladybird") and current.get("profile") == "mobile-ladybird"
        assert sha(path / "browser.elf") == current["native_sites_browser_sha256"]
        assert sha(path / "https-worker.elf") == current["native_sites_https_worker_sha256"]
        assert sha(path / "loader.img") == current["loader_sha256"]
        return path, current

    runner.stage = verify_candidate
    flag = "LADYBIRD_MOBILE_WASM_ONLY" if os.getenv("LADYBIRD_MOBILE_WASM_ONLY") else None if full_suite_only else "LADYBIRD_MOBILE_GET_FORM_ONLY" if get_form_only else "LADYBIRD_MOBILE_UNICODE_TEXT_ONLY" if unicode_only else "LADYBIRD_MOBILE_BLEND_ONLY" if blend_only else "LADYBIRD_MOBILE_INLINE_STYLE_ONLY" if inline_style_only else "LADYBIRD_MOBILE_FETCH_API_ONLY" if fetch_api_only else "LADYBIRD_MOBILE_POINTER_CAPTURE_ONLY" if pointer_capture_only else "LADYBIRD_MOBILE_SELECT_CONTROLS_ONLY" if select_only else "LADYBIRD_MOBILE_NUMBER_CONTROLS_ONLY" if number_only else "LADYBIRD_MOBILE_RANGE_CONTROLS_ONLY" if range_only else "LADYBIRD_MOBILE_TOGGLE_CONTROLS_ONLY" if toggle_only else "LADYBIRD_MOBILE_DECLARATIVE_SHADOW_ONLY" if shadow_only else "LADYBIRD_MOBILE_CUSTOM_ELEMENTS_ONLY" if custom_elements_only else "LADYBIRD_MOBILE_TEXTAREA_POINTER_ONLY"
    old_flag = os.environ.get(flag) if flag else None
    blend_route_flag = "LADYBIRD_SITE_DISPLAYLIST_GRADIENT_CANDIDATE"
    old_blend_route_flag = os.environ.get(blend_route_flag)
    try:
        runner.main.__globals__["__name__"] = "__main__"
        if flag:
            os.environ[flag] = "1"
        if blend_only:
            os.environ[blend_route_flag] = "1"
        sys.argv = [str(ROOT / "tests/mobile_browser_utm.py"), "--guest", str(stage), "--template", str(template), "--qmp-only"]
        if full_suite_only:
            sys.argv.append("--full-suite")
        runner.main()
    finally:
        runner.stage = original_stage
        template.unlink(missing_ok=True)
        if not flag:
            pass
        elif old_flag is None:
            os.environ.pop(flag, None)
        else:
            os.environ[flag] = old_flag
        if old_blend_route_flag is None:
            os.environ.pop(blend_route_flag, None)
        else:
            os.environ[blend_route_flag] = old_blend_route_flag

    state = json.loads((stage / "session.json").read_text())
    interaction = json.loads((stage / "interaction/validation.json").read_text())
    assert state.get("test_passed") and state.get("disposable_fixture_deleted")
    assert interaction.get("passed")
    wasm_only = bool(os.getenv("LADYBIRD_MOBILE_WASM_ONLY"))
    if not full_suite_only and not get_form_only and not unicode_only and not wasm_only and not blend_only and not inline_style_only and not fetch_api_only and not pointer_capture_only and not select_only and not number_only and not range_only and not toggle_only:
        assert 0 < interaction["caret_index_utf16"] < 20
    bundle = Path(state["bundle"])
    assert not bundle.exists()

    evidence = {
        "scope": "Native Ladybird mobile upstream WebAssembly interpreter and WebIDL API" if wasm_only else "Native Ladybird mobile launcher, apps, input, navigation and recovery full suite" if full_suite_only else "Native Ladybird mobile HTTPS GET form submission" if get_form_only else "Native Ladybird phone Unicode text entry" if unicode_only else "Native Ladybird phone separable display-list blending" if blend_only else "Native Ladybird phone inline custom-property resolution and CSSOM mutation" if inline_style_only else "Native Ladybird mobile Fetch/CORS and cross-origin subresource policy" if fetch_api_only else "Native Ladybird mobile pointer capture" if pointer_capture_only else "Native Ladybird mobile select controls" if select_only else "Native Ladybird mobile number controls" if number_only else "Native Ladybird mobile range controls" if range_only else "Native Ladybird mobile checkbox and radio controls" if toggle_only else "Native Ladybird phone textarea pointer caret",
        "passed": True,
        "platform": "mobile UTM, 1080x2340",
        "browser_css_width": 360,
        "disposable_vm_uuid": state["uuid"],
        "disposable_fixture_deleted": True,
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        **({"validation": interaction} if full_suite_only or get_form_only or wasm_only else {}),
        **({"input": interaction["input"], "utf16_length": interaction["utf16_length"]} if unicode_only else {"caret_index_utf16": interaction["caret_index_utf16"], "text_length_utf16": interaction["text_length_utf16"]} if not full_suite_only and not get_form_only and not wasm_only and not blend_only and not inline_style_only and not fetch_api_only and not pointer_capture_only and not select_only and not number_only and not range_only and not toggle_only else {}),
        **(interaction if blend_only else {}),
        "loader_sha256": state["loader_sha256"],
        "native_sites_build_manifest_sha256": sha(SITE / "build.json"),
        **({"test_ui_sha256": sha(stage / "slint_notes_utm.elf"), "test_trigger": "F12 invokes the shared mobile soft-keyboard text-scalar enqueue helper"} if unicode_only else {"test_ui_sha256": sha(stage / "slint_notes_utm.elf"), "test_trigger": "mobile UI forwards absolute contact movements to Ladybird as pointer events while preserving scroll gestures"} if pointer_capture_only and test_ui else {}),
        "checks": interaction["checks"],
        "limitations": ["This verifies simple i32 modules, a JavaScript host-function import, trapped infinite loops, invalid-module errors, asynchronous APIs, a 1 Mi instruction budget per invocation, a 16 MiB per-memory ceiling, and a 16 MiB process-wide memory budget across allocation and growth. CPU use across repeated calls, JIT, WASI, threads, non-function imports and broad WebAssembly conformance remain unverified or out of scope."] if wasm_only else ["This verifies a native HTTPS GET form on the disposable phone profile only; broad HTML form conformance remains incomplete."] if get_form_only else ["The Unicode probe validates queued committed text; a general IME/composition UI and clipboard integration remain open."] if unicode_only else ["The bounded raster handles CSS separable blend modes through exclusion and bounded color-filter chains; non-separable blend modes, non-color filters and masks still use fallback."] if blend_only else ["This verifies custom-property width/color resolution in the focused phone fixture only; it does not establish broad CSS compatibility."] if inline_style_only else ["This controlled fixture differs by HTTPS port but shares a hostname, so host-scoped cookies are expected; arbitrary origins and broad web compatibility remain outside scope."] if fetch_api_only else ["This verifies the native touch pointer-capture route on the disposable mobile profile only; broader Pointer Events compatibility remains incomplete."] if pointer_capture_only else ["This verifies a bounded single/multiple select interaction path on mobile; other HTML input types and broad form conformance remain incomplete."] if select_only else ["This verifies bounded number input step, bounds and trusted keyboard events on the mobile profile; other input types and broad form conformance remain incomplete."] if number_only else ["This verifies a bounded range control path; date/time/color/file inputs and broad form conformance remain incomplete."] if range_only else ["This verifies checkbox/radio checkedness and trusted user activation on the mobile profile; broader form conformance remains incomplete."] if toggle_only else ["This proves native touch caret placement on the disposable phone profile; IME/composition and clipboard integration remain open."],
    }
    output = ROOT / ("docs/ladybird-native-mobile-wasm-verification.json" if os.getenv("LADYBIRD_MOBILE_WASM_ONLY") else "docs/ladybird-native-mobile-full-suite-verification.json" if full_suite_only else "docs/ladybird-native-mobile-get-form-verification.json" if get_form_only else "docs/ladybird-native-mobile-unicode-text-verification.json" if unicode_only else "docs/ladybird-native-mobile-blend-verification.json" if blend_only else "docs/ladybird-native-mobile-inline-style-verification.json" if inline_style_only else "docs/ladybird-native-mobile-fetch-cors-verification.json" if fetch_api_only else "docs/ladybird-native-mobile-pointer-capture-verification.json" if pointer_capture_only else "docs/ladybird-native-mobile-select-controls-verification.json" if select_only else "docs/ladybird-native-mobile-number-controls-verification.json" if number_only else "docs/ladybird-native-mobile-range-controls-verification.json" if range_only else "docs/ladybird-native-mobile-toggle-controls-verification.json" if toggle_only else "docs/ladybird-native-mobile-pointer-caret-verification.json")
    output.write_text(json.dumps(evidence, indent=2) + "\n")
    shutil.rmtree(stage)
    print(f"PASS disposable mobile {probe}; evidence: {output}", flush=True)


if __name__ == "__main__":
    main()
