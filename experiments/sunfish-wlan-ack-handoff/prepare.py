"""Give a newly held firmware ACK one checked service turn without a nested write."""

import hashlib
from pathlib import Path
import subprocess
import sys

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "sunfish-wlan-ack-phases"))
from prepare import ROOT, patch

PARENT = ROOT / ".wifi/releases/native-wlan-ack-dispatch-gap-v1"
RELEASE = PARENT.with_name("native-wlan-ack-handoff-v2")
PARENT_SHA = "498081d7b2faed55924ee9c72480bbf01743b0c1c51e52aede8f1fac7daafa74"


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
        patch(RELEASE / name, "WLAN ACK DISPATCH GAP", "WLAN ACK HANDOFF")

    src = RELEASE / "source/rust/src"
    patch(src/"qcom_tftp.rs", "    /// Accept only the ACK needed", """    pub(crate) fn expects_data_ack(&self, packet: &[u8]) -> bool {
        !self.source_faulted && !self.complete && !self.awaiting_oack_ack
            && self.pending_ack.is_some_and(|n| decode_ack(packet) == Ok(n))
    }

    /// Accept only the ACK needed""")
    patch(src/"qcom_qrtr_tftp.rs", "    pub fn owns_transfer(", """    pub(crate) fn expects_data_ack(&self, local: u32, port: u32, peer: Peer, packet: &[u8]) -> bool {
        local == self.local_node && self.transfers.iter().flatten().any(|t|
            t.key.peer == peer && t.key.local_port == port && t.session.expects_data_ack(packet))
    }

    pub fn owns_transfer(""")
    owner = src/"qcom_modem_owner.rs"
    anchor = '    pub fn service_combined_tftp_step('
    patch(owner, anchor, """    #[cfg(all(feature="sunfish-tftp-rx-backlog-observer",feature="sunfish-tftp-rx-yield-experiment"))]
    pub fn wlan_ack_gate(&mut self, firmware: &crate::qcom_qrtr_tftp::Server<'_>) -> Result<usize, Error> {
        if !self.tftp_yield_debt || self.firmware_close_is_pending() || self.has_pending_tftp_reply()
            || self.tftp_requests.iter().flatten().count() != 1 { return Ok(1); }
        #[cfg(feature="sunfish-tftp-close-handoff-prototype")]
        if self.pending_tftp_close.is_some() { return Ok(1); }
        let Some(handle) = self.pending_tftp_request() else { return Ok(1); };
        // tftp_datagram validates the held handle and resamples both cursors.
        let (route, packet) = self.tftp_datagram(&handle)?;
        let destination = route.destination;
        let peer = crate::qcom_qrtr_tftp::Peer { node: route.destination.node, port: route.destination.port };
        if !(0x5100..=0x51ff).contains(&route.source.port) ||
            !firmware.expects_data_ack(route.source.node, route.source.port, peer, packet) { return Ok(2); }
        if self.adapter.wlan_tftp_stall(destination)[0] != 0 { return Ok(1); }
        if self.adapter.tftp_rx_snapshot() != Some((0,0)) { return Ok(3); }
        Ok(0)
    }

    #[cfg(feature = "sunfish-tftp-wlan-mux")]
"""+anchor)
    irq = src/"pixel_mpss_runtime_irq.rs"
    anchor = '    pub fn dispatch_queued_wlan_data<I: Io>'
    patch(irq, anchor, """    #[cfg(all(feature="sunfish-tftp-rx-backlog-observer",feature="sunfish-tftp-rx-yield-experiment",
              feature="sunfish-wlan-elf-timing"))]
    #[inline(never)]
    pub fn wlan_ack_handoff<I: Io>(&mut self, owner: &mut Owner<I>,
        check: &mut crate::qcom_tftp_server_check::ServerCheck,
        firmware: &mut crate::qcom_qrtr_tftp::Server<'_>,
    ) -> Result<bool, modem::Error> {
        use crate::qcom_glink_qmi::wlan_receipt::handoff_count;
        if !self.continuation || self.other != 0 || self.busy || self.error.is_some()
            || self.pending != self.delivered || owner.pending_tftp_request().is_none() { return Ok(false); }
        handoff_count(0);
        let gate = owner.wlan_ack_gate(firmware)?;
        if gate != 0 { handoff_count(gate); return Ok(false); }
        // Never dispatch recursively. The existing continuation owns all
        // publication, grant arbitration and interrupt rearming.
        handoff_count(4);
        let queued = owner.service_combined_tftp_step(check, firmware, self)?
            == modem::TftpServiceProgress::ResponseQueued;
        if queued { handoff_count(5); }
        Ok(queued)
    }

    #[cfg(feature = "sunfish-tftp-wlan-mux")]
"""+anchor)
    runtime = src/"pixel_mpss_runtime.rs"
    old = '                            self.router.dispatch_queued_wlan_data(owner).map_err(|_| 0x61u32)?;'
    patch(runtime, old, """                            let watch_ack = owner.pending_tftp_request().is_none()
                                && owner.wlan_data_writer_ready() && self.router.report().continuation_pending;
"""+old+"""
                            if watch_ack && self.router.wlan_ack_handoff(owner, &mut self.server_check,
                                &mut self.firmware).map_err(|_| 0x55u32)? {
                                self.server_check_queued = self.server_check_queued.saturating_add(1);
                            }""")
    trace = src/"qcom_wlan_data_receipt.rs"
    patch(trace,'const SLOTS: usize = 4;',"""const SLOTS: usize = 4;
static HANDOFF: [AtomicU32; 6] = [const { AtomicU32::new(0) }; 6];
pub fn handoff_count(i: usize) { HANDOFF[i].fetch_add(1, Relaxed); }
pub fn handoffs() -> [u32;6] { core::array::from_fn(|i| HANDOFF[i].load(Relaxed)) }
static RATE: [AtomicU32; 6] = [const { AtomicU32::new(0) }; 6];
pub fn rates() -> [u32;6] { core::array::from_fn(|i| RATE[i].load(Relaxed)) }""")
    patch(trace, '        cycle.begin(key, peer, head as u32,', """        // Consecutive first DATA heads only. Ignore repeat and skipped blocks.
        let previous = &CYCLES[(slot + SLOTS - 1) % SLOTS];
        if key & 0xffff > 1 && previous.matches(key - 1, peer) {
            let delta = (head as u32).wrapping_sub(previous.head.load(Relaxed));
            let ack = previous.marks[ACK_RX].load(Relaxed);
            let apply = previous.marks[ACK_APPLIED].load(Relaxed);
            if ack <= apply && apply <= delta && delta < 0x80000000 {
                for (i, value) in [1, delta, ack, apply - ack, delta - apply].into_iter().enumerate() {
                    RATE[i].store(RATE[i].load(Relaxed).saturating_add(value), Relaxed);
                }
                RATE[5].fetch_max(delta, Relaxed);
            }
        }
        cycle.begin(key, peer, head as u32,""")
    panel = src/"pixel_mpss_elf_publication_receipt.rs"
    t = panel.read_text()
    old = t[t.index('        row(14, "IND QUEUE'):t.index('        if owner.tftp_wire_counts()', t.index('        row(15, "IND FIRST'))]
    patch(panel,old,"""        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(14, "ACK TRY BUSY MISS RX RUN QUEUE",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::handoffs());
            row(15, "N SUM HEADACK APPLY NEXT MAX TICKS",
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::rates());
        } else {
"""+old+"        }\n")
    test = RELEASE/"source/tests/pixel_mpss_runtime_irq_test.rs"
    t = test.read_text()
    begin = t.index('    #[cfg(all(feature = "sunfish-tftp-wlan-mux"')
    fixture = t[begin:t.index('        let mut queued_data', begin)]
    fixture = fixture.replace('wlan_ack_router_replays_yield_and_normal_writer','wlan_ack_empty_fifo_handoff')
    fixture = fixture.replace("        use qcom_glink_qmi::wlan_receipt;", """        run(true,false);
        run(false,true);
        run(false,false);
        fn run(early: bool, backlog: bool) {
        use qcom_glink_qmi::wlan_receipt;""")
    patch(test,'    fn actor() -> (Owner<Fake>, Fake) {',fixture+"""
        use qcom_qrtr_tftp::{Dispatch, IncomingRoute, Peer};
        let remote = Peer { node: 0, port: 0x60f0 };
        let route = IncomingRoute { destination_node: 1, destination_port: 0x5100, source: remote };
        let mut out = [0; crate::qcom_tftp::MAX_REQUEST_BYTES];
        assert!(matches!(firmware.receive(route, &[0,4,0,0], &mut out), Dispatch::Send {bytes:1028,..}));
        let ack = [0,4,0,1];
        assert!(firmware.expects_data_ack(1,0x5100,remote,&ack));
        assert!(!firmware.expects_data_ack(1,0x5100,remote,&[0,4,0,0]));
        assert!(!firmware.expects_data_ack(1,0x5100,Peer{node:0,port:12},&ack));
        assert!(!firmware.expects_data_ack(1,0x5101,remote,&ack));
        owner.queue_tftp_response(qcom_glink_qmi::TftpReplyRoute {
            source: qcom_qmi_router::Address { node: 1, port: 0x5100 },
            destination: qcom_qmi_router::Address { node: 0, port: 0x60f0 },
        }, &out[..1028], &mut router).unwrap();
        let wire = data(slots[1], &packet(&ack, 0x5100));
        if early { peer.push(&wire); } else { peer.0.borrow_mut().append_after_notify = Some(wire); }
        router.capture(1 << 4).unwrap();
        router.dispatch_queued_wlan_data(&mut owner).unwrap();
        if early {
            assert_eq!(owner.wlan_ack_gate(&firmware), Ok(1));
            assert!(!router.wlan_ack_handoff(&mut owner,&mut check,&mut firmware).unwrap());
            assert!(firmware.expects_data_ack(1,0x5100,remote,&ack));
            return;
        }
        if backlog {
            peer.push(&data(slots[2], &packet(&ack, 0x5100)));
            assert_eq!(owner.wlan_ack_gate(&firmware), Ok(3));
            assert!(!router.wlan_ack_handoff(&mut owner,&mut check,&mut firmware).unwrap());
            assert!(firmware.expects_data_ack(1,0x5100,remote,&ack));
            router.dispatch_with_grant_receive_turn(&mut owner).unwrap();
            assert!(router.report().continuation_pending);
            return;
        }
        assert_eq!(owner.wlan_ack_gate(&firmware), Ok(0));
        let before = wlan_receipt::handoffs();
        let queued = router.wlan_ack_handoff(&mut owner,&mut check,&mut firmware).unwrap();
        assert_eq!(wlan_receipt::handoffs()[4], before[4]+1);
        assert!(!firmware.expects_data_ack(1,0x5100,remote,&ack));
        assert!(firmware.expects_data_ack(1,0x5100,remote,&[0,4,0,2]));
        assert!(!router.wlan_ack_handoff(&mut owner,&mut check,&mut firmware).unwrap());
        assert!(router.report().continuation_pending);
        assert_eq!(router.report().pending_modem,1<<4);
        assert_eq!(router.report().error,None);
        assert_eq!(queued, wlan_receipt::handoffs()[5] > before[5]);
        }
    }

    fn actor() -> (Owner<Fake>, Fake) {""")
    for old,new in [("('irq',1175)","('irq',1176)"),('[1117,1175,368]','[1117,1176,368]')]:
        patch(RELEASE/"verification.py",old,new)

if __name__ == "__main__":
    main()
