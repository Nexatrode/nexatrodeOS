#!/usr/bin/env python3
"""Stage upstream LibURL for the bounded, single-domain Nexatrode profile."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibURL/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibURL staging boundary changed: {label}")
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
    manifest = CRATE / "Cargo.toml"
    replace_once(
        manifest,
        'rustc-demangle = "0.1"\n',
        'rustc-demangle = "0.1"\n'
        'std = { package = "nexatrode-libjs-std", path = "../../../rust-compat", optional = true }\n',
        "memory-only compatibility facade",
    )
    add_feature_edge(manifest, "nexatrode", "dep:std")
    replace_once(
        manifest,
        'crate-type = ["rlib", "staticlib"]',
        'crate-type = ["rlib"]',
        "embed in the owning protection domain",
    )

    source = CRATE / "src/lib.rs"
    root_profile = (
        '#![cfg_attr(feature = "nexatrode", no_std)]\n'
        '#[cfg(feature = "nexatrode")]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate std;\n'
        '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
    )
    source.write_text(root_profile + source.read_text().replace(root_profile, ""))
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
        "host-only panic hook",
    )

    for path in (CRATE / "src").rglob("*.rs"):
        if path == source:
            continue
        text = path.read_text()
        target_import = '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
        if target_import in text:
            continue
        lines = text.splitlines(keepends=True)
        index = next(
            (i for i, line in enumerate(lines) if line.startswith(("use ", "pub use "))),
            None,
        )
        if index is None:
            index = next(
                (i for i, line in enumerate(lines) if not line.startswith(("//", "#![", "#[", "\n"))),
                None,
            )
        if index is not None:
            lines.insert(index, target_import)
            path.write_text("".join(lines))

    print("staged upstream LibURL with the Nexatrode single-domain no_std profile")


if __name__ == "__main__":
    main()
