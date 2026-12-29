# Ladybird worker-agent port boundary

The opt-in native profile composes two dedicated-worker protection domains.
Each domain has its own VM, mailbox, HTTPS connection and timer. The standard
desktop and mobile images still use the vault-backed browser profile without
the Worker constructor.

The storage builder's `--worker-candidate` option links the Worker bindings and mailbox lifecycle
against the vault-backed PageClient for both frontends. The combined images
retain the ordinary browser storage and cookie adapters. The worker service
uses private memory, the browser mailbox, dedicated HTTPS broker pages, and
one endpoint for timer requests and wakeups.

The combined desktop image has passed the controlled HTTPS message round
trip and sequential reuse of the worker slot in the reusable UTM VM. On the
same image, localStorage remained available across same-origin navigation and
isolated from a second origin. Both desktop and mobile passed the Worker
round trips and recovered localStorage and persistent cookies after a locked
restart. The mobile physical-memory check
included the Worker domain at initial boot, manual lock, and locked restart.
Session cookies were evicted.

The recovery fixture exercises missing scripts, rejected JavaScript MIME types,
direct cross-origin loads, cross-origin redirects, and successful same-origin
redirects. It checks that a fresh worker replies after the failures and uses
the fixture request log to confirm that the denied targets received no request.
The worker VM now schedules Promise jobs on LibWeb's microtask queue with the
job's execution context. The native HTTPS adapter keeps upstream response
callbacks reachable by LibGC while each request is in flight. Desktop passed
two consecutive recovery runs after unlocking, then exchanged messages with
two additional workers. Mobile passed the recovery fixture before and after
a locked restart and verified that locking cleared the worker domain's
writable pages. Both checks used the existing disposable UTM VMs.

The native worker admission path checks for a secure caller, a dedicated
worker, and a same-origin HTTPS script URL without embedded credentials.
The module worker path uses LibWeb's static graph loader and LibJS linking.
The native HTTPS broker checks origin before each request and redirect and
uses LibWeb's CSP rules for allowed destinations. A failed graph cancels its
remaining downloads before the slot is reused. Worker module graphs are
bounded to 32 script requests and 256 KiB per source. The worker broker sends
script GETs without cookies or authentication headers. It does not upload CSP
violation reports.

The reusable desktop and mobile UTM fixtures passed static JavaScript and
JSON imports, a shared dependency fetched once per realm, top-level `await`,
and `import.meta` after a same-origin redirect. Both recovered after missing
and oversized scripts, invalid MIME types, blocked destinations, and a
failed graph with queued downloads. The module graph passed again after a
locked reboot and passphrase unlock on both platforms.

Worker `fetch()` uses LibWeb's request, response, stream, CORS, redirect,
and abort implementations. The native loader returns one response at a time,
including HTTP errors, so LibWeb can apply policy to each redirect. It uses
the worker's dedicated HTTPS lane with a 16 KiB upload limit and a 2 MiB
response limit. The worker has no cookie storage or authentication header
access. Explicit abort cancels the broker request. Navigation and worker
termination retire the realm before canceling its requests.

The controlled Fetch fixture checks GET, HEAD, POST, HTTP errors, redirect
modes, CORS, CSP, and successful Fetch after aborting an in-flight request.
It uses the server log to check the exact POST body and verify that a
CSP-blocked request never leaves the browser.
The fixture passed on the reusable desktop and mobile UTM guests before and
after a cold locked restart. Mobile also checked that the worker's writable
pages were zeroed at manual lock and before the post-restart unlock, and
confirmed encrypted browser storage recovery.

The worker uses LibWeb's timer APIs and the native monotonic clock. It asks
the existing timer service to wake its private event loop at the next
deadline. It also requests a wakeup if runnable callbacks or a large HTTPS
response remain when its dispatch budget ends. Termination clears the
worker's active timers before the slot can be reused. The native timer
profile accepts function callbacks and retains the 64-live-timer limit per
global. The callback receives the worker global as `this`.

The reusable desktop and mobile UTM guests passed timeouts and intervals
without incoming messages or I/O, a Promise scheduled by a timer, timer
cancellation, and replacement of a worker with a pending timer. A 560 KiB
Fetch response completed across dispatches. Both guests repeated timers and
Fetch after a cold locked restart. Mobile again verified worker writable-page
erasure and encrypted browser storage recovery.

