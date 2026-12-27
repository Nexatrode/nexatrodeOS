"""Send a firmware TFTP reply as one GLINK data record instead of 16 fragments."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/sunfish-wlan-tftp-ack-repeat"))
from prepare import own, patch, sha  # noqa: E402

PARENT = ROOT / ".wifi/releases/native-wlan-cap-detail-v1"
RELEASE = ROOT / ".wifi/releases/native-wlan-tftp-wide-v1"
PARENT_FASTBOOT = (PARENT / "fastboot.sha256").read_text().split()[0] if (PARENT / "fastboot.sha256").exists() else ""
OLD_NAME = "native-wlan-cap-detail-v1"
NEW_NAME = "native-wlan-tftp-wide-v1"
OLD_TITLE = "WLAN CAP DETAIL"
NEW_TITLE = "WLAN TFTP WIDE"
SRC = RELEASE / "source/rust/src"

CONST_OLD = '''pub const MAX_TX_RECORD_BYTES: usize = 16 + TX_CHUNK_BYTES;
'''
CONST_NEW = CONST_OLD + '''/// A TFTP reply (at most one 4096-byte QRTR datagram) can be written as one
/// GLINK data record. Every write costs tens of milliseconds of domain
/// validation, so sixteen 256-byte fragments per firmware block took over
/// 0.7 s. The native runtime switches this on; host tests keep 256 unless a
/// test asks for wide records.
pub const TFTP_CHUNK_BYTES: usize = 4096;
pub const MAX_PUBLISH_RECORD_BYTES: usize = 16 + TFTP_CHUNK_BYTES;
static TFTP_CHUNK_LIMIT: core::sync::atomic::AtomicUsize = core::sync::atomic::AtomicUsize::new(TX_CHUNK_BYTES);
/// Select one-record (`true`) or 256-byte-fragment (`false`) TFTP replies.
pub fn set_wide_tftp_records(wide: bool) {
    TFTP_CHUNK_LIMIT.store(if wide { TFTP_CHUNK_BYTES } else { TX_CHUNK_BYTES }, core::sync::atomic::Ordering::Relaxed);
}
'''
RECORD_OLD = "        let mut record = [0u8; MAX_TX_RECORD_BYTES];\n        #[cfg(feature = \"sunfish-ipa-init-tx-trace\")]\n        let init_target"
RECORD_NEW = "        let mut record = [0u8; MAX_PUBLISH_RECORD_BYTES];\n        #[cfg(feature = \"sunfish-ipa-init-tx-trace\")]\n        let init_target"
CHUNK_OLD = "            let chunk = (tx.len - tx.sent).min(TX_CHUNK_BYTES);\n            let remaining = tx.len - tx.sent - chunk;"
CHUNK_NEW = ("            let limit = if matches!(tx.kind, TxKind::TftpReply { .. }) { TFTP_CHUNK_LIMIT.load(core::sync::atomic::Ordering::Relaxed) } else { TX_CHUNK_BYTES };\n"
             "            let chunk = (tx.len - tx.sent).min(limit);\n            let remaining = tx.len - tx.sent - chunk;")
FIFO_OLD = "record.len() > core::MAX_TX_RECORD_BYTES {\n            return Err(Error::InvalidRecord);"
FIFO_NEW = "record.len() > core::MAX_PUBLISH_RECORD_BYTES {\n            return Err(Error::InvalidRecord);"
CHECK_OLD = "        let mut check = [0; core::MAX_TX_RECORD_BYTES];\n        self.io.read_tx(at, &mut check[..first])?;"
CHECK_NEW = "        let mut check = [0; core::MAX_PUBLISH_RECORD_BYTES];\n        self.io.read_tx(at, &mut check[..first])?;"

RUNTIME_OLD = """        owner.set_rmtfs_event_clock(counter);
        self.stage = Some(Stage::Services(owner));
        self.activate_services(state)?;"""
RUNTIME_NEW = """        personal_os_rust_server::qcom_glink_qmi::set_wide_tftp_records(true);
        owner.set_rmtfs_event_clock(counter);
        self.stage = Some(Stage::Services(owner));
        self.activate_services(state)?;"""

SESSION_TEST = '''
#[cfg(feature = "sunfish-glink-tftp-fairness-experiment")]
#[test]
fn wide_firmware_tftp_reply_is_one_data_record() {
    use qcom_glink_qmi::TftpReplyRoute;
    use qcom_qmi_router::Address;
    struct Narrow;
    impl Drop for Narrow { fn drop(&mut self) { qcom_glink_qmi::set_wide_tftp_records(false); } }
    qcom_glink_qmi::set_wide_tftp_records(true);
    let _restore = Narrow;
    let mut s = session();
    s.prepare_service_available(1, Service::HeapMemory).unwrap();
    s.prepare_tftp_server(1, 0x5000).unwrap(); s.start_control(1).unwrap();
    s.ingest(1, &intents(&[(7, 4096), (8, 4096), (9, 4096)])).unwrap();
    let hello = offer(&mut s);
    assert!(matches!(s.ingest(1, &data(9, hello, &qrtr_control(2, [0; 4]), 0)), Ok(Event::QrtrControl(_))));
    for _ in 0..3 {
        let (Published::Data { remote_intent, .. }, _) = publish_until_data(&mut s) else { panic!("control data expected") };
        s.ingest(1, &control(14, remote_intent)).unwrap();
    }
    let mut block = vec![0, 3, 0, 1];
    block.extend((0..4060u32).map(|i| (i % 251) as u8));
    let route = TftpReplyRoute { source: Address { node: 1, port: 0x5100 }, destination: Address { node: 0, port: 0x56 } };
    s.queue_tftp_response(1, route, &block).unwrap();
    let (event, frame) = publish_until_data(&mut s);
    assert!(matches!(event, Published::Data { last_fragment: true, .. }));
    assert_eq!(frame[0], 9);
    assert_eq!(word(&frame, 8) as usize, 32 + block.len());
    assert_eq!(word(&frame, 12), 0);
    assert_eq!(&frame[16 + 32..16 + 32 + block.len()], &block[..]);
}
'''

OWNER_TEST = '''
#[cfg(all(feature = "sunfish-tftp-wlan-mux", feature = "sunfish-wlan-elf-timing"))]
#[test]
fn wide_firmware_data_block_is_one_glink_record_through_the_fifo() {
    use qcom_qrtr_tftp::{AuthorizedWlanImage, Server};
    use qcom_modem_owner::TftpServiceProgress;
    struct Narrow;
    impl Drop for Narrow { fn drop(&mut self) { qcom_glink_qmi::set_wide_tftp_records(false); } }
    qcom_glink_qmi::set_wide_tftp_records(true);
    let _restore = Narrow;
    let (peer, mut owner) = owner();
    owner.prepare_tftp_server(0x5000).unwrap(); owner.start_control().unwrap();
    let mut intents = control(5, 2, 8);
    for id in 0u32..8 { intents.extend(4096u32.to_le_bytes()); intents.extend(id.to_le_bytes()); }
    peer.push(&intents); let mut irqs = Irqs::default();
    owner.notified(8, &mut irqs).unwrap(); peer.take_tx();
    owner_control_peer_hello(&peer, &mut owner, &mut irqs); take_owner_datagrams(&peer, &mut owner, &mut irqs);
    let image: Vec<u8> = (0..9000u32).map(|i| (i * 7) as u8).collect();
    let mut firmware = Server::new_bounded(1, 0, 0x5000, 0x5100, 0x51ff, &[],
        AuthorizedWlanImage::test_fixture(&image)).unwrap();
    let mut check = qcom_tftp_server_check::ServerCheck::new();
    let rrq = tftp_rrq(b"/readonly/firmware/image/wlanmdsp.mbn", &[(b"blksize", b"4060")]);
    let receive = owner.offer_receive().unwrap(); owner.notified(8, &mut irqs).unwrap(); peer.take_tx();
    let mut packet = tftp_qrtr(&rrq, 0x6000, 0x5000); packet[16..20].copy_from_slice(&0u32.to_le_bytes());
    peer.push(&data(receive, &packet)); owner.notified(1, &mut irqs).unwrap();
    assert_eq!(owner.service_combined_tftp_step(&mut check, &mut firmware, &mut irqs), Ok(TftpServiceProgress::ResponseQueued));
    owner.notified(8, &mut irqs).unwrap();
    take_owner_datagrams(&peer, &mut owner, &mut irqs);
    for block in 0..2u16 {
        let continued = owner.wlan_tftp_burst()[0] & 0xffff;
        let receive = owner.offer_receive().unwrap(); owner.notified(8, &mut irqs).unwrap(); peer.take_tx();
        let [hi, lo] = block.to_be_bytes();
        let mut packet = tftp_qrtr(&[0, 4, hi, lo], 0x6000, 0x5100); packet[16..20].copy_from_slice(&0u32.to_le_bytes());
        peer.push(&data(receive, &packet));
        owner.notified(1, &mut irqs).unwrap();
        assert_eq!(owner.service_combined_tftp_step(&mut check, &mut firmware, &mut irqs), Ok(TftpServiceProgress::ResponseQueued));
        owner.notified(8, &mut irqs).unwrap();
        let records = peer.take_tx();
        let packets = owner_complete_datagrams(&records);
        acknowledge_outgoing_glink(&peer, &mut owner, &mut irqs, &records);
        let pkt = packets.iter().find(|p| owner_word(p, 12) == 0x5100 && owner_word(p, 28) == 0x6000).unwrap();
        let bytes = owner_word(pkt, 20) as usize;
        assert_eq!(bytes, 4 + 4060);
        assert_eq!(&pkt[32..36], &[0, 3, 0, block as u8 + 1]);
        let start = usize::from(block) * 4060;
        assert_eq!(&pkt[36..32 + bytes], &image[start..start + 4060]);
        assert_eq!(owner.wlan_tftp_burst()[0] & 0xffff, continued, "one record needs no continuation fragments");
    }
}
'''


def main() -> None:
    assert PARENT_FASTBOOT and sha(PARENT / "fastboot.img") == PARENT_FASTBOOT
    if not RELEASE.exists():
        subprocess.run(["cp", "-cR", str(PARENT), str(RELEASE)], check=True)
    elif (RELEASE / "manifest.json").exists():
        raise RuntimeError("refusing to overwrite a sealed candidate")
    for name in ("target-only.sh", "pack-final.sh", "tests.sh"):
        patch(RELEASE / name, OLD_NAME, NEW_NAME, None)
    for stale in ("fastboot.sha256", "fastboot.img", "native_startup_preflight.elf", "host-final.log"):
        path = RELEASE / stale
        if path.is_symlink() or path.exists():
            path.unlink()
    for relative in (
        "source/rust/src/pixel_mpss_elf_publication_receipt.rs",
        "source/tests/replay.rs",
        "source/tests/passive_panel.rs",
        "verification.py",
    ):
        patch(RELEASE / relative, OLD_TITLE, NEW_TITLE, None)
    patch(SRC / "qcom_glink_qmi.rs", CONST_OLD, CONST_NEW)
    patch(SRC / "qcom_glink_qmi.rs", RECORD_OLD, RECORD_NEW)
    patch(SRC / "qcom_glink_qmi.rs", CHUNK_OLD, CHUNK_NEW)
    patch(SRC / "qcom_glink_fifo.rs", FIFO_OLD, FIFO_NEW)
    patch(SRC / "qcom_glink_fifo.rs", CHECK_OLD, CHECK_NEW)
    patch(SRC / "pixel_mpss_runtime.rs", RUNTIME_OLD, RUNTIME_NEW)
    glink = RELEASE / "source/tests/sunfish_glink_qmi_test.rs"
    owner_tests = RELEASE / "source/tests/sunfish_modem_owner_test.rs"
    for path, test, name in ((glink, SESSION_TEST, "wide_firmware_tftp_reply_is_one_data_record"),
                             (owner_tests, OWNER_TEST, "wide_firmware_data_block_is_one_glink_record_through_the_fifo")):
        own(path)
        if name not in path.read_text():
            path.write_text(path.read_text() + test)
    verification = RELEASE / "verification.py"
    patch(verification, "[('owner',1112),('irq',1169),('device-profile',363)]:", "[('owner',1113),('irq',1170),('device-profile',364)]:")
    patch(verification, "return [1112,1169,363]", "return [1113,1170,364]")
    print(RELEASE)


if __name__ == "__main__":
    main()
