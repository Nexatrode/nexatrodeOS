#!/usr/bin/env python3
"""Run the opt-in native CookieJar candidate in a blank-data desktop UTM VM."""
import argparse
import datetime
import importlib.util
import json
import os
import subprocess
import sys
import zoneinfo
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
OUT = ROOT / "build/ladybird-native-cookie-profile"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--template", type=Path, required=True)
    args = parser.parse_args()

    subprocess.run([sys.executable, str(HERE / "cookie_profile.py")], check=True)
    manifest = json.loads((OUT / "build.json").read_text())
    assert manifest["cookie_profile"]["runtime_verified"] is False
    utm_module = ROOT / "experiments/ladybird-native-sites/utm.py"
    spec = importlib.util.spec_from_file_location("ladybird_cookie_utm_runtime", utm_module)
    runtime = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(runtime)
    old_environment = os.environ.get("LADYBIRD_SITE_COOKIE_ONLY")
    old_argv = sys.argv
    try:
        os.environ["LADYBIRD_SITE_COOKIE_ONLY"] = "1"
        sys.argv = [str(utm_module), "--template", str(args.template), "--stage", str(OUT), "--boots", "1", "--qmp-only"]
        runtime.main()
    finally:
        sys.argv = old_argv
        if old_environment is None:
            os.environ.pop("LADYBIRD_SITE_COOKIE_ONLY", None)
        else:
            os.environ["LADYBIRD_SITE_COOKIE_ONLY"] = old_environment

    validation = json.loads((OUT / "validation.json").read_text())
    assert validation.get("passed") and validation.get("disposable_fixture_deleted")
    interaction = json.loads((OUT / "boot-1-cookie-interaction.json").read_text())
    manifest["cookie_profile"]["runtime_verified"] = True
    manifest["cookie_profile"]["runtime_test"] = {
        "result": "passed",
        "profile": "shared native-sites probe ELF in a desktop-size UTM fixture",
        "checks": interaction["checks"],
        "resource_request_cookie_header": interaction["resource_request_cookie_header"],
        "navigation_request_cookie_header": interaction["navigation_request_cookie_header"],
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "disposable_fixture_deleted": True,
    }
    (OUT / "build.json").write_text(json.dumps(manifest, indent=2) + "\n")
    verification = {
        "scope": "Isolated native-sites CookieJar candidate; shared probe ELF runtime in a 1600x1000 desktop-size UTM fixture",
        "tested_at": datetime.datetime.now(zoneinfo.ZoneInfo("America/Chicago")).isoformat(),
        "passed": True,
        "boots": 1,
        "resolution": manifest["resolution"],
        "scale": manifest["scale"],
        "checks": interaction["checks"],
        "resource_request_cookie_header": interaction["resource_request_cookie_header"],
        "navigation_request_cookie_header": interaction["navigation_request_cookie_header"],
        "limitations": [
            "Session-only in-memory jar; no persistence or cross-view notification",
            "Same-origin and CORS-approved credentialed HTTPS requests receive SameSite-eligible cookies; wildcard ACAO and missing ACAC responses are rejected by upstream Fetch",
            "Not integrated into the normal native-sites build and not release-ready",
            "Desktop and mobile window ELFs compile and link but were not runtime-tested by this probe ELF run",
        ],
        "saved_data_used": False,
        "regular_vm_touched": False,
        "pixel_wifi_touched": False,
        "disposable_fixture_deleted": True,
        "disposable_vm_uuid": validation["uuid"],
        "artifacts": {
            "libweb_probe.elf": manifest["artifacts"]["libweb_probe.elf"],
            **{
                name: manifest["artifacts"][name]
                for name in ("ladybird_desktop.elf", "ladybird_mobile.elf", "loader.img")
            },
        },
    }
    (ROOT / "docs/ladybird-native-cookie-candidate-verification.json").write_text(
        json.dumps(verification, indent=2) + "\n"
    )
    print("PASS native CookieJar API and HTTPS navigation checks in disposable UTM")


if __name__ == "__main__":
    main()
