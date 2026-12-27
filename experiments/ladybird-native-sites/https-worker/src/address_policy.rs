// SPDX-License-Identifier: BSD-2-Clause
//! Fail-closed IPv4 destination policy for the browser HTTPS worker.
//! Call after DNS resolution and immediately before opening the socket.

pub fn allowed_destination(
    host: &str,
    port: u16,
    ip: [u8; 4],
    fixture_ports: Option<(u16, u16, u16)>,
) -> bool {
    if let Some((good, bad, cors)) = fixture_ports {
        if host == "10.0.2.2" && (port == good || port == bad || port == cors) && ip == [10, 0, 2, 2] {
            return true;
        }
    }
    if port != 443 {
        return false;
    }
    let [a, b, c, _] = ip;
    // Deny special-purpose, private, local and multicast IPv4 space.
    // This experimental browser transport does not support IPv6.
    !matches!((a, b, c),
        (0, _, _) | (10, _, _) | (127, _, _) | (169, 254, _) |
        (100, 64..=127, _) | (172, 16..=31, _) | (192, 168, _) |
        (192, 0, 0) | (192, 0, 2) | (192, 31, 196) | (192, 52, 193) |
        (192, 88, 99) | (192, 175, 48) |
        (198, 18..=19, _) | (198, 51, 100) | (203, 0, 113) |
        (224..=255, _, _))
}

#[cfg(test)]
mod tests {
    use super::allowed_destination;

    #[test]
    fn allows_public_https_and_denies_other_ports() {
        assert!(allowed_destination("example.com", 443, [93, 184, 216, 34], None));
        assert!(!allowed_destination("example.com", 8443, [93, 184, 216, 34], None));
    }

    #[test]
    fn denies_private_and_local_ranges() {
        for ip in [
            [0, 1, 2, 3], [10, 1, 2, 3], [100, 64, 0, 1], [100, 127, 255, 254],
            [127, 0, 0, 1], [169, 254, 1, 1], [172, 16, 0, 1], [172, 31, 255, 254],
            [192, 168, 1, 1], [224, 0, 0, 1], [255, 255, 255, 255],
        ] {
            assert!(!allowed_destination("example.com", 443, ip, None), "{ip:?}");
        }
    }

    #[test]
    fn denies_documentation_and_special_purpose_ranges() {
        for ip in [
            [192, 0, 0, 1], [192, 0, 2, 1], [192, 31, 196, 1], [192, 52, 193, 1],
            [192, 88, 99, 1], [192, 175, 48, 1], [198, 18, 0, 1], [198, 19, 255, 254],
            [198, 51, 100, 1], [203, 0, 113, 1],
        ] {
            assert!(!allowed_destination("example.com", 443, ip, None), "{ip:?}");
        }
    }

    #[test]
    fn fixture_exception_is_exact_and_test_only() {
        let ports = Some((18443, 18444, 18445));
        assert!(allowed_destination("10.0.2.2", 18443, [10, 0, 2, 2], ports));
        assert!(allowed_destination("10.0.2.2", 18444, [10, 0, 2, 2], ports));
        assert!(allowed_destination("10.0.2.2", 18445, [10, 0, 2, 2], ports));
        assert!(!allowed_destination("example.com", 18443, [10, 0, 2, 2], ports));
        assert!(!allowed_destination("10.0.2.2", 443, [10, 0, 2, 2], ports));
        assert!(!allowed_destination("10.0.2.2", 18443, [93, 184, 216, 34], ports));
        assert!(!allowed_destination("10.0.2.2", 18446, [10, 0, 2, 2], ports));
    }
}
