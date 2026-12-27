extern crate alloc;
#[path = "origin_header.rs"] mod origin_header;
#[test]
fn origin_header_is_bounded_and_safe() {
 assert_eq!(origin_header::header("https://example.org"),Some("Origin: https://example.org\r\n".into()));
 assert_eq!(origin_header::header("null"),Some("Origin: null\r\n".into()));
 for origin in ["", "https://example.org\r\nX-Injection: yes", "https://example.org/path", "https://example.org?x", "https://user@example.org", "http://example.org", "https://example.org "] {
  assert_eq!(origin_header::header(origin),None,"{origin:?}");
 }
 assert_eq!(origin_header::header(&format!("https://{}", "a".repeat(1024))),None);
}