The two-worker fixture runs a classic worker with a held HTTPS request
alongside a module worker with its own timer and Fetch requests. It verifies
that a third worker is rejected, a canceled request cannot resume in a new
worker, and the surviving worker can still send messages and fetch after the
first slot is reused. The fixture checks these assertions against the HTTPS
server's request log. The reusable mobile guest passed the full worker suite
before and after a cold locked restart and verified that both worker domains'
writable pages were cleared. The reusable desktop guest passed both worker
slots, the capacity limit, classic and module recovery, and navigation cleanup.
It repeated slot reuse, timers and Fetch after stopping and starting the same
VM, which booted locked and required the disposable passphrase to reopen.

Both unified build commands accept `--ladybird-workers`. Pass the combined
storage stage through `--ladybird-storage-stage` on desktop and
`--browser-storage-stage` on mobile. Use a composer built with the existing
session, Maps, Files and Ladybird options plus `--desktop-ladybird-workers`
or `--mobile-ladybird-workers`, respectively. The mobile composer also needs
`--mobile-browser-storage`. For the full desktop profile, use a four-core
CNode-18 SDK built with `experiments/hvf-smp/build.py 4 --root-cnode-bits 18
--memory-mib 3072 --output <sdk-build>` and pass `<sdk-build>/sdk` to
`./dev desktop build --composer-sdk`. Installation aligns the reusable
desktop VM's RAM with the assembled kernel. Use the unified stages in
[the desktop and mobile guide](unified-desktop.md) with `--resume` and
`install` to reuse their registered disposable VMs.

Full-page navigation asks the departing document's worker to stop before
the new page starts loading. The worker closes its port, clears
timers, and cancels any pending fetch. A worker requested by the next page can
wait for the old slot's terminal acknowledgement. Same-document history and
fragment changes keep the active worker. The reusable desktop and mobile UTM
VMs passed navigation during worker startup and while a worker was running.
Both confirmed cancellation of a held HTTPS script and message round trips
with workers on the destination page.

Classic and module workers can use dynamic `import()` for same-origin HTTPS
JavaScript and JSON modules. LibWeb resolves and caches the modules and LibJS
links and evaluates them. Static and dynamic imports share a 32-entry budget
per worker, including failed entries. Cached and pending imports reuse an
entry, and an import that exceeds the quota fails before starting a request.
The replacement realm gets a fresh budget, and worker termination discards
pending imports and cancels their network requests.

The reusable desktop and mobile UTM guests passed dynamic JavaScript and
JSON imports, cache reuse, policy rejections, quota exhaustion, and
cancellation when a pending import's worker is replaced. Both repeated the
checks after a cold restart into the locked screen and a passphrase unlock.
The mobile run also verified worker memory clearing, recovery of encrypted
localStorage and persistent cookies, and eviction of session cookies.

The follow-up recovery runs reused the existing disposable desktop and mobile
UTM VMs with their enrolled test disks. On desktop, stopping and starting UTM
restored the locked screen. After passphrase unlock, dynamic imports, pool
reuse, timers and Fetch passed again. Mobile repeated the full worker suite
after a cold restart and checked that writable pages for both worker domains
were cleared at lock and before unlocking the restarted VM.

The December 28 rerun exercised the worker suite with the larger-page renderer
candidate in the same two disposable UTM VMs. Desktop confirmed worker message
round trips, dynamic imports, slot reuse, timers and Fetch after a UTM stop and
start. Mobile repeated the full worker suite after restart, checked the writable
pages of both worker domains at lock and before unlock, and confirmed that
persistent browser storage recovered while the session cookie was evicted.

The larger-page, table and selector build (`215706d3`) also passed the
worker recovery suite on the same disposable VMs. Both passed classic and
module workers, load-failure recovery, concurrent HTTPS and cancellation
of an outgoing worker during navigation. After a locked power cycle,
desktop repeated message round trips, dynamic imports, slot reuse, timers
and Fetch. Mobile repeated the full suite and directly verified that both
worker domains' writable pages were zero at lock and before unlock.

The recovery test uses the HTTPS fixture request log to confirm that a held
worker script reached the server before navigation. It also requires guest
evidence of an in-flight worker cancellation and slot reclamation, plus a
successful message round trip on the destination page. This lets the test
survive interleaved guest serial output while still checking cancellation.

The larger-script build (`a72126a5`) passed the full worker suite before and
after a cold locked restart in the same desktop and mobile UTM VMs. Both
passed classic and module loads, failed-load recovery, dynamic imports,
concurrent HTTPS, timers, slot reuse, and navigation during worker startup
and execution. The mobile run checked that both worker domains' writable
pages were zero after manual lock and again before unlocking the restarted
guest. After unlock, encrypted localStorage and persistent cookies recovered,
and session cookies were evicted.

