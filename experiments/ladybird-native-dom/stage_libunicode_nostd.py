#!/usr/bin/env python3
"""Stage upstream Unicode code and ICU calendar data for Microkit without std."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibUnicode/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibUnicode staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def add_module_prelude(path: Path) -> None:
    text = path.read_text()
    prelude = '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
    text = text.replace(prelude, "")
    lines = text.splitlines(keepends=True)
    line_index = next(
        (i for i, line in enumerate(lines) if line.startswith(("use ", "pub use "))),
        None,
    )
    if line_index is None:
        line_index = next(
            (i for i, line in enumerate(lines)
             if line.startswith(("#[", "pub ", "const ", "struct ", "enum ", "type ", "fn ", "impl "))),
            None,
        )
    if line_index is None:
        return
    index = sum(len(line) for line in lines[:line_index])
    path.write_text(text[:index] + prelude + text[index:])


def add_feature(manifest: Path, feature: str, edge: str) -> None:
    lines = manifest.read_text().splitlines()
    if "[features]" not in lines:
        insertion = next(i for i, line in enumerate(lines) if line.startswith("[dependencies]"))
        lines[insertion:insertion] = ["[features]", f'{feature} = ["{edge}"]', ""]
        manifest.write_text("\n".join(lines) + "\n")
        return
    feature_index = next(i for i, line in enumerate(lines) if line == "[features]")
    next_table = next(
        (i for i in range(feature_index + 1, len(lines)) if lines[i].startswith("[")),
        len(lines),
    )
    existing = next(
        (i for i in range(feature_index + 1, next_table) if lines[i].startswith(feature + " = ")),
        None,
    )
    if existing is None:
        lines.insert(next_table, f'{feature} = ["{edge}"]')
    elif f'"{edge}"' not in lines[existing]:
        line = lines[existing]
        if not line.endswith("]"):
            raise SystemExit(f"feature format changed in {manifest.name}: {feature}")
        lines[existing] = line[:-1] + f', "{edge}"]'
    manifest.write_text("\n".join(lines) + "\n")


def stage() -> None:
    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        'ak = { path = "../../../AK/Rust", default-features = false, features = ["nexatrode-html-profile"] }',
        'ak = { path = "../../../AK/Rust" }',
        "keep AK target feature opt-in",
    )
    replace_once(
        manifest,
        'allocator = ["dep:ladybird_allocator"]\nidna = []',
        'allocator = ["dep:ladybird_allocator"]\nidna = []\n'
        'nexatrode = ["dep:std", "ak/nexatrode-html-profile"]',
        "allocation-only target feature",
    )
    replace_once(
        manifest,
        'ak = { path = "../../../AK/Rust" }\n'
        'calendrical_calculations = "=0.2.4"\n'
        'icu_calendar = { version = "=2.4.0", features = ["compiled_data"] }\n'
        'ladybird_allocator = { path = "../../RustAllocator", optional = true }\n'
        'rustc-demangle = "0.1"',
        'ak = { path = "../../../AK/Rust" }\n'
        'calendrical_calculations = "=0.2.4"\n'
        'icu_calendar = { version = "=2.4.0", default-features = false, features = ["compiled_data", "ixdtf"] }\n'
        'ladybird_allocator = { path = "../../RustAllocator", optional = true }\n'
        'rustc-demangle = "0.1"\n'
        'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }',
        "no-std ICU profile and scoped compatibility prelude",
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
        '#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;',
        '#![cfg_attr(feature = "nexatrode", no_std)]\n\n'
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\nextern crate std;\n'
        '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
        '#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;',
        "no-std root profile",
    )
    replace_once(
        source,
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;\n\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;\n\n'
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        "host-only demangle and panic initialization",
    )
    replace_once(
        source,
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;\n\n'
        '#[cfg(feature = "nexatrode")]\nmod rust_panic {\n'
        '    pub(crate) fn abort_on_panic<F: FnOnce() -> R, R>(f: F) -> R { f() }\n'
        '}',
        "target panic=abort policy",
    )
    for path in (CRATE / "src").glob("*.rs"):
        if path.name != "lib.rs":
            add_module_prelude(path)
    # Carry the feature through existing dependency edges to unify the one
    # target profile throughout Web's URL and regex dependency graph.
    compiler = PORT / "Libraries/LibRegex/Compiler/Rust/Cargo.toml"
    regex = PORT / "Libraries/LibRegex/Rust/Cargo.toml"
    url = PORT / "Libraries/LibURL/Rust/Cargo.toml"
    web_manifest = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    add_feature(compiler, "nexatrode", "libunicode_rust/nexatrode")
    add_feature(regex, "nexatrode", "libunicode_rust/nexatrode")
    add_feature(regex, "nexatrode", "libregex_compiler/nexatrode")
    add_feature(url, "nexatrode", "libunicode_rust/nexatrode")
    add_feature(url, "nexatrode", "libregex_compiler/nexatrode")
    add_feature(url, "nexatrode", "libregex_rust/nexatrode")
    lines = web_manifest.read_text().splitlines()
    index = next(i for i, line in enumerate(lines) if line.startswith("nexatrode = "))
    line = lines[index].replace(', "libunicode_rust/nexatrode"', "")
    for edge in ("liburl_rust/nexatrode", "libregex_rust/nexatrode", "libregex_compiler/nexatrode"):
        if f'"{edge}"' not in line:
            line = line[:-1] + f', "{edge}"]'
    lines[index] = line
    web_manifest.write_text("\n".join(lines) + "\n")
    print("staged upstream Unicode and compiled ICU calendar data for the alloc-only target")


if __name__ == "__main__":
    stage()
