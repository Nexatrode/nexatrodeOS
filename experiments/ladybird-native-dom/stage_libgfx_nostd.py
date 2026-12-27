#!/usr/bin/env python3
"""Stage upstream LibGfx for the single-domain Nexatrode target profile.

This keeps Ladybird's graphics algorithms and adds only the target crate
boundary: no_std, the existing memory-only compatibility facade, a target
prelude, and exclusion of host panic/demangling hooks. It does not add fonts,
IPC, files, threads, or graphics device access.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
CRATE = PORT / "Libraries/LibGfx/Rust"


def replace_once(path: Path, old: str, new: str, label: str) -> None:
    text = path.read_text()
    if new in text:
        return
    if text.count(old) != 1:
        raise SystemExit(f"LibGfx staging boundary changed: {label}")
    path.write_text(text.replace(old, new, 1))


def replace_text_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    if text.count(old) != 1:
        raise SystemExit(f"LibGfx staging boundary changed: {label}")
    return text.replace(old, new, 1)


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


def expose_ak_graphics_profile() -> None:
    manifest = PORT / "AK/Rust/Cargo.toml"
    replace_once(
        manifest,
        'nexatrode-event-loop-profile = ["nexatrode-html-profile"]\n',
        'nexatrode-event-loop-profile = ["nexatrode-html-profile"]\n'
        'nexatrode-gfx-profile = ["nexatrode-event-loop-profile"]\n',
        "AK target graphics feature",
    )
    source = PORT / "AK/Rust/src/lib.rs"
    text = source.read_text()
    for module in ("error", "format", "math"):
        old = f'#[cfg(not(feature = "nexatrode-html-profile"))]\npub mod {module};'
        new = (
            '#[cfg(any(not(feature = "nexatrode-html-profile"), '
            'feature = "nexatrode-gfx-profile"))]\n'
            f'pub mod {module};'
        )
        if module in ("error", "math"):
            text = replace_text_once(text, old, new, f"AK::{module} target support")
        elif new in text:
            text = text.replace(new, old, 1)
    source.write_text(text)
    error_source = PORT / "AK/Rust/src/error.rs"
    replace_once(
        error_source,
        "impl From<std::io::Error> for Error {",
        '#[cfg(not(feature = "nexatrode-gfx-profile"))]\nimpl From<std::io::Error> for Error {',
        "host-only std io conversion",
    )
    replace_once(
        error_source,
        '            return write!(\n                formatter,\n                "{} (errno={})",\n                std::io::Error::from_raw_os_error(self.code),\n                self.code\n            );',
        '#[cfg(feature = "nexatrode-gfx-profile")]\n            return write!(formatter, "errno={}", self.code);\n'
        '#[cfg(not(feature = "nexatrode-gfx-profile"))]\n'
        '            return write!(formatter, "{} (errno={})", std::io::Error::from_raw_os_error(self.code), self.code);',
        "target-safe errno formatting",
    )
    add_feature_edge(CRATE / "Cargo.toml", "nexatrode", "ak/nexatrode-gfx-profile")


def extend_memory_facade() -> None:
    source = PORT / "rust-compat/src/lib.rs"
    text = source.read_text()
    text = replace_text_once(
        text,
        "extern crate alloc;\n",
        "extern crate alloc;\nuse core_maths::CoreFloat;\n",
        "portable float helper import",
    )
    text = replace_text_once(
        text,
        "pub use core::{any,cell,cmp,error,ffi,fmt,hash,iter,marker,mem,num,ops,ptr,slice,str};",
        "pub use core::{any, array, cell, cmp, error, f32, f64, ffi, fmt, hash, iter, marker, mem, num, ops, ptr, slice, str};",
        "core-only namespaces used by LibGfx",
    )
    text = replace_text_once(
        text,
        "pub use alloc::{borrow,boxed,rc,string,vec};",
        "pub use alloc::{borrow, boxed, format, rc, string, vec};",
        "allocation-only format macro",
    )
    text = replace_text_once(
        text,
        "pub use alloc::{borrow::ToOwned,boxed::Box,string::{String,ToString},vec::Vec};",
        "pub use alloc::{borrow::ToOwned, boxed::Box, format, string::{String,ToString}, vec::Vec};",
        "target formatting prelude",
    )
    text = replace_text_once(
        text,
        "pub use core_maths::CoreFloat;",
        "pub use core_maths::CoreFloat;\n    pub use crate::RoundTiesEven;",
        "portable tie-to-even rounding trait",
    )
    text = replace_text_once(
        text,
        "pub trait RefCellWithBorrowMut<T> {",
        "pub trait RoundTiesEven: Sized + Copy { fn round_ties_even(self) -> Self; }\n"
        "impl RoundTiesEven for f32 {\n"
        "    fn round_ties_even(self) -> Self {\n"
        "        if self != self || self >= 16_777_216.0 || self <= -16_777_216.0 { return self; }\n"
        "        let lower = self.floor(); let fraction = self - lower;\n"
        "        if fraction < 0.5 { lower } else if fraction > 0.5 { lower + 1.0 }\n"
        "        else if (lower as i32) & 1 == 0 { lower } else { lower + 1.0 }\n"
        "    }\n}\n"
        "impl RoundTiesEven for f64 {\n"
        "    fn round_ties_even(self) -> Self {\n"
        "        if self != self || self >= 9_007_199_254_740_992.0 || self <= -9_007_199_254_740_992.0 { return self; }\n"
        "        let lower = self.floor(); let fraction = self - lower;\n"
        "        if fraction < 0.5 { lower } else if fraction > 0.5 { lower + 1.0 }\n"
        "        else if (lower as i64) & 1 == 0 { lower } else { lower + 1.0 }\n"
        "    }\n}\n"
        "pub trait RefCellWithBorrowMut<T> {",
        "memory-only portable rounding compatibility",
    )
    text = replace_text_once(
        text,
        "pub mod sync {\n    pub use alloc::sync::{Arc, Weak};\n    pub use core::sync::atomic;\n    pub use crate::{sync_mutex::Mutex, sync_once::OnceLock};\n}",
        "pub mod sync {\n    pub use alloc::sync::{Arc, Weak};\n    pub use core::sync::atomic;\n    pub use crate::{sync_mutex::{Mutex, MutexGuard}, sync_once::OnceLock, LazyLock, PoisonError};\n}\n"
        "pub struct PoisonError<T>(T);\n"
        "impl<T> core::fmt::Debug for PoisonError<T> { fn fmt(&self, f: &mut core::fmt::Formatter<'_>) -> core::fmt::Result { f.write_str(\"PoisonError { .. }\") } }\n"
        "impl<T> PoisonError<T> { pub fn into_inner(self) -> T { self.0 } }\n"
        "pub struct LazyLock<T> { init: fn() -> T, value: sync_once::OnceLock<T> }\n"
        "unsafe impl<T> Sync for LazyLock<T> {}\n"
        "impl<T> LazyLock<T> { pub const fn new(init: fn() -> T) -> Self { Self { init, value: sync_once::OnceLock::new() } } }\n"
        "impl<T> core::ops::Deref for LazyLock<T> { type Target = T; fn deref(&self) -> &T { self.value.get_or_init(self.init) } }",
        "single-mutator sync facade types",
    )
    text = replace_text_once(
        text,
        "pub fn lock(&self) -> Result<MutexGuard<'_, T>, ()> {",
        "pub fn lock(&self) -> Result<MutexGuard<'_, T>, super::PoisonError<MutexGuard<'_, T>>> {",
        "mutex compatibility result",
    )
    text = replace_text_once(
        text,
        "    impl<T> Deref for MutexGuard<'_, T> { type Target = T; fn deref(&self) -> &T { unsafe { &*self.mutex.value.get() } } }",
        "    impl<T: Default> Default for Mutex<T> { fn default() -> Self { Self::new(T::default()) } }\n"
        "    impl<T> Deref for MutexGuard<'_, T> { type Target = T; fn deref(&self) -> &T { unsafe { &*self.mutex.value.get() } } }",
        "defaultable target mutex",
    )
    old_set = "pub fn set(&mut self, value: T) -> Result<(), T> { let slot = self.0.get_mut(); if slot.is_some() { Err(value) } else { *slot = Some(value); Ok(()) } }"
    new_set = "pub fn set(&self, value: T) -> Result<(), T> { unsafe { let slot = &mut *self.0.get(); if slot.is_some() { Err(value) } else { *slot = Some(value); Ok(()) } } }"
    if old_set in text:
        text = text.replace(old_set, new_set, 1)
    elif new_set not in text:
        text = replace_text_once(
            text,
            "        pub fn take(&mut self) -> Option<T> { self.0.get_mut().take() }\n",
            "        pub fn take(&mut self) -> Option<T> { self.0.get_mut().take() }\n"
            f"        {new_set}\n",
            "upstream OnceLock set API",
        )
    if "impl<T> Default for OnceLock<T>" not in text:
        text = replace_text_once(
            text,
            f"        {new_set}\n"
            "    }\n}",
            f"        {new_set}\n"
            "    }\n"
            "    impl<T> Default for OnceLock<T> { fn default() -> Self { Self::new() } }\n}",
            "upstream OnceLock default API",
        )
    # The source facade has no PNG encoder/file API. LibGfx's browser profile
    # decodes images through the isolated service and does not encode them.
    SOURCE_GFX = CRATE / "src/lib.rs"
    source_text = SOURCE_GFX.read_text()
    source_text = replace_text_once(
        source_text,
        "pub mod png_encoder;",
        '#[cfg(not(feature = "nexatrode"))]\npub mod png_encoder;',
        "host-only PNG encoder module",
    )
    SOURCE_GFX.write_text(source_text)
    source.write_text(text)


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

    source = CRATE / "src/lib.rs"
    root_profile = (
        '#![cfg_attr(feature = "nexatrode", no_std)]\n'
        '#[cfg(feature = "nexatrode")]\nextern crate alloc;\n'
        '#[cfg(feature = "nexatrode")]\n#[macro_use]\nextern crate std;\n'
        '#[cfg(feature = "nexatrode")]\nuse std::prelude::*;\n\n'
    )
    root_text = source.read_text().replace(root_profile, "")
    source.write_text(root_profile + root_text)
    replace_once(
        source,
        "#[path = \"../../../RustDemangle.rs\"]\nmod rust_demangle;",
        "#[cfg(not(feature = \"nexatrode\"))]\n"
        "#[path = \"../../../RustDemangle.rs\"]\nmod rust_demangle;",
        "host-only symbol demangler",
    )
    replace_once(
        source,
        "#[path = \"../../../RustPanic.rs\"]\nmod rust_panic;",
        "#[cfg(not(feature = \"nexatrode\"))]\n"
        "#[path = \"../../../RustPanic.rs\"]\nmod rust_panic;",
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
        # Keep inner/module attributes at the top of the Rust source file.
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

    expose_ak_graphics_profile()
    extend_memory_facade()

    print("staged upstream LibGfx with the Nexatrode single-domain no_std profile")


if __name__ == "__main__":
    main()
