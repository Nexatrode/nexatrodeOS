#!/usr/bin/env python3
"""Stage upstream LibGC Rust API for the allocation-only Microkit profile."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibGC/RustAPI"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibGC API staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def stage() -> None:
    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        '[dependencies]\nak = { path = "../../../AK/Rust" }\n'
        'indexmap = { version = "2", default-features = false }\n'
        'libgc_api_macros = { path = "macros" }',
        '[features]\nnexatrode = ["dep:std", "ak/nexatrode-html-profile"]\n\n'
        '[dependencies]\nak = { path = "../../../AK/Rust", default-features = false, features = ["nexatrode-html-profile"] }\n'
        'indexmap = { version = "2", default-features = false }\n'
        'libgc_api_macros = { path = "macros" }\n'
        'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }',
        "target feature and allocation-only compatibility shim",
    )
    source = CRATE / "src/lib.rs"
    replace_once(
        source,
        "extern crate self as libgc_api;",
        '#![cfg_attr(feature = "nexatrode", no_std)]\n\n'
        '#[cfg(feature = "nexatrode")]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\nextern crate std;\n\n'
        "extern crate self as libgc_api;",
        "no-std crate root and alloc-only shim",
    )
    # These implementations only require owned collection iteration. The
    # bounded profile maps those names to alloc/hashbrown in rust-compat;
    # desktop builds retain upstream std types unchanged.
    visitor = CRATE / "src/visitor.rs"
    replace_once(
        visitor,
        "use core::ptr::NonNull;",
        "use core::ptr::NonNull;\n"
        '#[cfg(feature = "nexatrode")]\n'
        'use std::prelude::*;\n',
        "allocation prelude for no-std profile",
    )
    replace_once(
        visitor,
        "unsafe impl<K: Trace, V: Trace> Trace for indexmap::IndexMap<K, V> {",
        "unsafe impl<K: Trace, V: Trace, S> Trace for indexmap::IndexMap<K, V, S> {",
        "support IndexMap's explicit hasher parameter when default std hasher is disabled",
    )
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    web_lines = web_manifest.read_text().splitlines()
    index = next(i for i, line in enumerate(web_lines) if line.startswith("nexatrode = ["))
    line = web_lines[index]
    if '"libgc_api/nexatrode"' not in line:
        web_lines[index] = line[:-1] + ', "libgc_api/nexatrode"]'
        web_manifest.write_text("\n".join(web_lines) + "\n")
    print("staged LibGC Rust API with upstream tracing and allocation-only target profile")


if __name__ == "__main__":
    stage()
