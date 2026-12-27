# Ladybird storage service boundary

Status: Ladybird's upstream `Storage` implementation and WebIDL are exercised
in the opt-in browser candidate. `sessionStorage` stays in tab memory. The
opt-in `LADYBIRD_ENCRYPTED_STORAGE_CANDIDATE` replaces the volatile
`localStorage` map with a bounded, origin-keyed snapshot adapter that loads and
commits through browser-only vault IPC. A successful `setItem` is returned
only after the encrypted vault commit succeeds; failed sets return Ladybird's
quota error, and failed remove/clear commits leave the in-memory values
unchanged. This profile caps its serialized origin map at 256 KiB. A disposable
UTM check writes a 262,144-character value and verifies upstream JavaScript
receives `QuotaExceededError`, the rejected key remains absent, and the previous
value remains readable. It repeats that check after a cold restart, proving the
failed oversized write did not replace the recovered snapshot. The opt-in
candidate now uses two bounded copy-on-write banks, so committed snapshots can
reuse the alternate bank instead of exhausting an append-only history;
Ladybird's current void remove/clear callbacks also cannot report an IPC
failure. The candidate compiles and composes. The same disposable-UTM run
writes through upstream JavaScript `window.localStorage`, verifies Ladybird
reports the expected HTTPS `window.origin`, and reads the value after a cold
restart of the same disposable disk. A second HTTPS origin is checked for
isolation before and after that restart. This checks the JavaScript binding,
origin handoff, browser-to-vault transfer path, multi-origin separation, quota
error atomicity, and metadata-visible log recovery. A later corruption probe
checks that one tampered metadata-visible record is rejected fail-closed; this
is not yet a lock/unlock test or proof of power-loss behavior.

The browser profile snapshot now also stores Ladybird's upstream `CookieJar`
records through the same encrypted browser-only vault authority. The `NXBP0001`
format keeps website `localStorage` origins separate from the cookie section;
the reader still accepts the earlier `NXLS0001` localStorage-only format. The
jar remains the owner of cookie parsing, HttpOnly/Secure rules, domain/path
matching, expiry and SameSite semantics. Only unexpired persistent cookies are
serialized; session cookies remain in memory and disappear after a cold boot.
The two-boot disposable UTM exercise verifies JavaScript `document.cookie`
persistence, HTTPS response `Set-Cookie` persistence, host-only isolation,
HttpOnly hiding, and session-cookie eviction. After reboot, a same-origin HTTPS
request sent both the persistent JavaScript-visible cookie and persistent
HttpOnly cookie, but did not send the session cookie. The candidate logs
`BROWSER_STORAGE|COOKIE-COMMIT-FAILED` with the write source if an encrypted
profile commit fails. A disposable-only `utm-browser-storage-failure-test`
feature now makes the vault reject one next BEGIN with a storage error. The
two-cold-boot UTM test triggers that failure from a JavaScript cookie setter,
checks the diagnostic, then verifies that a later successful profile write
persists the still-live cookie and the next boot recovers it. This confirms the
current behavior: the void setter cannot report persistence failure to page
script, and the cookie remains in the in-memory jar for a later commit. A third
cold boot flips one ciphertext byte in the first metadata-visible browser
record on the disposable disk. Vault authentication rejects the record, the
browser reports `BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault`, and it emits
no successful profile-recovery marker. This is fail-closed detection, not
repair: the corrupted profile remains unavailable and there is no automatic
rollback or backup restore. Failure injection and corruption probing are absent
unless their test-only native compile flags are enabled. The copy-on-write
implementation has focused host tests and a Microkit-target vault build. A
disposable UTM cold-boot sequence now writes a second profile snapshot into the
alternate bank, reuses the first bank on the following commit, recovers the
newest metadata-visible snapshot after restart, and rejects a
ciphertext-corrupted visible record after a further restart. The fixture also
verifies origin isolation, cookie recovery, quota atomicity, and the injected
JavaScript cookie-commit failure. The blank bootstrap's successful zero-range
scan is persisted as `nonce_reservations=true`, avoiding a duplicate per-block
scan on the first commit; legacy metadata still uses the conservative
generation-reservation scan. The corruption probe resolves the GPT partition
start before editing the disposable image, matching the block numbers seen by
the guest. See
`docs/ladybird-native-storage-compaction-verification.json` for the loader hash
and bounded test result.

