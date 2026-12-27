"""Time the phases of one large GLINK write and latch the stall state before the crash."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "experiments/sunfish-wlan-tftp-ack-repeat"))
from prepare import own, patch, sha  # noqa: E402

PARENT = ROOT / ".wifi/releases/native-wlan-cap-site-v1"
RELEASE = ROOT / ".wifi/releases/native-wlan-write-phases-v1"
PARENT_FASTBOOT = (PARENT / "fastboot.sha256").read_text().split()[0] if (PARENT / "fastboot.sha256").exists() else ""
OLD_NAME = "native-wlan-cap-site-v1"
NEW_NAME = "native-wlan-write-phases-v1"
OLD_TITLE = "WLAN CAP SITE"
NEW_TITLE = "WLAN WRITE PHASES"
SRC = RELEASE / "source/rust/src"

FIFO_IMPL_OLD = "impl<I: Io> Ring<I> {\n    fn observation(&mut self) -> Result<(), Error> {\n"
FIFO_IMPL_NEW = '''/// Ticks spent in each phase of the newest record over 2048 bytes: store and
/// release barrier, readback comparison, second sample, head store, notify,
/// and the observers after notify.
static WIDE_WRITE_TICKS: [::core::sync::atomic::AtomicU32; 6] = [
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
    ::core::sync::atomic::AtomicU32::new(u32::MAX),
];
pub fn wide_write_ticks() -> [u32; 6] {
    ::core::array::from_fn(|i| WIDE_WRITE_TICKS[i].load(::core::sync::atomic::Ordering::Relaxed))
}
impl<I: Io> Ring<I> {
    fn write_stamp(&self, timed: bool) -> u64 {
        if timed { self.first_server_check_clock.map_or(0, |clock| clock()) } else { 0 }
    }
    fn observation(&mut self) -> Result<(), Error> {
'''
W0_OLD = "        let at = self.words[1] as usize;\n        let first = record.len().min(FIFO_BYTES - at);\n        self.io.write_tx(at, &record[..first])?;\n"
W0_NEW = ("        let timed = record.len() > 2048 && self.first_server_check_clock.is_some();\n"
          "        let mut stamps = [0u64; 6];\n        let began = self.write_stamp(timed);\n" + W0_OLD)
W1_OLD = "        let mut check = [0; core::MAX_PUBLISH_RECORD_BYTES];\n"
W1_NEW = "        stamps[0] = self.write_stamp(timed);\n" + W1_OLD
W2_OLD = "        #[cfg(feature = \"sunfish-registry-grant-headers\")]\n        { self.credit_check_phase = 2; }\n        self.sample()?;\n"
W2_NEW = ("        stamps[1] = self.write_stamp(timed);\n" + W2_OLD + "        stamps[2] = self.write_stamp(timed);\n")
W3_OLD = "        self.io.store_tx_head(next)?;\n        #[cfg(feature = \"sunfish-oack-grant-outcome\")]\n"
W3_NEW = "        self.io.store_tx_head(next)?;\n        stamps[3] = self.write_stamp(timed);\n        #[cfg(feature = \"sunfish-oack-grant-outcome\")]\n"
W4_OLD = "        self.notify()?;\n        #[cfg(feature = \"sunfish-tftp-first-oack-headers\")]\n"
W4_NEW = "        self.notify()?;\n        stamps[4] = self.write_stamp(timed);\n        #[cfg(feature = \"sunfish-tftp-first-oack-headers\")]\n"
W5_OLD = "            self.grant_reads.elf.elf_supply_tx(record);\n        }\n/* ELF_TX4_IO_WORK_END */\n        Ok(true)\n"
W5_NEW = ('''            self.grant_reads.elf.elf_supply_tx(record);
        }
/* ELF_TX4_IO_WORK_END */
        if timed {
            use ::core::sync::atomic::Ordering::Relaxed;
            stamps[5] = self.write_stamp(true);
            let marks = [began, stamps[0], stamps[1], stamps[2], stamps[3], stamps[4], stamps[5]];
            for i in 0..6 {
                WIDE_WRITE_TICKS[i].store(marks[i + 1].wrapping_sub(marks[i]).min(u64::from(u32::MAX - 1)) as u32, Relaxed);
            }
        }
        Ok(true)
''')

SNAP_STATIC_OLD = "/// Firmware DATA timing for the block after the newest accepted ACK, then the\n"
SNAP_STATIC_NEW = '''/// Stall state latched at each held repeated ACK until the writer is
/// quarantined: progress, intent request, why, FIFO, transmit flags, intents.
#[cfg(feature = "sunfish-wlan-elf-timing")]
static WLAN_TFTP_SNAP: [core::sync::atomic::AtomicU32; 6] = [
    core::sync::atomic::AtomicU32::new(u32::MAX),
    core::sync::atomic::AtomicU32::new(u32::MAX),
    core::sync::atomic::AtomicU32::new(u32::MAX),
    core::sync::atomic::AtomicU32::new(u32::MAX),
    core::sync::atomic::AtomicU32::new(u32::MAX),
    core::sync::atomic::AtomicU32::new(u32::MAX),
];
''' + SNAP_STATIC_OLD
LATCH_OLD = "                        let (held, tx, intents) = self.adapter.wlan_tftp_transport(peer);\n"
LATCH_NEW = LATCH_OLD + '''                        if held {
                            let s = self.adapter.wlan_tftp_stall(peer);
                            if s[2] & 0x400 == 0 {
                                for (slot, value) in WLAN_TFTP_SNAP.iter().zip([s[0], s[1], s[2], s[3], tx, intents]) {
                                    slot.store(value, Relaxed);
                                }
                            }
                        }
'''
STALL_OLD = "        let peer = self.firmware_peers.iter().flatten().next().copied();\n        let [progress, request, why, fifo] = peer.map_or("
STALL_NEW = ("        use core::sync::atomic::Ordering::Relaxed as SnapRelaxed;\n"
             "        if WLAN_TFTP_SNAP[4].load(SnapRelaxed) != u32::MAX {\n"
             "            return core::array::from_fn(|i| WLAN_TFTP_SNAP[i].load(SnapRelaxed));\n        }\n" + STALL_OLD)

PANEL_20_OLD = 'row(20, "STALL TX WHY FIFO BURST WORKT PASS", owner.wlan_tftp_stall());'
PANEL_20_NEW = 'row(20, "SNAP PROG REQ WHY FIFO TX RI", owner.wlan_tftp_stall());'
PANEL_21_OLD = 'row(21, "LAST ACK Q FIRST LAST DONE RPT US", owner.wlan_tftp_times(false));'
PANEL_21_NEW = 'row(21, "WRITE READ SAMP HEAD NTFY POST", personal_os_rust_server::qcom_glink_fifo::wide_write_ticks());'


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
    fifo = SRC / "qcom_glink_fifo.rs"
    patch(fifo, FIFO_IMPL_OLD, FIFO_IMPL_NEW)
    for old, new in ((W0_OLD, W0_NEW), (W1_OLD, W1_NEW), (W2_OLD, W2_NEW), (W3_OLD, W3_NEW), (W4_OLD, W4_NEW), (W5_OLD, W5_NEW)):
        patch(fifo, old, new)
    owner = SRC / "qcom_modem_owner.rs"
    patch(owner, SNAP_STATIC_OLD, SNAP_STATIC_NEW)
    patch(owner, LATCH_OLD, LATCH_NEW)
    patch(owner, STALL_OLD, STALL_NEW)
    panel = SRC / "pixel_mpss_elf_publication_receipt.rs"
    patch(panel, PANEL_20_OLD, PANEL_20_NEW)
    patch(panel, PANEL_21_OLD, PANEL_21_NEW)
    print(RELEASE)


if __name__ == "__main__":
    main()
