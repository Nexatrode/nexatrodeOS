"""Give eligible WLAN firmware DATA a bounded normal writer turn after queueing."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-burst-rx-reserve-v1"
RELEASE = PARENT.with_name("native-wlan-data-turn-v1")
PARENT_SHA = "8bf3b00757e5eebe1b94d6238d323d40df9adb66415d3d3c5cec958404d82847"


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
        patch(RELEASE / name, "WLAN BURST RX RESERVE", "WLAN DATA WRITER TURN")

    src = RELEASE / "source/rust/src"
    qmi = src / "qcom_glink_qmi.rs"
    marker = "    /// The first unfinished transmit to `destination` as sent"
    patch(qmi, marker, """    /// Use normal transmit selection. A firmware DATA packet that is blocked
    /// behind another packet or has no usable intent cannot request this turn.
    #[cfg(feature = "sunfish-tftp-wlan-mux")]
    pub fn wlan_data_writer_ready(&self) -> bool {
        let Some((index, _)) = self.next_transmit() else { return false; };
        let tx = &self.transmit[index];
        let header = routing::QRTR_HEADER_BYTES;
        tx.sent == 0 && tx.len >= header + 4
            && matches!(tx.kind, TxKind::TftpReply { source, .. } if (0x5100..=0x51ff).contains(&source.port))
            && tx.bytes[header..header + 2] == [0, 3]
    }

""" + marker)
    for name, field in [("qcom_glink_fifo.rs", "session"), ("qcom_modem_owner.rs", "adapter")]:
        path = src / name
        marker = '    #[cfg(feature = "sunfish-native-tftp-server-check")]\n    pub fn tftp_tx_progress'
        patch(path, marker, f'''    #[cfg(feature = "sunfish-tftp-wlan-mux")]
    pub fn wlan_data_writer_ready(&self) -> bool {{
        self.{field}.wlan_data_writer_ready()
    }}
''' + marker)

    router = src / "pixel_mpss_runtime_irq.rs"
    marker = '    #[cfg(feature = "sunfish-wlan-first-server-check-retry")]\n    pub fn dispatch_queued_tftp_retry'
    patch(router, marker, '''    #[cfg(feature = "sunfish-tftp-wlan-mux")]
    pub fn dispatch_queued_wlan_data<I: Io>(&mut self, owner: &mut Owner<I>) -> Result<(), Error> {
        if self.continuation && self.other == 0 && owner.wlan_data_writer_ready() {
            self.dispatch(owner)?;
        }
        Ok(())
    }

''' + marker)

    runtime = src / "pixel_mpss_runtime.rs"
    marker = "                        // The router consumes its existing continuation and\n"
    patch(runtime, marker, '''                        #[cfg(all(feature = "sunfish-tftp-wlan-mux",
                                  not(feature = "sunfish-tftp-early-dispatch-experiment")))]
                        {
                            self.router.dispatch_queued_wlan_data(owner).map_err(|_| 0x61u32)?;
                            #[cfg(feature = "sunfish-mcfg-close-cleanup")]
                            if owner.pending_mcfg_close().is_some() {
                                owner.resolve_mcfg_close(&mut self.server_check).map_err(|_| 0x64u32)?;
                            }
                            #[cfg(feature = "sunfish-tftp-wlan-close-handoff")]
                            if owner.pending_firmware_close().is_some() {
                                owner.resolve_firmware_close(&mut self.firmware).map_err(|_| 0x63u32)?;
                            }
                            #[cfg(feature = "sunfish-tftp-close-handoff-prototype")]
                            if owner.pending_tftp_close().is_some() {
                                owner.resolve_pending_tftp_close(&mut self.server_check).map_err(|_| 0x62u32)?;
                            }
                        }
''' + marker)

    test = RELEASE / "source/tests/sunfish_modem_owner_test.rs"
    source = test.read_text()
    start = source.index("fn wide_firmware_data_block_is_one_glink_record_through_the_fifo()")
    head, case = source[:start], source[start:]
    marker = "    owner.notified(8, &mut irqs).unwrap();\n    take_owner_datagrams(&peer, &mut owner, &mut irqs);\n    for block"
    if case.count(marker) != 1:
        raise RuntimeError("Cannot locate OACK in wide firmware test")
    case = case.replace(marker, "    assert!(!owner.wlan_data_writer_ready(), \"OACK is outside the DATA turn\");\n" + marker, 1)
    marker = "        owner.notified(8, &mut irqs).unwrap();\n        let records = peer.take_tx();"
    if case.count(marker) != 1:
        raise RuntimeError("Cannot locate DATA writes in wide firmware test")
    case = case.replace(marker, """        assert!(owner.wlan_data_writer_ready(), "queued DATA with a fitting intent");
        owner.notified(8, &mut irqs).unwrap();
        assert!(!owner.wlan_data_writer_ready(), "published DATA does not ask for another turn");
        let records = peer.take_tx();""", 1)
    test.write_text(head + case)


if __name__ == "__main__":
    main()