The disposable UTM harness also injects a guest reset at three copy-on-write
boundaries: immediately after generation reservation, after a snapshot fragment
has been flushed, and after the snapshot plus commit record are flushed but
before the metadata selector changes. For each boundary, the next boot recovered
the prior visible snapshot, wrote a new value, and a following boot recovered
that retry. The exact loader hashes and serial markers are recorded in
`docs/ladybird-native-storage-compaction-verification.json`. These are guest
resets on a disposable UTM disk; they do not establish physical power-fail
behavior on phone storage.

Snapshot reuse has an additional cryptographic invariant: browser record nonces
are deterministic from the browser-storage namespace and record generation
(`rust/src/vault_blob_record.rs`). Bank slot numbers are reused, so the vault
persists a monotonic generation high-water mark before encrypting any record,
including records in the inactive bank. An interrupted snapshot must not make
a reserved generation available again. Version-2 authenticated metadata carries
that high-water generation and active-bank selector; legacy metadata continues
reading from the old tail bank. Bootstrap recovery recognizes only an
authenticated staged empty-profile record.
`rust/src/vault_layout.rs` now models
non-overlapping geometry for a new browser extent and records why existing
tail-anchored history requires an offline migration. `rust/src/browser_storage_record.rs`
now defines individually authenticated fragments, a fixed-memory streaming
snapshot state machine, a final transaction commit record, and a bounded
recovery scanner. The adapter serializes the complete profile for each
mutation, so each commit writes from slot zero in the inactive bank rather than
carrying old records forward. It flushes the snapshot and commit record before
advancing the metadata-visible bank selector. The scanner validates each
complete transaction before replaying it through an atomic sink. Under the opt-in
`utm-browser-storage` feature, `rust/src/vault_disk.rs` now implements a
browser-only vault channel for append begin/chunk/commit/abort, visible-log
size, and authenticated record reads. The vault allocates records only inside
the versioned browser extent, validates the committed log before a new append,
commits metadata after the final record flush, rejects requests while the
dynamic vault is locked, and clears in-progress append state on lock. It
returns decoded fragments rather than raw disk blocks. The opt-in source
composer now includes the browser-only vault, sDDF block driver, block
virtualizer, and a shared transfer page. The authenticated V2 blank-layout
bootstrap records that both banks were zero-checked before marking generation
reservation ready, avoiding a redundant first-commit bank scan. The V1 legacy
path still performs its conservative scan. `cookie_js_prepare.py` compiles and
links the `PageClient` storage callbacks with `BrowserStorageRPC` and
`BrowserStorageIPC`; `storage_profile.py` packages those storage-capable
browser artifacts for desktop and mobile. Both packagers consume that shared
stage rather than relying on the cookie-only diagnostic build. The opt-in
combined Microkit image composes successfully. Both packagers now require the
storage-stage manifest to identify the test-only key, declare desktop and
mobile adapters, confirm that saved data and the regular VM and Pixel Wi-Fi
were untouched, and leave runtime verification false until a runtime fixture
actually runs. They verify hashes for both browser ELFs and both HTTPS workers;
the mobile packager also requires its source stage to remain under this
worktree's generated build directory.
The first disk-backed UTM test exposed and fixed a transfer-page clearing bug
that erased incoming chunks before the vault copied them. If metadata I/O
returns an uncertain error, the cached selector is invalidated so the next
operation reloads both authenticated metadata slots before reserving more
generations. The opt-in Microkit vault builds. Disposable UTM cold boots verify
repeated bank reuse, recovery of the latest committed snapshot, and interruption
at each in-progress update boundary. Separate V1 activation runs also verify
read/upgrade/reopen with a clear added bank, write denial without disk changes
when either the added bank or relocated history-sequence range is occupied, and
recovery after promoting staged empty V2 metadata. Trace paths and disk hashes
are recorded in
`docs/ladybird-native-storage-compaction-verification.json`. These are guest
resets on generated disposable disks with test-only keys, not physical storage
power-cut guarantees.

