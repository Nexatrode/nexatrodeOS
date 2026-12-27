"""Prepare the wide-write boot fix from the verified write-phases image."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT_NAME = "native-wlan-write-phases-v1"
NAME = "native-wlan-wide-boot-v1"
PARENT = ROOT / ".wifi/releases" / PARENT_NAME
RELEASE = PARENT.with_name(NAME)
PARENT_IMAGE = "143e032206ac15af7d44d52afc2dbc33a1dd89eaf94a40f57125f80e863b7d0b"
OLD_PANEL = "WLAN WRITE PHASES"
PANEL = "WLAN WIDE WRITE PHASES"


def replace_once(text: str, old: str, new: str) -> str:
    if text.count(old) != 1:
        raise RuntimeError(f"Expected one occurrence of {old!r}")
    return text.replace(old, new, 1)


def main() -> None:
    if hashlib.sha256((PARENT / "fastboot.img").read_bytes()).hexdigest() != PARENT_IMAGE:
        raise RuntimeError("Unexpected parent image")
    if RELEASE.exists():
        raise FileExistsError(RELEASE)
    subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    for name in ("fastboot.img", "fastboot.sha256", "manifest.json", "native_startup_preflight.elf",
                 "finish-build.out", "tests.out", "verify-image.log"):
        (RELEASE / name).unlink(missing_ok=True)
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        path.write_text(path.read_text().replace(PARENT_NAME, NAME))
    for name in ("verification.py", "source/tests/replay.rs", "source/tests/passive_panel.rs",
                 "source/rust/src/pixel_mpss_elf_publication_receipt.rs"):
        path = RELEASE / name
        path.write_text(replace_once(path.read_text(), OLD_PANEL, PANEL))

    runtime = RELEASE / "source/rust/src/pixel_mpss_runtime.rs"
    text = runtime.read_text()
    enable = "        personal_os_rust_server::qcom_glink_qmi::set_wide_tftp_records(true);\n"
    text = replace_once(text, enable, "")
    # Both startup paths activate services before the first owner service pass.
    gate = "            return Err(0x40);\n        };\n"
    runtime.write_text(replace_once(text, gate, gate + enable))


if __name__ == "__main__":
    main()
