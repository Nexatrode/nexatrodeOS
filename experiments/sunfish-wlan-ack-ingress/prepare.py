"""Reuse checked request metadata for local TFTP coalescing searches."""

import hashlib
from pathlib import Path
import subprocess

ROOT = Path(__file__).resolve().parents[2]
PARENT = ROOT / ".wifi/releases/native-wlan-data-receipts-v1"
RELEASE = PARENT.with_name("native-wlan-ack-ingress-v1")
PARENT_SHA = "7ee0e3ce85ab0974bbb658d591c78175a9a6f737b99cb4cd9b154ee8e086ace4"


def patch(source: str, old: str, new: str) -> str:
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
        path.write_text(patch(path.read_text(), "WLAN DATA RECEIPTS", "WLAN ACK INGRESS"))

    path = RELEASE / "source/rust/src/qcom_modem_owner.rs"
    source = path.read_text()
    start = source.index("            if let Receive::Session(Event::TftpRequest(handle)) = rx {")
    end = source.index('/* TFTP_ARRIVAL_ORDER_BEGIN */', start)
    local = source[start:end]
    local = patch(local, """                #[cfg(feature = "sunfish-native-tftp-server-check")]
                {
                    #[cfg(feature = "sunfish-tftp-data-peer-observer")]""",
        """                #[cfg(feature = "sunfish-native-tftp-server-check")]
                let (request_route, exact_server_check) = {
                    #[cfg(feature = "sunfish-tftp-data-peer-observer")]""")
    local = patch(local, """                }
                #[cfg(feature = "sunfish-ipa-tftp-original-trace")]
                let mut original = None;""",
        """                    (route, route.source.node == 1
                        && route.source.port == crate::qcom_tftp_server_check::SERVICE_PORT
                        && packet == crate::qcom_tftp_server_check::REQUEST)
                };
                #[cfg(feature = "sunfish-ipa-tftp-original-trace")]
                let mut original = None;""")
    local = patch(local, """                let coalesce_pending_legacy = if let Some(reply) = self.pending_tftp_reply {
                    let (route, packet) = self.adapter.tftp_datagram(self.generation, &handle)?;
                    route.source.node == 1 && route.source.port == crate::qcom_tftp_server_check::SERVICE_PORT
                        && route.destination == reply.route.destination
                        && reply.route.source.node == 1
                        && crate::qcom_tftp_server_check::is_transfer_port(reply.route.source.port)
                        && reply.bytes == crate::qcom_tftp_server_check::OACK.len()
                        && self.tftp_output[..reply.bytes] == *crate::qcom_tftp_server_check::OACK
                        && packet == crate::qcom_tftp_server_check::REQUEST
                } else { false };""",
        """                // Match only software-owned replies against the route and
                // exact payload observed on this checked, still-held handle.
                let coalesce_pending_legacy = exact_server_check && self.pending_tftp_reply.is_some_and(|reply| {
                    request_route.destination == reply.route.destination
                        && reply.route.source.node == 1
                        && crate::qcom_tftp_server_check::is_transfer_port(reply.route.source.port)
                        && reply.bytes == crate::qcom_tftp_server_check::OACK.len()
                        && self.tftp_output[..reply.bytes] == *crate::qcom_tftp_server_check::OACK
                });""")
    local = patch(local, """                let coalesce_pending = if coalesce_pending_legacy { true } else {
                    let (route, packet) = self.adapter.tftp_datagram(self.generation, &handle)?;
                    if route.source.node == 1 && route.source.port == crate::qcom_tftp_server_check::SERVICE_PORT
                        && packet == crate::qcom_tftp_server_check::REQUEST
                    {""",
        """                let coalesce_pending = if coalesce_pending_legacy { true } else {
                    if exact_server_check {""")
    local = patch(local, "reply.meta.route.destination == route.destination",
                        "reply.meta.route.destination == request_route.destination")
    local = patch(local, """                    let (route, matches_request) = {
                        let (route, packet) = self.adapter.tftp_datagram(self.generation, &handle)?;
                        (route, packet == crate::qcom_tftp_server_check::REQUEST)
                    };
                    let mut duplicate = false;
                    if route.source.node == 1 && route.source.port == crate::qcom_tftp_server_check::SERVICE_PORT
                        && matches_request {""",
        """                    let mut duplicate = false;
                    if exact_server_check {""")
    local = patch(local, "if held_route == route && held_packet",
                        "if held_route == request_route && held_packet")
    path.write_text(source[:start] + local + source[end:])


if __name__ == "__main__":
    main()