The combined desktop Trio now runs the browser profile through the OS lock
supervisor. In a fresh disposable UTM VM, an upstream HTTPS page wrote
`localStorage`, same-origin navigation retained it, and a second HTTPS port was
isolated. Returning to the first origin restored its value. OS lock evicted the
browser process; after authenticated unlock, its encrypted `localStorage`
value was available again. A cold reboot returned to the locked screen and the
value reappeared only after passphrase unlock. The test also searched the raw
vault image and guest diagnostics for the test values and passphrase. The
browser is explicitly reopened after each unlock because lock terminates its
process; `sessionStorage` is scoped to that process lifetime and is expected to
be empty after eviction. Evidence is in
`docs/ladybird-native-storage-lock-verification.json`. This verifies the
software-wrapped desktop UTM lifecycle, not Titan M, rollback resistance,
physical power-loss behavior, or Pixel hardware.

The mobile combined Ladybird/Maps lock profile has now passed the corresponding
fresh disposable UTM lifecycle in
`tests/mobile_maps_session_utm.py`. It verified first enrollment,
wrong/correct unlock, encrypted saved-place recovery, browser origin storage
creation and recovery after manual/idle lock, zeroing of the declared writable
process pages, and locked cold boot followed by recovery. During this run, the
browser storage IPC was denied because the vault handler selected the desktop
endpoint while the mobile composition pairs a different endpoint. The mobile
profile now selects its paired endpoint explicitly; the desktop endpoint
remains unchanged. This is a software-only QEMU/UTM result. The shell/UI and
shared network-service state remain outside the erased process set, and this
does not establish Pixel hardware, Titan M, cache/register scrubbing, or
physical power-loss guarantees.

## Reuse upstream behavior

Ladybird owns the web-facing semantics: `Storage` methods, key ordering,
same-origin rules, quota errors, and `StorageEvent` behavior. NexatrodeOS should
not implement a second JavaScript storage API. The port-specific boundary is
the `PageClient` callback in `experiments/ladybird-native-network-next/` that
provides data to Ladybird and the vault service that persists it.

The current callback receives Ladybird's `storage_key`. Treat that value as
untrusted IPC input at the OS boundary. The browser process must derive it from
the active document's security origin; website script must never choose a vault
namespace, file ID, or physical extent. The vault must bind storage to a
dedicated browser capability and reject requests from SimpleX, Notes, or the
wallet for browser data, and vice versa.

The current `ladybird-native-network-next` Microkit candidate has a browser,
input router, display, timer, and HTTPS worker. Its opt-in storage composition
now adds the feature-gated vault, block driver, block virtualizer, and
browser-to-vault transfer page. In QEMU's current device layout, the first two
virtio-mmio slots share one 4 KiB frame. The disposable composition therefore
maps that same frame into both trusted driver domains. Browser and vault app
domains do not receive MMIO authority. The `PageClient` bridge and a disposable
disk-backed recovery/corruption run are implemented. A production platform
layout should separate the devices onto page-aligned frames where possible.

The tokenizer candidate now assembles `input.system` through the checked-in
`experiments/ladybird-native-network-next/system_compose.py`, using the native
HTTPS composition contract and explicitly adding the browser's read-only RTC
mapping. It validates the result against the current generated candidate
topology in a host-side comparison. This is the source-owned point to extend
for browser storage; the network service descriptors still come from the
validated NetSurf donor.

The standalone browser-storage composition is separate from the curated
desktop lock supervisor. The combined desktop Trio now puts its managed
browser process and private worker inside the tested lock/restart lifecycle;
the standalone composition still does not include that supervisor. Vault lock
clears the key, vault cache, and shared transfer page, then rejects later
storage RPCs; that alone cannot erase data already loaded in Ladybird's cookie
jar, Web Storage, DOM, JavaScript heap, renderer state, or in-flight HTTPS
worker. The combined desktop test exercises process eviction and relaunch, but
does not prove secure erasure of every allocator, SIMD register, GPU buffer, or
hardware cache. That stronger guarantee needs platform-specific measurement and
should not be inferred from the software test.

## Required OS contract

- A dedicated browser storage authority, separate from the Messages/Agent,
  Notes, Contacts, Calendar, and Wallet authorities.
