#!/usr/bin/env python3
"""Stage upstream LibRegex for the single-mutator Microkit target profile.

This is a compile profile for one Microkit protection domain. It reuses the
memory-only compatibility facade and its single-mutator thread-local storage;
it is not a profile for a multithreaded LibWeb runtime.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibRegex/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibRegex staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def add_feature_edge(path: Path, feature_name: str, edge: str) -> None:
    lines = path.read_text().splitlines()
    prefix = f"{feature_name} = ["
    matches = [i for i, line in enumerate(lines) if line.startswith(prefix)]
    if len(matches) != 1:
        raise SystemExit(f"expected one {feature_name} feature in {path}")
    index = matches[0]
    if f'"{edge}"' not in lines[index]:
        if not lines[index].endswith("]"):
            raise SystemExit(f"feature format changed in {path}: {feature_name}")
        lines[index] = lines[index][:-1] + f', "{edge}"]'
        path.write_text("\n".join(lines) + "\n")


def main() -> None:
    compiler_manifest = PORT / "Libraries/LibRegex/Compiler/Rust/Cargo.toml"
    replace_once(
        compiler_manifest,
        'ak = { path = "../../../../AK/Rust", default-features = false, '
        'features = ["nexatrode-event-loop-profile"] }',
        'ak = { path = "../../../../AK/Rust" }',
        "restore upstream host AK dependency",
    )
    add_feature_edge(compiler_manifest, "nexatrode", "ak/nexatrode-event-loop-profile")

    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        'ak = { path = "../../../AK/Rust", default-features = false, '
        'features = ["nexatrode-html-profile"] }',
        'ak = { path = "../../../AK/Rust" }',
        "keep AK target feature opt-in",
    )
    replace_once(
        manifest,
        'rustc-demangle = "0.1"\n',
        'rustc-demangle = "0.1"\n'
        'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }\n',
        "memory-only compatibility facade",
    )
    add_feature_edge(manifest, "nexatrode", "ak/nexatrode-event-loop-profile")
    replace_once(
        manifest,
        'crate-type = ["staticlib", "rlib"]',
        'crate-type = ["rlib"]',
        "embed the target library in its owning protection domain",
    )

    source = CRATE / "src/lib.rs"
    replace_once(
        source,
        '#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;\n',
        '#![cfg_attr(feature = "nexatrode", no_std)]\n'
        '#[cfg(feature = "nexatrode")]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate std;\n'
        '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
        '#[cfg(feature = "allocator")]\nextern crate ladybird_allocator;\n',
        "no-std crate root and target prelude",
    )
    replace_once(
        source,
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;',
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustDemangle.rs"]\nmod rust_demangle;',
        "host-only symbol demangler",
    )
    replace_once(
        source,
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        '#[cfg(not(feature = "nexatrode"))]\n'
        '#[path = "../../../RustPanic.rs"]\nmod rust_panic;',
        "host panic hook (target uses panic=abort)",
    )
    for path in (CRATE / "src").rglob("*.rs"):
        if path.name == "lib.rs":
            continue
        text = path.read_text()
        target_import = '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
        if target_import in text:
            continue
        lines = text.splitlines(keepends=True)
        # Preserve module documentation and crate/module attributes, then put
        # the target-only prelude before the first ordinary import or item.
        index = next(
            (i for i, line in enumerate(lines) if line.startswith(("use ", "pub use "))),
            None,
        )
        if index is None:
            index = next(
                (i for i, line in enumerate(lines) if not line.startswith(("//", "#![", "#[", "\n"))),
                None,
            )
        if index is None:
            continue
        lines.insert(index, target_import)
        path.write_text("".join(lines))

    print("staged upstream LibRegex with the explicit single-mutator Microkit profile")


if __name__ == "__main__":
    main()
