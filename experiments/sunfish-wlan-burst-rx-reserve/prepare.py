"""Reserve one receive slot for the first already advertised IPA burst packet."""

import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-wide-notify-v1"
RELEASE = PARENT.with_name("native-wlan-burst-rx-reserve-v1")
PARENT_SHA = "49f464227b901b9ed47c2852f1086c0aa7289ee23e05a5fbd63a45160739646f"


def patch(path: Path, old: str, new: str) -> None:
    source = path.read_text()
    if source.count(old) != 1:
        raise RuntimeError(f"{path.name}: expected one match for {old!r}")
    path.write_text(source.replace(old, new, 1))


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
        patch(RELEASE / name, "WLAN WIDE NOTIFY COSTS", "WLAN BURST RX RESERVE")

    verification = RELEASE / "verification.py"
    patch(verification, "[('owner',1113),('irq',1170),('device-profile',364)]",
          "[('owner',1115),('irq',1172),('device-profile',366)]")
    patch(verification, "return [1113,1170,364]", "return [1115,1172,366]")
    src = RELEASE / "source/rust/src"
    qmi = src / "qcom_glink_qmi.rs"
    source = qmi.read_text()
    # Use the same feature combination as the burst admission path.
    gate = re.search(r'(?m)^        (#\[cfg\(all\([^\n]+\)\)\])\n        self\.admit_post_ipa_burst_rx', source)[1]
    start = "    fn maintain_receives(&mut self, generation: u64) -> Result<(), Error> {\n"
    reserve = """        // The peer can already select a burst intent. Keep the final free
        // slot available until the first burst record attaches to a slot.
        if self.post_ipa_burst_trace().is_some_and(|burst| {
            burst.state == 2 && burst.rx_packets == 0 && burst.available != 0
        }) && self.receive[..RX_SLOTS]
            .iter()
            .filter(|rx| rx.state == RxState::Free)
            .take(2)
            .count() == 1
        {
            return Ok(());
        }
"""
    patch(qmi, start, start + f"        {gate}\n" + reserve)
    test = Path(__file__).resolve().with_name("rx_reserve_cases.rs").read_text()
    with qmi.open("a") as output:
        output.write(f"\n#[cfg(test)]\n{gate}\n{test}")


if __name__ == "__main__":
    main()
