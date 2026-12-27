#!/usr/bin/env python3
"""Stage LibHTTP's Web-platform header algorithms for the no-std target."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"LibHTTP boundary changed at {path.relative_to(ROOT)}")
    path.write_text(text.replace(old, new, 1))


def adapt_header_cow(path: Path) -> None:
    text = path.read_text()
    before, marker, tests = text.partition("#[cfg(test)]")
    if not marker:
        raise SystemExit("HeaderList test boundary changed")
    updated = before.replace("std::borrow::Cow", "Cow")
    if updated == before and "with_normalized_values" not in before:
        raise SystemExit("HeaderList Cow implementation moved")
    path.write_text(updated + marker + tests)


def replace_import_block(path: Path, anchor: str, imports: str) -> None:
    text = path.read_text()
    comment_end = text.find("*/")
    anchor_at = text.find(anchor)
    if comment_end < 0 or anchor_at < 0:
        raise SystemExit(f"import boundary changed at {path.relative_to(ROOT)}")
    path.write_text(text[: comment_end + 2] + "\n\n" + imports + "\n\n" + text[anchor_at:])


def main() -> None:
    manifest = PORT / "Libraries/LibHTTP/Rust/Cargo.toml"
    replace_once(
        manifest,
        "[features]\ndefault = []",
        '[features]\ndefault = []\nnexatrode = ["ak/nexatrode-event-loop-profile"]',
    )
    manifest_text = manifest.read_text().replace('nexatrode = []\n', "")
    manifest_text = manifest_text.replace('crate-type = ["rlib", "staticlib"]', 'crate-type = ["rlib"]', 1)
    manifest.write_text(manifest_text)
    root = PORT / "Libraries/LibHTTP/Rust/src/lib.rs"
    replace_once(
        root,
        "// The unit tests link through it what the libraries that link the crate link it with.",
        '#![cfg_attr(all(feature = "nexatrode", target_os = "none"), no_std)]\n'
        '#[cfg(all(feature = "nexatrode", target_os = "none"))]\n'
        "extern crate alloc;\n\n"
        "// The unit tests link through it what the libraries that link the crate link it with.",
    )
    for module in ("authentication", "cache", "cookie", "hsts", "port", "proxy", "status"):
        replace_once(
            root,
            f"pub mod {module};",
            f'#[cfg(not(all(feature = "nexatrode", target_os = "none")))]\n'
            f"pub mod {module};",
        )

    header = PORT / "Libraries/LibHTTP/Rust/src/header.rs"
    replace_import_block(
        header,
        "use ak::parse_ascii_digits;",
        '#[cfg(all(feature = "nexatrode", target_os = "none"))]\n'
        "use alloc::{collections::BTreeSet, format, string::String, vec, vec::Vec};\n"
        '#[cfg(not(all(feature = "nexatrode", target_os = "none")))]\n'
        "use std::collections::BTreeSet;",
    )

    headers = PORT / "Libraries/LibHTTP/Rust/src/header_list.rs"
    replace_import_block(
        headers,
        "use ak::parse_ascii_digits;",
        '#[cfg(all(feature = "nexatrode", target_os = "none"))]\n'
        "use alloc::{borrow::Cow, rc::Rc as Arc, string::String, vec::Vec};\n"
        '#[cfg(all(feature = "nexatrode", target_os = "none"))]\n'
        "use core::cell::OnceCell as OnceLock;\n"
        '#[cfg(not(all(feature = "nexatrode", target_os = "none")))]\n'
        "use std::sync::{Arc, OnceLock};",
    )
    adapt_header_cow(headers)

    http = PORT / "Libraries/LibHTTP/Rust/src/http.rs"
    replace_once(
        http,
        "use ak::GenericLexer;",
        '#[cfg(all(feature = "nexatrode", target_os = "none"))]\n'
        "use alloc::vec::Vec;\n\n"
        "use ak::GenericLexer;",
    )

    webcommon = PORT / "Libraries/LibWebCommon/Rust/Cargo.toml"
    replace_once(
        webcommon,
        "[features]\ndefault = []",
        '[features]\ndefault = []\nnexatrode = ["ak/nexatrode-event-loop-profile", "libhttp_rust/nexatrode"]',
    )
    webcommon_text = webcommon.read_text().replace('nexatrode = ["libhttp_rust/nexatrode"]\n', "")
    webcommon.write_text(webcommon_text)
    web = PORT / "Libraries/LibWeb/Rust/Cargo.toml"
    web_manifest = web.read_text()
    if '"libwebcommon_rust/nexatrode"' not in web_manifest:
        lines = web_manifest.splitlines(keepends=True)
        for index, line in enumerate(lines):
            if line.startswith("nexatrode = ["):
                lines[index] = line[:-2] + ', "libwebcommon_rust/nexatrode"]\n'
                break
        else:
            raise SystemExit("LibWeb Nexatrode feature changed; review feature propagation")
        web.write_text("".join(lines))
    print("staged no-std LibHTTP web header algorithms")


if __name__ == "__main__":
    main()
