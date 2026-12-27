"""Measure the runtime work between the ACK's dispatch and the next outer turn."""

import hashlib
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunfish-wlan-ack-phases"))
from prepare import ROOT, patch

PARENT = ROOT / ".wifi/releases/native-wlan-ack-router-work-v1"
RELEASE = PARENT.with_name("native-wlan-ack-dispatch-gap-v1")
PARENT_SHA = "b398b871120f3b375de9a5e6d6eefa3a1c2949814bf0057380097a407cfcb597"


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
        patch(RELEASE / name, "WLAN ACK ROUTER WORK", "WLAN ACK DISPATCH GAP")

    src = RELEASE / "source/rust/src"
    trace = src / "qcom_wlan_data_receipt.rs"
    patch(trace, "const PHASES: usize = 15;", """#[derive(Clone, Copy)]
pub enum DispatchGap {
    DataReturn = 15,
    TftpEnd,
    RegistryEnd,
    StorageEnd,
    ServiceEnd,
    NextDispatch,
}

const PHASES: usize = DispatchGap::NextDispatch as usize + 1;""")
    patch(trace,
        """            // Seal the router breakdown at the dispatch containing HELD.
            && (kind < WRITER_ENTER || cycle.marks[DISPATCH_END].load(Relaxed) == MISSING)""",
        """            // Seal each measurement at its own completion boundary.
            && (!(WRITER_ENTER..=DISPATCH_END).contains(&kind)
                || cycle.marks[DISPATCH_END].load(Relaxed) == MISSING)
            && (kind <= DISPATCH_END || (cycle.marks[DISPATCH_END].load(Relaxed) != MISSING
                && cycle.marks[ROUTER].load(Relaxed) == MISSING))""")
    patch(trace, "pub fn recent_work() -> [u32; 6] {", """#[inline(always)]
pub fn dispatch_gap_phase(phase: DispatchGap, clock: fn() -> u64) {
    pending_phase(phase as usize, clock);
}

pub fn dispatch_gap() -> [u32; 6] {
    selected().map_or([MISSING; 6], gap_marks)
}

fn gap_marks(cycle: &Cycle) -> [u32; 6] {
    let first = DispatchGap::DataReturn as usize;
    core::array::from_fn(|i| cycle.marks[first + i].load(Relaxed))
}

#[cfg(test)]
pub(crate) fn dispatch_gap_for_ack(local: u32, peer: u32, packet: &[u8]) -> Option<[u32; 6]> {
    let (key, slot) = packet_key(local, packet, 4)?;
    let cycle = &CYCLES[slot];
    cycle.matches(key, peer).then(|| gap_marks(cycle))
}

pub fn recent_work() -> [u32; 6] {""")
    patch(trace, "MISSING, MISSING, MISSING, MISSING, MISSING, MISSING]);",
        """MISSING, MISSING, MISSING, MISSING, MISSING, MISSING,
                MISSING, MISSING, MISSING, MISSING, MISSING, MISSING]);""")

    router = src / "pixel_mpss_runtime_irq.rs"
    patch(router, """        if self.continuation && self.other == 0 && owner.wlan_data_writer_ready() {
            self.dispatch(owner)?;
        }""", """        if self.continuation && self.other == 0 && owner.wlan_data_writer_ready() {
            self.dispatch(owner)?;
            #[cfg(feature = "sunfish-wlan-elf-timing")]
            owner.mark_wlan_ack_router_phase(
                crate::qcom_glink_qmi::wlan_receipt::DispatchGap::DataReturn as usize,
            );
        }""")

    runtime = src / "pixel_mpss_runtime.rs"
    note = """        #[cfg(feature = "sunfish-wlan-elf-timing")]
        personal_os_rust_server::qcom_glink_qmi::wlan_receipt::dispatch_gap_phase(
            personal_os_rust_server::qcom_glink_qmi::wlan_receipt::DispatchGap::{phase}, counter,
        );
"""
    patch(runtime, "            };\n        }\n        #[cfg(feature = \"sunfish-ipa-registration-cold-handoff\")]\n        macro_rules! cold_ipa_step",
          "    "+note.format(phase="TftpEnd").replace("\n", "\n        ").rstrip()+"\n"
          "            };\n        }\n        #[cfg(feature = \"sunfish-ipa-registration-cold-handoff\")]\n        macro_rules! cold_ipa_step")
    marker = """        {self.router.dispatch_queued_elf_reply(owner).map_err(|_|0x61u32)?;}
        let started = counter();"""
    patch(runtime, marker, marker.replace("        let started = counter();",
          note.format(phase="RegistryEnd")+"        let started = counter();"))
    marker = "/* STORAGE_REPLY_TURN_END */\n        if !early_ipa {"
    patch(runtime, marker, marker.replace("        if !early_ipa {",
          note.format(phase="StorageEnd")+"        if !early_ipa {"))
    marker = """            let dispatched = self.router.dispatch_with_grant_receive_turn(owner);"""
    patch(runtime, """            #[cfg(feature = "sunfish-grant-rx-open")]
"""+marker, "    "+note.format(phase="NextDispatch").replace("\n", "\n    ").rstrip()+"\n"
          """            #[cfg(feature = "sunfish-grant-rx-open")]
"""+marker)
    patch(runtime, """            self.service_pass(state)?;
            if !self.router.report().continuation_pending {""", """            self.service_pass(state)?;
"""+ "    "+note.format(phase="ServiceEnd").replace("\n", "\n    ").rstrip()+"\n"
          """            if !self.router.report().continuation_pending {""")

    panel = src / "pixel_mpss_elf_publication_receipt.rs"
    marker = '        row(16, "IND PASS NOFIT NOTREADY FLOW WAIT FOLLOW", iw.map_or([missing;6],|t|\n            [t.gates[0],t.gates[1],t.gates[2],t.gates[3],t.gates[4],t.gates[5]]));'
    patch(panel, marker, """        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(16, "DATA TFTP REG STORE SVC NEXT TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::dispatch_gap());
        } else {
    """+marker.replace("\n", "\n    ")+"""
        }""")

    test = RELEASE / "source/tests/pixel_mpss_runtime_irq_test.rs"
    patch(test, """        router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
        peer.take_tx();
        owner.set_rmtfs_event_clock(clock);""",
        """        router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
        take_owner_datagrams(&peer, &mut owner, &mut setup);
        qcom_modem_owner::Interrupts::schedule(&mut router).unwrap();
        owner.set_rmtfs_event_clock(clock);""")
    patch(test, """        owner.set_rmtfs_event_clock(clock);

        // Drive two actual checked ACK receive passes""", """        owner.set_rmtfs_event_clock(clock);
        let mut queued_data = [0x5a; 1028];
        queued_data[..4].copy_from_slice(&[0, 3, 0, 112]);
        owner.queue_tftp_response(qcom_glink_qmi::TftpReplyRoute {
            source: qcom_qmi_router::Address { node: 1, port: 0x5100 },
            destination: qcom_qmi_router::Address { node: 0, port: 0x60f0 },
        }, &queued_data, &mut router).unwrap();
        assert!(owner.wlan_data_writer_ready());

        // Drive two actual checked ACK receive passes""")
    patch(test, """            router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
            let marks = wlan_receipt::router_work_for_ack(0x5100, 0x60f0, &ack).unwrap();""", """            if index == 0 {
                router.dispatch_queued_wlan_data(&mut owner).unwrap();
            } else {
                use wlan_receipt::DispatchGap;
                for phase in [DispatchGap::TftpEnd, DispatchGap::RegistryEnd,
                              DispatchGap::StorageEnd, DispatchGap::ServiceEnd, DispatchGap::NextDispatch] {
                    wlan_receipt::dispatch_gap_phase(phase, clock);
                }
                router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
                wlan_receipt::router_returned(clock);
            }
            let marks = wlan_receipt::router_work_for_ack(0x5100, 0x60f0, &ack).unwrap();""")
    patch(test, """        assert_eq!(first[..2], [u32::MAX; 2], "a later writer cannot fill this gap");""", """        assert_eq!(first[..2], [u32::MAX; 2], "a later writer cannot fill this gap");
        let gap = wlan_receipt::dispatch_gap_for_ack(0x5100, 0x60f0, &[0, 4, 0, 111]).unwrap();
        assert!(first[5] < gap[0] && gap[5] != u32::MAX && gap.windows(2).all(|w| w[0] < w[1]),
            "{first:x?} {gap:x?}");
        let next = wlan_receipt::dispatch_gap_for_ack(0x5100, 0x60f0, &[0, 4, 0, 112]).unwrap();
        assert_eq!(next, [u32::MAX; 6], "outer-dispatch ACK must not inherit the previous gap");
        wlan_receipt::dispatch_gap_phase(wlan_receipt::DispatchGap::DataReturn, clock);
        assert_eq!(wlan_receipt::dispatch_gap_for_ack(0x5100, 0x60f0, &[0, 4, 0, 112]), Some(next));""")


if __name__ == "__main__":
    main()
