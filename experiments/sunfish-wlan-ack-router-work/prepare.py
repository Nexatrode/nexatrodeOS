"""Measure the checked router work after holding a WLAN DATA ACK."""

import hashlib
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunfish-wlan-ack-phases"))
from prepare import ROOT, patch

HERE = Path(__file__).resolve().parent
PARENT = ROOT / ".wifi/releases/native-wlan-post-elf-quiet-v1"
RELEASE = PARENT.with_name("native-wlan-ack-router-work-v1")
PARENT_SHA = "c0ad9282df16ecd5da8bc0f59915327593cc0c3f4cc9fc9a3d5a408f1a100907"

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
        patch(RELEASE / name, "WLAN POST ELF QUIET", "WLAN ACK ROUTER WORK")
    verification = RELEASE / "verification.py"
    patch(verification, "('irq',1174)", "('irq',1175)")
    patch(verification, "[1117,1174,368]", "[1117,1175,368]")

    src = RELEASE / "source/rust/src"
    trace = src / "qcom_wlan_data_receipt.rs"
    patch(trace, "const PHASES: usize = 9;", """pub(crate) const WRITER_ENTER: usize = 9;
pub(crate) const WRITER_RETURN: usize = 10;
pub(crate) const LOOP_END: usize = 11;
pub(crate) const WORK_END: usize = 12;
pub(crate) const OWNER_END: usize = 13;
pub(crate) const DISPATCH_END: usize = 14;
const PHASES: usize = 15;""")
    patch(trace, '            && cycle.marks[kind].load(Relaxed) == MISSING\n',
          '            && cycle.marks[kind].load(Relaxed) == MISSING\n            // Seal the router breakdown at the dispatch containing HELD.\n            && (kind < WRITER_ENTER || cycle.marks[DISPATCH_END].load(Relaxed) == MISSING)\n')
    patch(trace, "pub fn recent_work() -> [u32; 6] {", """const ROUTER_WORK: [usize; 6] = [
    WRITER_ENTER, WRITER_RETURN, LOOP_END, WORK_END, OWNER_END, DISPATCH_END,
];

fn router_marks(cycle: &Cycle) -> [u32; 6] {
    ROUTER_WORK.map(|kind| cycle.marks[kind].load(Relaxed))
}

pub fn router_work() -> [u32; 6] {
    selected().map_or([MISSING; 6], router_marks)
}

#[cfg(test)]
pub(crate) fn router_work_for_ack(local: u32, peer: u32, packet: &[u8]) -> Option<[u32; 6]> {
    let (key, slot) = packet_key(local, packet, 4)?;
    let cycle = &CYCLES[slot];
    cycle.matches(key, peer).then(|| router_marks(cycle))
}

pub fn recent_work() -> [u32; 6] {""")
    patch(trace, "[8, 23, 13, 33, 15, 17, 19, 21, 22]", """[8, 23, 13, 33, 15, 17, 19, 21, 22,
                MISSING, MISSING, MISSING, MISSING, MISSING, MISSING]""")

    owner = src / "qcom_modem_owner.rs"
    patch(owner, "    fn notified_inner(", """    #[cfg(feature = "sunfish-wlan-elf-timing")]
    pub(crate) fn mark_wlan_ack_router_phase(&self, phase: usize) {
        if self.firmware_peers.iter().any(Option::is_some)
            && let Some(clock) = self.rmtfs_event_clock
        {
            crate::qcom_glink_qmi::wlan_receipt::pending_phase(phase, clock);
        }
    }

    fn notified_inner(""")
    patch(owner, "        let result = self.work(interrupts);", """        let result = self.work(interrupts);
        #[cfg(feature = "sunfish-wlan-elf-timing")]
        self.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::WORK_END);""")
    patch(owner, """                if progress.received != 0 { self.service_ipa_driver_receipt(interrupts)?; }
                Ok(progress)""", """                if progress.received != 0 { self.service_ipa_driver_receipt(interrupts)?; }
                #[cfg(feature = "sunfish-wlan-elf-timing")]
                self.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::OWNER_END);
                Ok(progress)""")
    patch(owner, """            #[cfg(feature = "sunfish-first-oack-grant-window")]
            let tx = {""", """            #[cfg(feature = "sunfish-wlan-elf-timing")]
            self.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::WRITER_ENTER);
            #[cfg(feature = "sunfish-first-oack-grant-window")]
            let tx = {""")
    patch(owner, """            if let Some(blocker) = self.service_registry_trace.elf.as_mut().and_then(|elf| elf.blocker.as_mut())
                && blocker.published.is_none()""", """            self.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::WRITER_RETURN);
            #[cfg(feature = "sunfish-wlan-elf-blocker-timing")]
            if let Some(blocker) = self.service_registry_trace.elf.as_mut().and_then(|elf| elf.blocker.as_mut())
                && blocker.published.is_none()""")
    patch(owner, """            #[cfg(feature = "sunfish-wlan-elf-blocker-timing")]
            self.mark_wlan_ack_router_phase""", """            #[cfg(feature = "sunfish-wlan-elf-timing")]
            self.mark_wlan_ack_router_phase""")
    patch(owner, """        if !exhausted {
            // Status/lifecycle check precedes EACH rearm.""", """        #[cfg(feature = "sunfish-wlan-elf-timing")]
        self.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::LOOP_END);
        if !exhausted {
            // Status/lifecycle check precedes EACH rearm.""")
    router = src / "pixel_mpss_runtime_irq.rs"
    patch(router, "            Ok(progress) => Ok(progress),", """            Ok(progress) => {
                #[cfg(feature = "sunfish-wlan-elf-timing")]
                owner.mark_wlan_ack_router_phase(crate::qcom_glink_qmi::wlan_receipt::DISPATCH_END);
                Ok(progress)
            },""")

    panel = src / "pixel_mpss_elf_publication_receipt.rs"
    patch(panel, '        row(13, "PRE RETURN DONE GRANT ADD CLOSE DATA OTHER", drv.counts);',
        '''        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(13, "WR IN OUT LOOP WORK OWN DISP TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::router_work());
        } else {
            row(13, "PRE RETURN DONE GRANT ADD CLOSE DATA OTHER", drv.counts);
        }''')

    test = RELEASE / "source/tests/pixel_mpss_runtime_irq_test.rs"
    patch(test, "    fn actor() -> (Owner<Fake>, Fake) {",
          (HERE / "replay.rs").read_text() + "\n    fn actor() -> (Owner<Fake>, Fake) {")


if __name__ == "__main__":
    main()