- Encrypted records keyed by a canonical origin (scheme, host, and effective
  port), with bounded per-origin storage and a bounded profile-wide limit.
- Atomic updates: a reset during `setItem`, `removeItem`, or `clear` must reopen
  either the previous complete value or the new complete value, never a torn
  serialization.
- Lock integration: the supervisor must stop and scrub the Ladybird frontend,
  HTTPS worker, and private IPC before reporting lock complete. Vault lock also
  revokes storage access and clears its decrypted state. Unlock must reconstruct
  the browser group and reload the profile only after capability restoration.
- Explicit behavior for an unavailable or full vault. Storage writes must
  return Ladybird's quota or operation errors rather than report success when
  persistence failed.
- A migration/version policy for the raw GPT vault. The current file IDs have
  fixed extents, and chat photos/history also allocate from this partition.
  History is anchored at the partition tail, so reserving a tail extent changes
  the history geometry. A new browser extent cannot be added by simply moving
  the photo base or changing `REQUIRED_BLOCKS`; those changes can make existing
  wallet, photo, attachment, or chat history data unreachable.

The browser must not borrow the Messages file IDs or its namespace as a shortcut.
That would make app ownership ambiguous and couple browser profile recovery to
chat storage. The current Notes and Contacts blob slots are only two 4 KiB
blocks per app and cannot hold the browser's normal storage quota.

Vault file IDs now have an explicit app-authority matrix: Messages may access
only its SQLCipher database and journal, Wallet only wallet state, and the
Browser endpoint only the browser profile ID. The generic file payload path
stores bytes as-is, so `BrowserStorage` remains denied by generic read, write,
truncate, size, and sync operations. The feature-gated browser channel uses the
separate encrypted record interface. A Rust test covers the cross-app
allow/deny matrix; the plaintext-path denial is a separate guard in the vault
implementation.

## Implementation sequence

1. Extend the tested layout planner into a versioned vault format and an
   offline migration path that preserves existing file, photo, attachment,
   and history data. Do not mutate an existing end-anchored history in place;
   reject layouts that cannot be migrated without overlap or data loss.
2. Compose a browser-only vault capability and bounded encrypted storage
   records into the native browser test system. The Microkit image composition
   now builds from the opt-in system composer. Test origin isolation, quotas, torn writes, corruption,
   lock/recovery, and denial from every other app endpoint on disposable disks.
3. Extend the current JavaScript write, two-origin isolation, and cold-restart
   recovery exercise to corrupt records, failed writes, and vault lock. Verify
   origin selection comes only from Ladybird's trusted document storage key,
   never from web script.
4. Run copy-on-write commits through disposable cold boots, injecting
   interruptions after generation reservation, during snapshot records, and
   around metadata switching. Then run combined HTTPS, navigation, lock, and
   multi-origin regression in disposable UTM. Do not treat the candidate as
   general-purpose storage until that evidence exists.

## Current evidence

The browser storage record host suite passes eleven cases: encrypted
fragment/commit round-trip, malformed and tampered record rejection,
maximum-size fragment privacy, committed-log recovery with a hidden interrupted
tail, fail-closed behavior for corruption inside the metadata-visible log,
multi-fragment append ordering, failures before visibility commit, and streaming
across shared-page-sized chunks without buffering the whole operation, plus
repeated copy-on-write snapshots that retain the old profile until metadata
switches banks. Focused metadata and geometry suites also cover staged-empty
bootstrap recognition, legacy bank mapping, and disjoint extents.
The Microkit-targeted vault binary check with
`utm-browser-storage,development-crypto` also passes. The focused host and
target checks cover the codec, bounded append/recovery logic, and no-std target
compatibility. The separate native bridge contract suite passes twelve tests.