Both reusable UTM guests passed the worker recovery suite with the native
page clock and timezone build (`a4bb0d46`). Before and after a cold restart
through passphrase unlock, the suite verified classic and module workers,
load failure recovery, dynamic imports, timers, Fetch, concurrent HTTPS,
slot reuse, and navigation cleanup. Mobile checked writable memory for both
worker domains at lock and before post-restart unlock. Encrypted localStorage
and persistent cookies recovered, and session cookies were cleared.

The desktop harness handles a browser-idle marker split by concurrent
worker and network diagnostics. It matches both parts of the idle marker
and still waits for a completed browser frame.

The December 29 recovery run repeated the full worker suite before and after
a cold restart in the existing disposable desktop and mobile UTM VMs.
Both passed classic and module loads, dynamic imports, timers, Fetch,
concurrent HTTPS, slot reuse, and navigation cancellation. Mobile checked
that both worker domains' writable pages were zero at lock and before
unlocking the restarted guest. It also verified recovery of encrypted
localStorage and persistent cookies and eviction of session cookies.
The mobile harness closes a failed QMP connection attempt before retrying
so that starting QEMU before its monitor pipe is open cannot strand the
monitor lock.

The worker-enabled profile assigns the page and each dedicated worker a separate
TCP session and wire page behind the HTTPS broker. Each lane advances its
own DNS, TLS and HTTP request and can be canceled independently. OS lock
clears all three lanes. Desktop uses its existing network lock transition. The
mobile supervisor suspends the browser domains and resets the three sessions
before wiping shared memory. In the disposable desktop and mobile VMs, a test
server held the worker script until it sent the page’s separate HTTPS
response. The page read that response and the released worker exchanged
messages successfully on both platforms.

Keep this profile opt-in. It supports two dedicated workers at a time. The
module profile is limited to same-origin JavaScript and JSON dependencies.
Cross-origin CORS module graphs, shared workers, and transferable messages
remain future work. Broader site compatibility will need more worker slots or
dynamic process provisioning based on measured demand.

## Upstream contract

The pinned upstream path already has the DOM-side lifecycle:

- `HTML::Worker` creates `WorkerAgentParent` and a transferred `MessagePort`.
- `WorkerAgentParent::initialize()` builds a `WorkerAgentStartRequest` with the
  URL, dedicated/shared type, classic/module mode, credentials, name, outside
  port, serialized environment settings, storage key, secure-context state,
  and owner token.
- `PageClient::start_worker_agent()` must return a live agent ID. Returning 0
  is the default and does not start a worker.
- The owner must later receive script-loaded, script-failed, exception, and
  closed notifications. Finalization calls `close_worker_agent()` for a live
  ID.
- Ladybird's ordinary `WorkerProcessManager` launches separate helper
  processes. Dedicated workers get a fresh process; shared workers are keyed
  by storage key, URL, and name and may reuse a live agent. It also connects
  request and image-decoder clients and brokers file and broadcast messages.

The relevant upstream implementation is in `Worker.cpp`,
`WorkerAgentParent.cpp`, `WorkerAgentTypes.h`, `WorkerAgentTypes.cpp`,
`LibWebView/WorkerProcessManager.cpp`, and `LibWebView/WebWorkerClient.ipc`.

## Original NexatrodeOS boundary

The remaining sections record the design and probes that preceded the
opt-in desktop and mobile profiles described above.

The browser profile compiles a selected set of upstream `LibWeb` units and
uses `HeadlessPageClient` as its page adapter. The client currently overrides
`start_worker_agent()` only to queue Ladybird's normal worker startup-error
event and return agent ID 0; `close_worker_agent()` remains a no-op because no
agent can be admitted. Worker bindings and worker global scopes are not part
of the linked Window profile. The HTTPS worker is a network service; it is not
a JavaScript worker agent and cannot stand in for one.

The current shared build compiles and links the upstream
`Worker.cpp`, `WorkerAgentParent.cpp`, `WorkerAgentTypes.cpp`,
`WorkerGlobalScope.cpp`, `WorkerEnvironmentSettingsObject.cpp`, and
`DedicatedWorkerGlobalScope.cpp` units in both the desktop and mobile ELFs.
The settings-object unit is now part of the native link closure so the next
bootstrap can use Ladybird's own worker realm setup. These remain dormant
lifecycle units:
`Worker` and `DedicatedWorkerGlobalScope` are still not in the Window
intrinsics, and `HeadlessPageClient` still does not implement an agent
launcher. Compiling and linking these units therefore does not expose a
constructor or provide a latent worker launch path. `WorkerGlobalScope.cpp` is
also required by CSP support; the settings-object unit likewise does not
create a Worker realm.

