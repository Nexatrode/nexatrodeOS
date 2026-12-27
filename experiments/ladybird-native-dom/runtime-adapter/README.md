# Ladybird Nexatrode runtime adapter

This `no_std` crate supplies the `getrandom` 0.4 custom-backend symbol for a
Ladybird Microkit protection domain. It forwards each 16-byte request through
the existing browser-to-HTTPS-worker protocol (`REQUEST_BYTES = 0x402`, reply
`0x400`) on browser endpoint 5. The worker, rather than the browser, owns the
direct protected call to `rust_entropy_rng`.

The adapter deliberately contains no fallback PRNG. If the service is missing,
denies the request, or returns a malformed reply, `fill_random` returns
`getrandom::Error::UNEXPECTED`. Consumers must propagate that failure.

It also exports monotonic and realtime clock hooks for the staged AK/LibCore
port. Monotonic time reads the ARM generic counter. Realtime time requests the
HTTPS worker's endpoint 4 using label `0x205` and expects a `0x100` reply
containing Unix seconds. The mobile profile uses browser endpoint 4; the
desktop profile uses browser endpoint 6 because endpoint 4 is reserved for
encrypted storage. Both endpoint mappings terminate at worker endpoint 4.

`bounded_ipc` contains a target-compiled synchronous request/reply primitive
for one statically declared Microkit peer and one shared region. It bounds
request and response payloads to 16 KiB, validates sequence/state, rejects
malformed replies, and clears the shared payload buffers after each completed
call. It transfers no attachments, file handles, or capabilities. It is not yet
connected to upstream `libipc_rust::Connection`, the compositor, image decoder,
or font provider; those need distinct service and shared-region contracts.

`async_mailbox` provides four fixed 16 KiB slots for one-way messages. Writers
publish a slot with release ordering and notify one statically declared
Microkit peer; the receiver drains slots with acquire ordering. Full queues
return backpressure instead of allocating, oversized payloads are rejected,
and consumed payload bytes are cleared before a slot is reused. The
`upstream_async_poster` wrapper applies Ladybird's typed `AsyncMessage` codec
with the same 16 KiB and zero-attachment limits, assigns nonzero request IDs,
and can post a typed response with the original ID. A paired-domain local QEMU
fixture verifies capacity/backpressure, an async request/response round trip,
local cancellation, cancellation notice delivery, and disposal of a late
response. This is a single-threaded event-loop adapter; cross-thread posting,
peer-side cancellation callback lifetime, and production `FfiConnection`
semantics remain unimplemented.

Compile the adapter for the pinned Microkit target using an SDK's installed
libsel4 headers:

```sh
SEL4_INCLUDE_DIRS=/path/to/microkit/build/qemu_virt_aarch64_el1/smp-debug/sel4/install/libsel4/include \
RUSTFLAGS='--cfg getrandom_backend="custom"' \
CARGO_TARGET_DIR=build/ladybird-native-dom-runtime-target \
cargo +nightly-2026-09-25 build --release -Zjson-target-spec \
  -Zbuild-std=core,alloc,compiler_builtins \
  -Zbuild-std-features=compiler-builtins-mem \
  --manifest-path experiments/ladybird-native-dom/runtime-adapter/Cargo.toml \
  --target rust/targets/aarch64-sel4-microkit.json
```

Build the mobile clock-channel profile by adding `--features mobile` to the
Cargo command above. Desktop is the default profile.

This verifies target compilation and that the archive exports
`__getrandom_v03_custom`, `ladybird_nexatrode_monotonic_time_ns`, and
`ladybird_nexatrode_realtime_time_ns`; the same check compiles `bounded_ipc`.
It does not verify entropy or clock replies, failure behavior in a running
browser, or the rest of LibWeb's target build. A separate paired typed-call
fixture now verifies request/reply, typed async callbacks, and cancellation
between two Microkit domains. It does not exercise this crate's clock and
entropy channels. LibCore's host-oriented
shared-memory and command-line modules, event-loop integration, and the PNG
`std::io` path remain separate integration work.

The upstream typed-message wrappers live in
[`src/upstream_connection.rs`](src/upstream_connection.rs). The repeatable
[`stage_libipc_wire_nostd.py`](../stage_libipc_wire_nostd.py) stage compiles it
with Ladybird's pinned `wire.rs` and this runtime-adapter crate for the same
Microkit target. Its staged encoder applies the 16 KiB message limit and
zero-attachment policy as bytes and handles are appended, so oversize messages
are rejected before growing an unbounded payload buffer. It validates the
response endpoint, message ID, and complete payload consumption. This compile
probe pairs those typed synchronous and async wrappers with a local QEMU
two-domain fixture. Neither wrapper is wired into the production upstream
`FfiConnection` or a full browser service yet.
