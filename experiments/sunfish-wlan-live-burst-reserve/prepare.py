"""Keep one RX slot for live burst intents, including after the first read."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-burst-grant-reserve-v1"
RELEASE = PARENT.with_name("native-wlan-live-burst-reserve-v1")
PARENT_SHA = "0fd04deda8d9144d3746ce00d26d6d98e22d9dffa2628a488d7aee86cafbe66a"


def replace(source: str, old: str, new: str) -> str:
    if source.count(old) != 1:
        raise RuntimeError(f"Expected one match for {old!r}")
    return source.replace(old, new, 1)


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
        path = RELEASE / name
        path.write_text(replace(path.read_text(), "WLAN BURST GRANT RESERVE", "WLAN LIVE BURST RESERVE"))

    qmi = RELEASE / "source/rust/src/qcom_glink_qmi.rs"
    source = qmi.read_text().replace("first_burst_owns_last_free_slot", "live_burst_owns_last_free_slot")
    source = replace(source, "            burst.state == 2 && burst.rx_packets == 0 && burst.available != 0",
        """            // A returned intent can become available again without a fresh grant.
            burst.state == 2
                && (burst.available != 0 || burst.pending_count != 0 || burst.attached_count != 0)""")
    source = replace(source, """        session.receive[0] = Receive::empty();
        session.maintain_receives(1).unwrap();
        assert!(session.receive[0].state == RxState::Advertising);
        assert_eq!(session.receive[0].id, next);""", """        // Model the first control record becoming pending for RX_DONE.
        let slot = RX_SLOTS - 1;
        session.receive[slot].state = RxState::Control;
        session.receive[slot].done_pending = true;
        session.detach_post_ipa_burst_control(slot);
        assert_eq!(session.post_ipa_burst_trace().unwrap().pending_count, 1);
        session.maintain_receives(1).unwrap();
        assert_eq!(session.next_local_intent, next);
        assert!(session.receive[slot].state == RxState::Free);
        session.admit_post_ipa_burst_rx(9, BASE + 1, 32, 0).unwrap();
        assert_eq!(session.receive[slot].id, BASE + 1);
        assert_eq!(session.post_ipa_burst_trace().unwrap().rx_packets, 2);

        session.receive[0] = Receive::empty();
        session.receive[1] = Receive::empty();
        session.maintain_receives(1).unwrap();
        assert!(session.receive[0].state == RxState::Advertising);
        assert_eq!(session.receive[0].id, next);
        assert!(session.receive[1].state == RxState::Free);""")
    source = replace(source, """        session.receive[0] = Receive::empty();
        assert_eq!(session.offer_receive(1), Ok(next));""", """        session.receive[0] = Receive::empty();
        assert_eq!(session.offer_receive(1), Err(Error::WouldBlock));
        session.receive[1] = Receive::empty();
        assert_eq!(session.offer_receive(1), Ok(next));""")
    source = replace(source, "routine_refill_leaves_first_burst_space_under_img0374_pressure",
                             "routine_refill_preserves_space_for_consecutive_burst_packets")
    qmi.write_text(source)


if __name__ == "__main__":
    main()
