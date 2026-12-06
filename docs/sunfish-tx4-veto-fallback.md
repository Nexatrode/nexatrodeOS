# TX4 normal fallback after RX veto

IMG9966 resolves the earlier one-shot: it entered and completed, returned Idle, and the fresh FIFO held8bytes (no early queue). No header committed; the exact TX4 remained unpublished. Its ordinal bracket25→25 joins the subsequent retained RX cmd7/120 record after accounting for first16/latest24 and7omissions; this is the next accepted callback, not a pre-acceptance peek proving physical identity.

TX4 queued→publication2539.368ms; ELF received→queued2500.678ms, queued35.150ms after TX4 publication. ELF queued→publication335.661ms; modem read5.900ms after publication, completion visible851.129ms later, processed389.438ms later, Owner17.556ms later. IPA and ELF complete; WLANrequests and WLFWservers both0. Timing matches the previous bottleneck rather than proving a speedup.

A minimal actual checked replay injects cmd7/120 after the ordinary positive ACK, reproduces the8-byte veto, then accepts the request and normal-publishes the exact TX4 immediately. Both wraps pass. It does not reproduce native occupancy and competing control timing; therefore this work does not add another loan or rearm the spent latch.

Feature sunfish-tx4-veto-fallback inherits sunfish-tx4-ack-outcome. It brackets only the already existing ordinary Owner `publish_next` in `publish_first_grant_turn`, after the exact typed first-pair RX veto. There are no new writer turns, hardware/clock reads, selectors or validation exceptions; all protocol, IO, return and quarantine boundaries remain. CPU observation/rendering can still affect timing, so no hardware speedup is claimed.

The fixed journal retains first4/latest4 ordinary calls after that veto, freezing on exact full TX4 publication. A confirmed successful publication by another checked writer also sets FIN, including a zero-record window, without adding a sampled call/header or rewriting its earlier publication result. Errors and unwinds cannot establish this termination. Capture requires matching opaque request owner/generation/intent in both first pair and existing control-work producer; peer labels cannot authorize a join. New committed header requires one TX and one total increment, unchanged unparsed count, successful call and TX direction. Missing/saturated/regressed/multiple deltas yield unknown. Priority/grant gate comes from exactly one increment in the existing gate arrays, not a new selection. Error publication/RX/header unknown; interrupted call retains ACTIVE1/result0. First-use count and omissions remain visible.

Panel **TX4 VETO FALLBACK** keeps the old exact ACK result, full40control headers, independent ELF receipts and live IPA/WLAN/WLFW outcomes. Rows7–10 replace the earlier first-conversion/gate summary with8fallback records; row7shows calls/omissions/active/finished and the existing pair call count/mask. Records occupy row8lanes2/3, row9lanes0–3 and row10lanes2/3, oldest retained first. Columns: header age, work count before/after, RGGP, command, parameter, cached RX bytes and early queue count. Cached RX is evidence only and cannot bypass the fresh checks.

RGGP bytes are result, priority gate, grant gate, publication flags. Results0–6 match the previous ACK outcome guide; gateFF is unknown. Publication low-byte bit0is before value, bit1after value, bit4before known, bit5after known. For example05070032means Session record committed, priority7,grant0,known false→true publication. A Session commit can be a credit/control record and is not automatically the TX4 reply; flags/header/ordinal identify it. Header age is unknown when no exact new header was recorded; no callback duration is inferred.

Offline gates cover actual120-byte request and complete receipts, backpressure, errors/unwind, foreign/reset and retention, both framebuffer buffers/full32-bit fields, complete feature-on/off IO/wire equality, original16complete streams, all Owner/IRQ/Core tests, exact feature-off source recovery, selected stack, pinned SDK/native/loader/report/CapDL reproduction,8Normal-NC mappings and304capability negatives. Stack excludes indirect/TLS/unlisted paths; WLAN acceptance/data path/scan/association remain unproved.

No device commands during preparation. After independent verification, cold boot to bootloader and temporarily boot:

```sh
"$HOME/Library/Android/sdk/platform-tools/fastboot" -s 02281FQC200058 boot \
  "/Volumes/untitled/sel4-personal-os/.cache/sunfish-native-wifi/private/native-tx4-veto-fallback-v1/fastboot.img"
```

Send the settled TX4 VETO FALLBACK panel. All original images, sealed profiles and workspaces retained.
