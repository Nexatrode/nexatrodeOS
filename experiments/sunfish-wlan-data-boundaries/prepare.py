"""Keep the fresh datagram gate and record exact WLAN DATA queue and head times."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-live-burst-reserve-v1"
RELEASE = PARENT.with_name("native-wlan-data-boundaries-v1")
PARENT_SHA = "c601bbaa32e8f5edb5adbd66970a1dddc766bebb2e8294a3c5b7cc1f23d88054"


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
        path.write_text(replace(path.read_text(), "WLAN LIVE BURST RESERVE", "WLAN DATA BOUNDARIES"))

    src = RELEASE / "source/rust/src"
    owner = src / "qcom_modem_owner.rs"
    source = owner.read_text()
    # Batched selection already checks the transport. tftp_datagram checks
    # again before exposing bytes, after local observer bookkeeping.
    marker = """        if let Err(error) = self.adapter.revalidate(self.generation) { return Err(self.stop(error.into())); }
        #[cfg(feature = "sunfish-wlan-elf-server-check-timing")]
        self.adapter.observe_elf_server_check_dispatch_start(&handle);"""
    source = replace(source, marker, '        #[cfg(not(feature = "sunfish-tftp-select-batch"))]\n' + marker)
    marker = 'static WLAN_TFTP_TIMES: [[core::sync::atomic::AtomicU32; 6]; 2] = ['
    source = replace(source, marker, """static WLAN_TFTP_TIMING_ROUTE: [core::sync::atomic::AtomicU32; 2] =
    [const { core::sync::atomic::AtomicU32::new(u32::MAX) }; 2];
#[cfg(feature = "sunfish-wlan-elf-timing")]
""" + marker)
    marker = '#[cfg(feature = "sunfish-wlan-elf-timing")]\nfn bump_wlan_tftp_stall(slot: usize, shift: u32) {'
    source = replace(source, marker, """#[cfg(feature = "sunfish-wlan-elf-timing")]
pub(crate) fn mark_wlan_data_boundary(
    index: usize, source: u32, peer: u32, payload: &[u8], now: Option<u64>,
) {
    use core::sync::atomic::Ordering::Relaxed;
    let Some([0, 3, hi, lo]) = payload.get(..4).and_then(|prefix| <[u8; 4]>::try_from(prefix).ok())
    else { return; };
    if !(0x5100..=0x51ff).contains(&source)
        || WLAN_TFTP_TIMING_ROUTE[0].load(Relaxed) != source
        || WLAN_TFTP_TIMING_ROUTE[1].load(Relaxed) != peer
        || WLAN_TFTP_REPEAT[1].load(Relaxed) & 0xffff != u32::from(u16::from_be_bytes([hi, lo]))
    {
        return;
    }
    mark_wlan_tftp_time(index, now);
}

""" + marker)
    old = """            if let Dispatch::Send { bytes, .. } = result
                && bytes >= 4 && self.tftp_output[..2] == [0, 3]
            {"""
    source = replace(source, old, old.replace("bytes, ..", "route, bytes"))
    old = """                if r1 & 0xffff != block {
                    for index in 0..6 {"""
    source = replace(source, old, """                if r1 & 0xffff != block
                    || WLAN_TFTP_TIMING_ROUTE[0].load(Relaxed) != route.source_port
                    || WLAN_TFTP_TIMING_ROUTE[1].load(Relaxed) != route.destination.port
                {
                    WLAN_TFTP_TIMING_ROUTE[0].store(route.source_port, Relaxed);
                    WLAN_TFTP_TIMING_ROUTE[1].store(route.destination.port, Relaxed);
                    for index in 0..6 {""")
    marker = """            Ok(()) => {
                #[cfg(feature = "sunfish-ipa-tftp-dispatch-trace")]
                if reply.bytes[..reply.meta.bytes].starts_with(&[0, 6]) {"""
    source = replace(source, marker, """            Ok(()) => {
                #[cfg(feature = "sunfish-wlan-elf-timing")]
                mark_wlan_data_boundary(1, reply.meta.route.source.port, reply.meta.route.destination.port,
                    &reply.bytes[..reply.meta.bytes], self.rmtfs_event_clock.map(|clock| clock()));
                #[cfg(feature = "sunfish-ipa-tftp-dispatch-trace")]
                if reply.bytes[..reply.meta.bytes].starts_with(&[0, 6]) {""")
    source = replace(source, "            if progress != 0 && progress >> 16 == 0 && last == 0 { mark_wlan_tftp_time(1, now); }\n", "")
    source = replace(source, "            if progress == 0 && last != 0 { mark_wlan_tftp_time(3, now); }\n", "")
    owner.write_text(source)

    fifo = src / "qcom_glink_fifo.rs"
    marker = "        stamps[4] = self.write_stamp(timed);\n"
    fifo.write_text(replace(fifo.read_text(), marker, marker + """        // A complete wide DATA packet has its QRTR header and TFTP opcode
        // in this record. Mark head time only after the doorbell succeeds.
        #[cfg(feature = "sunfish-wlan-elf-timing")]
        if timed && record[0] == 9 && word(record, 12) == 0 {
            crate::qcom_modem_owner::mark_wlan_data_boundary(
                3, word(record, 28), word(record, 44), &record[48..], Some(stamps[3]),
            );
        }
"""))
    panel = src / "pixel_mpss_elf_publication_receipt.rs"
    panel.write_text(replace(panel.read_text(), "ACK Q PUB PRE BELL POST TICKS", "DATA Q HEAD PRE BELL POST TICKS"))


if __name__ == "__main__":
    main()
