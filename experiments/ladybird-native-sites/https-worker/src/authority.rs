// SPDX-License-Identifier: BSD-2-Clause
pub fn allowed(host: &str, port: u16) -> bool {
    (port == 443 && matches!(host,"example.com"|"www.iana.org"|"www.w3.org")) || host == "10.0.2.2" && (port == env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap() || port == env!("LADYBIRD_BAD_PORT").parse::<u16>().unwrap())
}
#[test]
fn fixture_authority() {
    assert!(allowed("10.0.2.2", 18443));
    assert!(!allowed("example.com", 18443));
    assert!(!allowed("10.0.2.2", 443));
}
