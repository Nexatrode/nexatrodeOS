# Native Ladybird public-site experiment

Owned continuation of the verified `ladybird-native-https` milestone. Uses native guest DNS/TCP and Rust TLS with ordinary public certificate roots for exactly `example.com`, `www.iana.org`, and `www.w3.org` on port 443. The controlled host-loopback TLS fixtures remain separate and use their disposable test CA only for `10.0.2.2`.

No host HTTP proxy, host-rendered page, Linux VM, POSIX runtime or saved data. The browser PD still has only its existing memory regions and HTTPS request/response pages; the independently restricted worker owns network/entropy/time services. Same-origin subresources and up to four standard HTTPS redirects only. Fixed 1600×1000 display at 2×; CPU painter, bounded PNG/JPEG and HTML/style subset.

Expected unsupported HTML and quota failures produce a safe page error. A token-boundary admission callback reserves capacity for the upstream Rust tree builder before callbacks; it does not throw or longjmp across Rust. Partial documents are retired before cancellation callbacks drain. Reload retries a failed URL; Back/address/Stop remain available. Parser text, CSS rules, controls, link hits and painting have explicit bounds. Ordinary script errors remain page errors. Internal invariant failures remain assertions.

Build and test from the repository root:

```sh
python3 experiments/ladybird-native-sites/prepare.py
caffeinate -dimsu python3 experiments/ladybird-native-sites/build.py
python3 experiments/ladybird-native-sites/compose.py
python3 experiments/ladybird-native-sites/verify.py
caffeinate -dimsu python3 experiments/ladybird-native-sites/utm.py --template /Volumes/untitled/sel4-personal-os/.cache/utm-accelerated/template.plist --boots 2
python3 experiments/ladybird-native-sites/record.py
```

Prerequisite stages are fingerprint-validated and never rewritten. All test VMs have new UUIDs, no data disk/share/clipboard/host USB, and are stopped/deleted by exact UUID. Public pages receive a small number of smoke requests, while deterministic negative tests stay on loopback. `LADYBIRD_HTTPS_ONLY=1` is a development shortcut and cannot produce the final record.

This remains an engine-port experiment, not general or production-safe browsing: no complete Fetch/CORS/CSP implementation, modules, arbitrary origins, complete HTML types or full Ladybird display-list renderer. Public-site availability and content may change. Exact observed results live in the verification record after testing.
