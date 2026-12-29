// SPDX-License-Identifier: BSD-2-Clause
//! Browser-private bounded HTTP/1 framing, independent of wallet RPC policy.
extern crate alloc;
use alloc::{string::String, vec::Vec};
pub const HEADER_MAX: usize = 16384;
pub const BODY_MAX: usize = 2 * 1024 * 1024;
const USER_AGENT: &str = "Ladybird-NexatrodeOS/0.1";
pub const CSP_REPORT_BODY_MAX: usize = 16 * 1024;
/// Empty origin plus POST, separated and terminated by the metadata NULs.
pub const CSP_REPORT_METADATA_LENGTH: usize = b"\0POST\0".len();
pub fn valid_csp_report_metadata(input: &str) -> bool {
    if input.len() != CSP_REPORT_METADATA_LENGTH {
        return false;
    }
    matches!(
        parse_request_metadata(input),
        Ok((None, method, headers)) if method == "POST" && headers.is_empty()
    )
}
/// Fetch request bodies are copied through one dedicated, read-only worker mapping.
/// Keep the profile deliberately small until the transport supports streaming.
pub const REQUEST_BODY_MAX: usize = 16 * 1024;
pub const CSP_REPORT_RESPONSE_MAX: usize = 64 * 1024;
#[derive(Debug, PartialEq, Eq)]
pub enum Error {
    Url,
    Headers,
    Framing,
    Limit,
    Encoding,
    Truncated,
}
#[derive(Debug)]
pub struct Url {
    pub host: String,
    pub authority: String,
    pub port: u16,
    pub target: String,
}
impl Url {
    pub fn parse(input: &str) -> Result<Self, Error> {
        let rest = input.strip_prefix("https://").ok_or(Error::Url)?;
        if input.len() > 2047 || input.bytes().any(|b| b <= 32 || b >= 127 || b == b'\\') {
            return Err(Error::Url);
        }
        let end = rest.find(['/', '?', '#']).unwrap_or(rest.len());
        let authority = &rest[..end];
        let (host, port) = match authority.split_once(':') {
            Some((h, p)) => (h, p.parse::<u16>().map_err(|_| Error::Url)?),
            None => (authority, 443),
        };
        if host.is_empty()
            || host.len() > 127
            || port == 0
            || host.split('.').any(|s| {
                s.is_empty()
                    || s.starts_with('-')
                    || s.ends_with('-')
                    || !s.bytes().all(|b| b.is_ascii_alphanumeric() || b == b'-')
            })
        {
            return Err(Error::Url);
        }
        let tail = rest[end..].split('#').next().unwrap_or("");
        let target = if tail.starts_with('/') {
            String::from(tail)
        } else {
            alloc::format!("/{tail}")
        };
        Ok(Self {
            host: String::from(host),
            authority: String::from(authority),
            port,
            target,
        })
    }
    pub fn request(&self, method: &str, origin: Option<&str>, headers: &str) -> Result<Vec<u8>, Error> {
        self.request_with_body(method, origin, headers, &[])
    }

