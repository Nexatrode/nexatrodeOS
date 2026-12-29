// SPDX-License-Identifier: BSD-2-Clause
#![no_std]
#![no_main]
extern crate alloc;
use alloc::string::String;
#[path = "../../../../rust/src/freestanding.rs"]
mod freestanding;
mod http;
mod authority;
mod address_policy;
mod phase;
mod tcp;
use phase::{Phase, RetryAction};
use core::{
    ptr::{self, NonNull},
    sync::atomic::{AtomicU32, Ordering},
};
use nexatrode_guest_https::{PlaintextSink, Session};
use sel4_microkit::{
    Channel, ChannelSet, Handler, Infallible, MessageInfo, debug_println, get_mr,
    memory_region_symbol, protection_domain, set_mr,
};
const CLIENT_COUNT: usize = if cfg!(feature = "worker-client") { 3 } else { 1 };
const CLIENT: Channel = Channel::new(0);
#[cfg(feature = "worker-client")]
const WORKER_CLIENT: Channel = Channel::new(6);
#[cfg(feature = "worker-client")]
const WORKER_CLIENT_2: Channel = Channel::new(8);
const ENTROPY: Channel = Channel::new(2);
const TIMER: Channel = Channel::new(3);
const BROWSER_ENTROPY: Channel = Channel::new(5);
const BROWSER_ENTROPY_REQUEST: u64 = 0x402;
const BROWSER_ENTROPY_OK: u64 = 0x400;
const BROWSER_ENTROPY_UNAVAILABLE: u64 = 0x4ff;
const MAGIC: u32 = 0x31535448;
const DNS_RETRIES: u8 = 2;
const DNS_RETRY_BACKOFF_MS: u64 = 250;
#[global_allocator]
static HEAP: sel4_dlmalloc::DeferredStaticDlmalloc<sel4_microkit::_private::heap::RawOneShotMutex> =
    sel4_dlmalloc::DeferredStaticDlmalloc::new();
