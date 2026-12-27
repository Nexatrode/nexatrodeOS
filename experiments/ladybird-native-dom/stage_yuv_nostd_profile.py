#!/usr/bin/env python3
"""Stage YUV's scalar no-std profile for the Nexatrode target only."""

from pathlib import Path
import shutil
import re

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
VENDOR = PORT.parent / "vendor/yuv"
REGISTRY = Path.home() / ".cargo/registry/src/index.crates.io-1949cf8c6b5b557f/yuv-0.8.20"


def replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if old not in text:
        raise SystemExit(f"YUV source changed at {path.relative_to(ROOT)}")
    path.write_text(text.replace(old, new, 1))


def strip_target_imports(text: str) -> str:
    lines = text.splitlines(keepends=True)
    generated = {
        "use num_traits::Float;",
        "use alloc::{boxed::Box, vec::Vec};",
    }
    output: list[str] = []
    i = 0
    while i < len(lines):
        if lines[i].strip() in generated:
            while output and output[-1].strip() == '#[cfg(feature = "nexatrode")]':
                output.pop()
            i += 1
            continue
        output.append(lines[i])
        i += 1
    return "".join(output)


def main() -> None:
    if not VENDOR.exists():
        if not REGISTRY.is_dir():
            raise SystemExit(f"resolved YUV source missing: {REGISTRY}")
        shutil.copytree(REGISTRY, VENDOR)

    root_manifest = PORT / "Cargo.toml"
    root_text = root_manifest.read_text()
    yuv_patch = 'yuv = { path = "../vendor/yuv" }'
    if re.search(r"(?m)^yuv\s*=", root_text):
        root_text = re.sub(r"(?m)^yuv\s*=.*$", yuv_patch, root_text, count=1)
    else:
        anchor = '[patch.crates-io]\nfdeflate = { path = "../vendor/fdeflate" }\n'
        if anchor not in root_text:
            raise SystemExit("generated Cargo workspace patch section moved")
        root_text = root_text.replace(anchor, anchor + yuv_patch + "\n", 1)
    root_manifest.write_text(root_text)
    replace_once(
        VENDOR / "Cargo.toml",
        '[dependencies.num-traits]\nversion = "0.2.19"',
        '[dependencies.num-traits]\nversion = "0.2.19"\ndefault-features = false\nfeatures = ["libm"]',
    )
    manifest = VENDOR / "Cargo.toml"
    manifest_text = manifest.read_text()
    manifest_text = re.sub(
        r'(?ms)^\[dependencies\.num-traits\]\n.*?(?=^\[dependencies\.rayon\])',
        '[dependencies.num-traits]\nversion = "0.2.19"\ndefault-features = false\nfeatures = ["libm"]\n\n',
        manifest_text,
    )
    manifest.write_text(manifest_text)
    replace_once(
        VENDOR / "Cargo.toml",
        "[features]\navx = []",
        "[features]\nnexatrode = []\navx = []",
    )
    replace_once(
        VENDOR / "src/lib.rs",
        "#![allow(\n",
        '#![cfg_attr(feature = "nexatrode", no_std)]\n#![allow(\n',
    )

    lib = VENDOR / "src/lib.rs"
    text = lib.read_text()
    macro = '''
#[cfg(feature = "nexatrode")]
#[macro_use]
extern crate alloc;

#[cfg(feature = "nexatrode")]
macro_rules! aarch64_feature_detected {
    ("rdm") => { cfg!(target_feature = "rdm") };
    ("fp16") => { cfg!(target_feature = "fp16") };
    ("i8mm") => { cfg!(target_feature = "i8mm") };
}
#[cfg(feature = "nexatrode")]
pub(crate) use aarch64_feature_detected;
#[cfg(not(feature = "nexatrode"))]
macro_rules! aarch64_feature_detected {
    ("rdm") => { std::arch::is_aarch64_feature_detected!("rdm") };
    ("fp16") => { std::arch::is_aarch64_feature_detected!("fp16") };
    ("i8mm") => { std::arch::is_aarch64_feature_detected!("i8mm") };
}
#[cfg(not(feature = "nexatrode"))]
pub(crate) use aarch64_feature_detected;
'''
    start = text.find('#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate alloc;')
    if start < 0:
        end = text.find("\nmod ar30_rgb;")
        start = end
    else:
        end = text.find("\nmod ar30_rgb;", start)
    if start < 0 or end < 0:
        raise SystemExit("YUV crate attribute/module section moved")
    lib.write_text(text[:start] + macro.lstrip("\n") + text[end:])

    for path in (VENDOR / "src").rglob("*.rs"):
        if path == lib:
            continue
        text = path.read_text()
        original = text
        text = strip_target_imports(text)
        for path_name in ("fmt", "error", "marker", "mem", "ops", "ptr"):
            text = text.replace(f"std::{path_name}::", f"core::{path_name}::")
        text = text.replace("std::arch::aarch64::", "core::arch::aarch64::")
        text = text.replace("std::arch::x86_64::", "core::arch::x86_64::")
        text = text.replace("std::arch::x86::", "core::arch::x86::")
        for feature in ("rdm", "fp16", "i8mm"):
            text = text.replace(
                f'std::arch::is_aarch64_feature_detected!("{feature}")',
                f'crate::aarch64_feature_detected!("{feature}")',
            )
        if ".round()" in text or ".powf(" in text:
            lines = text.splitlines(keepends=True)
            insert = next(
                (
                    i
                    for i, line in enumerate(lines)
                    if line.startswith("use ") or line.startswith("#[inline]") or line.startswith("pub ")
                ),
                None,
            )
            if insert is None:
                raise SystemExit(f"YUV imports moved at {path.relative_to(ROOT)}")
            lines.insert(insert, '#[cfg(feature = "nexatrode")]\nuse num_traits::Float;\n')
            text = "".join(lines)
        if "Box<" in text or "Vec<" in text or "vec![" in text:
            lines = text.splitlines(keepends=True)
            insert = next((i for i, line in enumerate(lines) if line.startswith("use ")), None)
            if insert is None:
                raise SystemExit(f"YUV allocation imports moved at {path.relative_to(ROOT)}")
            lines.insert(
                insert,
                '#[cfg(feature = "nexatrode")]\nuse alloc::{boxed::Box, vec::Vec};\n',
            )
            text = "".join(lines)
        if text != original:
            path.write_text(text)

    gfx_manifest = PORT / "Libraries/LibGfx/Rust/Cargo.toml"
    text = gfx_manifest.read_text()
    if 'yuv = { version = "0.8.20", default-features = false, features = ["nexatrode"] }' not in text:
        if 'yuv = "0.8.20"' not in text:
            raise SystemExit("LibGfx YUV dependency moved; review target feature selection")
        text = text.replace('yuv = "0.8.20"', "", 1)
        anchor = "[build-dependencies]\n"
        target_deps = (
            "[target.'cfg(not(target_os = \"none\"))'.dependencies]\n"
            'yuv = "0.8.20"\n\n'
            "[target.'cfg(target_os = \"none\")'.dependencies]\n"
            'yuv = { version = "0.8.20", default-features = false, features = ["nexatrode"] }\n\n'
        )
        if anchor not in text:
            raise SystemExit("LibGfx build dependency section moved")
        text = text.replace(anchor, target_deps + anchor, 1)
        gfx_manifest.write_text(text)
    print("staged YUV target split: upstream host defaults, scalar no-std on Nexatrode")


if __name__ == "__main__":
    main()
