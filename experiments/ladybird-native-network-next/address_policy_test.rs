#[path = "address_policy.rs"] mod address_policy;
use address_policy::allowed_destination;

#[test]
fn permits_public_resolved_addresses() {
    for ip in [[1,1,1,1],[8,8,8,8],[93,184,216,34]] {
        assert!(allowed_destination("example.org",443,ip,None), "{ip:?}");
    }
}
#[test]
fn rejects_internal_and_non_unicast_destinations() {
    for ip in [[0,1,2,3],[10,0,2,2],[100,64,0,1],[127,0,0,1], [169,254,169,254], [172,16,0,1],[192,168,1,1],[198,18,0,1],[224,0,0,1],[240,0,0,1],[255,255,255,255]] {
        assert!(!allowed_destination("example.org",443,ip,None), "{ip:?}");
    }
}
#[test]
fn rejects_non_global_ipv4_range_boundaries() {
    // Check both ends of the broad deny rules so a prefix boundary change
    // cannot accidentally expose the last address in a reserved block.
    for ip in [
        [0, 0, 0, 0], [0, 255, 255, 255],
        [10, 0, 0, 0], [10, 255, 255, 255],
        [100, 64, 0, 0], [100, 127, 255, 255],
        [127, 0, 0, 0], [127, 255, 255, 255],
        [169, 254, 0, 0], [169, 254, 255, 255],
        [172, 16, 0, 0], [172, 31, 255, 255],
        [192, 0, 0, 0], [192, 0, 0, 255],
        [192, 0, 2, 0], [192, 0, 2, 255],
        [192, 88, 99, 0], [192, 88, 99, 255],
        [192, 168, 0, 0], [192, 168, 255, 255],
        [198, 18, 0, 0], [198, 19, 255, 255],
        [198, 51, 100, 0], [198, 51, 100, 255],
        [203, 0, 113, 0], [203, 0, 113, 255],
        [224, 0, 0, 0], [239, 255, 255, 255],
        [240, 0, 0, 0], [255, 255, 255, 255],
    ] {
        assert!(!allowed_destination("example.org", 443, ip, None), "{ip:?}");
    }
    for ip in [
        [100, 63, 255, 255], [100, 128, 0, 0],
        [172, 15, 255, 255], [172, 32, 0, 0],
        [198, 17, 255, 255], [198, 20, 0, 0],
        [223, 255, 255, 255],
    ] {
        assert!(allowed_destination("example.org", 443, ip, None), "{ip:?}");
    }
}
#[test]
fn rejects_special_purpose_ipv4_service_ranges() {
    // IANA's IPv4 Special-Purpose registry includes several globally
    // reachable protocol service ranges. The browser's general HTTPS policy
    // blocks these too; only ordinary public unicast destinations are in
    // scope, independent of whether a special allocation happens to route.
    for ip in [
        [192, 31, 196, 1], // AS112-v4
        [192, 52, 193, 1], // AMT
        [192, 175, 48, 1], // AS112 direct delegation
    ] {
        assert!(!allowed_destination("example.org", 443, ip, None), "{ip:?}");
    }
    // Adjacent ordinary public unicast addresses remain usable.
    for ip in [[192, 31, 195, 1], [192, 52, 192, 1], [192, 175, 49, 1]] {
        assert!(allowed_destination("example.org", 443, ip, None), "{ip:?}");
    }
}
#[test]
fn fixture_exception_cannot_be_obtained_by_a_dns_name() {
    let fixture=Some((18443,18444));
    assert!(allowed_destination("10.0.2.2",18443,[10,0,2,2],fixture));
    assert!(!allowed_destination("example.org",18443,[10,0,2,2],fixture));
    assert!(!allowed_destination("10.0.2.2",443,[10,0,2,2],fixture));
    assert!(!allowed_destination("10.0.2.2",18443,[10,0,2,3],fixture));
    assert!(!allowed_destination("10.0.2.2",18443,[10,0,2,2],None));
}