getrandom::register_custom_getrandom!(random);
fn random(out: &mut [u8]) -> Result<(), getrandom::Error> {
    for chunk in out.chunks_mut(16) {
        let reply = ENTROPY.pp_call(MessageInfo::new(0x401, 0));
        if reply.label() != 0x400 || reply.count() != 2 {
            out.fill(0);
            return Err(getrandom::Error::from(
                core::num::NonZeroU32::new(getrandom::Error::CUSTOM_START).unwrap(),
            ));
        }
        let mut sample = [0u8; 16];
        sample[..8].copy_from_slice(&get_mr(0).to_le_bytes());
        sample[8..].copy_from_slice(&get_mr(1).to_le_bytes());
        chunk.copy_from_slice(&sample[..chunk.len()]);
        sample.fill(0);
    }
    Ok(())
}
#[repr(C)]
struct Request {
    magic: u32,
    seq: AtomicU32,
    command: u32,
    length: u32,
    body_length: u32,
    reserved: u32,
    url: [u8; 2048],
}
#[repr(C)]
struct Reply {
    magic: u32,
    seq: u32,
    state: AtomicU32,
    error: u32,
    status: u32,
    headers_len: u32,
    body_len: u32,
    reserved: u32,
    headers: [u8; 16384],
    body: [u8; http::BODY_MAX],
}
const _: () = assert!(core::mem::size_of::<Reply>() <= 0x205000);
const _: () = assert!(core::mem::size_of::<Request>() <= 4096);
struct Job {
    seq: u32,
    url: http::Url,
    origin: Option<String>,
    method: String,
    headers: String,
    phase: Phase,
    dns_retries: u8,
    dns_retry_at: u64,
    tls: Option<Session>,
    response: http::Response,
    csp_report_body: Option<alloc::vec::Vec<u8>>,
    request_body: Option<alloc::vec::Vec<u8>>,
    started: u64,
    progress: u64,
    wire: u64,
}
impl Drop for Job {
    fn drop(&mut self) {
        if let Some(body) = self.csp_report_body.as_mut() {
            body.fill(0);
        }
        if let Some(body) = self.request_body.as_mut() {
            body.fill(0);
        }
    }
}
#[derive(Clone, Copy)]
struct ClientEndpoint {
    request: NonNull<Request>,
    reply: NonNull<Reply>,
    #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
    upload: Option<NonNull<u8>>,
    notify: Channel,
    seen: u32,
}
struct Worker {
    clients: [ClientEndpoint; CLIENT_COUNT],
    rtc: NonNull<u32>,
    tcp: [tcp::Tcp; CLIENT_COUNT],
    jobs: [Option<Job>; CLIENT_COUNT],
}
impl PlaintextSink for http::Response {
    fn append(&mut self, b: &[u8]) {
        self.append(b)
    }
    fn complete(&self) -> bool {
        self.complete()
    }
}
fn ms() -> u64 {
    let ticks: u64;
    let freq: u64;
    unsafe {
        core::arch::asm!("mrs {}, cntpct_el0",out(reg)ticks);
        core::arch::asm!("mrs {}, cntfrq_el0",out(reg)freq);
    }
    ticks / freq * 1000 + (ticks % freq) * 1000 / freq
}
#[protection_domain]
fn init() -> Worker {
    let heap = memory_region_symbol!(https_heap:*mut u8);
    HEAP.set_bounds(sel4_dlmalloc::StaticHeapBounds::new(
        heap.as_ptr(),
        0x1000000,
    ))
    .unwrap();
    let reply = memory_region_symbol!(https_response:*mut Reply);
    unsafe {
        ptr::write_bytes(
            reply.as_ptr().cast::<u8>(),
            0,
            core::mem::size_of::<Reply>(),
        );
        (*reply.as_ptr()).magic = MAGIC;
    }
    let browser = ClientEndpoint {
        request: memory_region_symbol!(https_request:*mut Request),
        reply,
        #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
        upload: NonNull::new(*sel4_microkit::var!(https_upload: usize = 0) as *mut u8),
        notify: CLIENT,
        seen: 0,
    };
    #[cfg(feature = "worker-client")]
    let clients = [browser, ClientEndpoint {
        request: memory_region_symbol!(worker_https_request:*mut Request),
        reply: memory_region_symbol!(worker_https_response:*mut Reply),
        #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
        upload: NonNull::new(*sel4_microkit::var!(worker_https_upload: usize = 0) as *mut u8),
        notify: WORKER_CLIENT,
        seen: 0,
    }, ClientEndpoint {
        request: memory_region_symbol!(worker_https_request_2:*mut Request),
        reply: memory_region_symbol!(worker_https_response_2:*mut Reply),
        #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
        upload: NonNull::new(*sel4_microkit::var!(worker_https_upload_2: usize = 0) as *mut u8),
        notify: WORKER_CLIENT_2,
        seen: 0,
    }];
    #[cfg(not(feature = "worker-client"))]
    let clients = [browser];
    #[cfg(feature = "worker-client")]
    unsafe {
        for client in &clients[1..] {
            let worker_reply = client.reply.as_ptr();
            ptr::write_bytes(worker_reply.cast::<u8>(), 0, core::mem::size_of::<Reply>());
            (*worker_reply).magic = MAGIC;
        }
    }
    #[cfg(feature = "worker-client")]
    let tcp = [tcp::Tcp::new(), tcp::Tcp::for_worker(), tcp::Tcp::for_second_worker()];
    #[cfg(not(feature = "worker-client"))]
    let tcp = [tcp::Tcp::new()];
    Worker {
        clients,
        rtc: memory_region_symbol!(https_rtc:*mut u32),
        tcp,
        jobs: [const { None }; CLIENT_COUNT],
    }
}
impl Worker {
    fn reply(&mut self, client_index: usize, seq: u32, error: u32, status: u16, headers: &[u8], body: &[u8]) {
        let endpoint = self.clients[client_index];
        let r = unsafe { endpoint.reply.as_ptr().as_mut().unwrap() };
        r.state.store(0, Ordering::Release);
        r.magic = MAGIC;
        r.seq = seq;
        r.error = error;
        r.status = status as u32;
        r.headers_len = headers.len() as u32;
        r.body_len = body.len() as u32;
        r.headers[..headers.len()].copy_from_slice(headers);
        r.body[..body.len()].copy_from_slice(body);
        r.state
            .store(if error == 0 { 1 } else { 2 }, Ordering::Release);
        endpoint.notify.notify();
    }
    fn incoming(&mut self, client_index: usize) {
        let endpoint = self.clients[client_index];
        let request = unsafe { endpoint.request.as_ref() };
        let seq = request.seq.load(Ordering::Acquire);
        if seq == 0 || seq == endpoint.seen {
            return;
        }
        self.clients[client_index].seen = seq;
        let canceled_job = self.jobs[client_index].as_ref().map_or(0, |job| job.seq);
        // Snapshot before parsing. The untrusted frontend can never select a TCP slot,
        // root store, TLS time, filesystem path, or executable in this broker.
        let magic = unsafe { ptr::read_volatile(ptr::addr_of!(request.magic)) };
        let command = unsafe { ptr::read_volatile(ptr::addr_of!(request.command)) };
        let n = unsafe { ptr::read_volatile(ptr::addr_of!(request.length)) } as usize;
        let body_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.body_length)) } as usize;
        let metadata_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.reserved)) } as usize;
        if command == 2 {
            if canceled_job != 0 {
                self.jobs[client_index] = None;
                self.tcp[client_index].cancel();
            }
            debug_println!("HTTPS|CANCEL|client={}|command_seq={}|job_seq={}", client_index, seq, canceled_job);
            return;
        }
        if canceled_job != 0 {
            self.jobs[client_index] = None;
            self.tcp[client_index].cancel();
        }
        let report = command == 3;
        #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
        if report && endpoint.upload.is_none() {
            debug_println!("HTTPS|DENY|csp-report-upload-unmapped");
            self.reply(client_index, seq, 1, 0, b"CSP report transport unavailable", b"");
            return;
        }
        if magic != MAGIC || n == 0 || n > 2047 || metadata_length < 2 || metadata_length > 2047 || n.checked_add(metadata_length).map_or(true, |total| total > 2047)
            || (report && (!cfg!(feature = "csp-report") || body_length == 0 || body_length > http::CSP_REPORT_BODY_MAX))
            || (!report && (command != 1 || body_length > http::REQUEST_BODY_MAX || (body_length != 0 && !cfg!(feature = "fetch-body"))))
            || (report && metadata_length != http::CSP_REPORT_METADATA_LENGTH)
        {
            self.reply(client_index, seq, 1, 0, b"Invalid HTTPS request", b"");
            return;
        }
        let mut bytes = [0u8; 2048];
        unsafe {
            ptr::copy_nonoverlapping(request.url.as_ptr(), bytes.as_mut_ptr(), n);
        }
        let url = core::str::from_utf8(&bytes[..n])
            .ok()
            .and_then(|s| http::Url::parse(s).ok());
        let Some(url) = url else {
            self.reply(client_index, seq, 1, 0, b"Only valid HTTPS URLs are supported", b"");
            return;
        };
        if !authority::allowed(&url.host, url.port) {
            self.reply(client_index, seq, 1, 0, b"Fixture authority denied", b"");return;
        }
        let mut metadata = alloc::vec![0u8; metadata_length];
        unsafe { ptr::copy_nonoverlapping(request.url.as_ptr().add(n), metadata.as_mut_ptr(), metadata_length); }
        let Ok(metadata) = core::str::from_utf8(&metadata) else {
            self.reply(client_index, seq, 1, 0, b"Invalid HTTPS request metadata", b"");return;
        };
        let Ok((origin,method,headers))=http::parse_request_metadata(metadata) else {
            self.reply(client_index, seq, 1, 0, b"Invalid HTTPS request metadata", b"");return;
        };
        if report && !http::valid_csp_report_metadata(metadata) {
            self.reply(client_index, seq, 1, 0, b"Invalid CSP report metadata", b"");return;
        }
        #[cfg(any(feature = "csp-report", feature = "fetch-body"))]
        if body_length != 0 && endpoint.upload.is_none() {
            self.reply(client_index, seq, 1, 0, b"Request body transport unavailable", b"");
            return;
        }
        if !report && url.request(&method,origin.as_deref(),&headers).is_err() {
            self.reply(client_index, seq, 1, 0, b"Invalid HTTPS method or request headers", b"");return;
        }
        debug_println!("HTTPS|START|id={}|host={}", seq, url.host);
        let now = ms();
        let csp_report_body = if report {
            #[cfg(feature = "csp-report")]
            {
                let mut body = alloc::vec![0u8; body_length];
                let Some(upload) = endpoint.upload else {
                    self.reply(client_index, seq, 1, 0, b"CSP report transport unavailable", b"");
                    return;
                };
                unsafe { ptr::copy_nonoverlapping(upload.as_ptr(), body.as_mut_ptr(), body_length); }
                Some(body)
            }
            #[cfg(not(feature = "csp-report"))]
            { None }
        } else { None };
        let request_body = if !report && body_length != 0 {
            #[cfg(feature = "fetch-body")]
            {
                let mut body = alloc::vec![0u8; body_length];
                let Some(upload) = endpoint.upload else {
                    self.reply(client_index, seq, 1, 0, b"Request body transport unavailable", b"");
                    return;
                };
                unsafe { ptr::copy_nonoverlapping(upload.as_ptr(), body.as_mut_ptr(), body_length); }
                Some(body)
            }
            #[cfg(not(feature = "fetch-body"))]
            { None }
        } else { None };
        let response = if report {
            http::Response::with_body_limit(http::CSP_REPORT_RESPONSE_MAX)
        } else {
            http::Response::for_request(&method)
        };
        self.jobs[client_index] = Some(Job {
            seq,
            url,
            origin,
            method: String::from(method),
            headers: String::from(headers),
            phase: Phase::DnsStart,
            dns_retries: 0,
            dns_retry_at: 0,
            tls: None,
            response,
            csp_report_body,
            request_body,
            started: now,
            progress: now,
            wire: 0,
        });
    }
    fn step(&mut self, client_index: usize, job: &mut Job) -> Result<bool, (u32, &'static str)> {
        let tcp = &mut self.tcp[client_index];
        let now = ms();
        if now - job.started > 45000 || now - job.progress > 15000 {
            return Err((3, "HTTPS request timed out"));
        }
        match phase::retry_action(job.phase, now, job.dns_retry_at) {
            RetryAction::Wait => return Ok(false),
            RetryAction::RestartDns => job.phase = Phase::DnsStart,
            RetryAction::Continue => {}
        }
        if job.phase == Phase::DnsStart {
            match tcp.dns_start(&job.url.host) {
                Ok(true) => job.phase = Phase::DnsPoll,
                Ok(false) => {},
                Err(()) if job.dns_retries < DNS_RETRIES => {
                    job.dns_retries += 1;
                    job.phase = Phase::RetryWait;
                    job.dns_retry_at = now + DNS_RETRY_BACKOFF_MS;
                    debug_println!("HTTPS|DNS-RETRY|id={}|attempt={}", job.seq, job.dns_retries);
                }
                Err(()) => return Err((4, "DNS lookup failed")),
            }
            return Ok(false);
        }
        if job.phase == Phase::DnsPoll {
            match tcp.dns_poll() {
                Ok(Some(ip)) => {
                    #[cfg(feature = "test-fixtures")]
                    let fixture_ports = Some((
                        env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap(),
                        env!("LADYBIRD_BAD_PORT").parse::<u16>().unwrap(),
                        env!("LADYBIRD_CORS_PORT").parse::<u16>().unwrap(),
                    ));
                    #[cfg(not(feature = "test-fixtures"))]
                    let fixture_ports = None;
                    if !address_policy::allowed_destination(
                        &job.url.host,
                        job.url.port,
                        ip,
                        fixture_ports,
                    ) {
                        debug_println!(
                            "HTTPS|REJECT|id={}|host={}|address={:?}",
                            job.seq,
                            job.url.host,
                            ip,
                        );
                        return Err((4, "Destination address denied"));
                    }
                    tcp.open(ip, job.url.port)
                        .map_err(|_| (5, "TCP connection failed"))?;
                    job.phase = Phase::TcpConnect;
                    job.progress = now;
                }
                Ok(None) => {},
                Err(()) if job.dns_retries < DNS_RETRIES => {
                    job.dns_retries += 1;
                    job.phase = Phase::RetryWait;
                    job.dns_retry_at = now + DNS_RETRY_BACKOFF_MS;
                    debug_println!("HTTPS|DNS-RETRY|id={}|attempt={}", job.seq, job.dns_retries);
                }
                Err(()) => return Err((4, "DNS lookup failed")),
            }
            return Ok(false);
        }
        if job.phase == Phase::TcpConnect {
            if !tcp.connected()
                .map_err(|_| (5, "TCP connection failed"))?
            {
                return Ok(false);
            }
            let seconds = unsafe { ptr::read_volatile(self.rtc.as_ptr()) } as u64;
            if seconds < 1_735_689_600 {
                return Err((6, "TLS clock unavailable"));
            }
            debug_println!("HTTPS|TLS|id={}|utc={}", job.seq, seconds);
            let mut request = if let Some(body) = job.csp_report_body.as_deref() {
                let request = job.url.csp_report_request(body);
                if let Some(body) = job.csp_report_body.as_mut() {
                    body.fill(0);
                }
                request.map_err(|_| (1, "Invalid CSP report"))?
            } else {
                let body = job.request_body.as_deref().unwrap_or(&[]);
                let request = job.url.request_with_body(&job.method, job.origin.as_deref(), &job.headers, body);
                if let Some(body) = job.request_body.as_mut() { body.fill(0); }
                request.map_err(|_| (1, "Invalid HTTPS request headers or body"))?
            };
            let session = {
                #[cfg(not(feature = "test-fixtures"))]
                let session = Session::new(
                    &job.url.host,
                    seconds,
                    &request,
                    http::BODY_MAX + http::HEADER_MAX,
                );
                #[cfg(feature = "test-fixtures")]
                let session = Session::new_browser_fixture(&job.url.host,seconds,
                    &request,http::BODY_MAX+http::HEADER_MAX,
                    include_bytes!(env!("NETSURF_TEST_CA_DER")));
                session
            };
            request.fill(0);
            job.tls = Some(session.map_err(|_| (6, "TLS initialization failed"))?);
            job.phase = Phase::TlsActive;
            job.progress = now;
        }
        let tls = job.tls.as_mut().unwrap();
        for _ in 0..64 {
            match tls.poll_stream(tcp, &mut job.response) {
                Ok(true) => {
                    if job.response.error.is_some() {
                        return Err((7, "Unsupported or invalid HTTP response"));
                    }
                    return Ok(true);
                }
                Ok(false) => {}
                Err(nexatrode_guest_https::Error::PrematureClose) => {
                    job.response.eof(tls.peer_closed_cleanly());
                    if job.response.error.is_none() {
                        return Ok(true);
                    }
                    return Err((8, "HTTPS response was truncated"));
                }
                Err(e) => {
                    debug_println!("HTTPS|TLS_ERROR|id={}|{:?}", job.seq, e);
                    return Err(
                        if e.kind() == nexatrode_guest_https::FailureKind::Certificate {
                            (9, "TLS certificate rejected")
                        } else {
                            (2, "TLS verification or transport failed")
                        },
                    );
                }
            }
            let wire = tls.wire_progress();
            if wire == job.wire {
                break;
            }
            job.wire = wire;
            job.progress = now;
        }
        Ok(false)
    }
    fn tick(&mut self) {
        for client_index in 0..self.clients.len() {
            self.incoming(client_index);
            let Some(mut job) = self.jobs[client_index].take() else {
                continue;
            };
            match self.step(client_index, &mut job) {
                Ok(true) => {
                    debug_println!(
                        "HTTPS|DONE|id={}|host={}|status={}|bytes={}|ms={}",
                        job.seq,
                        job.url.host,
                        job.response.status,
                        job.response.body.len(),
                        ms() - job.started
                    );
                    self.reply(
                        client_index,
                        job.seq,
                        0,
                        job.response.status,
                        &job.response.headers,
                        &job.response.body,
                    );
                    self.tcp[client_index].cancel();
                }
                Err((code, message)) => {
                    debug_println!(
                        "HTTPS|ERROR|id={}|host={}|code={}|{}",
                        job.seq,
                        job.url.host,
                        code,
                        message
                    );
                    self.reply(client_index, job.seq, code, 0, message.as_bytes(), b"");
                    self.tcp[client_index].cancel();
                }
                Ok(false) => {
                    self.jobs[client_index] = Some(job);
                }
            }
        }
        if self.jobs.iter().any(Option::is_some) {
            set_mr(0, 2_000_000);
            TIMER.pp_call(MessageInfo::new(1, 1));
        }
    }
}
impl Handler for Worker {
    fn protected(
        &mut self,
        channel: Channel,
        request: MessageInfo,
    ) -> Result<MessageInfo, Self::Error> {
        if channel == BROWSER_ENTROPY
            && request.label() == BROWSER_ENTROPY_REQUEST
            && request.count() == 0
        {
            let mut sample = [0u8; 16];
            if random(&mut sample).is_err() {
                sample.fill(0);
                return Ok(MessageInfo::new(BROWSER_ENTROPY_UNAVAILABLE, 0));
            }
            let first = u64::from_le_bytes(sample[..8].try_into().expect("eight byte field"));
            let second = u64::from_le_bytes(sample[8..].try_into().expect("eight byte field"));
            sample.fill(0);
            set_mr(0, first);
            set_mr(1, second);
            return Ok(MessageInfo::new(BROWSER_ENTROPY_OK, 2));
        }
        if channel == Channel::new(4) && request.label() == 0x205 && request.count() == 0 {
            set_mr(0, unsafe { ptr::read_volatile(self.rtc.as_ptr()) } as u64);
            return Ok(MessageInfo::new(0x100, 1));
        }
        Ok(MessageInfo::new(0x2ff, 0))
    }

    type Error = Infallible;
    fn notified(&mut self, _: ChannelSet) -> Result<(), Self::Error> {
        self.tick();
        Ok(())
    }
}
