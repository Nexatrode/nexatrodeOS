// SPDX-License-Identifier: BSD-2-Clause
// The URL parser validates hostname syntax. The destination is checked again
// after resolution, before socket creation. Test ports are fixture-only.
pub fn allowed(host: &str, port: u16) -> bool {
    if host.is_empty() { return false; }
    if port == 443 { return true; }
    #[cfg(feature = "test-fixtures")]
    {
        host == "10.0.2.2" && (port == env!("LADYBIRD_GOOD_PORT").parse::<u16>().unwrap() || port == env!("LADYBIRD_BAD_PORT").parse::<u16>().unwrap())
    }
    #[cfg(not(feature = "test-fixtures"))]
    { false }
}