    pub fn request_with_body(&self, method: &str, origin: Option<&str>, headers: &str, body: &[u8]) -> Result<Vec<u8>, Error> {
        if method.is_empty() || method.len() > 16 || !method.bytes().all(|b| b.is_ascii_uppercase() || b == b'-')
            || !matches!(method, "GET" | "HEAD" | "OPTIONS" | "POST" | "PUT" | "PATCH" | "DELETE")
            || headers.len() > 1024
            || headers.bytes().any(|b| b >= 127)
            || body.len() > REQUEST_BODY_MAX
            || (!body.is_empty() && matches!(method, "GET" | "HEAD"))
        {
            return Err(Error::Headers);
        }
        let mut serialized_headers = String::new();
        let mut cookie_seen = false;
        for line in headers.split_inclusive("\r\n") {
            if headers.is_empty() { break; }
            let Some(line) = line.strip_suffix("\r\n") else { return Err(Error::Headers) };
            let Some((name, value)) = line.split_once(':') else { return Err(Error::Headers) };
            let value = value.strip_prefix(' ').unwrap_or(value);
            let lower = name.to_ascii_lowercase();
            if lower == "cookie" {
                if cookie_seen { return Err(Error::Headers); }
                cookie_seen = true;
            }
            if !valid_name(name)
                || matches!(lower.as_str(), "host" | "origin" | "cookie2" | "authorization" | "proxy-authorization" | "connection" | "content-length" | "transfer-encoding" | "user-agent" | "accept-encoding")
                || value.bytes().any(|b| b < 32 && b != b'\t' || b == 127)
            {
                return Err(Error::Headers);
            }
            serialized_headers.push_str(name);
            serialized_headers.push_str(": ");
            serialized_headers.push_str(value);
            serialized_headers.push_str("\r\n");
        }
        let origin_header = match origin {
            Some(value) => alloc::format!("Origin: {}\r\n", Self::validate_origin(value)?),
            None => String::new(),
        };
        let content_length = if !body.is_empty() || matches!(method, "POST" | "PUT" | "PATCH") { alloc::format!("Content-Length: {}\r\n", body.len()) } else { String::new() };
        let mut request = alloc::format!("{} {} HTTP/1.1\r\nHost: {}\r\nUser-Agent: {USER_AGENT}\r\nAccept: */*\r\nAccept-Encoding: identity\r\n{}{}{}Connection: close\r\n\r\n", method, self.target, self.authority, origin_header, serialized_headers, content_length).into_bytes();
        request.try_reserve(body.len()).map_err(|_| Error::Limit)?;
        request.extend_from_slice(body);
        Ok(request)
    }

    pub fn validate_origin(input: &str) -> Result<String, Error> {
        if input.is_empty() || input.len() > 255 || input == "null"
            || input.bytes().any(|byte| byte <= 32 || byte >= 127 || byte == b'\\') {
            return Err(Error::Url);
        }
        let full = alloc::format!("{input}/");
        let parsed = Self::parse(&full)?;
        if parsed.target != "/" || input != alloc::format!("https://{}", parsed.authority) {
            return Err(Error::Url);
        }
        Ok(String::from(input))
    }

