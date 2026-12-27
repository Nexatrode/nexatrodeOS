"""Protect first-burst receive capacity from all fresh ordinary offers."""

import hashlib
from pathlib import Path
import re
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-data-turn-v1"
RELEASE = PARENT.with_name("native-wlan-burst-grant-reserve-v1")
PARENT_SHA = "9948f5f4cdac4f0c0e8250a1859b43b9fb47c47f135c3cb01afe7b44bc324b99"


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
                 "finish-build.out", "tests.out", "verify-image.log", "wlan-data-turn-codegen.log"):
        (RELEASE / name).unlink(missing_ok=True)
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        path = RELEASE / name
        path.write_text(path.read_text().replace(PARENT.name, RELEASE.name))
    for name in ("verification.py", "source/tests/replay.rs", "source/tests/passive_panel.rs",
                 "source/rust/src/pixel_mpss_elf_publication_receipt.rs"):
        path = RELEASE / name
        path.write_text(replace(path.read_text(), "WLAN DATA WRITER TURN", "WLAN BURST GRANT RESERVE"))

    qmi = RELEASE / "source/rust/src/qcom_glink_qmi.rs"
    source = qmi.read_text()
    gate = re.search(r'(?m)^        (#\[cfg\(all\([^\n]+\)\)\])\n        // The peer can already select', source)[1]
    old_guard = f"        {gate}\n" + """        // The peer can already select a burst intent. Keep the final free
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
    source = replace(source, old_guard, "")
    insert = "    /// Queue a one-shot receive intent backed by a private 4096-byte slot.\n"
    helper = """    fn first_burst_owns_last_free_slot(&self) -> bool {
""" + f"        {gate}\n" + """        if self.post_ipa_burst_trace().is_some_and(|burst| {
            burst.state == 2 && burst.rx_packets == 0 && burst.available != 0
        }) {
            return self.receive[..RX_SLOTS]
                .iter()
                .filter(|rx| rx.state == RxState::Free)
                .take(2)
                .count() == 1;
        }
        false
    }

    fn can_offer_fresh_receive(&self) -> bool {
        self.receive[..RX_SLOTS].iter().any(|rx| rx.state == RxState::Free)
            && !self.first_burst_owns_last_free_slot()
    }

"""
    source = replace(source, insert, helper + insert)
    offer = """    pub fn offer_receive(&mut self, generation: u64) -> Result<u32, Error> {
        self.check(generation)?;
"""
    source = replace(source, offer, offer + """        if self.first_burst_owns_last_free_slot() {
            return Err(Error::WouldBlock);
        }
""")
    source = replace(source,
        "&& (reusable.is_some() || self.receive[..RX_SLOTS].iter().any(|rx| rx.state == RxState::Free));",
        "&& (reusable.is_some() || self.can_offer_fresh_receive());")
    source = replace(source,
        """        if available < self.receive_target()
            && self.receive[..RX_SLOTS].iter().any(|rx| rx.state == RxState::Free)
        {""", "        if available < self.receive_target() && self.can_offer_fresh_receive() {")
    # Prime's optional offer already treats WouldBlock as backpressure. The
    # return-driven retry must leave the negative ACK queued in this case.
    source = replace(source,
        """                        && self.receive[index].state == RxState::Free
                        && self.next_local_intent.checked_add(1).is_some()
                    {
                        let id = self.offer_receive(generation)?;""",
        """                        && self.receive[index].state == RxState::Free
                        && self.can_offer_fresh_receive()
                        && self.next_local_intent.checked_add(1).is_some()
                    {
                        let id = self.offer_receive(generation)?;""")
    marker = "    #[test]\n    fn routine_refill_can_use_extra_space_before_the_burst() {"
    source = replace(source, marker, """    #[test]
    fn fresh_peer_grant_cannot_take_first_burst_slot() {
        let mut session = session_with_free_slots(1);
        let next = session.next_local_intent;
        let mut request = [0; 8];
        glink_header(&mut request, 7, session.config.remote_channel, 108);
        assert!(matches!(session.ingest(1, &request),
            Ok(Event::ReceiveIntentRequest { granted: false })));
        assert_eq!(session.intent_request_ack, Some(false));
        assert_eq!(session.next_local_intent, next);
        assert_eq!(session.offer_receive(1), Err(Error::WouldBlock));
        assert!(session.receive[RX_SLOTS - 1].state == RxState::Free);
        session.admit_post_ipa_burst_rx(9, BASE, 32, 0).unwrap();
        assert_eq!(session.receive[RX_SLOTS - 1].id, BASE);
        session.receive[0] = Receive::empty();
        assert_eq!(session.offer_receive(1), Ok(next));

        let mut session = session_with_free_slots(2);
        assert!(matches!(session.ingest(1, &request),
            Ok(Event::ReceiveIntentRequest { granted: true })));
        assert!(session.receive[RX_SLOTS - 2].state == RxState::Advertising);
        assert!(session.receive[RX_SLOTS - 1].state == RxState::Free);
    }

""" + marker)
    qmi.write_text(source)
    audit = RELEASE / "verification.py"
    source = replace(audit.read_text(),
        "[('owner',1115),('irq',1172),('device-profile',366)]",
        "[('owner',1116),('irq',1173),('device-profile',367)]")
    audit.write_text(replace(source, "return [1115,1172,366]", "return [1116,1173,367]"))


if __name__ == "__main__":
    main()
