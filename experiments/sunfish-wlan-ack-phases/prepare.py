"""Split the observed WLAN ACK delay without changing transport ordering."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-ack-ingress-v1"
RELEASE = PARENT.with_name("native-wlan-ack-phases-v1")
PARENT_SHA = "9cb725ee7b0b28e1d06ca99102e7930ead3a44ff02dc49bdab6e9bb61629c327"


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
        patch(RELEASE / name, "WLAN ACK INGRESS", "WLAN ACK PHASES")

    src = RELEASE / "source/rust/src"
    trace = src / "qcom_wlan_data_receipt.rs"
    patch(trace, "pub(crate) const ACK_APPLIED: usize = 3;", """pub(crate) const ACK_APPLIED: usize = 3;
pub(crate) const HELD: usize = 4;
pub(crate) const ROUTER: usize = 5;
pub(crate) const SERVICE: usize = 6;
pub(crate) const HANDLER: usize = 7;
pub(crate) const ACCEPT: usize = 8;
const PHASES: usize = 9;""")
    patch(trace, "marks: [AtomicU32; 4]", "marks: [AtomicU32; PHASES]")
    patch(trace, "marks: [const { AtomicU32::new(MISSING) }; 4]", "marks: [const { AtomicU32::new(MISSING) }; PHASES]")
    patch(trace, "pub fn latest() -> [u32; 6] {", """pub(crate) fn pending_phase(kind: usize, clock: fn() -> u64) {
    for cycle in &CYCLES {
        if cycle.marks[HELD].load(Relaxed) != MISSING
            && cycle.marks[ACK_APPLIED].load(Relaxed) == MISSING
            && cycle.marks[kind].load(Relaxed) == MISSING
        {
            cycle.mark(kind, clock() as u32);
        }
    }
}

