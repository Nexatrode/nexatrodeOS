"""Build the WLAN DATA receipt panel from the verified boundary image."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-data-boundaries-v1"
RELEASE = PARENT.with_name("native-wlan-data-receipts-v1")
PARENT_SHA = "d3276bad84919bf0619ec51ed8277f05e11584d71faf4b889db2429ff2a6a585"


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
        patch(RELEASE / name, "WLAN DATA BOUNDARIES", "WLAN DATA RECEIPTS")

    src = RELEASE / "source/rust/src"
    qmi = src / "qcom_glink_qmi.rs"
    module = """
#[cfg(feature = "sunfish-wlan-elf-timing")]
#[path = "qcom_wlan_data_receipt.rs"]
pub(crate) mod wlan_receipt;
"""
    with qmi.open("a") as output:
        output.write(module)
    (src / "qcom_wlan_data_receipt.rs").write_bytes(
        Path(__file__).with_name("receipt.rs").read_bytes()
    )
    marker = "                return Ok(Event::TftpRequest(handle));"
    patch(qmi, marker, """                #[cfg(all(feature = "sunfish-wlan-elf-timing", feature = "sunfish-wlan-registry-ack-trace"))]
                if body == 4 {
                    wlan_receipt::observed(destination.port, source.port,
                        &self.receive[index].bytes[32..len], wlan_receipt::ACK_RX, self.intent_ack_clock);
                }
""" + marker)
    marker = "        self.transmit[index].remote_slot = None;\n        self.transmit[index].glink_done = true;"
    patch(qmi, marker, """        #[cfg(all(feature = "sunfish-wlan-elf-timing", feature = "sunfish-wlan-registry-ack-trace"))]
        if let TxKind::TftpReply { source, destination } = self.transmit[index].kind {
            let tx = &self.transmit[index];
            if tx.len >= routing::QRTR_HEADER_BYTES + 4 {
                wlan_receipt::observed(source.port, destination.port,
                    &tx.bytes[routing::QRTR_HEADER_BYTES..tx.len], wlan_receipt::DONE, self.intent_ack_clock);
            }
        }
""" + marker)
    fifo = src / "qcom_glink_fifo.rs"
    marker = "        self.rx_bytes = rx;\n        self.barrier_observation(Barrier::Acquire)?;"
    patch(fifo, marker, marker + """
        #[cfg(feature = "sunfish-wlan-elf-timing")]
        core::wlan_receipt::tail(consumed,
            rx.map_or(u32::MAX, |length| ring_distance(new[2], new[3], length) as u32),
            self.first_server_check_clock);""")
    marker = "        stamps[3] = self.write_stamp(timed);\n"
    patch(fifo, marker, marker + """        #[cfg(feature = "sunfish-wlan-elf-timing")]
        if timed && record[0] == 9 && word(record, 12) == 0 {
            core::wlan_receipt::started(word(record, 28), word(record, 44), &record[48..],
                stamps[3], distance(self.words[0], next));
        }
""")
    owner = src / "qcom_modem_owner.rs"
    marker = "            self.firmware_peers = firmware.active_peers().map(|p| p.map(|p|"
    patch(owner, marker, """            #[cfg(feature = "sunfish-wlan-elf-timing")]
            if let [0, 4, hi, lo] = packet {
                let next = u16::from_be_bytes([*hi, *lo]).wrapping_add(1).to_be_bytes();
                let accepted = match &result {
                    Dispatch::Send { bytes, .. } => *bytes >= 4
                        && self.tftp_output[..4] == [0, 3, next[0], next[1]],
                    Dispatch::Closed { reason: CloseReason::TransferComplete, .. } => true,
                    _ => false,
                };
                if accepted {
                    crate::qcom_glink_qmi::wlan_receipt::observed(
                        incoming.destination.port, incoming.source.port, packet,
                        crate::qcom_glink_qmi::wlan_receipt::ACK_APPLIED, self.rmtfs_event_clock,
                    );
                }
            }
""" + marker)
    patch(src / "pixel_mpss_elf_publication_receipt.rs",
        '            row(21, "WRITE READ SAMP HEAD NTFY POST", personal_os_rust_server::qcom_glink_fifo::wide_write_ticks());',
        '            row(21, "BLK TAIL DONE ACK RX APPLY QBYTES", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::latest());')
    # The panel also compiles as a binary using the library. Export only the
    # read-only snapshot and leave all mutators within the library.
    patch(qmi, "pub(crate) mod wlan_receipt;", "pub mod wlan_receipt;")
    patch(src / "qcom_wlan_data_receipt.rs", "pub(crate) fn latest()", "pub fn latest()")
    audit = RELEASE / "verification.py"
    patch(audit, "[('owner',1116),('irq',1173),('device-profile',367)]",
                 "[('owner',1117),('irq',1174),('device-profile',368)]")
    patch(audit, "return [1116,1173,367]", "return [1117,1174,368]")
    patch(RELEASE / "receipt-stack.py", "['notify_wide_write','AuthEpoch',",
          "['wlan_receipt::','notify_wide_write','AuthEpoch',")


if __name__ == "__main__":
    main()
