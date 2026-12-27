#!/usr/bin/env python3
"""Stage PNG's allocation-backed target profile for NexatrodeOS."""

from pathlib import Path
import re
import shutil

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
VENDOR = PORT.parent / "vendor/png-nexatrode"
REGISTRY_ROOT = Path.home() / ".cargo/registry/src"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"PNG source changed at {path.relative_to(ROOT)}")
    path.write_text(text.replace(old, new, 1))


def add_target_import(path: Path, names: str) -> None:
    text = path.read_text()
    marker = f'#[cfg(feature = "nexatrode")]\nuse alloc::{{{names}}};\n'
    if marker in text:
        return
    lines = text.splitlines(keepends=True)
    index = next(
        (i for i, line in enumerate(lines) if line.startswith("use ") or line.startswith("pub use ")),
        None,
    )
    if index is None:
        index = next(
            (i for i, line in enumerate(lines) if line.startswith("mod ") or line.startswith("pub mod ") or line.startswith("pub struct ")),
            None,
        )
    if index is None:
        raise SystemExit(f"PNG import insertion point moved at {path.relative_to(ROOT)}")
    lines.insert(index, marker)
    path.write_text("".join(lines))


def main() -> None:
    if not VENDOR.exists():
        registry = next(REGISTRY_ROOT.glob("*/png-0.18.1"), None)
        if registry is None:
            raise SystemExit("resolved png 0.18.1 source is missing from Cargo's registry cache")
        shutil.copytree(registry, VENDOR)

    root_manifest = PORT / "Cargo.toml"
    text = root_manifest.read_text()
    patch_line = 'png = { path = "../vendor/png-nexatrode" }'
    if re.search(r"(?m)^png\s*=", text):
        text = re.sub(r"(?m)^png\s*=.*$", patch_line, text, count=1)
    else:
        if "[patch.crates-io]\n" not in text:
            raise SystemExit("generated Cargo workspace has no crates.io patch section")
        text = text.replace("[patch.crates-io]\n", f"[patch.crates-io]\n{patch_line}\n", 1)
    root_manifest.write_text(text)

    manifest = VENDOR / "Cargo.toml"
    text = manifest.read_text()
    if 'nexatrode = ["fdeflate/nexatrode"]' not in text:
        text = text.replace("[features]\n", '[features]\nnexatrode = ["fdeflate/nexatrode"]\n', 1)
    dependencies = {
        "crc32fast": '[dependencies.crc32fast]\nversion = "1.2.0"\ndefault-features = false\n',
        "flate2": '[dependencies.flate2]\nversion = "1.0.35"\ndefault-features = false\nfeatures = ["rust_backend"]\n',
        "miniz_oxide": '[dependencies.miniz_oxide]\nversion = "0.8"\ndefault-features = false\nfeatures = ["simd", "with-alloc"]\n',
    }
    for name, replacement in dependencies.items():
        text, count = re.subn(
            rf"(?ms)^\[dependencies\.{re.escape(name)}\]\n.*?(?=^\[|\Z)", replacement + "\n", text, count=1
        )
        if count != 1:
            raise SystemExit(f"PNG dependency section moved: {name}")
    if "[dependencies.num-traits]" not in text:
        anchor = "[dependencies.miniz_oxide]\n"
        text = text.replace(
            anchor,
            '[dependencies.num-traits]\nversion = "0.2.19"\ndefault-features = false\nfeatures = ["libm"]\n\n' + anchor,
            1,
        )
    text = re.sub(
        r'(?ms)^\[target\.[^\]]+\.dev-dependencies(?:\.[^\]]+)?\]\n.*?(?=^\[|\Z)',
        "",
        text,
    )
    manifest.write_text(text)

    gfx_manifest = PORT / "Libraries/LibGfx/Rust/Cargo.toml"
    gfx_text = gfx_manifest.read_text()
    gfx_text = re.sub(
        r'(?m)^nexatrode\s*=\s*\[.*\]$',
        'nexatrode = ["png/nexatrode", "libcompress_rust/nexatrode", "ak/nexatrode-event-loop-profile"]',
        gfx_text,
        count=1,
    )
    gfx_manifest.write_text(gfx_text)
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    web_text = web_manifest.read_text().replace('"ak/nexatrode-html-profile"', '"ak/nexatrode-event-loop-profile"', 1)
    web_manifest.write_text(web_text)

    lib = VENDOR / "src/lib.rs"
    replace_once(
        lib,
        "#![forbid(unsafe_code)]",
        '#![cfg_attr(feature = "nexatrode", no_std)]\n'
        '#![cfg_attr(feature = "nexatrode", feature(alloc_io))]\n'
        "#![forbid(unsafe_code)]",
    )
    replace_once(
        lib,
        "mod adam7;",
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate alloc;\n\nmod adam7;',
    )

    src = VENDOR / "src"
    for path in src.rglob("*.rs"):
        text = path.read_text()
        for old, new in (
            ("std::io::", "alloc::io::"),
            ("std::borrow::", "alloc::borrow::"),
            ("std::string::", "alloc::string::"),
            ("std::vec::", "alloc::vec::"),
            ("std::fmt::", "core::fmt::"),
            ("std::error::", "core::error::"),
            ("std::cmp::", "core::cmp::"),
            ("std::convert::", "core::convert::"),
            ("std::mem::", "core::mem::"),
            ("std::ops::", "core::ops::"),
            ("std::result::", "core::result::"),
            ("std::str::", "core::str::"),
        ):
            text = text.replace(old, new)
        if path.name == "common.rs":
            text = text.replace(
                "use std::{borrow::Cow, convert::TryFrom, fmt, io};",
                "use alloc::io;\nuse core::{convert::TryFrom, fmt};",
            )
            if "use num_traits::Float;" not in text:
                text = text.replace("use core::{convert::TryFrom, fmt};", 'use core::{convert::TryFrom, fmt};\n#[cfg(feature = "nexatrode")]\nuse num_traits::Float;', 1)
            path.write_text(text)
            add_target_import(path, "borrow::Cow, boxed::Box, string::{String, ToString}, vec, vec::Vec")
            continue
        for old, new in (
            ("use std::{borrow::Cow, cmp::min};", "use alloc::borrow::Cow;\nuse core::cmp::min;"),
            ("use std::{convert::TryFrom, io::Write};", "use alloc::io::Write;\nuse core::convert::TryFrom;"),
            ("use std::{borrow, error, fmt, io, mem, ops, result};", "use alloc::{borrow, io};\nuse core::{error, fmt, mem, ops, result};"),
            ("use std::io;", "use alloc::io;"),
            ("use std::error;", "use core::error;"),
            ("use std::fmt;", "use core::fmt;"),
            ("use std::mem;", "use core::mem;"),
        ):
            text = text.replace(old, new)
        path.write_text(text)

    add_target_import(src / "decoder/stream.rs", "string::{String, ToString}, vec, vec::Vec")
    add_target_import(src / "decoder/mod.rs", "string::String, vec, vec::Vec")
    add_target_import(src / "encoder.rs", "string::{String, ToString}, vec, vec::Vec")
    add_target_import(src / "text_metadata.rs", "borrow::ToOwned, string::{String, ToString}, vec, vec::Vec")
    for path in src.rglob("*.rs"):
        if path == lib or path in {src / "common.rs", src / "decoder/stream.rs", src / "decoder/mod.rs", src / "encoder.rs", src / "text_metadata.rs"}:
            continue
        text = path.read_text()
        if any(token in text for token in ("Vec<", "String", "Box<", "vec![", "Cow<")):
            add_target_import(path, "borrow::Cow, boxed::Box, string::{String, ToString}, vec, vec::Vec")

    print("staged PNG allocation-backed no-std profile for Nexatrode")


if __name__ == "__main__":
    main()