The normal Ladybird manager depends on host process creation and IPC services.
NexatrodeOS uses a fixed Microkit system composition, so workers need a real
composed component/service boundary rather than a host `fork`/`exec` shim or a
fake success response. The fixed composition also means capacity and resource
limits must be explicit.

The native stage previously copied only `Libraries/` and omitted the pinned
upstream `Services/WebWorker` sources. The exact files from the build's
`upstream_commit` are now retained under
[`experiments/ladybird-native-sites/upstream/Services/WebWorker`](../experiments/ladybird-native-sites/upstream/Services/WebWorker)
and copied into the stage by `prepare.py`. This imports Ladybird's existing
`WorkerHost`, `PageHost`, and IPC connection logic without importing the
POSIX process manager. The worker image links the adapted `WorkerHost`,
`NativeWorkerPageClient`, and dispatcher. The dispatcher validates Start
packets and decodes the upstream `WorkerAgentStartRequest`. The bootstrap
installs Ladybird's `Core::EventLoop` and `EventLoopPlugin`, initializes the
private worker VM, and calls `WorkerHost::run()`.

The opt-in desktop and mobile profiles keep the worker's VM, GC pool and
stack in its own protection domain. Worker channels 0 and 1 serve the
browser mailbox, channel 6 serves HTTPS, and channel 7 serves the timer.
The mailbox carries start results, messages, exceptions and close events.

## Portability probe

The pinned upstream `WorkerHost.cpp` was compiled as an unlinked candidate
object with the current AArch64 freestanding Ladybird compile flags. Its
`PageHost` lifecycle calls are adapted to the native callback client; the
candidate compiles against the native profile and is fingerprinted in the
composed build metadata. This confirms that the upstream worker-realm and
script-fetch implementation can compile past the host IPC `PageHost` include
boundary. It does not prove that the object can be linked into a worker
service, that script fetching is connected to the supervised HTTPS service,
or that a worker can run.

The corresponding `PageHost.cpp` probe stops at
`LibWeb/Worker/WebWorkerClientEndpoint.h`: that header is generated from the
upstream IPC description and is absent from this profile. More importantly,
the upstream `PageHost` delegates worker start/close to
`ConnectionFromClient`, whose type is `IPC::ConnectionFromClient` and whose
service lifecycle assumes the host IPC transport. Merely generating those
headers would not make that boundary usable under Microkit.

The worker start request also contains a transferred `MessagePort`. Upstream
`MessagePort::transfer_steps()` serializes an `IPC::TransportHandle` attachment
after draining its queued messages, and the receiving steps recreate a host
transport from that handle. The current worker mailbox carries only bytes, so
copying the `IPC::Encoder` byte stream alone would silently lose the endpoint.
The existing native `MessagePort` adapter explicitly rejects transfer of an
entangled port; it is a same-agent adapter, not a worker transport. A real
worker port therefore needs either a bounded native transport token and
mailbox-backed `IPC::Transport`, or a dedicated structured message bridge that
preserves queue ordering, close state, ownership, and supported transferables.
Until one of those is implemented, the start path must reject the request
instead of reporting a live agent.

The next implementation should keep `WorkerHost::run()` and replace the
host-specific `PageHost`/`ConnectionFromClient` layer with a small native
`Web::PageClient` adapter that owns a worker `Web::Page`, receives the bounded
start/message/terminate mailbox protocol, and reports lifecycle events through
the reverse mailbox. The worker domain needs its own VM, GC pool, stack, and
event loop. It should not reuse the browser VM or claim a successful agent ID
until the worker PD has accepted and validated a start request. Resource
fetches and entropy/clock access must use explicitly wired supervised service
channels. The initial profile should reject transferable attachments until a
bounded attachment protocol is implemented.

## Worker script network route

The worker has its own bounded request, response and upload pages, shared
with the HTTPS broker. Browser worker-agent control uses channels 8/9 ↔ 0/1.
Worker HTTPS completion uses the paired channel 6. The broker retains its
existing address and certificate policies for each request.

