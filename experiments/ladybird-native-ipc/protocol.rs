use alloc::vec::Vec;
use libipc_rust::attachment::Attachment;
use libipc_rust::wire::{AsyncMessage, Decode, Encode, EndpointMessage, File, SyncMessage};

pub struct BrowserEndpoint;

#[derive(Encode, Decode)]
pub struct Ping {
    pub nonce: u64,
}

#[derive(Encode, Decode)]
pub struct Pong {
    pub nonce: u64,
    pub value: u64,
}

#[derive(Encode, Decode)]
pub struct LargePing {
    pub payload: Vec<u8>,
}

#[derive(Encode, Decode)]
pub struct AttachedPing {
    pub file: File,
}

#[derive(Encode, Decode)]
pub struct AsyncPing {
    pub nonce: u64,
}

impl EndpointMessage for Ping {
    const ENDPOINT_MAGIC: u32 = 0x4e58_4252;
    const MESSAGE_ID: i32 = 0x11;
    type Endpoint = BrowserEndpoint;
}

impl SyncMessage for Ping {
    type Response = Pong;
}

impl EndpointMessage for LargePing {
    const ENDPOINT_MAGIC: u32 = 0x4e58_4252;
    const MESSAGE_ID: i32 = 0x13;
    type Endpoint = BrowserEndpoint;
}

impl SyncMessage for LargePing {
    type Response = Pong;
}

impl EndpointMessage for AttachedPing {
    const ENDPOINT_MAGIC: u32 = 0x4e58_4252;
    const MESSAGE_ID: i32 = 0x14;
    type Endpoint = BrowserEndpoint;
}

impl SyncMessage for AttachedPing {
    type Response = Pong;
}

impl EndpointMessage for AsyncPing {
    const ENDPOINT_MAGIC: u32 = 0x4e58_4252;
    const MESSAGE_ID: i32 = 0x15;
    type Endpoint = BrowserEndpoint;
}

impl AsyncMessage for AsyncPing {
    type Response = Pong;
}

impl EndpointMessage for Pong {
    const ENDPOINT_MAGIC: u32 = 0x4e58_4252;
    const MESSAGE_ID: i32 = 0x12;
    type Endpoint = BrowserEndpoint;
}
