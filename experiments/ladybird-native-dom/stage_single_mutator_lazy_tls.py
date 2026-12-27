#!/usr/bin/env python3
"""Allow lazy upstream thread-local initializers in the single-mutator profile.

This adapter is valid only while a target protection domain has one mutator.
It preserves upstream per-thread cache semantics within that domain; it is not
cross-thread TLS and must not be enabled for concurrent LibWeb calls.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "build/ladybird-fullweb-review/port/rust-compat/src/lib.rs"

OLD_CELL = '''/// Single-mutator storage used only by the isolated NexatrodeOS parser probe.
/// Replace with real thread-local storage before enabling concurrent parser calls.
pub struct SingleMutatorCell<T>(core::cell::UnsafeCell<T>);
unsafe impl<T> Sync for SingleMutatorCell<T> {}
impl<T> SingleMutatorCell<T> {
    pub const fn new(value:T)->Self { Self(core::cell::UnsafeCell::new(value)) }
    pub fn try_with<R>(&self, f: impl FnOnce(&T) -> R) -> Result<R, ()> { Ok(f(self)) }
}
impl<T> core::ops::Deref for SingleMutatorCell<T> {
    type Target=T;
    fn deref(&self)->&T { unsafe { &*self.0.get() } }
}
'''

NEW_CELL = '''/// Lazy single-mutator storage for one NexatrodeOS protection domain.
/// This is not cross-thread TLS: only one thread may access this cell.
pub struct SingleMutatorCell<T> {
    init: fn() -> T,
    value: sync_once::OnceLock<T>,
}
// SAFETY: the browser profile guarantees one mutator per protection domain.
unsafe impl<T> Sync for SingleMutatorCell<T> {}
impl<T> SingleMutatorCell<T> {
    pub const fn new(init: fn() -> T) -> Self {
        Self { init, value: sync_once::OnceLock::new() }
    }
    fn value(&self) -> &T { self.value.get_or_init(self.init) }
    pub fn try_with<R>(&self, f: impl FnOnce(&T) -> R) -> Result<R, ()> { Ok(f(self.value())) }
}
impl<T> core::ops::Deref for SingleMutatorCell<T> {
    type Target = T;
    fn deref(&self) -> &T { self.value() }
}
'''

OLD_MACRO = '''#[macro_export]
macro_rules! thread_local {
    ($( $(#[$attr:meta])* $vis:vis static $name:ident: $ty:ty = const { $init:expr }; )+) => {$ (
        $(#[$attr])* $vis static $name: $crate::SingleMutatorCell<$ty> =
            $crate::SingleMutatorCell::new($init);
    )+ };
}
'''

NEW_MACRO = '''#[macro_export]
macro_rules! thread_local {
    ($( $(#[$attr:meta])* $vis:vis static $name:ident: $ty:ty = $init:expr; )+) => {$ (
        $(#[$attr])* $vis static $name: $crate::SingleMutatorCell<$ty> =
            $crate::SingleMutatorCell::new(|| $init);
    )+ };
}
'''


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if new in text:
        return text
    if text.count(old) != 1:
        raise SystemExit(f"single-mutator facade boundary changed: {label}")
    return text.replace(old, new, 1)


def main() -> None:
    text = SOURCE.read_text()
    text = replace_once(text, OLD_CELL, NEW_CELL, "lazy thread-local cell")
    text = replace_once(text, OLD_MACRO, NEW_MACRO, "thread_local! macro")
    SOURCE.write_text(text)
    print("staged lazy thread-local initialization for the single-mutator profile")


if __name__ == "__main__":
    main()
