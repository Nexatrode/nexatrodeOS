# Native Ladybird public-site loading and recoverable errors

User intent: extend the existing native HTTPS experiment to a few real websites, with usable navigation/input after failures and verified cleanup in disposable UTM.

## Approach
Extend the tested native worker/broker and bounded upstream DOM profile in a new `experiments/ladybird-native-sites` experiment. Preserve the HTTPS prerequisite. A full browser/process restart architecture is a later milestone; host proxying or substituting downloaded fixtures would not test native networking. This implementation choice follows the requested native experiment.

## Behavior and limits
Exact public hosts on port 443: `example.com`, `www.iana.org`, `www.w3.org`. Initial smoke URLs: `/`, `/help/example-domains`, `/History/19921103-hypertext/hypertext/WWW/TheProject.html`. Use ordinary public certificate roots, guest DNS, guest TCP and Rust TLS. Keep the two controlled fixture ports for deterministic tests. Independently enforce the authority in the frontend and TLS worker. Subresources and redirects remain same-origin; accept only 301/302/303/307/308 redirects, at most four hops. No HTTP downgrade. Public sites are smoke tests, not stress targets.

Expected page failures (HTTP/TLS/MIME/body limits, unsupported HTML and bounded parser quotas) must leave a usable visible error/status and Back/Reload/address input, with cancellation and retired Window cleanup. Do not unwind C++ through Rust. Add a native Rust token-boundary admission hook: reject unsupported token kinds/namespaces before processing, and reserve room for bounded tree construction before each token. Retain internal invariant assertions. Ordinary script errors are page errors, not fatal assertions. Public HTML uses real upstream cells, style/layout and CPU painter; this does not claim unrestricted web compatibility.

Input remains responsive while loading; stale top-level callbacks cannot commit. Preserve existing controlled CSS/script/image and local DOM/form tests. Add inline stylesheet handling and ordinary HTML container support as needed by selected pages, with explicit bounded limits. Reject unsupported rendering work rather than invoking known fail-closed stubs. No promise of preserving a partially installed document: replace it with a small safe error document and discard the failed Window.

## Verification
Host behavioral policy/parser-boundary tests first (observed failure then success), strict target link, deterministic controlled error/recovery/navigation tests, three public-site smoke attempts with successful native page rendering required before claiming support, native input after failures, retired realm GC checks, and two cold boots. Save exact URLs/statuses, rendered screenshots, hashes, checks and limitations. No shared main checkout modifications; no Pixel work, saved wallet/chats, regular VM or disks/shares/clipboard/host USB. Only exact owned disposable UUIDs may be stopped/deleted.

## Builder discretion
Choose implementation file boundaries, conservative quota reserves and fixture cases; document stricter compatibility limits and any real-site availability failures. Public-site tests must be low rate. Build and acceptance evidence must match final source hashes. No commit/push is authorized by this task; leave a reviewable diff.

## Observed profile limitations
IANA's large stylesheet and jQuery asset exceed the inherited per-resource limits, so the test verifies readable native fallback rendering rather than a full reproduction of its design. Unsupported CSS at-rules are skipped. DOM/style/layout still execute synchronously within the bounded profile; a long layout may pause input before a recoverable painting-limit error is shown. A deferred minor remains: focus auto-scroll matches IDs, so an offscreen control without an ID may receive Tab focus without scrolling into view. These do not broaden the browser's origin authority or touch personal-data VMs.
