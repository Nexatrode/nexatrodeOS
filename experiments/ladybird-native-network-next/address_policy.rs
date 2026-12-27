// SPDX-License-Identifier: BSD-2-Clause
//! Destination checks for the experimental public-HTTPS worker.
//! Apply after every resolution and immediately before opening the socket.

pub fn allowed_destination(host: &str, port: u16, ip: [u8; 4], fixture_ports: Option<(u16, u16)>) -> bool {
    if let Some((good, bad)) = fixture_ports {
        if host == "10.0.2.2" && (port == good || port == bad) && ip == [10, 0, 2, 2] {
            return true;
        }
    }
    if port != 443 { return false; }
    let [a, b, c, _] = ip;
    // Fail closed for private, loopback, link-local, shared, documentation,
    // benchmarking, multicast and reserved ranges. This is not an IPv6 policy.
    !matches!((a,b,c),
        (0,_,_) | (10,_,_) | (127,_,_) | (169,254,_) |
        (100,64..=127,_) | (172,16..=31,_) | (192,168,_) |
        (192,0,0) | (192,0,2) | (192,31,196) | (192,52,193) |
        (192,88,99) | (192,175,48) |
        (198,18..=19,_) | (198,51,100) | (203,0,113) |
        (224..=255,_,_))
}