The broker's `worker-client` feature uses TCP slots 4 and 5, through its
protected channels 1 and 7 respectively. DHCP chooses the TCP slot from the
incoming endpoint. Only the broker, DHCP and the session supervisor map the
TCP wire pages. The renderer and worker use their bounded broker IPC instead.
A late DNS reply from a canceled request cannot complete a later request on
that lane. The default browser build uses the single-client broker.

## Native implementation contract

The current shared-memory ABI is defined in
[`worker_agent_wire.h`](../experiments/ladybird-native-sites/worker_agent_wire.h).
It reserves separate browser-to-worker and worker-to-browser mailboxes, each
1 MiB, with a 2 MiB total shared region. The request kinds are Start, Message,
and Terminate; worker events are Started, StartFailed, Message, Exception, and
Closed. Each packet carries the upstream agent ID, owner token, monotonic
sequence, and logical port ID (nonzero for Start and Message traffic, zero for
other lifecycle traffic); its payload is bounded to 1 MiB minus the 48-byte header. Each
mailbox has one producer and one consumer. A release atomic store publishes a
packet and the receiver must acquire-load the state before reading it. The
mailbox rejects writes while occupied and
consumption requires the exact agent, owner, sequence, and kind. Consumed
payload bytes are cleared; full reset scrubs all payload bytes and is only
valid after the slot has been stopped or otherwise quiesced. Version 3 uses
the existing 48-byte header and reserves the startup port ID before later
messages use it for demultiplexing. The header and Microkit adapter compile
in C11, C++20, and both AArch64 Microkit roles; no mailbox behavior test has
been run for this version. It is not consumed by an OS service and does not
enable Worker in pages. Upstream transfer encodings can
carry attachments; this fixed byte-only slot does not yet transport those, so
transferable objects must be rejected or given an explicit bounded attachment
protocol before messages can claim full upstream `postMessage` semantics.

The wire validator reserves agent ID zero for the initial Start command. All
messages and lifecycle events after admission must carry the nonzero ID
returned for that slot, and Terminate commands must have an empty payload.
Malformed identity/body combinations are rejected at publication and receive
validation, before an agent service interprets the body.
Published packets must also carry a non-empty status; the `EMPTY` status is
reserved for cleared mailboxes and cannot accompany the `READY` state.

The Start packet's port ID is required because the worker's implicit port is
transferred at startup and needs a route before the service can emit Started.
The Start payload is explicitly a native envelope, not an upstream
`IPC::Encoder` byte stream: a `TransferDataEncoder` can contain host
`TransportHandle` attachments, which cannot cross a Microkit domain in a
shared byte page. The v3 ABI defines a 16-byte `LWPT` port descriptor (version
1, zero flags, logical port ID, zero reserved field) plus transfer tag `0xd1`.
Its validator requires the descriptor ID to match the Start packet's reserved
port ID. The native codec must replace host handles with this descriptor and
reconstruct the port against the logical ID. Until that
codec and `MessagePort` backend exist, reserving the ID makes routing explicit
but does not admit workers.

The wire header now also has direction-specific helpers for implicit-port
traffic: browser-to-worker messages can only use the request lane and
worker-to-browser messages can only use the event lane. Receive validates the
active agent and owner token before copying, returns the required payload size
and exact sequence even when the destination buffer is too small, and leaves
that message published for retry. These helpers are still protocol code only:
no C++ `MessagePort` or Microkit PD is connected to them yet, and attachments
remain unsupported.

`worker_agent_microkit_transport.c` adds a Microkit-facing adapter around that
ABI. `worker_agent_transport_build.py` builds and fingerprints its browser and
worker-service role objects independently; the full native-sites build uses
the same helper. The adapter enforces which side
may publish each packet kind, notifies the paired endpoint, and keeps an
oversized receive queued so the consumer can retry with an adequate bounded
buffer. The worker role can admit a Start packet before an agent ID exists;
all later traffic is checked against the assigned agent and owner token. The
build stage writes role-specific candidate objects and records
`linked: false`: they are intentionally not part of either live browser ELF.
The shared-page setvar symbol, notification IDs, two-domain ownership, worker
supervisor, and actual lifecycle dispatch still need to be composed and
verified before these objects can run.

The browser-side `MessagePort` adapter also has a separately compiled
candidate, produced by
[`worker_agent_message_port_build.py`](../experiments/ladybird-native-sites/worker_agent_message_port_build.py)
at `build/ladybird-native-sites/worker-agent-message-port-candidate.o`.
It serializes attachment-free `SerializedTransferRecord` values into the
bounded Message lane, carries agent/owner/port identity and monotonic
sequences, rejects transfer lists and host IPC attachments, and retains up to
32 outbound records while the single mailbox slot is occupied. It also has a
per-port receive method that validates packet identity/sequence, decodes the
record without attachments, and queues the upstream posted-message task. The
compiler accepts this candidate against the current upstream headers. Its
manifest records `linked: false`; it is not included in either browser ELF,
and no caller pumps that receive method or runs a worker service yet. This is
compile evidence for both port directions, not working `postMessage` between
realms.

