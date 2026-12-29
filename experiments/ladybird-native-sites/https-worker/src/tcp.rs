// SPDX-License-Identifier: BSD-2-Clause
//! Dedicated browser transport. Desktop uses a separate wire page/session.
use core::ptr::NonNull;
use nexatrode_guest_https::{PollTransport, StreamError};
use sel4_microkit::{Channel, MessageInfo, debug_println, get_mr, memory_region_symbol};
const SLOT: u32 = if cfg!(feature = "desktop-tcp") { 4 } else { 2 };
const PAGE: usize = if cfg!(feature = "desktop-tcp") { 0 } else { 2 };
const NET: Channel = Channel::new(1);
#[cfg(feature = "worker-client")]
const WORKER_NET: Channel = Channel::new(7);
#[cfg(feature = "worker-client")]
const WORKER_SLOT: u32 = 5;
#[repr(C)]
struct Page {
    magic: u32,
    request_len: u32,
    response_len: u32,
    slot: u32,
    ip: [u8; 4],
    port: u16,
    pad: u16,
    request: [u8; 128],
    response: [u8; 128],
}
pub struct Tcp {
    page: NonNull<Page>,
    base: *mut u8,
    wide: usize,
    slot: u32,
    channel: Channel,
    literal_ip: Option<[u8;4]>,
}
impl Tcp {
    pub fn new() -> Self {
        Self::with_endpoint(memory_region_symbol!(haskell_tcp_page:*mut u8), PAGE, SLOT, NET)
    }

    #[cfg(feature = "worker-client")]
    pub fn for_worker() -> Self {
        Self::with_endpoint(memory_region_symbol!(worker_tcp_page:*mut u8), 0, WORKER_SLOT, WORKER_NET)
    }

    #[cfg(feature = "worker-client")]
    pub fn for_second_worker() -> Self {
        Self::with_endpoint(memory_region_symbol!(worker_tcp_page_2:*mut u8), 0, WORKER_SLOT + 1, Channel::new(9))
    }

    fn with_endpoint(base: NonNull<u8>, offset: usize, slot: u32, channel: Channel) -> Self {
        let base = base.as_ptr();
        let page = unsafe { NonNull::new_unchecked(base.cast::<Page>().add(offset)) };
        unsafe {
            page.as_ptr().write(Page {
                magic: 0x31504354,
                request_len: 0,
                response_len: 0,
                slot,
                ip: [0; 4],
                port: 0,
                pad: 0,
                request: [0; 128],
                response: [0; 128],
            });
        }
        Self {
            page,
            base,
            wide: 0,
            slot,
            channel,
            literal_ip: None,
        }
    }
    fn p(&mut self) -> &mut Page {
        unsafe { self.page.as_mut() }
    }
    fn call(&mut self, label: u64) -> u64 {
        self.p().magic = 0x31504354;
        self.p().slot = self.slot;
        self.channel.pp_call(MessageInfo::new(label, 0)).label()
    }
    pub fn cancel(&mut self) {
        self.call(0x426);
    }
    pub fn dns_start(&mut self, host: &str) -> Result<bool, ()> {
        if host.is_empty() || host.len()>127 {return Err(());}
        self.literal_ip=host.parse::<core::net::Ipv4Addr>().ok().map(|ip|ip.octets());
        if self.literal_ip.is_some(){return Ok(true);}
        let p = self.p();
        p.request[..host.len()].copy_from_slice(host.as_bytes());
        p.request_len = host.len() as u32;
        let reply = self.call(0x440);
        debug_println!("BROWSER_NET|DNS_START|slot={}|length={}|reply=0x{:x}", self.slot, host.len(), reply);
        match reply {
            0x430 | 0x433 => Ok(true),
            0x431 | 0x435 | 0x437 => Ok(false),
            _ => Err(()),
        }
    }
    pub fn dns_poll(&mut self) -> Result<Option<[u8; 4]>, ()> {
        if self.literal_ip.is_some(){return Ok(self.literal_ip.take());}
        let reply = self.call(0x441);
        debug_println!("BROWSER_NET|DNS_POLL|slot={}|reply=0x{:x}", self.slot, reply);
        match reply {
            0x433 if self.p().response_len == 4 => {
                let mut ip = [0u8; 4];
                ip.copy_from_slice(&self.p().response[..4]);
                Ok(Some(ip))
            }
            0x431 | 0x435 | 0x437 => Ok(None),
            _ => Err(()),
        }
    }
    pub fn open(&mut self, ip: [u8; 4], port: u16) -> Result<(), ()> {
        self.p().ip = ip;
        self.p().port = port;
        let reply=self.call(0x421);
        match reply {
            0x430 | 0x432 => Ok(()),
            _ => Err(()),
        }
    }
    pub fn connected(&mut self) -> Result<bool, ()> {
        match self.call(0x422) {
            0x432 => Ok(true),
            0x431 | 0x435 => Ok(false),
            _ => Err(()),
        }
    }
}
impl PollTransport for Tcp {
    type Error = StreamError;
    fn try_write(&mut self, data: &[u8]) -> Result<Option<usize>, Self::Error> {
        let n = data.len().min(128);
        self.p().request[..n].copy_from_slice(&data[..n]);
        self.p().request_len = n as u32;
        match self.call(0x423) {
            0x430 => Ok(Some(n)),
            0x431 | 0x435 => Ok(None),
            _ => Err(StreamError::Unavailable),
        }
    }
    fn try_read(&mut self, out: &mut [u8]) -> Result<Option<usize>, Self::Error> {
        if self.wide == 0 && cfg!(feature = "desktop-tcp") { self.wide=128; }
        if self.wide == 0 {
            let reply = self.channel.pp_call(MessageInfo::new(0x428, 0));
            self.wide = if reply.label() == 0x438 {
                if reply.count() == 1 {
                    (get_mr(0) as usize).clamp(128, 2048)
                } else {
                    1024
                }
            } else {
                128
            };
        }
        let n = out.len().min(self.wide);
        self.p().request_len = n as u32;
        self.p().response_len = 0;
        match self.call(if n > 128 { 0x427 } else { 0x424 }) {
            0x433 => {
                let count = self.p().response_len as usize;
                if count > n {
                    return Err(StreamError::InvalidReply);
                }
                if n > 128 {
                    unsafe {
                        core::ptr::copy_nonoverlapping(
                            self.base.add(2048),
                            out.as_mut_ptr(),
                            count,
                        );
                    }
                } else {
                    out[..count].copy_from_slice(&self.p().response[..count]);
                }
                Ok(if count == 0 { None } else { Some(count) })
            }
            0x431 | 0x435 => Ok(None),
            0x434 => Ok(Some(0)),
            _ => Err(StreamError::Unavailable),
        }
    }
}
