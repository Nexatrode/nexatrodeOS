#!/usr/bin/env python3
"""Build a target-only probe of Ladybird's upstream LibIPC Microkit adapter.

The probe keeps upstream wire.rs and its derive macros, and compiles the
typed MicrokitConnection wrapper against the bounded transport. Its Attachment
is only a slot token for the upstream codec boundary: the wrapper rejects
nonempty attachment lists and this stage does not authorize capability transfer.
"""

from pathlib import Path
import shutil

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
OUT = ROOT / "build/ladybird-fullweb-review/libipc-wire-nostd"
SOURCE = PORT / "Libraries/LibIPC/Rust/src"


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(f"LibIPC wire boundary changed: {label}")
    return text.replace(old, new, 1)


def stage() -> None:
    if not SOURCE.is_dir():
        raise SystemExit("full upstream stage is missing; stage Ladybird first")
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "src").mkdir(parents=True)
    shutil.copy2(SOURCE / "wire.rs", OUT / "src/wire.rs")
    (OUT / "src/wire").mkdir()
    shutil.copy2(SOURCE / "wire/time.rs", OUT / "src/wire/time.rs")
    shutil.copy2(
        ROOT / "experiments/ladybird-native-dom/runtime-adapter/src/upstream_connection.rs",
        OUT / "src/microkit_connection.rs",
    )
    shutil.copy2(
        ROOT / "experiments/ladybird-native-dom/runtime-adapter/src/upstream_async_poster.rs",
        OUT / "src/microkit_async_poster.rs",
    )

    wire_path = OUT / "src/wire.rs"
    wire = wire_path.read_text()
    wire = replace_once(
        wire,
        "#[cfg(windows)]\nuse crate::transport_windows::OwnedDescriptor;\nuse std::collections::VecDeque;\n#[cfg(unix)]\nuse std::os::fd::OwnedFd as OwnedDescriptor;",
        "use alloc::{boxed::Box, collections::VecDeque, string::String, vec::Vec};\n"
        "use core::mem::size_of;\n"
        "use crate::attachment::{Attachment, AttachmentError};\n",
        "alloc/core imports",
    )
    wire = wire.replace("use crate::attachment::Attachment;\n", "")
    wire = wire.replace("use std::", "use core::")
    wire = wire.replace("std::mem::", "core::mem::")
    wire = wire.replace("std::str::", "core::str::")
    wire = wire.replace("std::string::FromUtf8Error", "alloc::string::FromUtf8Error")
    wire = wire.replace("std::sync::Arc", "alloc::sync::Arc")
    wire = wire.replace("std::io::Error", "AttachmentError")
    wire = replace_once(
        wire,
        "    Attachment(AttachmentError),\n}",
        "    Attachment(AttachmentError),\n    TooManyAttachments(usize),\n}",
        "bounded attachment error",
    )
    wire = replace_once(
        wire,
        "#[derive(Default)]\npub struct Encoder {\n    bytes: Vec<u8>,\n    attachments: Vec<Attachment>,\n}",
        "pub struct Encoder {\n"
        "    bytes: Vec<u8>,\n"
        "    attachments: Vec<Attachment>,\n"
        "    max_bytes: Option<usize>,\n"
        "    max_attachments: Option<usize>,\n"
        "    attempted_bytes: usize,\n"
        "    exceeded_byte_limit: bool,\n"
        "    exceeded_attachment_limit: bool,\n"
        "}\n\n"
        "impl Default for Encoder {\n"
        "    fn default() -> Self { Self::with_bytes(Vec::new()) }\n"
        "}",
        "bounded encoder state",
    )
    wire = replace_once(
        wire,
        "            attachments: Vec::new(),\n        }\n    }\n\n    pub fn encode<T: Encode + ?Sized>(&mut self, value: &T) -> Result<(), EncodeError> {",
        "            attachments: Vec::new(),\n"
        "            max_bytes: None,\n"
        "            max_attachments: None,\n"
        "            attempted_bytes: 0,\n"
        "            exceeded_byte_limit: false,\n"
        "            exceeded_attachment_limit: false,\n"
        "        }\n"
        "    }\n\n"
        "    pub fn with_bounds(mut bytes: Vec<u8>, max_bytes: usize, max_attachments: usize) -> Self {\n"
        "        bytes.clear();\n"
        "        Self { bytes, attachments: Vec::new(), max_bytes: Some(max_bytes),\n"
        "            max_attachments: Some(max_attachments), attempted_bytes: 0,\n"
        "            exceeded_byte_limit: false, exceeded_attachment_limit: false }\n"
        "    }\n\n"
        "    pub fn check_bounds(&self) -> Result<(), EncodeError> {\n"
        "        if self.exceeded_byte_limit { return Err(EncodeError::SizeTooLarge(self.attempted_bytes)); }\n"
        "        if self.exceeded_attachment_limit { return Err(EncodeError::TooManyAttachments(self.attachments.len().saturating_add(1))); }\n"
        "        Ok(())\n"
        "    }\n\n"
        "    pub fn encode<T: Encode + ?Sized>(&mut self, value: &T) -> Result<(), EncodeError> {",
        "bounded encoder constructors",
    )
    wire = replace_once(
        wire,
        "    #[inline]\n    pub fn append_bytes(&mut self, bytes: &[u8]) {\n        self.bytes.extend_from_slice(bytes);\n    }",
        "    #[inline]\n    pub fn append_bytes(&mut self, bytes: &[u8]) {\n"
        "        self.attempted_bytes = self.attempted_bytes.checked_add(bytes.len()).unwrap_or(usize::MAX);\n"
        "        if self.max_bytes.is_some_and(|limit| self.attempted_bytes > limit) {\n"
        "            self.exceeded_byte_limit = true;\n"
        "            return;\n"
        "        }\n"
        "        self.bytes.extend_from_slice(bytes);\n"
        "    }",
        "bounded byte append",
    )
    wire = replace_once(
        wire,
        "    pub fn append_attachment(&mut self, attachment: Attachment) {\n        self.attachments.push(attachment);\n    }",
        "    pub fn append_attachment(&mut self, attachment: Attachment) {\n"
        "        if self.max_attachments.is_some_and(|limit| self.attachments.len() >= limit) {\n"
        "            self.exceeded_attachment_limit = true;\n"
        "            return;\n"
        "        }\n"
        "        self.attachments.push(attachment);\n"
        "    }",
        "bounded attachment append",
    )
    wire = replace_once(
        wire,
        "    fn encode_message_with_capacity(self, capacity: usize) -> Result<EncodedMessage, EncodeError>\n    where\n        Self: Sized,\n    {",
        "    fn encode_message_bounded(self, max_bytes: usize, max_attachments: usize) -> Result<EncodedMessage, EncodeError>\n    where\n        Self: Sized,\n    {\n"
        "        let mut encoder = Encoder::with_bounds(Vec::with_capacity(max_bytes), max_bytes, max_attachments);\n"
        "        encoder.encode(&MessageHeader::of::<Self>())?;\n"
        "        encoder.encode_owned(self)?;\n"
        "        encoder.check_bounds()?;\n"
        "        Ok(encoder.finish())\n"
        "    }\n\n"
        "    fn encode_message_with_capacity(self, capacity: usize) -> Result<EncodedMessage, EncodeError>\n    where\n        Self: Sized,\n    {",
        "bounded endpoint encoding",
    )
    wire = replace_once(
        wire,
        "                    let byte_count = elements.len().checked_mul(size_of::<Self>()).ok_or(EncodeError::SizeTooLarge(elements.len()))?;\n                    encoder.bytes.reserve(byte_count);\n                    for element in elements {\n                        encoder.bytes.extend_from_slice(&element.to_ne_bytes());\n                    }",
        "                    let _byte_count = elements.len().checked_mul(size_of::<Self>()).ok_or(EncodeError::SizeTooLarge(elements.len()))?;\n"
        "                    for element in elements { encoder.append_bytes(&element.to_ne_bytes()); }",
        "bounded numeric slices",
    )
    wire = replace_once(
        wire,
        "            encoder.bytes.reserve(self.0.len());\n            encoder.bytes.extend(self.0.iter().map(|&code_unit| code_unit as u8));",
        "            for &code_unit in &self.0 { encoder.append_bytes(&[code_unit as u8]); }",
        "bounded UTF-16 slices",
    )
    wire = replace_once(
        wire,
        "/// `IPC::File`: a file descriptor, which goes as an attachment.\n#[derive(Debug)]\npub struct File(pub OwnedDescriptor);\n\nimpl Encode for File {",
        "/// A typed upstream wire attachment token. This probe does not map it to an OS capability.\n"
        "#[derive(Debug)]\npub struct File(pub Attachment);\n\nimpl Encode for File {",
        "File target type",
    )
    file_start = wire.index("impl Encode for File {")
    endpoint_start = wire.index("/// A message of an endpoint", file_start)
    wire = wire[:file_start] + """impl Encode for File {
    fn encode(&self, encoder: &mut Encoder) -> Result<(), EncodeError> {
        encoder.append_attachment(self.0.clone());
        Ok(())
    }

    fn encode_owned(self, encoder: &mut Encoder) -> Result<(), EncodeError> {
        encoder.append_attachment(self.0);
        Ok(())
    }
}

impl Decode for File {
    fn decode(decoder: &mut Decoder<'_>) -> Result<Self, DecodeError> {
        Ok(Self(decoder.take_attachment()?))
    }
}

""" + wire[endpoint_start:]
    wire_path.write_text(wire)

    (OUT / "Cargo.toml").write_text(f'''[package]
name = "libipc_rust"
version = "0.1.0"
edition = "2024"

[lib]
crate-type = ["rlib"]

[dependencies]
ak = {{ path = "{(PORT / 'AK/Rust').as_posix()}", default-features = false, features = ["nexatrode-event-loop-profile"] }}
ladybird-nexatrode-runtime-adapter = {{ path = "{(ROOT / 'experiments/ladybird-native-dom/runtime-adapter').as_posix()}" }}
libipc_rust_macros = {{ path = "{(PORT / 'Libraries/LibIPC/Rust/macros').as_posix()}" }}

[workspace]
''')
    (OUT / "src/lib.rs").write_text("""#![no_std]
extern crate alloc;
extern crate self as libipc_rust;

pub mod attachment {
    #[derive(Clone, Debug)]
    pub struct Attachment(pub u16);

    #[derive(Clone, Copy, Debug)]
    pub struct AttachmentError;
}

pub mod reply {
    pub struct ReplyTo;
}

pub mod transport_handle {
    pub struct TransportHandle;
}

pub mod wire;
pub mod microkit_connection;
pub mod microkit_async_poster;
""")
    print(f"staged upstream LibIPC Microkit adapter at {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    stage()
