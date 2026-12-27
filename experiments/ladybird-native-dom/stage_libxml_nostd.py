#!/usr/bin/env python3
"""Stage upstream LibXML with allocation-only support and platform CSPRNG."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibXML/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibXML staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def stage() -> None:
    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        '[features]\ndefault = []\nallocator = ["dep:ladybird_allocator"]',
        '[features]\ndefault = []\nallocator = ["dep:ladybird_allocator"]\n'
        'nexatrode = ["dep:std", "ak/nexatrode-html-profile"]',
        "allocation-only target feature",
    )
    replace_once(
        manifest,
        'ak = { path = "../../../AK/Rust" }\n'
        'ladybird_allocator = { path = "../../RustAllocator", optional = true }\n'
        'rustc-demangle = "0.1"',
        'ak = { path = "../../../AK/Rust", default-features = false, features = ["nexatrode-html-profile"] }\n'
        'getrandom = "0.4"\n'
        'ladybird_allocator = { path = "../../RustAllocator", optional = true }\n'
        'rustc-demangle = "0.1"\n'
        'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }',
        "AK profile, platform CSPRNG and compatibility prelude",
    )
    replace_once(
        manifest,
        'crate-type = ["staticlib", "rlib"]',
        'crate-type = ["rlib"]',
        "compose into the protection domain that owns allocation and panic policy",
    )

    source = CRATE / "src/lib.rs"
    replace_once(
        source,
        '#![deny(unsafe_op_in_unsafe_fn)]',
        '#![deny(unsafe_op_in_unsafe_fn)]\n'
        '#![cfg_attr(feature = "nexatrode", no_std)]\n\n'
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\nextern crate std;\n',
        "no-std root and allocation-only compatibility layer",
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
        "target panic=abort policy",
    )

    # no_std removes Rust's alloc-backed prelude. Import the scoped shim in
    # each upstream module that otherwise receives the standard prelude.
    for path in (CRATE / "src").glob("*.rs"):
        if path.name == "lib.rs":
            continue
        text = path.read_text()
        marker = "use "
        index = text.find(marker)
        if index < 0:
            index = next(
                (position for position, line in enumerate(text.splitlines(keepends=True))
                 if line.startswith(("pub ", "const ", "struct ", "enum ", "type ", "fn ", "impl "))),
                -1,
            )
            if index < 0:
                raise SystemExit(f"LibXML module has no import insertion point: {path.name}")
            index = sum(len(line) for line in text.splitlines(keepends=True)[:index])
        prelude_import = '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
        if prelude_import not in text:
            path.write_text(text[:index] + prelude_import + text[index:])
    replace_once(
        source,
        'extern crate std;\n',
        'extern crate std;\n#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n',
        "crate root allocation prelude",
    )

    names = CRATE / "src/names.rs"
    replace_once(
        names,
        'use std::hash::BuildHasher;\nuse std::hash::RandomState;\n',
        '#[cfg(not(feature = "nexatrode"))]\nuse std::hash::{BuildHasher, RandomState};\n',
        "host-only RandomState imports",
    )
    replace_once(
        names,
        '    *SEED.get_or_init(|| RandomState::new().hash_one(0x584D4Cu32) | 1)',
        '    *SEED.get_or_init(|| {\n'
        '        #[cfg(not(feature = "nexatrode"))]\n'
        '        { RandomState::new().hash_one(0x584D4Cu32) | 1 }\n'
        '        #[cfg(feature = "nexatrode")]\n'
        '        {\n'
        '            // Preserve Ladybird\'s unpredictability requirement for attacker-controlled XML names.\n'
        '            let mut seed = [0u8; 8];\n'
        '            getrandom::fill(&mut seed).expect("the platform CSPRNG fills buffers");\n'
        '            u64::from_ne_bytes(seed) | 1\n'
        '        }\n'
        '    })',
        "native CSPRNG for adversarial-name hash seed",
    )
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    lines = web_manifest.read_text().splitlines()
    index = next(i for i, line in enumerate(lines) if line.startswith("nexatrode = ["))
    if '"libxml_rust/nexatrode"' not in lines[index]:
        lines[index] = lines[index][:-1] + ', "libxml_rust/nexatrode"]'
        web_manifest.write_text("\n".join(lines) + "\n")

    compat = PORT / "rust-compat/src/lib.rs"
    replace_once(
        compat,
        'pub mod collections {\n    pub use alloc::collections::*;\n    pub use hashbrown::{HashMap,HashSet};\n}',
        'pub mod collections {\n    pub use alloc::collections::*;\n'
        '    pub use hashbrown::{hash_map, HashMap, HashSet};\n}',
        "upstream collection entry path",
    )
    print("staged LibXML with upstream parser and platform-backed unpredictable hash seed")


if __name__ == "__main__":
    stage()
