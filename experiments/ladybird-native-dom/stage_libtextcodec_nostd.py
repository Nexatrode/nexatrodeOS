#!/usr/bin/env python3
"""Stage Ladybird's text codec for the allocation-only Microkit profile."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibTextCodec/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibTextCodec staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def stage() -> None:
    manifest = CRATE / "Cargo.toml"
    lines = manifest.read_text().splitlines()
    lines = [line for line in lines if not line.startswith("nexatrode = ")]
    allocator_index = lines.index('allocator = ["dep:ladybird_allocator"]')
    lines.insert(allocator_index + 1, 'nexatrode = ["dep:std", "ak/nexatrode-html-profile"]')
    lines = [line for line in lines if not line.startswith('std = { package = "nexatrode-libjs-std"')]
    ak_index = next(index for index, line in enumerate(lines) if line.startswith('ak = { path = "../../../AK/Rust"'))
    lines[ak_index] = 'ak = { path = "../../../AK/Rust", default-features = false, features = ["nexatrode-html-profile"] }'
    lines.insert(ak_index + 1, 'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }')
    manifest.write_text("\n".join(lines) + "\n")
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    web_lines = web_manifest.read_text().splitlines()
    feature_index = next(
        index for index, line in enumerate(web_lines) if line.startswith("nexatrode = [")
    )
    feature_line = web_lines[feature_index]
    if '"libtextcodec_rust/nexatrode"' not in feature_line:
        web_lines[feature_index] = feature_line[:-1] + ', "libtextcodec_rust/nexatrode"]'
        web_manifest.write_text("\n".join(web_lines) + "\n")
    replace_once(
        manifest,
        'crate-type = ["staticlib", "rlib"]',
        'crate-type = ["rlib"]',
        "compose rlibs into the PD that owns the allocator",
    )

    source = CRATE / "src/lib.rs"
    if '#![cfg_attr(feature = "nexatrode", no_std)]' not in source.read_text():
        replace_once(
            source,
            '*/\n\n#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;',
            '*/\n\n#![cfg_attr(feature = "nexatrode", no_std)]\n\n'
            '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate alloc;\n'
            '#[cfg(feature = "nexatrode")]\nuse alloc::vec::Vec;\n\n'
            '#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;',
            "no-std crate setup",
        )
    replace_once(
        source,
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;\n\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;\n\n'
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;\n\n'
        '#[cfg(feature = "nexatrode")]\nmod rust_panic {\n'
        '    pub(crate) fn abort_on_panic<F: FnOnce() -> R, R>(f: F) -> R { f() }\n'
        '}',
        "no-unwind Microkit panic policy",
    )
    source_text = source.read_text()
    source_text = source_text.replace('use std::ffi::c_void;', 'use core::ffi::c_void;')
    source_text = source_text.replace(
        '#[cfg(feature = "nexatrode")]\nuse core::ffi::c_void;\n',
        "",
    )
    source.write_text(source_text)
    replace_once(
        source,
        '            ak::warnln!("bytes_from_raw: null pointer with non-zero length {len}");',
        '            #[cfg(not(feature = "nexatrode"))]\n'
        '            ak::warnln!("bytes_from_raw: null pointer with non-zero length {len}");',
        "target logging boundary",
    )
    replace_once(
        source,
        '            ak::warnln!("set_static_string: null output pointer");',
        '            #[cfg(not(feature = "nexatrode"))]\n'
        '            ak::warnln!("set_static_string: null output pointer");',
        "target output logging boundary",
    )
    replace_once(
        source,
        'std::str::from_utf8(input)',
        'core::str::from_utf8(input)',
        "UTF-8 validation",
    )
    replace_once(
        CRATE / "src/streaming_decoder.rs",
        'use encoding_rs::{CoderResult, Decoder, DecoderResult, Encoding};',
        'use encoding_rs::{CoderResult, Decoder, DecoderResult, Encoding};\n'
        '#[cfg(feature = "nexatrode")]\nuse alloc::vec::Vec;',
        "decoder allocation type",
    )
    print("staged upstream LibTextCodec with alloc and panic=abort target policy")


if __name__ == "__main__":
    stage()