// The latest matched full sample is shared by both panel rows.
fn selected() -> Option<&'static Cycle> {""")
    patch(trace, """    best.map_or([MISSING; 6], |c| [""", """    best
}

pub fn phases() -> [u32; 6] {
    selected().map_or([MISSING; 6], |cycle| {
        let [held, router, service, handler, accept] =
            [HELD, ROUTER, SERVICE, HANDLER, ACCEPT].map(|kind| cycle.marks[kind].load(Relaxed));
        [cycle.local_block.load(Relaxed) & 0xffff, held, router, service, handler, accept]
    })
}

pub fn recent_work() -> [u32; 6] {
    let mut result = [MISSING; 6];
    let mut before = u32::MAX;
    for pair in result.chunks_exact_mut(2) {
        let sample = CYCLES.iter().filter(|cycle| {
            cycle.sequence.load(Relaxed) < before
                && cycle.marks[ACK_RX].load(Relaxed) != MISSING
                && cycle.marks[ACK_APPLIED].load(Relaxed) != MISSING
        }).max_by_key(|cycle| cycle.sequence.load(Relaxed));
        let Some(cycle) = sample else { break; };
        before = cycle.sequence.load(Relaxed);
        pair[0] = cycle.local_block.load(Relaxed) & 0xffff;
        pair[1] = cycle.marks[ACK_APPLIED].load(Relaxed)
            .checked_sub(cycle.marks[ACK_RX].load(Relaxed)).unwrap_or(MISSING);
    }
    result
}

pub fn latest() -> [u32; 6] {
    selected().map_or([MISSING; 6], |c| [""")
    patch(trace, "        assert_eq!(cycle.marks.each_ref().map(|mark| mark.load(Relaxed)), [8, 23, 13, 33]);",
        """        cycle.mark(HELD, 12);
        cycle.mark(ROUTER, 14);
        cycle.mark(SERVICE, 16);
        cycle.mark(HANDLER, 18);
        cycle.mark(ACCEPT, 19);
        assert_eq!(cycle.marks.each_ref().map(|mark| mark.load(Relaxed)),
            [8, 23, 13, 33, 15, 17, 19, 21, 22]);""")

    owner = src / "qcom_modem_owner.rs"
    patch(owner, "let (request_route, exact_server_check) = {", "let (request_route, exact_server_check, ack_prefix) = {")
    patch(owner, """                        && packet == crate::qcom_tftp_server_check::REQUEST)
                };""", """                        && packet == crate::qcom_tftp_server_check::REQUEST,
                        <[u8; 4]>::try_from(packet).ok())
                };""")
    patch(owner, """                *slot = Some(handle);
                #[cfg(feature = "sunfish-tftp-rx-yield-experiment")]
                { new_tftp_request = true; }""", """                *slot = Some(handle);
                #[cfg(all(feature = "sunfish-wlan-elf-timing", feature = "sunfish-native-tftp-server-check"))]
                if let Some(packet) = ack_prefix {
                    crate::qcom_glink_qmi::wlan_receipt::observed(
                        request_route.source.port, request_route.destination.port, &packet,
                        crate::qcom_glink_qmi::wlan_receipt::HELD, self.rmtfs_event_clock,
                    );
                }
                #[cfg(all(not(feature = "sunfish-wlan-elf-timing"), feature = "sunfish-native-tftp-server-check"))]
                let _ = ack_prefix;
                #[cfg(feature = "sunfish-tftp-rx-yield-experiment")]
                { new_tftp_request = true; }""")
    marker = """    pub fn service_combined_tftp_step(&mut self, server: &mut crate::qcom_tftp_server_check::ServerCheck,
        firmware: &mut crate::qcom_qrtr_tftp::Server<'_>, interrupts: &mut impl Interrupts)
        -> Result<TftpServiceProgress, Error> {
"""
    patch(owner, marker, marker + """        #[cfg(feature = "sunfish-wlan-elf-timing")]
        if let Some(clock) = self.rmtfs_event_clock {
            crate::qcom_glink_qmi::wlan_receipt::pending_phase(crate::qcom_glink_qmi::wlan_receipt::SERVICE, clock);
        }
""")
    patch(owner, """            let result = firmware.receive(IncomingRoute {
                destination_node: incoming.destination.node, destination_port: incoming.destination.port,
                source: Peer { node: incoming.source.node, port: incoming.source.port },
            }, packet, &mut self.tftp_output);
""", """            let firmware_route = IncomingRoute {
                destination_node: incoming.destination.node, destination_port: incoming.destination.port,
                source: Peer { node: incoming.source.node, port: incoming.source.port },
            };
            #[cfg(feature = "sunfish-wlan-elf-timing")]
            let result = {
                use crate::qcom_glink_qmi::wlan_receipt::{observed, ACCEPT, HANDLER};
                let clock = self.rmtfs_event_clock;
                observed(incoming.destination.port, incoming.source.port, packet, HANDLER, clock);
                firmware.receive_with_ack_observer(firmware_route, packet, &mut self.tftp_output, || {
                    observed(incoming.destination.port, incoming.source.port, packet, ACCEPT, clock);
                })
            };
            #[cfg(not(feature = "sunfish-wlan-elf-timing"))]
            let result = firmware.receive(firmware_route, packet, &mut self.tftp_output);
""")

    server = src / "qcom_qrtr_tftp.rs"
    marker = "    pub fn receive(&mut self, route: IncomingRoute, packet: &[u8], output: &mut [u8]) -> Dispatch {\n"
    patch(server, marker, marker + """        self.receive_with_ack_observer(route, packet, output, || {})
    }

    pub(crate) fn receive_with_ack_observer(
        &mut self, route: IncomingRoute, packet: &[u8], output: &mut [u8], on_accept: impl FnOnce(),
    ) -> Dispatch {
""")
    patch(server, "        self.receive_transfer_packet(route.destination_port, route.source, packet, output)",
                  "        self.receive_transfer_packet(route.destination_port, route.source, packet, output, on_accept)")
    marker = """    fn receive_transfer_packet(
        &mut self,
        local_port: u32,
        peer: Peer,
        packet: &[u8],
        output: &mut [u8],
"""
    patch(server, marker, marker + "        on_accept: impl FnOnce(),\n")
    patch(server, "                Ok(AckOutcome::Accepted) => match transfer.session.next_packet(output) {",
                  """                Ok(AckOutcome::Accepted) => {
                    on_accept();
                    match transfer.session.next_packet(output) {""")
    patch(server, """                    Err(_) => Dispatch::Ignored(IgnoreReason::InvalidTransferPacket),
                },
                Ok(AckOutcome::Duplicate | AckOutcome::Unexpected)""",
        """                    Err(_) => Dispatch::Ignored(IgnoreReason::InvalidTransferPacket),
                    }
                },
                Ok(AckOutcome::Duplicate | AckOutcome::Unexpected)""")

    runtime = src / "pixel_mpss_runtime.rs"
    marker = """            let dispatched = self.router.dispatch(owner);
            self.ipa_report = owner.linux_ipa_report();"""
    patch(runtime, marker, """            let dispatched = self.router.dispatch(owner);
            #[cfg(feature = "sunfish-wlan-elf-timing")]
            if dispatched.is_ok() {
                personal_os_rust_server::qcom_glink_qmi::wlan_receipt::router_returned(counter);
            }
            self.ipa_report = owner.linux_ipa_report();""")

    panel = src / "pixel_mpss_elf_publication_receipt.rs"
    patch(panel, '        row(18, "IND OUT OK BLOCK OTHER ERROR FLAGS", if self.error != 0 {',
        '''        if owner.tftp_wire_counts()[2] != 0 && owner.capacity_diagnostic().is_none() {
            row(18, "RECENT BLK ACK TO APPLY TICKS", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::recent_work());
        } else {
        row(18, "IND OUT OK BLOCK OTHER ERROR FLAGS", if self.error != 0 {''')
    patch(panel, "        let burst = owner.post_ipa_burst_trace().filter(|b| b.state != 0);",
                 "        }\n        let burst = owner.post_ipa_burst_trace().filter(|b| b.state != 0);")
    patch(panel, """            let [ack, queued, _, published, _, _] = owner.wlan_tftp_times(true);
            let [before, doorbell, after] = personal_os_rust_server::qcom_glink_fifo::wide_notify_ticks();
            row(19, "DATA Q HEAD PRE BELL POST TICKS", [ack, queued, published, before, doorbell, after]);""",
        """            row(19, "BLK HELD ROUTER SVC HAND ACCEPT", personal_os_rust_server::qcom_glink_qmi::wlan_receipt::phases());""")
    # The runtime binary is a separate crate. Export the one sampling hook it uses.
    with trace.open("a") as stream:
        stream.write("\npub fn router_returned(clock: fn() -> u64) { pending_phase(ROUTER, clock); }\n")


if __name__ == "__main__":
    main()