`experiments/ladybird-native-network-next/system_compose_test.py` checks the
browser-storage Microkit topology. Microkit successfully produced a disposable
loader image containing the browser, vault, block driver, and block virtualizer.
For the disk-backed runtime fixture, the vault was built with
`storage-test,utm-browser-storage` and a disposable test key; it was not built
with the wrapped-vault/dynamic-lock feature and did not use an installation key.
The runtime probe executes upstream JavaScript `window.localStorage` against a
document created at `https://storage.nexatrode.test/reboot-probe`; it verifies
`window.origin`, writes values for that origin and
`https://other.storage.nexatrode.test` on the first boot, and verifies that each
origin sees only its own value. It then cold-restarts the same disposable disk
and repeats the isolation and recovery checks. This proves the JS binding
reaches the vault and recovers both isolated origin entries. It does not
exercise lock/unlock or power-loss interruption during a write. A third cold
boot of the same disposable disk flips a ciphertext bit in its first visible
browser record. The authenticated read is rejected with
`BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault`; no profile-recovery marker
is emitted. Corruption is detected fail-closed, but there is no automatic
repair or backup restoration. The composition aliases the page-aligned QEMU MMIO frame for the two trusted
drivers as described above. The runner preserves first-boot and second-boot
serial traces under the marked disposable build directory.

The same cold-boot run now also navigates to a controlled HTTPS response that
sets a persistent cookie, a persistent HttpOnly cookie, and a session cookie. A
disposable-only one-shot BEGIN failure is injected immediately before a
JavaScript `document.cookie` write; the first-boot trace confirms the vault RPC
returns its storage error and Ladybird emits
`BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=javascript`. The fixture then
performs a later successful write, and the second-boot trusted-origin probe
confirms that cookie recovered. This verifies diagnostic visibility and the
actual current cookie-jar persistence behavior after a transient failure.
After reboot, the page sees only the persistent non-HttpOnly cookie; a
subsequent same-origin request confirms the server receives both persistent
cookies and not the session cookie. The fixture sends these response cookies
only during the first boot, so the recovery check cannot pass by receiving a
fresh `Set-Cookie` response. It does not test cookie behavior during OS lock/unlock, interrupted writes, or
corrupt-profile repair or lock/unlock behavior.

The disposable run also caught a real integration defect: the vault had been
zeroing the shared browser transfer page for every request, including chunk
requests. It now preserves that page until the chunk handler copies and clears
the payload. This fix is covered by the cold-restart runtime exercise.

`docs/ladybird-native-session-storage-verification.json` records the current
candidate run. It verifies upstream Web Storage API behavior, session lifetime,
same-origin retention, port-based origin separation, and the upstream Window
origin/security-context bindings. It explicitly does not prove persistence,
vault encryption, lock eviction, or crash recovery.

Relevant implementation points are `experiments/ladybird-native-sites/
storage_profile.py`, `experiments/ladybird-native-network-next/
cookie_js_prepare.py`, `experiments/ladybird-native-network-next/
browser_storage_adapter.inc`, `rust/src/browser_storage_record.rs`,
`rust/src/vault_file.rs`, `rust/src/vault_disk.rs`, `rust/src/vault_history.rs`,
and `rust/src/vault_protocol.rs`.

## Copy-on-write interruption results

Three additional disposable UTM sequences injected resets after generation
reservation, after a snapshot fragment flush, and immediately before the
metadata-visible bank switch. Each sequence verified the interruption marker,
recovered the old profile on the next boot, committed a fresh retry, then
recovered the retry on a third boot. These guest-reset checks exercise the
generation high-water mark and metadata visibility ordering; they are not a
physical-storage power-cut guarantee. The disposable UTM bundle and disk were
removed after each run. Candidate loaders and serial traces remain under the
marked `build/ladybird-browser-storage-cow-interruptions` directory for review.

A separate disposable activation check seeded a nonzero byte in the proposed
browser bank on a fresh disk. The vault denied browser storage activation and
the disk SHA-256 was unchanged after the guest stopped. The V1 activation runs
then exercised both the proposed second bank and relocated history-sequence
range: a clear bank upgraded and reopened after a cold boot, while either
occupied range remained readable but denied writes without changing the disk.
An authenticated staged empty V2 selector was promoted, accepted the first
profile write, and recovered after a cold boot. The host fixture generator,
trace paths, marker results, and hashes are recorded in
`docs/ladybird-native-storage-compaction-verification.json`. Together these
checks cover the candidate's activation and guest-reset paths; they do not
establish production migration or physical power-fail behavior.