    pub fn csp_report_request(&self, body: &[u8]) -> Result<Vec<u8>, Error> {
        if body.is_empty() || body.len() > CSP_REPORT_BODY_MAX {
            return Err(Error::Limit);
        }
        let mut request = alloc::format!("POST {} HTTP/1.1\r\nHost: {}\r\nUser-Agent: {USER_AGENT}\r\nAccept: */*\r\nAccept-Encoding: identity\r\nContent-Type: application/csp-report\r\nContent-Length: {}\r\nConnection: close\r\n\r\n", self.target, self.authority, body.len()).into_bytes();
        request.try_reserve(body.len()).map_err(|_| Error::Limit)?;
        request.extend_from_slice(body);
        Ok(request)
    }
}
pub fn parse_request_metadata(input: &str) -> Result<(Option<String>, String, String), Error> {
    if input.matches('\0').count() != 2 { return Err(Error::Headers); }
    let mut fields = input.splitn(3, '\0');
    let raw_origin = fields.next().ok_or(Error::Headers)?;
    let method = fields.next().ok_or(Error::Headers)?;
    let headers = fields.next().ok_or(Error::Headers)?;
    if method.is_empty() { return Err(Error::Headers); }
    let origin = if raw_origin.is_empty() { None } else { Some(Url::validate_origin(raw_origin)?) };
    Ok((origin, String::from(method), String::from(headers)))
}
#[derive(Clone, Copy, PartialEq, Eq)]
enum State {
    Headers,
    Fixed(usize),
    ChunkSize,
    Chunk(usize),
    ChunkCr,
    ChunkLf,
    Trailers,
    Close,
    Done,
}
pub struct Response {
    state: State,
    line: Vec<u8>,
    metadata: usize,
    pub status: u16,
    length: Option<usize>,
    chunked: bool,
    head_request: bool,
    body_limit: usize,
    pub headers: Vec<u8>,
    pub body: Vec<u8>,
    pub error: Option<Error>,
}
impl Response {
    pub fn new() -> Self {
        Self {
            state: State::Headers,
            line: Vec::new(),
            metadata: 0,
            status: 0,
            length: None,
            chunked: false,
            head_request: false,
            body_limit: BODY_MAX,
            headers: Vec::new(),
            body: Vec::new(),
            error: None,
        }
    }
    pub fn with_body_limit(body_limit: usize) -> Self {
        let mut response = Self::new();
        response.body_limit = body_limit.min(BODY_MAX);
        response
    }
    pub fn for_request(method: &str) -> Self {
        let mut response = Self::new();
        response.head_request = method == "HEAD";
        response
    }
    pub fn complete(&self) -> bool {
        self.state == State::Done || self.error.is_some()
    }
    /// Only authenticated TLS close_notify may terminate an unframed response.
    pub fn eof(&mut self, authenticated: bool) {
        if authenticated && self.state == State::Close {
            self.state = State::Done;
        } else if self.state != State::Done {
            self.error = Some(Error::Truncated);
        }
    }
    pub fn append(&mut self, data: &[u8]) {
        if self.error.is_none() {
            self.error = self.consume(data).err();
        }
    }
    fn consume(&mut self, mut data: &[u8]) -> Result<(), Error> {
        while !data.is_empty() {
            match self.state {
                State::Headers | State::ChunkSize | State::Trailers => {
                    let n = data
                        .iter()
                        .position(|&b| b == b'\n')
                        .map_or(data.len(), |i| i + 1);
                    self.metadata = self.metadata.checked_add(n).ok_or(Error::Limit)?;
                    if self.metadata > HEADER_MAX || self.line.len() + n > 8192 {
                        return Err(Error::Limit);
                    }
                    self.line.extend_from_slice(&data[..n]);
                    data = &data[n..];
                    if self.line.last() != Some(&b'\n') {
                        continue;
                    }
                    if !self.line.ends_with(b"\r\n") {
                        return Err(Error::Framing);
                    }
                    let line = core::mem::take(&mut self.line);
                    self.line(&line[..line.len() - 2])?;
                }
                State::Fixed(left) | State::Chunk(left) => {
                    let chunk = matches!(self.state, State::Chunk(_));
                    let n = left.min(data.len());
                    self.store(&data[..n])?;
                    data = &data[n..];
                    self.state = if left > n {
                        if chunk {
                            State::Chunk(left - n)
                        } else {
                            State::Fixed(left - n)
                        }
                    } else if chunk {
                        State::ChunkCr
                    } else {
                        State::Done
                    };
                }
                State::ChunkCr => {
                    if data[0] != b'\r' {
                        return Err(Error::Framing);
                    }
                    data = &data[1..];
                    self.state = State::ChunkLf;
                }
                State::ChunkLf => {
                    if data[0] != b'\n' {
                        return Err(Error::Framing);
                    }
                    data = &data[1..];
                    self.state = State::ChunkSize;
                }
                State::Close => {
                    self.store(data)?;
                    return Ok(());
                }
                State::Done => return Err(Error::Framing),
            }
        }
        Ok(())
    }
    fn store(&mut self, data: &[u8]) -> Result<(), Error> {
        if data.len() > self.body_limit.saturating_sub(self.body.len()) {
            return Err(Error::Limit);
        }
        self.body
            .try_reserve(data.len())
            .map_err(|_| Error::Limit)?;
        self.body.extend_from_slice(data);
        Ok(())
    }
    fn line(&mut self, raw: &[u8]) -> Result<(), Error> {
        let text = core::str::from_utf8(raw).map_err(|_| Error::Headers)?;
        if self.state == State::ChunkSize {
            let size = text.split(';').next().ok_or(Error::Framing)?;
            if size.is_empty() || size.len() > 8 || !size.bytes().all(|b| b.is_ascii_hexdigit()) {
                return Err(Error::Framing);
            }
            let n = usize::from_str_radix(size, 16).map_err(|_| Error::Framing)?;
            if n > self.body_limit.saturating_sub(self.body.len()) {
                return Err(Error::Limit);
            }
            self.state = if n == 0 {
                State::Trailers
            } else {
                State::Chunk(n)
            };
            return Ok(());
        }
        if self.state == State::Trailers {
            if raw.is_empty() {
                self.state = State::Done;
                return Ok(());
            }
            // Trailer fields cannot change routing, framing or content metadata.
            let (name, _) = text.split_once(':').ok_or(Error::Framing)?;
            if !valid_name(name)
                || [
                    "content-length",
                    "transfer-encoding",
                    "content-encoding",
                    "location",
                    "content-type",
                ]
                .iter()
                .any(|x| name.eq_ignore_ascii_case(x))
            {
                return Err(Error::Framing);
            }
            return Ok(());
        }
        if self.status == 0 {
            let mut p = text.splitn(3, ' ');
            if !matches!(p.next(), Some("HTTP/1.0" | "HTTP/1.1")) {
                return Err(Error::Headers);
            }
            let code = p.next().ok_or(Error::Headers)?;
            if code.len() != 3 || !code.bytes().all(|b| b.is_ascii_digit()) {
                return Err(Error::Headers);
            }
            self.status = code.parse().map_err(|_| Error::Headers)?;
            if !(100..=599).contains(&self.status) || self.status == 101 {
                return Err(Error::Headers);
            }
        } else if raw.is_empty() {
            if self.status < 200 {
                self.status = 0;
                self.headers.clear();
                self.length = None;
                self.chunked = false;
                return Ok(());
            }
            if self.chunked && self.length.is_some() {
                return Err(Error::Framing);
            }
            self.state = if self.head_request || matches!(self.status, 204 | 304) {
                State::Done
            } else if self.chunked {
                State::ChunkSize
            } else if let Some(n) = self.length {
                if n == 0 { State::Done } else { State::Fixed(n) }
            } else {
                State::Close
            };
        } else {
            let (name, value) = text.split_once(':').ok_or(Error::Headers)?;
            if !valid_name(name) || value.bytes().any(|b| b < 32 && b != b'\t' || b == 127) {
                return Err(Error::Headers);
            }
            let value = value.trim_matches([' ', '\t']);
            if name.eq_ignore_ascii_case("content-length") {
                if self.length.is_some()
                    || value.is_empty()
                    || !value.bytes().all(|b| b.is_ascii_digit())
                {
                    return Err(Error::Framing);
                }
                let n = value.parse().map_err(|_| Error::Limit)?;
                if !self.head_request && n > self.body_limit {
                    return Err(Error::Limit);
                }
                self.length = Some(n);
            } else if name.eq_ignore_ascii_case("transfer-encoding") {
                if self.chunked || !value.eq_ignore_ascii_case("chunked") {
                    return Err(Error::Framing);
                }
                self.chunked = true;
            } else if name.eq_ignore_ascii_case("content-encoding")
                && !value.eq_ignore_ascii_case("identity")
            {
                return Err(Error::Encoding);
            }
            // The frontend receives decoded bytes, so framing headers are replaced.
            let retain_head_length = self.head_request && name.eq_ignore_ascii_case("content-length");
            if retain_head_length || ![
                "content-length",
                "transfer-encoding",
                "connection",
                "content-encoding",
            ]
            .iter()
            .any(|x| name.eq_ignore_ascii_case(x))
            {
                self.headers.extend_from_slice(raw);
                self.headers.extend_from_slice(b"\r\n");
            }
        }
        Ok(())
    }
}
fn valid_name(s: &str) -> bool {
    !s.is_empty()
        && s.bytes()
            .all(|b| b.is_ascii_alphanumeric() || b"!#$%&'*+-.^_`|~".contains(&b))
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn urls_and_injection() {
        let u = Url::parse("https://example.com:443/a?b=c#x").unwrap();
        assert_eq!(u.target, "/a?b=c");
        assert_eq!(u.port, 443);
        for u in [
            "http://example.com/",
            "https://user@example.com/",
            "https://a/\r\nX: yes",
            "https://a:0/",
            "https://a\\b/",
            "https://a..b/",
        ] {
            assert_eq!(Url::parse(u).unwrap_err(), Error::Url);
        }
        assert!(
            String::from_utf8(u.request("GET", None, "").unwrap())
                .unwrap()
                .contains("Accept-Encoding: identity\r\n")
        );
        assert!(String::from_utf8(u.request("GET", Some("https://origin.example"), "").unwrap()).unwrap().contains("Origin: https://origin.example\r\n"));
        let preflight = String::from_utf8(u.request("OPTIONS", Some("https://origin.example"), "Access-Control-Request-Method: PATCH\r\nAccess-Control-Request-Headers: x-nexa-test\r\n").unwrap()).unwrap();
        assert!(preflight.contains("OPTIONS /a?b=c HTTP/1.1\r\n"));
        assert!(preflight.contains("Access-Control-Request-Method: PATCH\r\n"));
        assert!(String::from_utf8(u.request("PATCH", Some("https://origin.example"), "X-Nexa-Test: present\r\n").unwrap()).unwrap().contains("PATCH /a?b=c HTTP/1.1\r\n"));
        let post = String::from_utf8(u.request_with_body("POST", Some("https://origin.example"), "Content-Type: text/plain\r\n", b"hello=world").unwrap()).unwrap();
        assert!(post.contains("POST /a?b=c HTTP/1.1\r\n"));
        assert!(post.contains("Content-Length: 11\r\n"));
        assert!(post.ends_with("\r\n\r\nhello=world"));
        let empty_post = String::from_utf8(u.request_with_body("POST", None, "Content-Type: application/x-www-form-urlencoded\r\n", b"").unwrap()).unwrap();
        assert!(empty_post.contains("Content-Length: 0\r\n"));
        assert!(u.request_with_body("GET", None, "", b"no").is_err());
        assert!(u.request_with_body("POST", None, "", &alloc::vec![0; REQUEST_BODY_MAX + 1]).is_err());
        assert!(u.request("TRACE", None, "").is_err());
        assert!(u.request("GET", None, "X-Test: ok\r\nAuthorization: secret\r\n").is_err());
        let cookie_request = u.request("GET", None, "Cookie: session=one; theme=dark\r\n").unwrap();
        assert!(cookie_request.windows(b"Cookie: session=one; theme=dark\r\n".len()).any(|window| window == b"Cookie: session=one; theme=dark\r\n"));
        assert!(u.request("GET", None, "Cookie: a=1\r\nCookie: b=2\r\n").is_err());
        assert!(u.request("GET", None, "X-Test: ok\r\nInjected: yes\n").is_err());
        assert_eq!(parse_request_metadata("\0OPTIONS\0Access-Control-Request-Method: PATCH\r\n").unwrap(),(None,String::from("OPTIONS"),String::from("Access-Control-Request-Method: PATCH\r\n")));
        assert_eq!(parse_request_metadata("https://origin.example\0PATCH\0X-Nexa-Test: yes\r\n").unwrap().0,Some(String::from("https://origin.example")));
        assert!(parse_request_metadata("https://origin.example\0\0").is_err());
        assert!(parse_request_metadata("null\0GET\0").is_err());
        assert_eq!(Url::validate_origin("https://origin.example").unwrap(), "https://origin.example");
        for origin in ["null", "http://origin.example", "https://user@origin.example", "https://origin.example/path", "https://origin.example\r\nX: injected"] {
            assert!(Url::validate_origin(origin).is_err(), "{origin:?}");
        }
    }
    #[test]
    fn csp_report_post_is_bounded_and_omits_site_credentials() {
        let metadata = "\0POST\0";
        assert_eq!(metadata.len(), CSP_REPORT_METADATA_LENGTH);
        assert_eq!(parse_request_metadata(metadata).unwrap(), (None, String::from("POST"), String::new()));
        assert!(valid_csp_report_metadata(metadata));
        for invalid in ["\0GET\0", "\0POST\0x", "https://site.example\0POST\0", "\0PATCH\0"] {
            assert!(!valid_csp_report_metadata(invalid), "invalid CSP report metadata: {:?}", invalid);
        }
        let url = Url::parse("https://reports.example.test/security/csp?source=page").unwrap();
        let body = br#"{"csp-report":{"document-uri":"https://site.example.test/","violated-directive":"script-src"}}"#;
        let request = String::from_utf8(url.csp_report_request(body).unwrap()).unwrap();
        assert!(request.starts_with("POST /security/csp?source=page HTTP/1.1\r\n"));
        assert!(request.contains("Host: reports.example.test\r\n"));
        assert!(request.contains("Content-Type: application/csp-report\r\n"));
        assert!(request.contains(&alloc::format!("Content-Length: {}\r\n", body.len())));
        assert!(request.ends_with(core::str::from_utf8(body).unwrap()));
        assert!(!request.contains("Cookie:"));
        assert!(!request.contains("Authorization:"));
        assert_eq!(url.csp_report_request(b"").unwrap_err(), Error::Limit);
        assert_eq!(url.csp_report_request(&alloc::vec![b'x'; CSP_REPORT_BODY_MAX + 1]).unwrap_err(), Error::Limit);
    }
    fn fragmented(wire: &[u8]) -> Response {
        let mut r = Response::new();
        for b in wire {
            r.append(core::slice::from_ref(b));
        }
        r
    }
    #[test]
    fn fixed_fragmented() {
        let r = fragmented(
            b"HTTP/1.1 200 OK\r\nContent-Type: text/html\r\nContent-Length: 5\r\n\r\nhello",
        );
        assert!(r.complete());
        assert!(r.error.is_none());
        assert_eq!(r.body, b"hello");
    }
    #[test]
    fn head_content_length_describes_the_get_response() {
        let mut response = Response::for_request("HEAD");
        response.append(b"HTTP/1.1 200 OK\r\nContent-Length: 9000000\r\n\r\n");
        response.eof(true);
        assert!(response.complete());
        assert!(response.error.is_none());
        assert!(response.body.is_empty());
        assert!(response.headers.ends_with(b"9000000\r\n"));
    }
    #[test]
    fn native_document_limit_accepts_responses_above_64k() {
        let mut r = Response::with_body_limit(512 * 1024);
        r.append(b"HTTP/1.1 200 OK\r\nContent-Length: 65537\r\n\r\n");
        assert!(r.error.is_none());
        let body = alloc::vec![b'x'; 65_537];
        r.append(&body);
        assert!(r.complete());
        assert!(r.error.is_none());
        assert_eq!(r.body.len(), 65_537);
    }
    #[test]
    fn native_document_limit_rejects_responses_above_one_megabyte() {
        let mut r = Response::with_body_limit(1024 * 1024);
        r.append(b"HTTP/1.1 200 OK\r\nContent-Length: 1048577\r\n\r\n");
        assert_eq!(r.error, Some(Error::Limit));
    }
    #[test]
    fn chunks_and_trailers() {
        let r=fragmented(b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n3;x=y\r\nabc\r\n2\r\nde\r\n0\r\nX-End: yes\r\n\r\n");
        assert!(r.complete());
        assert!(r.error.is_none());
        assert_eq!(r.body, b"abcde");
    }
    #[test]
    fn redirect_and_interim() {
        let r=fragmented(b"HTTP/1.1 100 Continue\r\n\r\nHTTP/1.1 302 Found\r\nLocation: https://example.com/\r\nContent-Length: 0\r\n\r\n");
        assert_eq!(r.status, 302);
        assert!(r.complete());
        assert!(r.headers.starts_with(b"Location:"));
    }
    #[test]
    fn rejects_bad_framing() {
        for wire in [
            b"HTTP/1.1 200 OK\r\nContent-Length: 1\r\nContent-Length: 1\r\n\r\nx".as_slice(),
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\nContent-Length: 1\r\n\r\nx",
            b"HTTP/1.1 200 OK\r\nContent-Encoding: gzip\r\n\r\nx",
            b"HTTP/1.1 200 OK\r\nContent-Length: 99999999\r\n\r\n",
            b"HTTP/1.1 200 OK\r\nTransfer-Encoding: chunked\r\n\r\n1\r\naZ",
        ] {
            assert!(fragmented(wire).error.is_some());
        }
    }
    #[test]
    fn close_requires_authentication_and_fixed_is_never_truncated() {
        let mut r = fragmented(b"HTTP/1.0 200 OK\r\n\r\nbody");
        r.eof(false);
        assert_eq!(r.error, Some(Error::Truncated));
        let mut r = fragmented(b"HTTP/1.0 200 OK\r\n\r\nbody");
        r.eof(true);
        assert!(r.complete());
        assert!(r.error.is_none());
        let mut r = fragmented(b"HTTP/1.1 200 OK\r\nContent-Length: 99\r\n\r\nbody");
        r.eof(true);
        assert_eq!(r.error, Some(Error::Truncated));
    }
    #[test]
    fn metadata_limit() {
        let mut r = Response::new();
        r.append(b"HTTP/1.1 200 OK\r\n");
        r.append(&alloc::vec![b'x';HEADER_MAX]);
        assert_eq!(r.error, Some(Error::Limit));
    }
}
