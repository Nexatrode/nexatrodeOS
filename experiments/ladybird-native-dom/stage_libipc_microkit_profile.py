#!/usr/bin/env python3
"""Stage LibIPC's upstream wire codec with the bounded Microkit transport."""

from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibIPC/Rust"
WIRE_PROBE = ROOT / "build/ladybird-fullweb-review/libipc-wire-nostd"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibIPC Microkit boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def stage() -> None:
    desktop_builder = (ROOT / "experiments/desktop-apps/ladybird.py").read_text()
    mobile_builder = (ROOT / "experiments/mobile-browser/build.py").read_text()
    if "frontend = domain('ladybird_web', 'ladybird_web.elf', 107, 4500, 0x100000)" not in desktop_builder:
        raise SystemExit("desktop Ladybird stack size no longer matches the Microkit profile")
    if "name='native_browser',priority='96',budget='2000',period='10000',stack_size='0x100000'" not in mobile_builder:
        raise SystemExit("mobile Ladybird stack size no longer matches the Microkit profile")
    subprocess.run(
        [sys.executable, ROOT / "experiments/ladybird-native-dom/stage_libipc_wire_nostd.py"],
        cwd=ROOT,
        check=True,
    )

    # Compile the exact upstream wire module used by the separate paired-domain
    # probe, now inside LibIPC's own Cargo package. The probe transport is
    # bounded and rejects attachments; no host transport is compiled for this
    # target feature.
    wire_text = (WIRE_PROBE / "src/wire.rs").read_text()
    if "mod time;" in wire_text:
        wire_text = wire_text.replace(
            "mod time;", '#[path = "wire_nexatrode/time.rs"]\nmod time;', 1
        )
    (CRATE / "src/wire_nexatrode.rs").write_text(wire_text)
    (CRATE / "src/wire_nexatrode").mkdir(exist_ok=True)
    (CRATE / "src/wire_nexatrode/time.rs").write_bytes(
        (WIRE_PROBE / "src/wire/time.rs").read_bytes()
    )
    (CRATE / "src/microkit_connection.rs").write_bytes(
        (WIRE_PROBE / "src/microkit_connection.rs").read_bytes()
    )
    (CRATE / "src/microkit_async_poster.rs").write_bytes(
        (WIRE_PROBE / "src/microkit_async_poster.rs").read_bytes()
    )
    (CRATE / "src/attachment_nexatrode.rs").write_text(
        """//! Bounded wire attachment token for the current no-handle Microkit profile.
//!
//! This type only preserves upstream codec shape. The Microkit connection
//! rejects every nonempty attachment vector; it grants no capability access.

#[derive(Clone, Debug)]
pub struct Attachment(pub u16);

#[derive(Clone, Copy, Debug)]
pub struct AttachmentError;
"""
    )
    (CRATE / "src/reply_nexatrode.rs").write_text(
        """//! Reply marker required by the upstream typed wire traits.
//!
//! Request/reply delivery uses the bounded Microkit adapter's correlation
//! table; no host `ReplyPoster` or thread callback is available in this profile.

pub struct ReplyTo;
"""
    )
    (CRATE / "src/transport_handle_nexatrode.rs").write_text(
        """//! Marker preventing host transport handles from entering Microkit wire code.
pub struct TransportHandle;
"""
    )

    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        'ak = { path = "../../../AK/Rust" }',
        'ak = { path = "../../../AK/Rust", default-features = false, '
        'features = ["nexatrode-event-loop-profile"] }',
        "bounded AK Microkit profile",
    )
    manifest_text = manifest.read_text()
    manifest_text = manifest_text.replace(
        'nexatrode = ["dep:ladybird_runtime"]\n', ""
    )
    target_feature = 'nexatrode = ["dep:ladybird_runtime", "ladybird_runtime/browser-stack"]'
    if target_feature not in manifest_text:
        marker = 'allocator = ["dep:ladybird_allocator"]\n'
        if manifest_text.count(marker) != 1:
            raise SystemExit("LibIPC feature table moved")
        manifest_text = manifest_text.replace(marker, marker + target_feature + "\n", 1)
    manifest.write_text(manifest_text)

    ak_root = PORT / "AK/Rust/src/lib.rs"
    ak_text = ak_root.read_text()
    ak_stack = 'pub mod stack;'
    target_stack = (
        '#[cfg(not(feature = "nexatrode-event-loop-profile"))]\n'
        'pub mod stack;\n'
        '#[cfg(feature = "nexatrode-event-loop-profile")]\n'
        '#[path = "stack_nexatrode.rs"]\n'
        'pub mod stack;'
    )
    if target_stack not in ak_text:
        if ak_text.count(ak_stack) != 1:
            raise SystemExit("AK stack module declaration moved")
        ak_text = ak_text.replace(ak_stack, target_stack, 1)
    ak_root.write_text(ak_text)
    (PORT / "AK/Rust/src/stack_nexatrode.rs").write_text(
        (ROOT / "experiments/ladybird-native-dom/ak_stack_nexatrode.rs").read_text()
    )
    replace_once(
        manifest,
        'libipc_rust_macros = { path = "macros" }',
        'libipc_rust_macros = { path = "macros" }\n'
        f'ladybird_runtime = {{ package = "ladybird-nexatrode-runtime-adapter", path = "{(ROOT / "experiments/ladybird-native-dom/runtime-adapter").as_posix()}", optional = true }}',
        "bounded Microkit transport dependency",
    )

    root = CRATE / "src/lib.rs"
    text = root.read_text()
    if '#![cfg_attr(feature = "nexatrode", no_std)]' not in text:
        text = text.replace(
            '#![deny(unsafe_code)]',
            '#![deny(unsafe_code)]\n#![cfg_attr(feature = "nexatrode", no_std)]\n'
            '#[cfg(feature = "nexatrode")]\nextern crate alloc;',
            1,
        )
    if 'extern crate ladybird_runtime as ladybird_nexatrode_runtime_adapter;' not in text:
        text = text.replace(
            'extern crate self as libipc_rust;',
            'extern crate self as libipc_rust;\n'
            '#[cfg(feature = "nexatrode")]\n'
            'extern crate ladybird_runtime as ladybird_nexatrode_runtime_adapter;',
            1,
        )
    # Host modules remain the authoritative desktop implementations. The
    # Microkit profile explicitly selects the upstream wire file and the
    # bounded target adapters instead.
    host_modules = (
        "mod anonymous_buffer;", "pub mod attachment;", "mod buffer_copied_on_receipt;",
        "mod channel_end;", "pub mod connection;", "pub mod cpp_connection;",
        "pub mod cpp_transport;", "mod dispatcher_slot;", "mod receive_queue;",
        "mod reply;", "mod response_router;", "pub mod startup_transport;",
        "pub mod transport;", "mod transport_handle;", "pub mod transport_handle_ffi;",
    )
    for line in host_modules:
        if f'#[cfg(not(feature = "nexatrode"))]\n{line}' not in text:
            if line not in text:
                raise SystemExit(f"LibIPC module declaration moved: {line}")
            text = text.replace(line, f'#[cfg(not(feature = "nexatrode"))]\n{line}', 1)
    if 'path = "wire_nexatrode.rs"' not in text:
        if text.count("pub mod wire;") != 1:
            raise SystemExit("LibIPC wire module declaration moved")
        text = text.replace(
            "pub mod wire;",
            '#[cfg(not(feature = "nexatrode"))]\npub mod wire;\n'
            '#[cfg(feature = "nexatrode")]\n#[path = "wire_nexatrode.rs"]\npub mod wire;\n'
            '#[cfg(feature = "nexatrode")]\n#[path = "attachment_nexatrode.rs"]\npub mod attachment;\n'
            '#[cfg(feature = "nexatrode")]\n#[path = "reply_nexatrode.rs"]\npub mod reply;\n'
            '#[cfg(feature = "nexatrode")]\n#[path = "transport_handle_nexatrode.rs"]\npub mod transport_handle;\n'
            '#[cfg(feature = "nexatrode")]\npub mod microkit_connection;\n'
            '#[cfg(feature = "nexatrode")]\npub mod microkit_async_poster;',
            1,
        )
    for line in (
        "pub use attachment::Attachment;", "pub use channel_end::ChannelEnd;",
        "pub use buffer_copied_on_receipt::BufferCopiedOnReceipt;",
        "pub use connection::{", "pub use dispatcher_slot::{ArrivedMessages, DispatcherSlot};",
        "pub use reply::{CancellationCallback, Reply, ReplyPoster, ReplyTo};",
        "pub use transport_handle::TransportHandle;", "pub use wire::{",
    ):
        if line in text and f'#[cfg(not(feature = "nexatrode"))]\n{line}' not in text:
            text = text.replace(line, f'#[cfg(not(feature = "nexatrode"))]\n{line}', 1)
    # The target exposes only types actually implemented by its adapter.
    target_exports = '''

#[cfg(feature = "nexatrode")]
pub use attachment::Attachment;
#[cfg(feature = "nexatrode")]
pub use wire::{
    AsyncMessage, Decode, DecodeError, Decoder, DispatchError, Encode, EncodeError,
    EncodedMessage, Encoder, Endpoint, EndpointMessage, MessageHeader, Misbehavior,
    SyncMessage, set_request_id,
};
'''
    if target_exports.strip() not in text:
        text += target_exports
    host_validation = 'fn validate_message_size(payload_size: usize, attachment_count: usize) -> std::io::Result<()> {'
    target_host_validation = '#[cfg(not(feature = "nexatrode"))]\n' + host_validation
    if target_host_validation not in text:
        if text.count(host_validation) != 1:
            raise SystemExit("LibIPC host validation helper moved")
        text = text.replace(host_validation, target_host_validation, 1)
    root.write_text(text)

    # `staticlib` forces a global allocator at this stage, although the real
    # application binary supplies its allocator. Keep this check at the rlib
    # boundary so we measure the crate's target type-check independently.
    crate_types = manifest.read_text().replace(
        'crate-type = ["rlib", "staticlib"]', 'crate-type = ["rlib"]'
    )
    manifest.write_text(crate_types)

    web = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    web_lines = web.read_text().splitlines()
    feature_index = next(i for i, line in enumerate(web_lines) if line.startswith("nexatrode = "))
    line = web_lines[feature_index]
    if '"libipc_rust/nexatrode"' not in line:
        web_lines[feature_index] = line[:-1] + ', "libipc_rust/nexatrode"]'
        web.write_text("\n".join(web_lines) + "\n")
    print("staged upstream LibIPC wire with bounded Microkit sync/async adapters")


if __name__ == "__main__":
    stage()
