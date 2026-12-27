"""Hold startup repaint briefly after publishing the ELF reply."""

import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunfish-wlan-ack-phases"))
from prepare import ROOT, patch

import hashlib
import subprocess

PARENT = ROOT / ".wifi/releases/native-wlan-ack-phases-v1"
RELEASE = PARENT.with_name("native-wlan-post-elf-quiet-v1")
PARENT_SHA = "78e55a34bb8ebdb6b7d2e1755924e9160b3ab9bc81e81c89b6337619a152749d"


def main() -> None:
    if hashlib.sha256((PARENT / "fastboot.img").read_bytes()).hexdigest() != PARENT_SHA:
        raise RuntimeError("Unexpected parent image")
    if RELEASE.exists():
        raise FileExistsError(RELEASE)
    subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    for name in ("fastboot.img", "fastboot.sha256", "manifest.json", "native_startup_preflight.elf",
                 "finish-build.out", "tests.out", "verify-image.log"):
        (RELEASE / name).unlink(missing_ok=True)
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        path.write_text(path.read_text().replace(PARENT.name, RELEASE.name))
    for name in ("verification.py", "source/tests/replay.rs", "source/tests/passive_panel.rs",
                 "source/rust/src/pixel_mpss_elf_publication_receipt.rs"):
        patch(RELEASE / name, "WLAN ACK PHASES", "WLAN POST ELF QUIET")

    owner = RELEASE / "source/rust/src/qcom_modem_owner.rs"
    patch(owner, "        let loc_anchor = {", """        // A framebuffer flush can occupy the same service loop used for the
        // first post-ELF packets. Keep it clear for a bounded observation window.
        #[cfg(all(feature = "sunfish-wlan-elf-timing", feature = "sunfish-native-tftp-server-check"))]
        if self.tftp_wire_counts[2] == 0
            && let Some(published) = self.service_registry_trace.elf.and_then(|elf| elf.published)
            && let Some(budget) = hz.checked_mul(2)
            && now_ticks.wrapping_sub(published) < budget
        {
            return true;
        }
        let loc_anchor = {""")


if __name__ == "__main__":
    main()
