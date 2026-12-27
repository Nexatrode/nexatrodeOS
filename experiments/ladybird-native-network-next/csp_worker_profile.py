"""Adapt the isolated HTTPS worker for bounded, body-only CSP report POSTs."""


def _replace_once(source: str, before: str, after: str, marker: str) -> str:
    count = source.count(before)
    assert count == 1, f"worker request validation marker {marker!r} occurred {count} times"
    return source.replace(before, after)


def _prepare_main(source: str) -> str:
    if "job.url.csp_report_request(body)" in source:
        for marker in ("mod request_validation;", "upload: NonNull<u8>",
                       "csp_report_body: Option<alloc::vec::Vec<u8>>",
                       "request_validation::classify"):
            assert marker in source, f"CSP worker profile is incomplete: {marker}"
        return source

    source = _replace_once(source, "mod tcp;", "mod tcp;\nmod request_validation;", "module")
    source = _replace_once(source,
        "    origin: [u8; 1024],\n}",
        "    origin: [u8; 1024],\n    cookie_length: u32,\n    cookie: [u8; 1000],\n}",
        "request upload length")
    source = _replace_once(source,
        "    origin_header: Option<alloc::vec::Vec<u8>>,\n    phase: u8,",
        "    origin_header: Option<alloc::vec::Vec<u8>>,\n    csp_report_body: Option<alloc::vec::Vec<u8>>,\n    phase: u8,",
        "report job body")
    source = _replace_once(source,
        "    rtc: NonNull<u32>,\n    tcp: tcp::Tcp,",
        "    rtc: NonNull<u32>,\n    upload: NonNull<u8>,\n    tcp: tcp::Tcp,",
        "upload memory mapping")
    source = _replace_once(source,
        "        rtc: memory_region_symbol!(https_rtc:*mut u32),\n        tcp: tcp::Tcp::new(),",
        "        rtc: memory_region_symbol!(https_rtc:*mut u32),\n        upload: memory_region_symbol!(https_upload:*mut u8),\n        tcp: tcp::Tcp::new(),",
        "upload memory initialization")
    source = _replace_once(source,
        "        if command == 2 {\n            return;\n        }\n        if magic != MAGIC || command != 1 || n == 0 || n > 2047 {\n            self.reply(seq, 1, 0, b\"Invalid HTTPS request\", b\"\");\n            return;\n        }",
        "        let payload_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.cookie_length)) } as usize;\n"
        "        let origin_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.origin_length)) } as usize;\n"
        "        let command_kind = match request_validation::classify(magic, MAGIC, command, n, payload_length, origin_length, http::CSP_REPORT_BODY_MAX) {\n"
        "            Ok(request_validation::Command::Cancel) => return,\n"
        "            Ok(kind) => kind,\n"
        "            Err(_) => { self.reply(seq, 1, 0, b\"Invalid HTTPS request\", b\"\"); return; }\n"
        "        };",
        "request validation")
    source = _replace_once(source,
        "        let origin_length = unsafe { ptr::read_volatile(ptr::addr_of!(request.origin_length)) } as usize;\n        if origin_length > 1023 { self.reply(seq, 1, 0, b\"Invalid origin\", b\"\"); return; }",
        "        if origin_length > 1023 { self.reply(seq, 1, 0, b\"Invalid origin\", b\"\"); return; }",
        "validated origin length")
    before = ("        debug_println!(\"HTTPS|START|id={}|host={}\", seq, url.host);\n"
              "        let now = ms();\n        self.job = Some(Job {\n            seq,\n            url,\n            origin_header,")
    after = ("        let csp_report_body = if command_kind == request_validation::Command::CspReport {\n"
             "            let mut body = alloc::vec![0u8; payload_length];\n"
             "            unsafe { ptr::copy_nonoverlapping(self.upload.as_ptr(), body.as_mut_ptr(), payload_length); }\n"
             "            Some(body)\n        } else { None };\n"
             "        debug_println!(\"HTTPS|START|id={}|host={}\", seq, url.host);\n"
             "        let now = ms();\n        self.job = Some(Job {\n            seq,\n            url,\n            origin_header,\n            csp_report_body,")
    source = _replace_once(source, before, after, "copy validated report body")
    source = _replace_once(source,
        "            let mut wire_request = job.url.request();",
        "            let mut wire_request = if let Some(body) = job.csp_report_body.as_deref() {\n"
        "                job.url.csp_report_request(body).map_err(|_| (1, \"Invalid CSP report\"))?\n"
        "            } else { job.url.request() };",
        "build GET or report POST")
    return source


def _prepare_http(source: str) -> str:
    if "CSP_REPORT_BODY_MAX" in source:
        assert "application/csp-report" in source and "pub fn csp_report_request" in source
        return source
    source = _replace_once(source,
        "pub const HEADER_MAX: usize = 16384;\npub const BODY_MAX: usize = 2 * 1024 * 1024;",
        "pub const HEADER_MAX: usize = 16384;\npub const BODY_MAX: usize = 2 * 1024 * 1024;\npub const CSP_REPORT_BODY_MAX: usize = 16 * 1024;",
        "report body bound")
    before = ('    pub fn request(&self) -> Vec<u8> {\n'
              '        alloc::format!("GET {} HTTP/1.1\\r\\nHost: {}\\r\\nUser-Agent: Ladybird-NexatrodeOS/0.1\\r\\nAccept: */*\\r\\nAccept-Encoding: identity\\r\\nConnection: close\\r\\n\\r\\n", self.target, self.authority).into_bytes()\n'
              '    }')
    after = before + '\n' + '''    pub fn csp_report_request(&self, body: &[u8]) -> Result<Vec<u8>, Error> {
        if body.is_empty() || body.len() > CSP_REPORT_BODY_MAX { return Err(Error::Limit); }
        let mut request = alloc::format!("POST {} HTTP/1.1\\r\\nHost: {}\\r\\nUser-Agent: Ladybird-NexatrodeOS/0.1\\r\\nAccept: */*\\r\\nAccept-Encoding: identity\\r\\nContent-Type: application/csp-report\\r\\nContent-Length: {}\\r\\nConnection: close\\r\\n\\r\\n", self.target, self.authority, body.len()).into_bytes();
        request.extend_from_slice(body);
        Ok(request)
    }'''.replace("+", "")
    source = _replace_once(source, before, after, "fixed report POST builder")
    return source


def prepare_worker(source: str, http: bool = False) -> str:
    """Return an idempotently adapted Rust worker source file."""
    return _prepare_http(source) if http else _prepare_main(source)
