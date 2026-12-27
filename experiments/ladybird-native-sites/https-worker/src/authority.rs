// SPDX-License-Identifier: BSD-2-Clause
fn valid_host(host: &str) -> bool {
    if host.is_empty() || host.len() > 127 {
        return false;
    }
    let mut labels = host.split('.');
    labels.all(|label| {
        !label.is_empty()
            && label.len() <= 63
            && !label.starts_with('-')
            && !label.ends_with('-')
            && label
                .bytes()
                .all(|byte| byte.is_ascii_alphanumeric() || byte == b'-')
    })
}

pub fn allowed(host: &str, port: u16) -> bool {
    if host == "10.0.2.2" {
        return port == env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap()
            || port == env!("LADYBIRD_BAD_PORT").parse::<u16>().unwrap()
            || port == env!("LADYBIRD_CORS_PORT").parse::<u16>().unwrap();
    }
    if port == 443 {
        return valid_host(host);
    }
    false
}
#[test]
fn fixture_authority() {
    assert!(allowed("10.0.2.2", env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap()));
    assert!(!allowed("example.com", 18443));
    assert!(!allowed("10.0.2.2", 443));
}

#[test]
fn public_https_authorities_are_not_tied_to_test_domains() {
    for host in ["example.com", "example.net", "docs.example.org", "93.184.216.34"] {
        assert!(allowed(host, 443), "{}", host);
    }
    for host in ["", "-invalid.example", "example..org", "name:443", "example.org@evil"] {
        assert!(!allowed(host, 443), "{}", host);
    }
    for port in [0, 80, 444, 8443] {
        assert!(!allowed("example.net", port), "{}", port);
    }
    assert!(!allowed("10.0.2.2", 443));
}
