#[path = "worker_authority.rs"] mod authority;
#[test]
fn public_names_use_standard_https() {
    assert!(authority::allowed("example.org",443));
    assert!(authority::allowed("www.iana.org",443));
    assert!(!authority::allowed("",443));
    assert!(!authority::allowed("example.org",18443));
}
#[test]
fn fixture_requires_feature_and_exact_host_and_port() {
    assert_eq!(authority::allowed("10.0.2.2",18443),cfg!(feature="test-fixtures"));
    assert!(!authority::allowed("example.org",18443));
    assert!(!authority::allowed("10.0.2.3",18443));
}
