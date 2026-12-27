extern crate alloc;

#[allow(dead_code)]
#[path = "../src/http.rs"]
mod http;

#[test]
fn csp_report_request_has_fixed_headers_and_exact_body() {
    let url = http::Url::parse("https://reports.example.test/csp?key=1").unwrap();
    let body = br#"{"csp-report":{"blocked-uri":"https://bad.example.test/"}}"#;
    let request = url.csp_report_request(body).unwrap();
    let header_end = request.windows(4).position(|bytes| bytes == b"\r\n\r\n").unwrap() + 4;
    let headers = core::str::from_utf8(&request[..header_end]).unwrap();

    assert!(headers.starts_with("POST /csp?key=1 HTTP/1.1\r\n"));
    assert!(headers.contains("Host: reports.example.test\r\n"));
    assert!(headers.contains("Content-Type: application/csp-report\r\n"));
    assert!(headers.contains(&alloc::format!("Content-Length: {}\r\n", body.len())));
    assert!(!headers.to_ascii_lowercase().contains("cookie:"));
    assert!(!headers.to_ascii_lowercase().contains("authorization:"));
    assert_eq!(&request[header_end..], body);
}

#[test]
fn csp_report_request_is_bounded() {
    let url = http::Url::parse("https://reports.example.test/csp").unwrap();
    assert!(url.csp_report_request(&vec![b'x'; http::CSP_REPORT_BODY_MAX]).is_ok());
    assert_eq!(
        url.csp_report_request(&vec![b'x'; http::CSP_REPORT_BODY_MAX + 1]).unwrap_err(),
        http::Error::Limit
    );
}