The upstream `WorkerAgentStartRequest` also has a separately compiled native
codec candidate. It uses Ladybird's existing IPC encoders for the URL, worker
options, serialized environment settings, storage key, and transfer record,
then admits only a bounded byte payload with no IPC attachments. Its inverse
decoder rejects oversize or empty payloads, decode errors, trailing bytes,
attachments, and a missing owner token. It requires the `LWPT` descriptor
emitted by the adapted `WorkerAgentParent`; a request that still contains a
host transport attachment is rejected. The object is fingerprinted in the
composed build and records `linked: false`. This proves the request data model
can cross the planned mailbox boundary in the no-attachment profile; no
browser PageClient calls it, no worker receives or decodes the request, and
the worker port still has no service-side route.

The service bootstrap candidate consumes that decoded upstream request shape,
creates the worker's `Core::EventLoop` and `EventLoopPlugin`, initializes
Ladybird's VM with the dedicated-worker agent type, creates a private
`Web::Page` and native `PageClient`, and invokes upstream `WorkerHost::run()`.
It exposes a bounded event-loop pump for a future Microkit notification
dispatcher. It is compiled and fingerprinted but unlinked. It does not
initialize `Web::ResourceLoader`, receive a mailbox packet, or wire its pump to
Microkit notifications. Those remain runtime requirements: as-is, the initial
worker script fetch cannot run. This candidate proves the VM/Page/WorkerHost
boundary plus event-loop construction and pumping compile against the native
profile.

The current native headless `PageClient` now explicitly takes the unsupported
startup path: it reports `did_fail_loading_worker_script()` for the request's
owner token and returns a null agent ID. Upstream queues the normal Worker
error event, so a page does not silently retain a Worker that can never start.
This is graceful failure behavior, not worker execution; `close_worker_agent`
has nothing to close until a real agent is admitted.

The first runtime implementation should support bounded dedicated workers.
Shared workers can follow once worker lifecycle and broadcast routing are
proven. The service must validate the packet kind, length, owner token, and
sequence before decoding or dispatching it; a mailbox must not be reused until
the corresponding protected call has completed.
The native broker needs to:

1. Validate the request and enforce same-origin, secure-context, credential,
   storage-key, URL, and message-size rules before admitting an agent.
2. Allocate a free worker-agent slot from a statically composed pool and return
   a nonzero ID only after the slot has accepted the start request.
3. Transfer the serialized port and environment data through bounded IPC; do
   not share the browser's private heap or vault mappings with the worker.
4. Route script fetches through the existing supervised HTTPS/resource path,
   and return success/failure, exceptions, and close notifications using the
   owner token so stale messages cannot attach to a later worker.
5. Reclaim the slot and revoke its grants on `close_worker_agent`, worker
   failure, browser shutdown, and OS lock. Capacity exhaustion must yield a
   normal worker error and must not stall the page event loop.
6. Keep filesystem, wallet, chat, and vault capabilities out of the worker.
   Any future capability must be explicit and origin-scoped.

The composition validator requires a separate worker ELF, one bounded shared
mailbox mapping, at least one private writable runtime mapping, protected
request/event channels, and membership in the desktop supervisor group. Any
additional worker mappings must be private to that worker; a worker cannot map
the browser heap, browser frame, vault, wallet, or chat regions. This is a
composition precondition only: no current desktop or mobile image declares the
worker domain, and the PageClient still returns no agent.

## Original verification gate

Before exposing the `Worker` constructor, a desktop and mobile disposable-VM
fixture should prove: successful classic dedicated-worker startup; `postMessage`
and `onmessage` in both directions with structured-clone data; asynchronous
script-load failure; runtime exception delivery; `terminate()` cleanup; slot
exhaustion/reuse; stale-owner rejection; and lock/restart cleanup. A module
worker and `SharedWorker` should be separate follow-up gates. Tests should use
the existing disposable desktop/mobile UTM VMs and must not touch saved wallet
or chat data.

This is an integration plan for upstream Worker APIs. It does not replace
Ladybird's Worker implementation with a Nexatrode-specific JavaScript runtime.
