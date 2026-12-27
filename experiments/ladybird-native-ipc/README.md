# Native Ladybird typed IPC boundary

This fixture links the staged upstream Ladybird LibIPC wire codec and Microkit
adapters into two separate Microkit protection domains. The client issues one
typed upstream `Ping` as a protected call; the server validates the upstream
message header, decodes the body, serializes a typed `Pong`, and returns it
through the bounded shared-call transport. The client also posts a typed
upstream `AsyncPing` through a fixed-capacity shared mailbox and Microkit
notification. The server validates its request ID, sends a typed `Pong` through
a reverse mailbox, and the client checks the matching response ID.

The fixture is a transport integration exercise, not a full browser service.
It has no disk, network, wallet, chat, or Pixel/Wi-Fi access. It uses a local
QEMU process and does not create or alter a UTM VM. It verifies the fixed-value
request/reply path, pre-transport rejection of an oversized message, rejection
of a message carrying an attachment, mailbox capacity/backpressure, and a
typed async request/response round trip with request-ID correlation. It also
checks cancellation notice delivery and that a late response for a locally
canceled call is discarded without invoking its callback. It fills the bounded
cancellation tombstone table and checks that a further cancellation is rejected
without overwriting an older request ID. It also forces the outgoing mailbox
full, verifies a failed cancel keeps its pending call, then retries successfully
after draining the queue. Capability transfer, peer-side cancellation callback
lifetime, malformed peer behavior, restart cleanup, and production
`FfiConnection` integration remain separate work.

Run `python3 experiments/ladybird-native-ipc/verify.py`. The script stages the
upstream LibIPC wire crate, builds both target protection domains, composes the
Microkit image, boots it in QEMU, and requires the typed protected-call marker.
