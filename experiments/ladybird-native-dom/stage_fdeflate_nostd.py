#!/usr/bin/env python3
"""Apply the scoped allocation-only fdeflate profile to the 7922 review stage."""

from pathlib import Path
import shutil
import re

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
VENDOR = PORT.parent / "vendor/fdeflate"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"upstream source changed at {path.relative_to(ROOT)}")
    path.write_text(text.replace(old, new, 1))


def ensure_feature_dependency(path: Path, old: str, new: str, required: str) -> None:
    """Upgrade an older staged feature edge, or verify the current one."""
    text = path.read_text()
    if required in text:
        return
    if old not in text:
        raise SystemExit(f"target feature boundary changed at {path.relative_to(ROOT)}")
    path.write_text(text.replace(old, new, 1))


def main() -> None:
    replace_once(
        VENDOR / "Cargo.toml",
        "[lib]\nname = \"fdeflate\"",
        "[features]\nnexatrode = []\n\n[lib]\nname = \"fdeflate\"",
    )
    lib = VENDOR / "src/lib.rs"
    text = lib.read_text()
    canonical = (
        '#![cfg_attr(feature = "nexatrode", no_std)]\n'
        '#![cfg_attr(feature = "nexatrode", feature(alloc_io))]\n'
        "#![forbid(unsafe_code)]\n"
        "#![warn(missing_docs)]\n\n"
        '#[cfg(feature = "nexatrode")]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\nuse alloc::vec;'
    )
    start = text.find('#![cfg_attr(feature = "nexatrode", no_std)]')
    if start < 0:
        start = text.find("#![forbid(unsafe_code)]")
    end = text.find("\nmod compress;", start)
    if start < 0 or end < 0:
        raise SystemExit("fdeflate crate attributes moved; review the target patch")
    lib.write_text(text[:start] + canonical + text[end:])
    replace_once(
        VENDOR / "src/compress.rs",
        "use std::io::{self, Seek, SeekFrom, Write};",
        "#[cfg(feature = \"nexatrode\")]\n"
        "use alloc::{io::{self, Seek, SeekFrom, Write}, vec::Vec};\n"
        "#[cfg(not(feature = \"nexatrode\"))]\n"
        "use std::io::{self, Seek, SeekFrom, Write};",
    )
    replace_once(
        VENDOR / "src/decompress.rs",
        "use simd_adler32::Adler32;",
        "#[cfg(feature = \"nexatrode\")]\n"
        "use alloc::{boxed::Box, vec, vec::Vec};\n\n"
        "use simd_adler32::Adler32;",
    )
    replace_once(
        VENDOR / "src/huffman.rs",
        "use crate::decompress::{EXCEPTIONAL_ENTRY, LITERAL_ENTRY, SECONDARY_TABLE_ENTRY};",
        "#[cfg(feature = \"nexatrode\")]\nuse alloc::vec::Vec;\n\n"
        "use crate::decompress::{EXCEPTIONAL_ENTRY, LITERAL_ENTRY, SECONDARY_TABLE_ENTRY};",
    )
    ensure_feature_dependency(
        PORT / "Libraries/LibWeb/Rust/Cargo.toml",
        'nexatrode = ["libcompress_rust/nexatrode", "ak/nexatrode-html-profile"]',
        'nexatrode = ["libcompress_rust/nexatrode", "ak/nexatrode-html-profile", "libgfx_rust/nexatrode"]',
        '"libgfx_rust/nexatrode"',
    )
    ensure_feature_dependency(
        PORT / "Libraries/LibGfx/Rust/Cargo.toml",
        'allocator = ["dep:ladybird_allocator"]',
        'allocator = ["dep:ladybird_allocator"]\nnexatrode = ["png/nexatrode", "libcompress_rust/nexatrode", "ak/nexatrode-event-loop-profile"]',
        'nexatrode = ["png/nexatrode"',
    )
    replace_once(
        PORT.parent / "vendor/png/Cargo.toml",
        "[features]\nbenchmarks = []",
        '[features]\nnexatrode = ["fdeflate/nexatrode"]\nbenchmarks = []',
    )
    # The Microkit embedding protection domain installs its own bounded
    # global allocator. LibAllocator's desktop fallback to System is not
    # available on target_os=none, so route only that target through alloc.
    allocator_runtime = PORT / "Libraries/LibAllocator/src/runtime.rs"
    replace_once(
        allocator_runtime,
        """    #[cfg(not(any(ladybird_links_ak, ladybird_native_heap)))]
    {
        let _ = domain;
        // SAFETY: Standalone builds use the system allocator with a nonempty layout.
        unsafe { std::alloc::System.alloc(layout) }
    }
""",
        """    #[cfg(all(target_os = \"none\", not(any(ladybird_links_ak, ladybird_native_heap))))]
    {
        let _ = domain;
        // SAFETY: The embedding Microkit protection domain installs its bounded global allocator.
        unsafe { alloc::alloc::alloc(layout) }
    }
    #[cfg(all(not(target_os = \"none\"), not(any(ladybird_links_ak, ladybird_native_heap))))]
    {
        let _ = domain;
        // SAFETY: Standalone host builds use the system allocator with a nonempty layout.
        unsafe { std::alloc::System.alloc(layout) }
    }
""",
    )
    replace_once(
        allocator_runtime,
        "        #[cfg(not(any(ladybird_links_ak, ladybird_native_heap)))]\n"
        "        std::alloc::System.dealloc(pointer, layout);",
        "        #[cfg(all(target_os = \"none\", not(any(ladybird_links_ak, ladybird_native_heap))))]\n"
        "        alloc::alloc::dealloc(pointer, layout);\n"
        "        #[cfg(all(not(target_os = \"none\"), not(any(ladybird_links_ak, ladybird_native_heap))))]\n"
        "        std::alloc::System.dealloc(pointer, layout);",
    )
    replace_once(
        allocator_runtime,
        "        #[cfg(not(any(ladybird_links_ak, ladybird_native_heap)))]\n"
        "        {\n"
        "            std::alloc::System.realloc(pointer, old, new.size())\n"
        "        }",
        "        #[cfg(all(target_os = \"none\", not(any(ladybird_links_ak, ladybird_native_heap))))]\n"
        "        {\n"
        "            alloc::alloc::realloc(pointer, old, new.size())\n"
        "        }\n"
        "        #[cfg(all(not(target_os = \"none\"), not(any(ladybird_links_ak, ladybird_native_heap))))]\n"
        "        {\n"
        "            std::alloc::System.realloc(pointer, old, new.size())\n"
        "        }",
    )
    allocator_lib = PORT / "Libraries/LibAllocator/src/lib.rs"
    allocator_text = allocator_lib.read_text()
    # Earlier staged runs may have inserted an extra alloc import before the
    # original crate attribute. Keep the upstream attribute/import block once.
    allocator_text = allocator_text.replace(
        "#![no_std]\n\nextern crate alloc;\n\n#![no_std]\n",
        "#![no_std]\n",
        1,
    )
    allocator_lib.write_text(allocator_text)
    replace_once(
        PORT / "Libraries/LibWeb/Rust/Cargo.toml",
        'indexmap = "2"',
        'indexmap = { version = "2", default-features = false }',
    )
    replace_once(
        PORT / "Libraries/LibGC/RustAPI/Cargo.toml",
        'indexmap = "2"',
        'indexmap = { version = "2", default-features = false }',
    )
    rayon_source = ROOT / "experiments/ladybird-native-dom/rayon-sequential"
    rayon_target = PORT / "Libraries/LibWeb/Rust/rayon-nexatrode"
    if rayon_target.exists():
        shutil.rmtree(rayon_target)
    shutil.copytree(rayon_source, rayon_target)
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    manifest = web_manifest.read_text()
    target_edges = re.compile(
        r"\[target\.'cfg\(not\(target_os = \"none\"\)\)'\.dependencies\]\n"
        r"rayon = \"1\.12\"\n\n"
        r"\[target\.'cfg\(target_os = \"none\"\)'\.dependencies\]\n"
        r"rayon = \{ path = \"rayon-nexatrode\" \}"
    )
    manifest, _ = target_edges.subn('rayon = { path = "rayon-nexatrode" }', manifest)
    if 'rayon = { path = "rayon-nexatrode" }' not in manifest:
        if 'rayon = "1.12"' not in manifest:
            raise SystemExit("Rayon dependency changed; review the sequential profile boundary")
        manifest = manifest.replace('rayon = "1.12"', 'rayon = { path = "rayon-nexatrode" }', 1)
    web_manifest.write_text(manifest)
    print("staged allocation-only codecs and sequential Rayon profile")


if __name__ == "__main__":
    main()
