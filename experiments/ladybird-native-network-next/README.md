# Native Ladybird network expansion: current boundary

The successor frontend and isolated HTTPS worker support standard-rooted HTTPS
on port 443. After each DNS lookup, the worker checks the returned IPv4 address
immediately before opening TCP. It rejects private, loopback, link-local,
shared, documentation, benchmarking, multicast, reserved, and IANA
special-purpose protocol-service ranges, including globally routed AS112 and
AMT allocations. The check deliberately permits only ordinary public
destinations. Its IPv4 special-purpose classifications follow the
[IANA IPv4 Special-Purpose Address Registry](https://www.iana.org/assignments/iana-ipv4-special-registry/iana-ipv4-special-registry.xhtml).

The sole non-public exception is test-only: exact host `10.0.2.2`, exact
fixture ports, and the matching resolved address. A public DNS name resolving
to that address does not inherit the exception. Test CA trust is likewise
restricted to the exact fixture IP; production uses the ordinary root store.
TLS hostname verification and request/response size, timeout, redirect, and
queue bounds remain in force.

The transport is IPv4-only and its resolver returns one address per lookup; it
does not implement an IPv6 policy or a complete Fetch security boundary. The
frontend still applies its own host, origin, redirect, and resource policies.
Host tests cover both ends of denied ranges, adjacent public addresses, the
fixture exception, and the special-purpose ranges. Disposable UTM smoke tests
also reject direct loopback and a DNS name resolving to loopback while loading
`example.org` with verified HTTPS. These tests do not establish broad website
compatibility or complete DNS-rebinding resistance.

## Successor image under development

`prepare_worker.py` creates a separate worker from the sites implementation and
adds the destination check just before `Tcp::open`. The host-side
`address_policy_test.rs` and `worker_authority_test.rs` exercise the policy,
including a test-fixture build. `policy.h` is the successor frontend gate;
`frontend_policy_test.cpp` checks it. `build_frontend.py` relinks the verified
fragments frontend with the new gate, and a separate Microkit loader was composed
in `build/ladybird-native-network-next` using the successor worker.

The successor image passed its disposable UTM smoke sequence: the controlled
HTTPS page and same-origin redirect loaded, an invalid fixture certificate was
rejected, direct loopback and a DNS name resolving to loopback were rejected,
and direct destinations in the AS112-v4, AMT, and AS112 direct-delegation
ranges were denied before TCP. `example.org` loaded with guest DNS and
certificate-verified HTTPS. The same run checked the upstream `navigator`
identity against the HTTP User-Agent header. The fixture exited cleanly and
was deleted. Evidence is in `build/ladybird-native-network-next/smoke-validation.json`
and `smoke-trace.log`. These are focused checks, not a full browser regression.
Its policy remains an IPv4-only experiment, not a complete browser security
boundary. The frontend continues to restrict cross-origin subresources and
their redirects. The predecessor's test fixtures, image and source were not
modified.

## Upstream Fetch MIME extraction

The successor frontend now uses upstream Fetch's `extract_mime_type` for
top-level HTML responses, external classic scripts, stylesheets, and image
responses. Script acceptance checks the upstream JavaScript MIME essence;
stylesheets compare the CSS essence; images pass the parsed essence to
Ladybird's image-type selection. Content-Type parameters are retained by the
parser without causing a type mismatch, and repeated Content-Type fields are
handled through upstream `HTTP::HeaderList` parsing. The parser and header
implementation are linked from upstream LibWeb/LibHTTP sources. This is the
default in the `network-next` successor build; the earlier cookie-runtime
candidate switches described later in this log remain separate experiments.

The controlled UTM run accepted a repeated-header HTML response when its last
valid type was `text/html`, rejected it when the final type was not HTML, then
recovered on a later page. It also accepted parameterized JavaScript, CSS and
PNG responses and rejected their `text/plain` counterparts. The controlled
HTTPS, redirect, certificate, origin, resource-size, and navigation checks
passed in the same run. The VM contained no saved wallet/chat data and was
deleted after the run. The broader public-site run remains limited by the
previously observed `example.org` script exception; this change does not alter
that behavior or establish general website compatibility.

## Top-level redirects

The successor distinguishes top-level navigation from subresource requests.
A top-level redirect may change HTTPS origin; subresources still require the
original origin. Both remain subject to the four-hop bound, HTTPS policy,
worker destination check and certificate verification. The earlier image
rejected a controlled redirect to example.org; the successor followed it in
disposable UTM. A redirected script was denied before any request to the new
host; downgrade and redirect loops were also rejected. See
`build/ladybird-native-network-next/smoke-validation.json` and `smoke-trace.log`.
These checks do not prove full Fetch/CORS/CSP behavior or broad site compatibility.

## Resource destination metadata

The native link and image adapters now populate Ladybird's existing
`LoadRequest::destination` for stylesheets, classic scripts, and images. The
loader records these destination categories; the same-origin policy is still
enforced unchanged. A disposable UTM run loaded the controlled fixture and
observed all three categories, and repeated the HTTPS redirect, certificate and
address-denial smoke checks. Before this change, the same fixture loaded but did
not provide these destination values.

This does not yet propagate the element's `crossorigin` mode, implement CORS or
opaque response semantics, or allow cross-origin resources. Test-fixture resource
requests and other adapters are not all categorized by this experiment.

## CORS mode metadata for links and classic scripts

The native link adapter now carries the presence of a `crossorigin` attribute
from stylesheet and classic-script elements into Ladybird's existing
`LoadRequest::request_mode` as `CORS`; absent attributes retain `NoCORS`. A
disposable UTM fixture verified both element types reach the loader with CORS
mode, and existing HTTPS, redirect, denial and destination checks still pass.

This is metadata plumbing only. The loader continues to reject cross-origin
resources, does not yet validate CORS response headers,
distinguish anonymous from use-credentials, or provide opaque responses. Image
mode is not propagated: the current shared-image cache is keyed by URL and
needs to account for request mode and origin before that is safe.

## Origin header transport

For CORS-mode stylesheet and classic-script requests, the frontend now sends
the source document's serialized origin through the bounded worker request
page. The worker validates and formats it before adding an HTTP Origin header;
ordinary navigation sends no header. Disposable UTM verification checked the
actual headers received by the fixture server and repeated the network smoke
checks. Host tests cover malformed and injection-bearing origin values.

At the time of the Origin transport test cross-origin resources remained denied;
the later anonymous CORS experiment is described below.

## Anonymous cross-origin CORS resources

The successor accepts cross-origin classic scripts and stylesheets when they
request CORS, omit credentials, and the response permits the serialized source
origin (or uses `*`). Missing, mismatched, or combined origin values are denied
before resource bytes are delivered. For scripts and stylesheets, credentialed
and no-CORS cross-origin requests remain blocked. The immediate policy-rejection
callback is deferred to avoid stalling a parser-inserted script.

A disposable UTM fixture exercised an allowed script and stylesheet, confirmed
the allowed script ran, rejected missing and mismatched headers, and verified
credentialed and no-CORS scripts never reached the second test server. A
separate UTM smoke run checked the untrusted-certificate path. Both guests
exited cleanly and were deleted. CORS redirects across origins, credentialed
requests, images, opaque responses, full Fetch/CSP and broad site compatibility
remain unsupported. This is not a complete browser security review.

## Cross-origin image requests

Native image requests now preserve `crossorigin` and credentials mode through
`HTMLImageElement`, `ImageRequest`, the shared-resource cache, and the HTTPS
loader. Anonymous CORS images load only when the response allows the document
origin (or uses `*`); missing or mismatched permissions fail. Credentialed CORS
images remain unsupported and fail closed. An image without `crossorigin` can
load cross-origin as a no-CORS image resource. The shared cache keeps that mode
separate from anonymous CORS, so a successful response in one mode cannot
satisfy the other mode's request.

The disposable UTM fixture checked actual `Origin` headers, image decoding,
missing and mismatched ACAO rejection, credentialed rejection, default no-CORS
image loading, and same-URL cache separation. Its guest exited cleanly; the
fixture was deleted, and the result records that no saved data, regular VM, or
Pixel Wi-Fi work was touched. At this milestone cross-origin image redirects
were not covered; a later focused test is recorded below. Credentialed image
access and canvas origin-taint behavior remain unsupported. This remains a
narrow native port experiment, not complete Fetch conformance.

## CORS validation on redirects

Cross-origin anonymous CORS resource requests now check the response's
`Access-Control-Allow-Origin` before following each redirect. A controlled
fixture verified that a redirect without permission is stopped before the
next request, while a permitted same-target-origin redirect executes. The
final response still receives its own CORS check. Cross-origin redirect
destinations for subresources remain unsupported; this does not implement
the complete Fetch redirect and tainted-origin algorithms.

### Focused image redirect regression

A later disposable UTM run covered image redirects specifically. An allowed
anonymous CORS image redirect completed and decoded; a redirect whose response
did not permit the document origin was stopped before the destination request.
The same run rechecked missing/mismatched ACAO rejection, no-CORS opaque image
loading, and separate CORS/no-CORS cache entries. The guest exited cleanly and
was deleted without using saved data or touching the regular VM or Pixel Wi-Fi
work. This is a focused redirect case, not coverage of arbitrary redirect
chains or the full Fetch tainted-origin algorithm.

## Same-origin to cross-origin CORS redirects

Anonymous CORS scripts and stylesheets can now follow a redirect from the
requesting document's origin to a permitted HTTPS origin. The final response is
checked against the document's origin even when the request began same-origin.
Once a request has moved cross-origin, a redirect to a different origin remains
denied; the full Fetch origin-tainting algorithm is not implemented.

Disposable UTM tests verified an allowed final script executes, a final response
without permission is rejected, the forbidden third-origin hop is not requested,
and earlier CORS, certificate, redirect and address-denial smoke cases pass.

## Redirect-tainted Origin

For the supported anonymous CORS resource profile, redirects now carry a
per-request taint flag. When a cross-origin response redirects to a different
origin, subsequent requests send `Origin: null`, and CORS checks use that
effective origin for intermediate and final responses. A controlled disposable
UTM test verified a `null`-authorized final script executes and a final response
that only allows the original origin is rejected. A public third-origin response
without permission was also rejected. The prior four-redirect limit and HTTPS
destination policy remain in force. This covers the tested redirect subset, not
the full Fetch, credentials, cookies, CSP, or opaque-response implementation.

## Public-site compatibility probe

A disposable diagnostic-only build adds a bounded, sanitized unhandled-exception
message to its serial log. Its fixture verified that the message path works.
The probe associates observations with each navigation and waits for page
settlement or failure. On the observed run, Mozilla's home page began loading
but encountered missing `navigator`, missing `document.getElementsByTagName`,
and the native HTML limit. The English Wikipedia HTML page and the RFC Editor
home page were rejected by the 64 KiB response cap (their observed response
bodies were 806,738 and 183,227 bytes respectively). Results depend on the sites
and network at test time and do not establish general site compatibility.

Full evidence and the disposable guest cleanup are in
`build/ladybird-native-network-next/public-probe-verification.json`. Diagnostic
messages are emitted by the experimental successor build and may include page
error text; do not treat this as a privacy-preserving production logging policy.

On a later disposable run, Mozilla reached a CSS rule limit, Wikipedia
encountered an unsupported input type and a missing `document.cookie`, and the
RFC Editor page reached the inline SVG guard. The probe fetched the pages but
none completed rendering, so this is not a real-site compatibility success.

The December 2 rerun uses a probe-only driver from the first navigation. It
does not mistake a page's `SCRIPT|UNHANDLED-EXCEPTION` for a monitor or guest
fault, but still fails on monitor faults, explicit Ladybird failures, blocked
resource policy violations, and stale callbacks. The ordinary runtime test
driver remains strict. The production-sized image still rejects Mozilla at the
256 KiB HTML limit. The isolated 1 MiB tokenizer candidate passed three
successive 1 MiB boundary pages and rejected an oversized page, but then faulted
while resuming the external script on example.org (`RefPtr.h:280`) after that
script reported missing `querySelectorAll`. The candidate is not suitable to
promote until this guest fault is understood and fixed. Neither run establishes
that public websites render correctly.

The successor now exposes upstream `ParentNode.querySelector` and
`querySelectorAll` through the native `Document` and `Element` WebIDL bindings.
The generated methods call Ladybird's existing selector implementation and
return its upstream static `NodeList`; the runtime does not carry a separate
selector engine. A focused disposable UTM fixture verified document and
element scoping, ID/class/descendant selectors, indexed and `item()` access,
and that returned lists remain unchanged after later DOM insertion. The full
network/navigation smoke passed afterward. The earlier 1 MiB candidate fault
was observed before these bindings existed and has not been rerun with them.

The opt-in `LADYBIRD_SEARCH_INPUT_CANDIDATE` extends the bounded text-input
profile to support the upstream search state and transitions between text and
search. Disposable UTM checks covered focus, keyboard text, input and Enter
key events, and recoverable rejection of a checkbox followed by a working
page. The earlier candidate rejected the search field. This is not complete
search-form behavior: implicit form submission and other input types, including
checkboxes, are not established by this test. The ordinary
browser profile is unchanged.

A combined disposable UTM regression also passed with search input, the SVG
namespace parser candidate, and the bounded 1 MiB tokenizer profile linked in
the same image. It exercised text/search transitions, focus and keyboard
events, unsupported-radio recovery, repeated 1 MiB documents, oversized-page
rejection, HTTPS and navigation recovery. The features remain opt-in; the
combined pass does not change the shipping profile.

The opt-in `LADYBIRD_HIDDEN_INPUT_CANDIDATE` additionally supports hidden
inputs in the bounded profile. A disposable UTM fixture verified value-attribute
reflection, no focus or layout box, value preservation across hidden/text
transitions, and subsequent typing in a visible search input. The prior image
rejected the hidden input. Full form submission and broader type-transition
semantics remain unverified.

The separate `LADYBIRD_CHECKBOX_CANDIDATE` profile adds basic checkbox state,
checked/default-checked and indeterminate bindings, pointer and Space-key
activation, and software drawing. Disposable UTM tests exercised initial and
script-set checked state, indeterminate clearing, input/change events, canceled
click rollback, pointer interaction, visible redraw and disabled rejection.
Radio buttons remain guarded. This is not complete checkbox conformance: form
submission, label activation, CSS appearance and accessibility are not covered.
An earlier build of this candidate let the live Wikipedia HTML page pass the
input-type guard but then hit the HTML limit and missing `document.cookie`;
that page did not render successfully. The final visual adjustment was tested
in the local fixture, not rerun against Wikipedia.

An independent `LADYBIRD_RADIO_CANDIDATE` now experiments with upstream radio
group and canceled-activation behavior, native keyboard routing, and a simple
software indicator. In disposable UTM, a fixture verified initial selection,
separate named groups, selecting with Space, input/change events, and restoring
the prior selection when a click on a different radio is canceled. The checkbox,
HTTPS and 1,500-node stress regressions also passed in the navigation-GC
configuration. An earlier run without that configuration exhausted the 32 MiB
heap during the large-page stress test. Additional UTM fixtures verified a
pointer selection and visible redraw, disabled-click rejection, script-set
checkedness, changing a selected radio's group name, and setting another radio's
default checked attribute. The latter two cases first exposed group-exclusivity
errors and were fixed. Form submission, label activation, other dynamic group
changes, appearance and accessibility have not been verified. The radio work
remains an isolated candidate, not full HTML
radio conformance or the normal build. The older unsupported-radio fixture is
still valid only for the non-radio profile.

A further UTM regression reproduced and fixed same-value `checked = true`
failing to mark a radio's checked state dirty. The fixture also exercised
subsequent checked-attribute changes and group selection, and the radio,
checkbox, HTTPS and large-page regressions passed. Label activation required
additional element hit-testing and integration with label activation behavior,
as described below.

An isolated `LADYBIRD_LABEL_CANDIDATE` now creates upstream
`HTMLLabelElement` objects and exposes their `control` binding. A disposable
UTM fixture verified explicit `for` lookup and a nested control; the radio,
checkbox, HTTPS and large-page regressions also passed. The upstream label
activation path is linked with adapters for the native focus and control
geometry services. The experimental painter now records bounded label text
fragments for pointer hit testing and dispatches click events to the upstream
label. Disposable UTM fixtures verified clicking an explicit radio label and a
nested checkbox label, canceled label events, and disabled controls. Radio,
checkbox, HTTPS, and large-page regressions passed afterward. A follow-up adds
visible label layout boxes to the hit regions. UTM tests confirmed clicking the
background selects its radio and clicking a nested link does not select it;
the earlier interaction and large-page regression passed. Non-text descendants,
complex overlapping paint order, drag selection, keyboard and accessibility
behavior require further work. This is not complete label or general element
hit-testing support.

The separate `LADYBIRD_VISIBILITY_CANDIDATE` adds the CSS `visibility`
declaration to the experimental stylesheet parser and suppresses hidden boxes,
control hit regions, and hidden text fragments in the native painter. A
disposable UTM fixture reproduced a hidden label incorrectly receiving a click;
after the change its event handlers did not run and its red background was
absent at a sampled scanout pixel. The visible label, radio, checkbox, HTTPS and
large-page regressions also passed. A follow-up enables the property in inline
styles. A disposable UTM fixture verified a hidden inline label did not paint
its sampled red background or intercept a click, and a visible child of a hidden
parent painted green at a sampled pixel and received a click. The full label,
radio, checkbox, HTTPS and large-page regression passed. The earlier hidden
background fixture used an unsupported `background` shorthand, so that earlier
pixel observation alone did not prove suppression; the corrected fixture uses
`background-color` and waits for the new page's frame. Other inheritance cases,
images, complex stacking and complete visibility semantics have not been
verified. This remains a separately flagged experiment.

A further disposable UTM fixture verified that a hidden checkbox rejects an
initial programmatic focus request, Tab skips it, Tab reaches it after its
visibility changes to visible, and Space does not toggle it after it becomes
hidden again. A subsequent Tab reached the visible checkbox. The broader label,
radio, checkbox, HTTPS and large-page regression passed in the same run. This
does not prove automatic blur when an already focused control becomes hidden,
or complete focus behavior across every element type.

A separate disposable UTM fixture exercised changing an existing label's inline
visibility from visible to hidden and back. It checked the background at a
scanout pixel, verified that a hidden click did not select the radio, and then
verified a click after the label became visible. The network, cookie and
large-document smoke checks also passed. This tests the existing invalidation
path for that sequence; it does not establish all dynamic CSS behavior.

The separately flagged `LADYBIRD_BACKGROUND_COLOR_ONLY_CANDIDATE` recognizes
stylesheet `background` declarations consisting solely of a color, using the
upstream background-color value parser. A disposable UTM fixture checked hex
and `rgb()` colors at scanout pixels and confirmed that a mixed color-and-image
value was ignored as a whole without fetching its image. Label, visibility,
radio, checkbox, HTTPS and large-page regression checks passed in a separate
run. Inline CSSOM background shorthand, images, gradients, positioning and the
full shorthand reset semantics remain unsupported; this experiment is not
complete CSS `background` support and is not enabled by default.

## Live tag-name collections

The successor generates upstream WebIDL for `Document.getElementsByTagName`
and `HTMLCollection`, and links the upstream live collection implementation.
A disposable UTM fixture checks mixed-case HTML names, wildcard lookup, indexed
and `item()` access, and collection updates on insertion and removal. The
Mozilla page probe no longer reported the missing tag-name method in this run;
it still reported missing `navigator` and an HTML-size limit. The Wikipedia
and RFC Editor pages remained above the current response cap. Results are
focused compatibility observations, not a full web-platform conformance test.

## Navigator identity

The successor exposes a per-Window upstream `Navigator` object with the
identity properties `userAgent`, `platform`, `appCodeName`, `appName`, and
`product`. The loader's user-agent value matches the current HTTPS worker's
actual User-Agent header. Unsupported Navigator interfaces remain absent;
gamepad initialization is not performed. This is not a complete Navigator API.

The native Ladybird worker and navigator now identify as
`Ladybird-NexatrodeOS/0.1`, replacing the inherited NetSurf identifier. A
disposable UTM run verified both the actual HTTPS header and the JavaScript
value, along with navigation, image cancellation and SVG-fixture regressions.
This identifier does not imply full Ladybird or modern-browser compatibility.

The upstream `NavigatorLanguage` binding is also enabled in the experimental
profile. It currently returns the resource loader's existing `en` default;
NexatrodeOS language settings are not connected. A disposable UTM fixture
verified `navigator.language`, the corresponding `navigator.languages` value,
and that the array is frozen. The earlier image failed this fixture. Upstream
currently notes that repeated `languages` access should return the same object,
so that behavior is not claimed here.

Two disposable UTM runs verified object identity and the exposed values; the
normal run also checked the HTTP header received by the fixture server and
repeated the bad-certificate and network smoke checks. A subsequent optional
public-site probe stalled waiting for an input acknowledgment while Mozilla's
page was loading, so its full site comparison remains incomplete.

## Larger bounded top-level pages

The successor accepts up to 256 KiB for top-level HTML and parser text; the
512-node limit and 64 KiB subresource transport cap remain. A disposable UTM
fixture verified 128 KiB and exactly 256 KiB pages, rejection above the bound,
and recovery into subsequent Navigator, DOM and network checks. A second run
exercised the same boundary and the untrusted-certificate path. The RFC Editor
home page reached the parser but encountered an unsupported HTML feature; one
of its resources was also above the subresource cap.

An attempted 1 MiB bound caused the tokenizer to request a 16 MiB allocation and
exhaust the 32 MiB browser heap on an exactly 1 MiB comment; that image must not
be treated as safe. The tested 256 KiB bound does not establish a general OOM
guarantee for arbitrary pages or repeated navigation. At the time of that
build, the host generator's ICU and cpptrace paths were unresolved, so it reused
previously generated Navigator bindings. The mounted checkout libraries were
subsequently located and fresh binding regeneration is now verified below.

## Tokenizer memory investigation

`tokenizer_memory_probe.py` compiles a host-only, instrumented copy of the
currently used Rust tokenizer and compares it with an experimental comment
history change. It requires the generated entity and interned-name tables in
the existing `ladybird-native-selection` build. The probe does not alter or
rebuild the guest tokenizer.

The one-MiB comment caused 1,048,583 live source-position entries (16,777,328
bytes of position data), while a 256 KiB attribute also produced about 4 MiB.
The candidate keeps the most recent eight entries during the ordinary Comment
and BogusComment states. On 405 deterministic host inputs, including malformed
comments, newlines, Unicode, and a trailing tag/entity sequence, its token debug
hashes matched the original; the measured peak for the large comment fell to
10 entries. This is a targeted hypothesis, not a production fix or a proof of
HTML conformance. It does not bound long attributes or other tokenizer states,
has not been integrated into the guest, and has not been exercised in UTM.

A separate candidate guest now applies that comment-state change to a copied
Rust port and links it into an isolated image with an experimental 1 MiB HTML
limit. The heap remains 32 MiB. Two disposable UTM runs loaded the exact 1 MiB
comment page; the second loaded it three times in succession. Both rejected
an above-limit page and continued through subsequent browser/network checks;
the first checked an untrusted certificate, and the second exercised the CORS
fixtures. The previously failing unchanged guest aborted on the same boundary
fixture. This result is specific to those cases: long attributes and other
states can still grow the position stack, so the ordinary successor image
retains its 256 KiB limit and this candidate is not a general OOM-safety claim.

`tokenizer_comment_profile.py` records the source-checked change;
`build_tokenizer_candidate.py` links the copied Rust archive and composes the
separate image. The build currently relies on existing generated WebIDL bindings
and other predecessor artifacts; it is not a clean source build. The test is
selected with `LADYBIRD_TOKENIZER_1M_TEST=1`; it uses a separate build stage,
no user storage, and disposable QEMU/UTM fixtures.

The candidate was subsequently extended to the three attribute-value states.
A 1 MiB single-quoted attribute page reproduced a guest allocation failure
with the comment-only candidate. In host differential tests, the extended
candidate matched the original token debug hashes for 808 deterministic cases,
including malformed comments, quoted and unquoted attributes, Unicode, and
character references. The host position-history peak for the 1 MiB attribute
fell from 1,048,585 to 9 entries. A disposable UTM run then loaded a 1 MiB
attribute page, and its JavaScript read back an attribute longer than one million
characters. This is still a candidate image with a 1 MiB test limit. Other
states, larger or different pages, memory pressure, and complete tokenizer
conformance remain unproven; the ordinary image remains limited to 256 KiB.

## Inline SVG investigation

The RFC Editor homepage reached the HTML parser and hit admission kind 1; its
retrieved document contains inline `<svg>` elements. Kind 1 currently covers
both SVG and MathML. The candidate browser now reports a specific recoverable
error for that class, HTML templates, and custom elements. A disposable UTM run
checked each error and then successfully loaded a normal page. The live RFC
Editor page still fails, including a stylesheet above the 64 KiB resource cap.
This diagnostic does not add SVG rendering or change the production guard.

`svg_port_probe.py` compiles five upstream SVG units separately and inventories
symbols absent from the current candidate ELF. All five compiled; dependencies
include SVG attribute/transform types, WebIDL prototypes, geometry objects and
SVG layout boxes. Their successful compilation does not imply that they link or
work together. The inventory is a starting point for wiring native upstream
SVG DOM, bindings, layout and painting, with explicit handling of SVG scripts
and external resources; no unsupported content is silently accepted.

The isolated parser candidate now admits upstream SVG namespace nodes as inert
DOM elements while leaving MathML recoverably unsupported. Its first combined
run exposed a build-composition regression: rebuilding the Rust parser archive
had recopied the tokenizer without the previously tested bound on comment and
attribute source-position history, so an exact 1 MiB comment failed while
requesting an 8 MiB allocation. `prepare_svg_dom_candidate.py` now reapplies
that bounded tokenizer profile before rebuilding. The 808-case host
differential retained identical token hashes; a disposable UTM run passed the
SVG namespace/MathML recovery fixture, the exact 1 MiB boundary, three
consecutive boundary navigations, and over-limit rejection. This verifies only
the isolated composition and inert SVG DOM creation; SVG layout, painting,
scripts and external resource behavior remain unimplemented, and the shipping
profile is unchanged.

## Larger linked stylesheet experiment

With `LADYBIRD_LARGE_CSS_CANDIDATE=1`, the separate candidate permits up to
512 KiB for linked stylesheet requests in the HTTPS, link-transport and
HTMLLinkElement boundaries. Script and image request limits remain unchanged.
The baseline rejected a 480 KiB fixture; two disposable UTM runs with the
candidate attached it to `document.styleSheets`, rejected a stylesheet above
512 KiB, and continued loading subsequent pages. One run exercised the
cross-origin checks and the other the untrusted-certificate path. The live RFC
Editor stylesheet (486,423 bytes during that run) passed the HTTPS and link
transport checks, but the page still stopped at the inline SVG guard. That
observation does not prove that the real stylesheet was applied or rendered.

The fixture is mostly a CSS comment with one rule. Existing limits on rule
count, supported CSS and simultaneous sheets still apply, and the candidate
has not demonstrated safe memory behavior for complex sheets or multiple large
sheets. The ordinary successor image retains its earlier limits. The build uses
existing generated bindings and predecessor artifacts.

## Bounded larger classic-script candidate

`LADYBIRD_LARGE_SCRIPT_CANDIDATE=1` composes a separate 64 MiB profile with a
64 KiB limit at both stylesheet transport and classic-script source admission.
The diskless UTM fixture verified that a 24 KiB script executes and that a
70 KiB script is rejected while the document continues. The stylesheet case
also passed again: 480 KiB is accepted and content above 512 KiB is rejected.

A focused live Mozilla probe fetched and admitted its 63,734-byte and 39,257-
byte stylesheets, and fetched its 65,506-byte Sentry script. With an explicit
flex-to-block fallback, the page parsed 1,260 nodes without a guest fault, but
did not reach idle within 120 seconds. Exposing upstream `EventTarget`, `Node`
and `Element` constructors passed a focused guest check; `document.body
instanceof Element` and `instanceof Node` remain false, so prototype wiring is
incomplete. The Mozilla probe no longer reports a missing `Element`; its
remaining JavaScript diagnostic is that `URLSearchParams` is not defined. The
flex fallback is only a survivability experiment; it does not implement flex
layout. These results apply to the isolated candidate only; the ordinary
successor image and shipping limits were not changed.

## CSS rule-count experiment

The previous candidate rejected a linked sheet containing 128 ordinary style
rules at the 64-rule matching limit. With `LADYBIRD_CSS_RULE_CANDIDATE=1`, the
separate candidate raises the per-sheet matching limit to 256. Two disposable
UTM runs confirmed the 128th rule computed the expected color, a 257-rule sheet
reported the existing recoverable limit error, and a subsequent normal page
loaded. One run included the 480 KiB stylesheet boundary and an untrusted
certificate; the other exercised the existing cross-origin network checks.

The change retains a finite rule cap and conservative per-element matching.
It does not establish responsive performance for complex selectors, many
large sheets, or real sites with more than 256 rules. The ordinary successor
build remains at its earlier rule and stylesheet limits. This candidate still
uses previously generated bindings and predecessor build artifacts.


## Host binding generator recovery

The generator's earlier failure was caused by paths pointing at
`/Users/steve/github/ladybird`; the required libraries were present in the
mounted `/Volumes/untitled/github/ladybird` checkout. `tag_bindings.py` now
uses that library directory for the generator process when its required
libraries are present, with `LADYBIRD_HOST_LIBRARY_DIR` available for another
checkout. An isolated regeneration matched six previously generated core
files byte for byte. The successor frontend was then freshly generated and
strict-linked; disposable UTM runs exercised the result with both certificate
rejection and cross-origin checks. This is fresh WebIDL generation, not a clean
rebuild of all other inherited browser components.

`svg_bindings_probe.py` separately compiled six generated upstream SVG binding
units against the native headers. The units are not linked into the browser
and SVG remains guarded; the SVG DOM, WebIDL runtime dependencies, layout and
painting still need integration and runtime tests.

## Upstream SVG path parser probe

The isolated candidate can link Ladybird's upstream `SVG::AttributeParser`
into the guest with `LADYBIRD_SVG_PATH_CANDIDATE=1`. A test-only hook runs fixed
path strings in disposable UTM: absolute and relative lines, cubic and
quadratic curves, an arc, an invalid initial command, and a truncated command.
Two guest runs passed these cases; one also verified that the inline-SVG guard
remains active and the other ran the CORS regression fixtures. The baseline
fixture had no parser hook. The probe invokes the real upstream parser and
checks its instruction objects; it is not connected to page SVG input, has no
untrusted-input memory budget, and does not draw paths. The normal successor
image remains unchanged. DOM integration, SVG styling, geometry conversion,
painting and safe resource handling remain future work.

## Upstream SVG geometry conversion probe

With both `LADYBIRD_SVG_PATH_CANDIDATE=1` and
`LADYBIRD_SVG_GEOMETRY_CANDIDATE=1`, the disposable candidate also links
upstream `SVG::Path::to_gfx_path`. A test-only implementation of `Gfx::PathImpl`
records commands rather than rendering. Two UTM runs verified absolute and
relative line endpoints, closing a path, cubic and quadratic control points,
and arc endpoint, radii and flags. One run also exercised the SVG admission
guard and CORS; the other exercised certificate rejection. The recorder is not
a production graphics backend and deliberately aborts for unsupported methods;
it must not be enabled for ordinary browsing. SVG DOM, actual rasterization,
clipping, transforms, safe handling of untrusted paths and page rendering remain
unimplemented. The normal successor image is unchanged.

## Offscreen SVG path raster experiment

The isolated candidate can add pinned `tiny-skia` 0.11.4 with its no-std
feature (`LADYBIRD_SVG_RASTER_CANDIDATE=1`, together with the path and geometry
candidate flags). A test-only bridge takes the upstream parser's rectangular
path through the recorded geometry commands and fills an offscreen 64×64 RGBA
buffer on the CPU. Two disposable UTM runs checked an opaque red interior,
transparent exterior, and rejection of an unsupported command without altering
its output buffer. One run also checked the SVG guard and certificate rejection;
the other exercised CORS. The recorded Rust dependencies rebuild offline with
the checked-in experimental lockfile; license texts for the newly added packages
are in `third-party/svg-raster`.

This is not page SVG rendering: the color and fixture are fixed, the recorder is
not a production graphics backend, arcs are not passed through this raster
boundary, and the result is not composited to the display. The boundary allows
at most 256 commands and a 128×128 output; its pointer contract is only tested
with trusted local callers. DOM integration, general SVG styling, clipping,
transforms, untrusted-input safety, other raster primitives and resource limits
remain unfinished. The ordinary successor image remains unchanged.

## Displayed fixed SVG raster fixture

The isolated candidate's `LADYBIRD_SVG_DISPLAY_CANDIDATE=1` connects the fixed
64×64 offscreen rectangle to the existing image painter on the exact local
`svg-path-probe.html` fixture. The bridge converts the rasterizer's premultiplied
RGBA pixels to the painter's straight-alpha ARGB format. Two disposable UTM
runs checked the displayed 2× scanout: a point inside the shape was red, and a
point outside was not. A second scanout after navigation showed the test image
was absent. One run verified the SVG admission guard and untrusted-certificate
path; the other exercised CORS. The previous candidate's scanout showed only
the page background at the same point.

This draws a fixed test overlay; it does not render SVG supplied by a page or
implement SVG DOM, style, clipping, transforms, arcs, or untrusted input. The
recorder and software path remain test-only and the ordinary successor image is
unchanged.

## Document-supplied SVG path fixture

With `LADYBIRD_SVG_DOM_PATH_CANDIDATE=1` and the preceding SVG candidate flags,
a test-only hook reads `data-path` from the exact local
`svg-dom-fixture.html` document, passes it through upstream SVG path parsing
and geometry conversion, and displays the software-rasterized result. The
fixture's shorter rectangle was checked against scanout pixels that distinguish
it from the earlier fixed rectangle. Two disposable UTM runs also checked
rejection of an arc, an input over 4,096 bytes, more than 256 instructions,
and an out-of-range coordinate; one checked that navigation removes the image.
Certificate and CORS regressions were covered across the two runs.

This is not native page-level SVG: it uses a fixture-specific hook, fixed red
fill, fixed image dimensions and placement, and a deliberately limited,
single-threaded recording backend. The admission guard still rejects actual
`<svg>` elements. The bounded checks are an experiment, not proof of safety for
arbitrary content. Geometry, styling, DOM binding, SVG scripts and resources,
accessibility, arbitrary transforms, and rendering integration remain work.

## Upstream SVG DOM strict-link probe

`LADYBIRD_SVG_BINDING_PROFILE=1 tag_bindings.py` generates a separate, limited
SVG WebIDL profile. `svg_dom_link_probe.py` compiles upstream SVG DOM classes,
these generated bindings, SVG name tables, transforms, layout and painting
units, plus their identified HTML and accessibility dependencies. It forces a
real SVG root/path construction symbol into a separate link. An earlier strict
link failed with 89 unresolved symbols. The newly exposed dependencies include
upstream display-list recording and painting, graphics surfaces, layout, SVG
paint resources, DOM and WebIDL support. An earlier smaller probe had 50
unresolved symbols before these additional units were included; the increase is
expected because more upstream code and its dependencies are now retained.

The generated SVG profile deliberately exposes an initially restricted API;
it is not a complete SVG WebIDL implementation. The probe image did not link,
was not booted, and does not replace the working browser. Ordinary core binding
regeneration was rechecked after adding this profile and matched the previous
six generated core files byte for byte. Page SVG remains guarded. No symbol was
stubbed merely to make the strict link pass.

The probe also compiles twelve upstream SVG layout, paintable, mask,
stacking, scrollbar and viewport units. In the initial comparison, it compared
two links built from the same objects: the original support set has 69
unresolved symbols and the expanded set has 54. The expanded set resolves 42
previously missing symbols while introducing 27 transitive dependencies; the
counts are not a measure of overall completion. Remaining needs include
graphics surfaces and the Skia player, SVG masks and clips, generated
bindings, and additional layout and painting components. `comparison.json`
records the exact symbol sets and added sources. Neither link succeeds, no
image from this probe was booted, and ordinary page SVG remains guarded.

The experimental SVG binding profile and strict-link probe now include the
upstream `SVGMaskElement`, `SVGClipPathElement`, `SVGGradientElement` and
`SVGPatternElement` implementations and generated bindings. These additional
profiles expose a restricted initial interface, not full WebIDL behavior. All
four implementation and binding object pairs compiled, and the resulting
strict-link report has no remaining unresolved symbols naming those four
interfaces. With these added units, the same-build comparison reports 68
unresolved symbols without the twelve painting units and 49 with them; neither
link succeeds. The probe does not prove mask, clip or gradient behavior in a
page, and the ordinary SVG guard remains enabled.

The strict probe additionally compiles seven upstream background, border,
corner-clip, scroll-state, shadow, table-border and CSS edge-rectangle units.
With all 19 painting/layout support units, its same-build comparison has 68
unresolved symbols in the baseline and 46 in the expanded link; the added
units resolve some symbols while exposing other transitive dependencies. The
expanded link still fails, and compilation alone does not test the painting
behavior. In particular, the upstream graphics surface and player are not yet
available, and page SVG remains disabled.

The probe additionally compiles upstream blending, sizing, border geometry,
paint fragments, resize handles and filter-conversion units, plus the upstream
`SVGFilterElement` implementation with a restricted generated binding. It now
reports an extra same-object comparison: excluding the filter element leaves
37 unresolved symbols, while retaining it leaves 117 (82 newly required and
two resolved). Filter primitives, their animated values and bindings account
for much of the added dependency set. Both strict links still fail; the probe
only establishes compilation and dependency evidence, not working filters or
SVG rendering. The exact comparison is in `filter-comparison.json`.

The strict probe now also compiles 26 upstream filter primitive and animated
value implementations with restricted generated bindings, plus the shared
filter-primitive attribute implementation. On the current build the comparison
reports 37 unresolved symbols without the filter family and 42 with it. The
remaining filter-specific references include SVG lengths and number-list
infrastructure and the real resource-fetch machinery. Neither variant links;
the reduced counts do not establish functional filter behavior. Skia surfaces,
other document services and ordinary page SVG remain unavailable.

The probe also compiles upstream SVG length, animated-length and generic list
implementations, plus the upstream CSS fetch, CORS request and shared-resource
request code. For this isolated link it replaces the smaller native-profile
shared-resource object with the upstream one to avoid duplicate definitions;
the normal browser is not changed. The strict link reports 74 unresolved
symbols and no other linker errors. New requirements include Fetch machinery,
browsing-context services, image codec integration and adapting the existing
native resource-retirement hook to the upstream implementation. The probe now
fails explicitly on non-undefined linker errors; a zero missing-symbol count
cannot hide duplicate definitions. This is compile-and-link evidence only,
not a working network or SVG integration.

`full_shared_request_profile.py` generates an isolated upstream-based request
implementation with the existing native retirement entry point. It clears the
document and callbacks before terminating a fetch, guards late fetch/decode
completions, and snapshots callbacks so reentrant navigation can stop further
dispatch. Generation rejects missing or ambiguous upstream anchors. The adapter
compiles and its retirement symbol resolves in the strict probe, which still
fails with 74 unresolved symbols. These checks do not establish runtime
correctness: upstream Fetch and image decoding are not linked or exercised,
and this adapter has not replaced the running browser's request implementation.

An opt-in `LADYBIRD_IMAGE_RETIRE_TEST` UTM test now holds a real HTTPS image
response at the local fixture server, navigates away after the request reaches
the server, and releases the response. It requires the browser to report one
canceled request, suppress the old page's image callbacks, clear decoded image
state, and load the replacement page. This passed in two disposable runs. The
test exercises the current native resource transport; it does not exercise the
unlinked upstream-based request adapter or prove all late-decode races.

## Upstream display-list recording probe

With `LADYBIRD_DISPLAY_LIST_CANDIDATE=1` and the SVG test flags, the isolated
candidate links the used sections of upstream `DisplayList`,
`DisplayListRecorder`, visual-context, resource-storage and filter sources.
The candidate removes the earlier duplicate placeholder destructors so the
upstream implementations link. Two disposable UTM runs exercised a fixed
rectangle: the actual upstream recorder produced one `FillRect` command with
the expected bounds and color and omitted transparent and empty rectangles.
One run checked the unsupported-SVG guard and untrusted certificate; the other
ran CORS checks. The prior candidate had no such recorder probe.

This only verifies command recording and inspection. The browser still uses its
existing painter; the probe does not replay display lists, render SVG elements,
or integrate the complete upstream display-list pipeline. The link uses section
garbage collection, so it does not prove every function in the compiled upstream
units is linked or usable. The ordinary successor image remains unchanged.

## Display-list rectangle replay fixture

With `LADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE=1`, the isolated candidate retains
the upstream-recorded fixture display list and replays root-context `FillRect`
commands through the existing rectangle painter on the exact local SVG probe
page. The adapter first rejects unknown command types, non-root contexts,
excess command/data counts and out-of-range rectangles. It accepts only lists
created inside this trusted fixture; it is not a parser for untrusted serialized
lists. Two disposable UTM runs checked the red rectangle in the scanout, the
absence of the fixture after navigation, and rejection of a recorded ellipse.
One run covered CORS and the SVG guard; the other covered certificate rejection.

This supports one fixture command type only. It does not implement upstream
display-list replay generally, resource playback, transforms, clip contexts,
compositing, or page-level SVG, and it does not replace the browser's existing
painter. The ordinary successor image remains unchanged.

## Display-list path replay fixture

With `LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE=1` and the preceding fixture flags,
the candidate records an upstream `FillPath` command for a fixed parsed SVG
rectangle. Its test-only `Gfx::PathImpl` serializes bounded commands in a
versioned native fixture format, which the narrow replay adapter validates and
passes to the no-std software rasterizer. Two disposable UTM runs checked the
upstream path record and the resulting scanout; one also checked that it
vanishes after navigation. The earlier candidate recorded only a rectangle and
failed the new path test. A subsequent rebuild of the same candidate reproduced
the tested loader, ELF and Rust archive hashes exactly.

The serialization is explicitly not Skia's format and the test recorder is not
an upstream graphics backend. The path is fixed, red, root-context and
nonzero-winding; the bridge does not accept untrusted serialized display lists
or implement general path paints, transforms, clipping, arcs or SVG DOM. The
browser's ordinary painter and SVG admission guard remain unchanged.

## Path color, opacity and winding fixture

`LADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE=1` extends the isolated path replay
fixture to two upstream `FillPath` records. The bounded test adapter carries
solid color, opacity and nonzero/even-odd winding into the software rasterizer.
Two disposable UTM runs checked the red underlying path, a half-opacity blue
ring blended over it, and the even-odd hole. The ring scanout sample was
`(127, 0, 128)` and the hole sample remained red. Navigation cleanup,
certificate rejection and CORS were also checked across the two runs.

This is still a trusted fixture using the experimental recorder's private path
format, a two-path limit, and a 64×64 offscreen surface. It does not support
gradients, arbitrary display-list serialization, transforms, clipping, arcs,
page SVG, or general untrusted input. The recorder holds global test state and
is not a production path backend. The ordinary successor image is unchanged.

## Independent path instances

The fixture now creates both path objects before recording either. This exposed
a bug in the test recorder: its global command vector caused the first path's
bounds and serialized geometry to be replaced by the second path's commands.
The candidate now keeps the geometry used for bounds and serialization in each
`PathImpl` instance. The global vector remains solely for fixture diagnostics and
is still not thread-safe. Two disposable UTM runs verified both independently
retained paths, their red/blue blend and hole, and navigation cleanup; one also
covered the bounded document-path fixture, SVG guard and certificate rejection,
while the other ran CORS checks. The test recorder remains incomplete and is not
a production graphics backend; actual page SVG remains guarded.

## Copied path isolation

The optional `LADYBIRD_PATH_CLONE_CANDIDATE=1` fixture copies an upstream
`Gfx::Path`, mutates the copy, and verifies that the original's serialized
geometry and endpoint stay unchanged. It then records a separate copy and
checks the resulting pixels. Before the change, copying aborted in the test
recorder; its `clone()` now copies the instance's geometry and current point.
Two disposable UTM runs passed the isolation, rendered-pixel and navigation
cleanup checks, with certificate rejection in one and CORS in the other.

This only implements copying in the experimental recorder. Other operations
remain incomplete; its private serialization
and global diagnostics are not a production graphics backend. Actual page SVG
remains guarded.

## Transformed path copies

The experimental recorder supports affine transformed copies of move, line,
quadratic and cubic segments, including control points. Without the optional arc
candidate, a transform containing an arc still aborts in this test-only backend.
The opt-in `LADYBIRD_PATH_TRANSFORM_CANDIDATE`
fixture checks translation, scale, original-path independence and quadratic and
cubic control points, then records and renders a restored copy. Before the
change the transform call aborted. Two disposable UTM runs passed the new
checks, expected scanout pixels, navigation cleanup and networking regressions.
This is not a general SVG renderer and actual page SVG remains guarded.

## Elliptical arc conversion prototype

`arc-conversion` is a separate no-std Rust prototype that uses pinned
`lyon_geom` and `euclid` to approximate SVG endpoint arcs with up to four
cubic Bézier segments. It bounds inputs and checks the generated coordinates.
Host tests cover quarter and reverse sweeps, a large rotated arc, coincident
endpoints, zero radii, and invalid inputs. The library also cross-compiles for
the NexatrodeOS AArch64 target. The opt-in `LADYBIRD_SVG_ARC_CANDIDATE`
connects it to the isolated path recorder: arcs are converted into cubic
segments before applying an affine transform. A disposable UTM fixture parsed
a circle, translated it, and checked its rasterized interior and exterior;
navigation and HTTPS regressions also passed. One CORS run initially timed out
when concurrent diagnostic lines interleaved; the same image passed on retry.
The source licenses for the newly introduced packages are recorded under
`third-party/svg-raster`. This remains a bounded test fixture, not page SVG;
real page SVG remains guarded.

The opt-in `LADYBIRD_SVG_ARC_DOM_CANDIDATE` extends the document-path fixture
to read a circle made of arc commands from the local test document, parse it
with upstream SVG code, and display the bounded software-rasterized result.
An invalid arc now marks the recorder invalid and causes serialization to fail
instead of aborting. Disposable UTM checks covered the circle's scanout
pixels, invalid and oversized paths, a relative arc exceeding the coordinate
bound, clearing a previous image on failure, recovery with the circle, and
clearing the image on navigation. The input hook is restricted to the local
fixture and does not enable ordinary page SVG.

### Experimental node and style budgets

With `LADYBIRD_NODE_LIMIT_CANDIDATE=1` and
`LADYBIRD_CSS_RULE_CANDIDATE=1`, the isolated tokenizer candidate raises the
node and styled-element limits from 512 to 1,024. The existing per-token
reservation and the 32 MiB heap remain in place. The build rejects the node
candidate without the matching style candidate. The ordinary build retains
its existing limits.

A disposable UTM run loaded and checked three successive pages containing 700
`meta` elements, rejected a 1,100-element page with a recoverable limit error,
and loaded a subsequent page. The run also passed the existing input,
navigation and network checks. These mostly nonvisual pages do not establish a
safe bound for all combinations of DOM, CSS, scripts and images. In the same
run, Wikipedia advanced to 826 nodes but still reached the HTML page limit;
its scripts also reported that `document.cookie` was unavailable. An HTTP
load alone does not mean the page rendered successfully. This remains an
opt-in experiment, not a general increase to the production limit.

### Cookie component inventory

`python3 experiments/ladybird-native-network-next/cookie_port_probe.py`
cross-compiles the pinned upstream HTTP cookie parser, cookie matching code,
and a modified copy of the upstream cookie jar against the current native
headers. The jar copy substitutes a no-op for desktop view notifications and
adds an explicit ownership header; it is an inventory artifact and is not
linked into the browser. The probe records per-object unresolved symbols in
`build/ladybird-tokenizer-candidate/cookie-inventory/`; counts overlap and
some are supplied by the other cookie objects, so they are not a link-failure
count. The current jar also references database storage even though upstream
provides an in-memory creation path.

A usable integration still needs an actual transient jar and a reliable clock,
public-suffix data and URL matching, bounded storage, invalidation across
views, `document.cookie` bindings, and HTTP request/response integration.
It must enforce HttpOnly, Secure, domain/path, expiry and SameSite semantics,
credential mode, and redirects without leaking cookies between origins. No
cookie support or persistence is enabled by this probe; a successful compile
does not establish that the jar links or behaves securely.

The inventory now also performs a forced native link of a test function that
creates a transient jar, parses a cookie and calls its set/get methods. The
isolated link succeeded after the probe's generated jar copy removed its
persistent database path; the upstream cookie matching object was already in
the browser link. This is a link-only check: the resulting ELF is not composed
into a UTM image or executed. The no-op view notifications, the public-suffix
data and clock behavior, resource limits, and cookie security rules all need
runtime verification before any browser integration.

`python3 experiments/ladybird-native-network-next/cookie_runtime_utm.py`
composes a separate diskless UTM image and invokes the modified transient jar
directly. One run passed host-only and path isolation, Secure filtering,
HttpOnly visibility and attempted script setting, foreign-domain rejection,
and Max-Age=0 deletion. The checks distinguish cookies returned for an HTTP
caller from those visible to a non-HTTP caller; they do not send a request or
exercise `document.cookie`. The test VM was deleted afterward and did not
attach the regular VM's storage. The generated jar still suppresses view
notifications and has no persistence; this small suite does not verify public
suffixes, SameSite, redirect/credential behavior, memory bounds, or general
web compatibility. Cookie support remains disconnected from the browser.

### Experimental JavaScript cookie binding

`cookie_js_prepare.py` builds a separate test candidate using the generated
upstream `Document.cookie` WebIDL binding and Document implementation, with a
session-only upstream jar behind a dedicated page client. A disposable UTM run
(`LADYBIRD_COOKIE_JS_TEST=1 LADYBIRD_TOKENIZER_1M_TEST=1 runtime_smoke.py`)
passed JavaScript set/get, Path filtering across document navigation, rejection
of script-set HttpOnly, and deletion. It also passed the harness's navigation,
HTTPS and large-document regression checks. The test VM was removed afterward.

This experiment does not yet implement persistent storage or notify other views.
Its temporary
64-cookie admission guard is implemented inside the transient jar; it admits
updates and deletions of existing keys at capacity and drops dirty tracking
because this candidate has no persistence. SameSite, public-suffix handling,
cross-host script isolation, clock correctness, third-party policy and full
cookie security remain unverified. The normal browser profile does not expose
the binding or use this test jar.

A follow-up UTM regression filled all 64 slots, confirmed a new key was
rejected, then updated and deleted existing keys and reused the freed slot. The
previous candidate failed the update and delete checks. The cap is enforced on
the upstream storage key after expiry cleanup, and the session-only adapter no
longer accumulates database dirty entries. This is not a general heap bound or
proof of a total browser heap bound.

The isolated cookie parser rejects strings over 8,192 bytes and inputs with
more than 64 semicolon-delimited attributes before invoking upstream recursive
attribute parsing. These are candidate resource limits, not web-standard
limits, and may reject otherwise valid cookies.

The isolated candidate now feeds individual `Set-Cookie` headers from a
successfully loaded top-level HTML response to the same session jar before
running page scripts. A disposable UTM fixture verified that the page sees a
normal cookie and cannot see the test HttpOnly or foreign-domain values;
separate direct jar tests cover HttpOnly storage. The HTTPS/navigation and
cookie-limit regression passed. The candidate subsequently gained restricted
handling for HTTP 4xx and 5xx responses, as described below.
Consequently it is not complete HTTP cookie or SameSite support.

The successor experiment can send a bounded Cookie header for HTTPS top-level
GET navigation that starts on the same origin and has not crossed origins on
redirect. It recomputes the jar selection at each hop and sends no cookie for
cross-origin navigation. The worker checks the serialized
header independently and rejects controls, non-ASCII data and values longer
than 999 bytes; the frontend omits the whole header when it cannot fit. In a
disposable UTM test, a same-origin fixture received ordinary and HttpOnly
cookies; a redirect to a separate HTTPS origin received neither. The CORS,
HTTPS and navigation regression also passed. This restricted policy is not
general SameSite, redirect, persistence or cookie-credentials support.

The test candidate also processes individual Set-Cookie headers from accepted
top-level redirect responses against the URL that supplied each header, before
the next hop. A disposable UTM test verified that a same-origin destination
received both normal and HttpOnly redirect cookies while JavaScript could read
only the normal one. The separate-origin redirect destination received none
of four fixture cookies. Redirect responses denied by the current policy are
not processed; broader redirect and
credentials semantics remain incomplete.

The candidate also carries credential intent from the resource loader to the
worker. Credentialed same-origin resource GETs can send cookies and apply
Set-Cookie on a successful final response; anonymous and cross-origin resource
loads send no cookies and do not apply response cookies. A disposable UTM test
exercised ordinary stylesheet and script requests, a same-origin anonymous
script, and a cross-origin anonymous script; it verified both their requests
and rejection of Set-Cookie from anonymous responses. This is a conservative
subset: cross-origin credentialed requests and general SameSite semantics are
still incomplete.

Eligible same-origin resource redirects now apply their response cookies before
the next request. A disposable UTM test verified that the redirected script
received the cookie, whereas an anonymous script redirect neither sent cookies
on either hop nor stored its response cookie. The CORS, HTTPS, navigation and
earlier cookie checks passed with the change.

The candidate processes Set-Cookie from validated HTTP 4xx and 5xx responses
for top-level navigations and eligible same-origin resources, while preserving
the existing failed-load behavior. Anonymous resources remain ineligible. A
disposable UTM fixture covers a 503 navigation, a 404 same-origin script and a
404 anonymous script. This does not handle 304 responses or establish general
HTTP cache and credentials behavior.

### Experimental public-suffix correction

Direct disposable UTM jar tests exposed a suffix-check mismatch: generated PSL
entries use reversed domain labels, but `URL::is_public_suffix` passed a normal
hostname directly to the generated table lookup. The first correction using
`get_public_suffix` passed ordinary cases but failed a wildcard case. This
candidate instead checks reversed exact, wildcard and exception entries, with
an implicit wildcard for single-label names. Tests covered `co.uk`, the
private suffix `github.io`, `*.ck` and its `!www.ck` exception, rejection of
cookies for suffixes, and an allowed sibling-domain cookie. The same test
checked that the guest clock was later than 2025, a past Expires value was
rejected, and a positive Max-Age cookie was stored. These are representative
checks, not a full public-suffix-list conformance suite or a guarantee that
the locally bundled list is current. The change is isolated to this candidate;
the ordinary browser's URL code has not been changed.

A subsequent guest test exposed a second issue: the pinned PSL contains Unicode
rules, while cookie domains arrive in ASCII-compatible form. The isolated
candidate now converts each rule to ASCII before sorting and compiling the
table. The pinned snapshot has 459 non-ASCII rules; their Python standard-library
IDNA conversion was checked against an independent UTS #46 implementation
with no differences. The candidate refuses to build against a different list
hash until that conversion is revalidated. A disposable UTM test checked all
10,510 rules using generated exact, wildcard or exception examples and tested
a real internationalized cookie-domain rejection. The cases derive from the
same list as the table, so this is not an independent complete PSL conformance
suite, nor does it verify list freshness. The ordinary browser remains
unchanged.

A follow-up independent set of upstream-style suffix and registrable-domain
checks exposed a separate defect in the generated `get_public_suffix`
implementation: wildcard and exception lookups returned the wrong site. The
candidate now checks progressively shorter host suffixes against the corrected
exact/wildcard/exception predicate. Disposable guest checks cover ordinary and
internationalized suffixes, `*.ck`, `!www.ck`, registrable domains, trailing
dots and malformed input, in addition to the list-derived cases. This code
assumes canonical lower-case ASCII URL hosts and is still experimental; it is
not a complete independent PSL conformance audit or full SameSite policy.

### Wikipedia page-limit diagnostic

A disposable UTM probe of `https://en.wikipedia.org/wiki/HTML` no longer
reported the prior missing `document.cookie` diagnostic. The page still did
not render successfully: the experimental 1,024-node limit stopped parsing
at 826 nodes and 27,111 parser text bytes. Instrumentation reported nesting
16, active-formatting count 1 and a 200-node worst-case reservation; the
reservation exceeded the remaining 198 nodes. These are parser counts, not
heap usage or a measurement of the next token's actual allocation. The
reservation guards potentially complex tree construction, so this observation
does not justify reducing it without further analysis. The optional
`LADYBIRD_PAGE_LIMIT_DIAGNOSTICS=1` build records only numeric limit data; the
regular candidate does not enable it. This was one live-site observation and
may change with the site's content.

A follow-up diagnostic counted the largest increase in native parser-created
nodes between admission checks. In one disposable UTM run, malformed
formatting-repair and table/foster-parenting fixtures completed with observed
peaks of three and four nodes respectively; Wikipedia peaked at two across
9,736 admission checks before the same 1,024-node budget stopped it. These
counts can include work between checks and are observations, not a proof of a
per-token maximum. The 200-node worst-case reservation remains unchanged.
The controlled browser regression passed; Wikipedia still reached its page
limit. Diagnostics are only included when the explicit diagnostic build flag
is set.

### Larger node and GC-pool experiment

An opt-in candidate (`LADYBIRD_NODES_2048_CANDIDATE=1`) doubles the parser and
styled-element caps while keeping the existing per-token reservation and the
32 MiB GC pool. It requires diagnostics and is not the normal build. Without
an extra pre-navigation collection, a disposable run parsed three consecutive
1,500-meta-element fixtures but exhausted the GC pool during the third page's
completion. Instrumentation recorded 32 MiB reserved and roughly 22.3 MiB in
allocated blocks at exhaustion; the difference is not necessarily available to
the allocator that needed a block because the backend has per-type free lists.

A second opt-in candidate requests collection before navigation. Two separate
disposable runs completed three 1,500-element fixtures, rejected a 2,200-element
fixture recoverably, and continued to another page. One also passed the cookie
and CORS regression. The latter run peaked at 27,459,584 bytes reserved; none
of its 43 immediate before/after measurements showed a reduction in allocated
block bytes. These observations do not establish why the runs differ, prove a
memory fix, bound worst-case usage or measure navigation latency. Wikipedia
reached 1,853 nodes before the conservative reservation hit the larger cap;
it still did not render. Keep both changes experimental pending root-cause,
performance and hostile-page testing.

A subsequent disposable UTM run with the radio, label, visibility and
color-only background candidates fetched Wikipedia's HTML successfully but
again stopped at 1,853 nodes with a 200-node reservation. The resulting error
page was previously reported as `loaded: true` because the probe treated an
`NHTTPS|PAGE` marker as success even when a page error preceded it. The probe
now reports commitment and settlement separately and marks this run
`loaded: false`; host tests cover error, unsettled, successful and network
failure cases. This is one live-site result, not a guarantee about later pages.

An opt-in `LADYBIRD_NODES_4096_CANDIDATE` doubles the experimental parser,
style and paint-box limits and reserves a 64 MiB GC pool, keeping the existing
per-token parser reservation. In disposable UTM it loaded three consecutive
3,000-node meta-element fixtures, rejected a 4,300-node fixture, recovered to a
normal page, and passed the label, visibility, radio, checkbox, HTTPS and
large-document checks. The largest sampled GC reservation in that controlled
run was 40.6 MiB. A separate live Wikipedia probe progressed from 1,853 to
3,890 nodes before hitting the larger limit; it still did not render. This is a
fixed, larger memory budget, not a general solution for arbitrary pages: larger
and adversarial documents, resource-heavy pages, memory-pressure handling and
longer runs are unverified. The candidate is not the normal build.

A subsequent fixture with 2,201 styled `div` elements exposed a separate
2,048-node layout-tree limit after parsing succeeded. The same opt-in profile
now raises that layout limit to 4,096. In disposable UTM, a run captured 2,204
paint boxes, checked a red pixel before scrolling and a green pixel afterward,
and passed the 3,000-node/rejection/recovery, label, radio, checkbox, HTTPS and
large-document checks. Sampled peak GC reservation was 43.31 MiB. This tests
one simple styled layout; it does not establish bounds for complex formatting,
fonts, images, arbitrary input, or out-of-memory recovery.

Another disposable run loaded and scrolled three consecutive fixtures with
1,100 styled `div` elements, 1,100 nested spans and 4,400 rendered glyphs per
page, then returned to the normal resource fixture. The same run covered the
2,204-box fixture, 3,000-node and over-limit recovery cases, HTTPS and cookie
checks. Sampled peak GC reservation was 45.94 MiB. This remains a simple,
repetitive fixture; fonts, images, long-lived pages and hostile inputs remain
unverified at this larger limit.

A follow-up disposable UTM fixture combined approximately 3,000 text/element
nodes with a decoded PNG and a JavaScript `load` listener that changed a DOM
style. Another gated image on a similarly sized page was canceled on
navigation; decoded bytes were released and no image callback was observed
after the replacement page committed. The cancellation did dispatch an error
while the old page was still active and displayed, so the check does not claim
that all callbacks stop at navigation initiation. The HTTPS, cookie and
large-document checks passed. A first version relying on an inline `onload`
attribute did not invoke its handler; this profile's inline event-attribute
support remains an open compatibility gap. These two image cases do not prove
general image-heavy or long-lived-page memory behavior.

An inline-event experiment confirmed that the reduced native `HTMLElement`
profile omits upstream's handler-attribute change hook. A fixture with
`<img onload>` decoded its image but did not call the handler. Restoring the
upstream hook in the separately flagged `LADYBIRD_INLINE_EVENT_CANDIDATE`
compiled, but did not link: full upstream handler dispatch and CSP violation
handling pull in worker type information, Fetch request/reporting services,
policy directives and violation-event support that this port has not connected.
The current native document initializes an empty policy container, and this
profile has not wired response CSP headers into it. Calling an upstream CSP
check alone would therefore not establish actual policy enforcement. The
inline-event candidate remains unlinked and disabled; the last working build
was rebuilt without it. No CSP bypass or no-op policy check was added. Further
work needs policy initialization and enforcement, event-handler dependencies,
and tests for policy-blocked as well as allowed handlers before this can be
treated as functional or safe.

A follow-up disposable UTM stress run with pre-navigation collection completed
10 consecutive 1,500-element fixture loads, rejected the 2,200-element fixture,
and passed its controlled HTTPS and navigation checks. Instrumentation showed
that each explicit collection left an incremental sweep active, explaining why
the immediately sampled live-block count did not decrease. Across 37 measured
collection calls in this run, synchronous time was 471 microseconds median,
56,502 microseconds at the nearest-rank 95th percentile, and 62,149
microseconds maximum. These timings cover the collection call, not later
incremental sweep work or end-to-end navigation, and are one host/run sample.
Peak reserved GC-pool space was 27,459,584 bytes. The 2,048-node and forced-GC
settings remain experimental: a longer stress test, retained-object analysis,
latency improvements and hostile-page/OOM handling are still needed.

### GC phase and pending-sweep experiment

An instrumented disposable run of the 10-page fixture recorded 37 explicit
navigation collections. Its two slowest calls were approximately 69.8 ms and
44.8 ms; phase probes attributed about 68.8 ms and 42.6 ms respectively to
finishing a previous incremental sweep before the new collection. The phase
instrumentation itself changes timing, and this is a single run.

A separately gated candidate (`LADYBIRD_GC_AVOID_PENDING=1`) skips the explicit
navigation collection when an incremental sweep is already active. In one
subsequent disposable run it completed the ten larger fixtures and recovery;
among 37 navigation checks, one encountered an active sweep and the check
returned in about 1 microsecond. The measured call durations had a 1,028 us
median, 2,463 us nearest-rank p95 and 2,498 us maximum, with peak reserved GC
pool of 27,459,584 bytes. These are separate runs, not a controlled benchmark;
call timing excludes later sweep work and end-to-end input/navigation latency.
This does not prove the pause has disappeared or that starvation/OOM is solved.
The candidate remains experimental and requires longer stress, latency and
lifecycle testing before any default change.

A follow-up measured navigation preparation from entry into the browser's
`open_https` function through the synchronous loading-state render, before
starting the request. This does not include the input delivery or GPU
presentation. Two sequential disposable UTM runs used the same 10-large-page
and recovery workload, with phase instrumentation enabled. Each had 37
navigation samples and passed its controlled regression. Always requesting
collection had preparation median 36.685 ms, nearest-rank p95 135.437 ms,
and maximum 159.046 ms. Skipping a request while a sweep was active had median
36.509 ms, p95 135.647 ms, and maximum 136.774 ms. Each run encountered two
active sweeps. The second run also had a 98.114 ms collection call while no
sweep was active, with 96.537 ms attributed to finalization; scheduling or
instrumentation effects have not been ruled out. These are single sequential
runs on a changing host, not proof of an end-to-end improvement or causality.
The collection strategy and enlarged node budget remain experimental.

### Experimental response CSP guard

A disposable HTTPS fixture returned `Content-Security-Policy: script-src
'none'` alongside inline and external scripts. With the existing native
loader, both scripts executed: the response policy is not yet connected to
upstream CSP enforcement.

The opt-in `LADYBIRD_CSP_RESPONSE_GUARD=1` build rejects a top-level HTML
response containing an enforcing CSP header before parsing it. In the
disposable UTM regression, the guarded build showed a recoverable page error,
ran neither script, made no request for the external script, and successfully
loaded a subsequent page. The larger-page, image, cookie, redirect and HTTPS
fixtures in the same run also passed.

This is a conservative compatibility guard, not CSP enforcement: it blocks
otherwise safe pages with an enforcing header, is not enabled by default, and
does not cover CSP delivered by meta elements or implement subresource policies.
Upstream policy initialization and enforcement still need to be integrated;
inline event-handler support remains disabled.

The opt-in inline-handler link experiment now also compiles and includes the
upstream CSP policy, directive factory and directive-name objects in the link. A
fresh link probe reduced the earlier 14 unresolved symbols to eight: worker
global-scope RTTI, HTTP scheme classification, Infra JSON serialization,
SecurityPolicyViolationEvent creation, and four Fetch request/algorithm
entry points. The build still fails to link and none of those capabilities
has been replaced with a security bypass. Additional dependencies may appear
once policy parsing and Fetch paths are actually referenced; this is link
inventory, not a functional CSP or inline-handler implementation.

The further opt-in `LADYBIRD_CSP_FETCH_LINK_PROBE=1` compiles the upstream
Fetch URL, request, algorithms and fetching implementations, Infra JSON,
worker global scope and violation-event implementation into that experimental
link. With the existing native profile, these objects compile, but the link
reports 88 unresolved symbols, including Fetch responses and streams,
mixed-content and CORS checks, HTTP cache and platform request services.
The larger dependency count reflects code pulled in by the real Fetch entry
point, rather than a regression in the working guarded build. The probe does
not run, and does not establish that any of those services function. The
working profile continues to use the native resource transport and does not
claim upstream Fetch or CSP enforcement. The demangled unresolved-symbol
inventory is in `csp-fetch-link-unresolved.json`.

The opt-in `LADYBIRD_FETCH_CORE_LINK_PROBE=1` extends that profile with 18
upstream Fetch infrastructure, response, CORS and task source files, replacing
the reduced native response object with the upstream one for this link. All
18 sources compile; the experimental link still fails with 50 unresolved
symbols, recorded in `fetch-core-link-unresolved.json`. Streams, HTTP header
and cache support, mixed-content checks, and platform request services remain
among the dependencies. This is a link experiment only: replacing the reduced
response has not been exercised in UTM and does not establish working Fetch or
CSP enforcement. Both link-probe flags are disabled in the working build.

The additional opt-in `LADYBIRD_FETCH_STREAM_LINK_PROBE=1` includes 17
upstream readable and transform stream, HTTP header/method, mixed-content,
referrer and secure-context sources. They compile for the native target. In
this link, 32 of the preceding probe's 50 missing symbols resolve, while 53
new dependencies become reachable, leaving 71 missing symbols. These include
writable streams, structured cloning, cache, Blob and request services; see
`fetch-stream-link-unresolved.json`. The probe still fails to link and has
not run, so this does not establish working stream, Fetch or CSP behavior.

With `LADYBIRD_UPSTREAM_HEADER_CANDIDATE=1`, the native build also links
upstream `LibHTTP/Header.cpp` and invokes its header-list parser on a
controlled HTTPS response header. A disposable UTM regression verified that
`alpha, "beta,gamma", delta` is returned as three values with the quoted
comma intact; the same test failed on the baseline before the candidate was
added. The guarded CSP rejection and subsequent navigation, cookies,
redirect and HTTPS checks also passed. This is an opt-in diagnostic use of
the real parser on the fixture header, not yet a migration of all response
processing or CSP enforcement to upstream Fetch.

The separate `LADYBIRD_UPSTREAM_MIME_CANDIDATE=1` uses upstream Fetch
`extract_mime_type` for actual top-level HTTPS navigation instead of parsing
the combined Content-Type header as one MIME value. A disposable UTM fixture
with two Content-Type headers first failed on the prior build. With this
candidate it loaded when the final valid type was HTML, rejected the reverse
order when the final type was octet-stream, and loaded a subsequent page.
The same run passed the upstream quoted-header, guarded CSP, cookie, redirect
and HTTPS regression. This remains opt-in; subresource MIME handling, full
Fetch and CSP enforcement are not implied by this navigation change.

The opt-in `LADYBIRD_SUBRESOURCE_MIME_CANDIDATE=1` extends upstream MIME
extraction to the native script, stylesheet and PNG/JPEG image consumers.
In disposable UTM, a controlled fixture loaded an `application/javascript`
script, a `text/css` stylesheet and a PNG when their MIME types included
parameters; it rejected corresponding `text/plain` resources. The prior
build failed that fixture. The controlled HTTPS, cookie, CSP-guard, redirect
and navigation regression passed with `LADYBIRD_CONTROLLED_ONLY_TEST=1`.

The broader regression including live `example.org` did **not** pass: its
`s.js` was admitted by the broadened JavaScript MIME handling and raised an
unhandled exception when accessing `children` on an undefined object. The
driver flags that exception, and the cause and compatibility impact remain
unresolved. The controlled-only switch explicitly omits the two public-site
checks; it is not evidence that the full regression passed. The candidate is
opt-in and does not imply full Fetch, MIME sniffing or CSP enforcement.

With `LADYBIRD_CSS_CHARSET_CANDIDATE=1`, the stylesheet path passes the
upstream-extracted Content-Type charset to Ladybird's CSS decoder. In a
disposable UTM fixture, a Windows-1252 stylesheet containing a non-ASCII
selector matched the UTF-8 HTML element and painted the expected color; the
same pixel check failed before the candidate. The controlled MIME, DOM,
cookie, redirect and HTTPS regression passed. This run used
`LADYBIRD_CONTROLLED_ONLY_TEST=1` and does not resolve the live-site
`insertAdjacentHTML` limitation or establish support for every encoding.

`LADYBIRD_SCRIPT_CHARSET_CANDIDATE=1` uses upstream MIME encoding extraction
and TextCodec's BOM-aware decoder for external classic scripts, falling back
to the document encoding or UTF-8. In disposable UTM a controlled page
successfully executed a Windows-1252 script, a UTF-8 script, and a UTF-8-BOM
script whose HTTP header declared Windows-1252. The same fixture failed on
the previous candidate. The controlled MIME, CSS charset, DOM, CSP-guard,
cookie, redirect and HTTPS checks also passed. This remains opt-in; it does
not cover module scripts, all encodings or the live-site fragment failure.

The additional `LADYBIRD_SCRIPT_ATTRIBUTE_CHARSET_CANDIDATE=1` captures a
classic script element's charset at fetch start and uses a recognized value
as fallback before applying the response MIME charset. In disposable UTM,
controlled fixtures verified a Windows-1252 script attribute, a UTF-8 HTTP
header overriding it, and an invalid attribute falling back to the UTF-8
document encoding. The previous candidate failed this fixture. The broader
controlled charset, MIME, DOM, cookie and navigation regression passed. A
separate gated disposable UTM test changed the element's charset after its
request reached the server and confirmed the response used the original
charset. These controlled runs did not include the public-site checks.

`LADYBIRD_HTML_CHARSET_CANDIDATE=1` applies upstream MIME charset selection
and BOM-aware TextCodec decoding to top-level HTTPS HTML before parsing. A
disposable UTM fixture that previously failed verified Windows-1252, UTF-8,
and a UTF-8 BOM overriding a conflicting Windows-1252 header. The controlled
resource, DOM, cookie, redirect and HTTPS regression passed. This is not the
full HTML encoding-sniffing algorithm: meta charset prescanning remains
unimplemented. The candidate remains opt-in and public-site checks were not
included in that controlled run.

The additional `LADYBIRD_DOCUMENT_ENCODING_CANDIDATE=1` records the
transport-selected or BOM-selected encoding on the new document. The native
bridge restores it after constructing the parser for already-decoded UTF-8,
before running the parser. In disposable UTM, charset-less dependent scripts
and styles used the Windows-1252 document encoding, while a UTF-8 BOM
overrode a conflicting header for both resource types. The controlled MIME,
DOM, cookie, redirect and HTTPS regression passed. Full upstream HTML
encoding sniffing, including meta charset prescan, remains unimplemented;
the candidate is opt-in and the controlled run omitted public-site checks.

`LADYBIRD_HTML_META_CHARSET_CANDIDATE=1` adds Ladybird's upstream 1,024-byte
meta prescan when no supported HTTP charset or BOM is present, using a rooted
temporary document for the prescan's attribute objects. Disposable UTM tests
covered a `charset` meta element, an HTTP-equivalent pragma, an ignored
comment, HTTP charset precedence, BOM precedence, and charset-less dependent
scripts and styles. The prior candidate failed the corrected Unicode-escape
fixture. Controlled navigation and HTTPS checks passed; public-site checks
were omitted. This is still not full HTML encoding detection or autodetection.
The build now runs `cbindgen` offline on the staged Ladybird Rust source using
the upstream encoding-header configuration. With cbindgen 0.29.2, an
independent `--verify` passed and the result matched the local upstream
release header byte for byte. The rebuilt candidate passed the controlled
meta-charset, dependent-resource and HTTPS regression in disposable UTM;
cross-version tool reproducibility has not been established.

The opt-in `LADYBIRD_BODY_CHILDREN_CANDIDATE=1` uses a separately generated
WebIDL profile to expose upstream `document.body` and `Element.children`.
A controlled page failed on the previous build because `document.body` was
undefined. In disposable UTM the candidate returned the actual body and a
live children collection that reflected an appended element; the controlled
MIME, cookie, redirect and HTTPS checks passed in the same run. The body
setter is exposed by the generated binding but was not exercised in this
fixture.

The full regression still fails on the live `example.org` script: after
getting past `document.body` and `children`, it calls the currently unexposed
`insertAdjacentHTML` method. The controlled-only pass does not include that
public-site check. The new bindings and earlier MIME changes remain opt-in.

An opt-in `LADYBIRD_ADJACENT_HTML_CANDIDATE=1` generates the upstream
`insertAdjacentHTML` WebIDL and adds upstream Trusted Types and XML fragment
parser sources. A disposable controlled fixture first confirmed the method is
missing in the previous candidate. The new candidate compiles but does not
link: 22 missing symbols remain across CSP, Trusted Types, worker context and
XML services, listed in `adjacent-html-link-unresolved.json`. The experiment
replaces the prior simplified attribute service with the upstream Trusted
Types implementation rather than adding a bypass. Fragment insertion, error
handling and inert inserted scripts are therefore not yet tested or enabled.

The candidate now compiles the upstream `DOMElement` object with an explicit
HTML-only fragment profile: XML fragment requests return `NotSupportedError`,
while HTML continues through upstream `HTMLParser::parse_html_fragment`. This
removes the XML fragment parser reference from the object without replacing
the HTML parser. Focused profile tests pass, and `llvm-nm` confirms the object
contains upstream `parse_fragment` and `insert_adjacent_html` but no
`XMLFragmentParser::parse_xml_fragment` reference. The complete candidate
still does not link. Adding the real Trusted Types classes, CSP policy and
violation code, worker-scope hook, SVG names, and generated security bindings
reduces the failures to seven upstream Fetch/CSP-reporting symbols. Trying the
upstream Fetch request, algorithm, reporting-event, and SVG script sources
then expands the unresolved closure to 87 symbols, including streams, file
APIs, resource timing, and memory-cache interfaces. This shows that CSP report
transport needs a narrow native platform seam rather than importing the full
Fetch stack into this profile. Neither candidate linked or ran in UTM, so the
feature remains unavailable.

`LADYBIRD_ADJACENT_DEPS_PROBE=1` extends that build with upstream CSP,
Trusted Types, worker and XML sources, plus the named-character table from
the local Ladybird checkout's `Build/release` output. Compilation reaches
the upstream `LibXML/Parser/Parser.cpp` and fails because its `libxml/encoding.h`
dependency is unavailable for the native target. The generated table has not
been verified against a fresh upstream generator run. This profile has not
linked or run; libxml2 and the other unresolved services still require a
native integration. No host libxml2 binary was linked into the guest.

`LADYBIRD_ADJACENT_BINDING_PROBE=1` adds upstream CDATA, processing
instruction and character-reference code plus separately generated minimal
WebIDL profiles for the relevant XML and Trusted Types objects. These
compile in the experimental link, leaving 12 unresolved symbols documented
in `adjacent-binding-link-unresolved.json`: guest file/time interfaces,
Fetch/CSP reporting, and SVG script processing. The minimal profiles are a
link investigation, not complete interface support. This candidate still
does not link, and real Web DOM fragment behavior has not been run.

`LADYBIRD_ADJACENT_FETCH_PROBE=1` adds upstream Fetch request and algorithm,
CSP enforcement/reporting and SVG script source files to the adjacent-HTML
experiment. Combining it with the existing Fetch core and streams profiles
compiles but does not link: 76 symbols remain unresolved, including writable
streams, structured cloning, request services and guest file/time interfaces.
The demangled inventory is `adjacent-fetch-core-link-unresolved.json`. This
combined profile is not runnable and does not establish Fetch, CSP or SVG
behavior; no file-access or CSP bypass was added.

The additional `LADYBIRD_FETCH_WRITABLE_LINK_PROBE=1` compiles six upstream
writable-stream and BYOB reader/request sources for the same experimental
link. Against the preceding 76-symbol inventory, 26 symbols resolved and
nine new dependencies appeared, leaving 59 unresolved; details are in
`adjacent-fetch-writable-link-unresolved.json`. This is a link investigation,
not a runnable browser or a verification of stream semantics, Fetch, CSP,
or fragment insertion. The probe is opt-in.

`LADYBIRD_FETCH_PLATFORM_WEB_LINK_PROBE=1` adds upstream abort signals,
WebIDL buffers, referrer policy, subresource integrity, HTTP cache,
structured serialization and message-port sources to that link. All eight
compile; for `MessagePort.cpp`, the staged copy omits its unused
`LibCore/System.h` include, which otherwise requires unavailable POSIX
headers. The link resolves 31 prior symbols and exposes 54 new ones, leaving
82 unresolved, including IPC transport and OpenSSL digest APIs; see
`adjacent-fetch-platform-link-unresolved.json`. The result is not runnable
and does not test or implement IPC, integrity enforcement, Fetch or CSP.

The optional `LADYBIRD_SRI_TEST=1` diskless UTM fixture compiles upstream
`LibWeb/SRI/SRI.cpp` against a narrowly scoped native hash adapter and
Mbed TLS 3.6.2 SHA-256, SHA-384 and SHA-512 implementations. It tested
known digests for empty, `abc` and 1,000-byte inputs, a mismatched digest,
and selection of a stronger failing hash over a weaker matching one. An
unrecognized-only algorithm also followed upstream's empty-set behavior.
Before the adapter, this fixture failed to link on missing OpenSSL symbols.
This tests the isolated integrity algorithm, not response eligibility,
browser resource loading, failure handling, CSP or policy enforcement. The
adapter is limited to the API used by SRI and is not a full LibCrypto port.
The additional `LADYBIRD_SRI_NATIVE_LINK_PROBE=1` uses the tested adapter
and fixture-built Mbed TLS objects in the larger Fetch/fragment link probe.
It removes nine OpenSSL/SHA constructor references and adds none, leaving
73 unresolved symbols as recorded in `adjacent-fetch-sri-link-unresolved.json`.
The combined browser still does not link or enforce integrity.

The separate, opt-in `LADYBIRD_SCRIPT_SRI_CANDIDATE=1` connects upstream
integrity metadata checking and the native SHA adapter to the current
classic-script loader. It captures the integrity attribute at fetch start,
checks bounded response bytes before decoding and script creation, and
treats verification or allocation errors as a load failure. A controlled
page failed in the preceding candidate because a mismatched script ran.
In disposable UTM, matching and absent metadata allowed execution, a mismatch
prevented execution, and a gated in-flight attribute change preserved the
original request's metadata. A trusted second-origin fixture confirmed that
matching CORS-authorized content ran while a mismatched or CORS-denied script
did not. This script-only profile is not full upstream Fetch/SRI integration:
module integrity, all response types and redirects, full policy enforcement,
and error event/lifecycle coverage remain unverified. These controlled runs
exclude public-site checks; the candidate is not the default browser build.

The additional opt-in `LADYBIRD_STYLE_SRI_CANDIDATE=1` checks external
stylesheet response bytes before installation, using the same upstream SRI
implementation and bounded native SHA adapter. The previous candidate
incorrectly installed a sheet with a mismatched hash. In disposable UTM,
matching and absent metadata produced a painted sheet, while a mismatch
prevented installation. A trusted second origin confirmed matching CORS
content painted and mismatched or CORS-denied content did not install. A
gated dynamic-sheet fixture confirmed that changing the integrity attribute
after the server received the request preserved the original metadata.
The normal untrusted-certificate regression passed in a separate run. These
checks do not establish full Fetch/SRI conformance, module scripts, or
comprehensive load/error lifecycle handling.

A separate disposable UTM run verified same-origin redirects for both script
and stylesheet integrity: matching final bytes were used, mismatches were
rejected, and the matching sheet painted. The fixture confirmed each redirect
and destination request reached its server. Two server-gated resources were
also canceled by navigation, and no old-page test callbacks appeared after the
replacement document committed. A stylesheet cancellation did dispatch an
error on the old page before the new document committed; this test does not
claim all callbacks are suppressed from the start of navigation.

In a separate disposable UTM run, anonymous CORS script and stylesheet
requests redirected from the document origin to a trusted second origin.
Matching authorized final resources executed or painted; mismatching or
CORS-denied final resources did not. The fixture checked that each final
request reached the second server with the document's Origin header. This
does not cover every redirect chain, module scripts, or public-site checks.
An additional dynamic-resource fixture observed `load` for matching script
and stylesheet hashes and `error` for mismatches; the bad script did not run
and only the matching stylesheet was installed. This is targeted event
coverage, not verification of all loading and cancellation event sequences.
Another disposable UTM run exercised SHA-384 and SHA-512 through the actual
classic-script and stylesheet loaders, including a stronger matching hash
over a weaker mismatch and a stronger mismatch over a weaker match. A separate
trusted-origin run sent CORS requests to the second origin and redirected them
back to the document origin; the server observed `Origin: null` at each final
request. For both scripts and stylesheets, a matching `null`-authorized final
resource was used, while a mismatched resource or a final response authorizing
only the original origin was rejected. These are controlled cases, not full
Fetch or SRI conformance coverage.

`sri_source.py` prepares a narrowly patched copy of upstream `SRI.cpp` for
the native SRI candidates. Upstream splitting discarded empty components and
then indexed the result: integrity metadata consisting only of `?` caused an
out-of-bounds verification fault in the diskless UTM fixture. The patch keeps
empty components and checks for empty lists before indexing, so a leading
separator cannot turn a later token into a recognized hash. The diskless UTM
fixture passed separator-only, leading-separator, mixed recognized/malformed
and double-hyphen cases as well as the existing SHA vectors. In a separate
disposable browser UTM run, malformed script and stylesheet metadata no longer
faulted, and a recognized mismatch alongside malformed metadata was still
rejected. This is an opt-in native source patch, not an upstream fix or a
claim of complete malformed-input coverage.

The diskless regression now enumerates every `?`/`-` separator pattern of
length one through eight (510 patterns). It checks that separator-only and
leading-separator forms remain unrecognized, trailing separators do not make
a recognized mismatching digest pass, and a separate recognized mismatch
still fails when preceded by malformed tokens. The expanded fixture rebuilt
and passed in diskless, networkless UTM.

`libxml_build_probe.py` now builds the cached Ladybird-pinned libxml2 2.13.8
source as a freestanding AArch64 ELF archive in `build/`, with network,
threads, optional integrations and command-line tools disabled. The optional
`LADYBIRD_NATIVE_LIBXML_PROBE=1` uses its headers and archive in the adjacent
HTML link probe. The upstream XML parser compiles, but the link still fails
with 23 unresolved symbols, including guest C runtime file/time operations,
upstream Fetch/CSP services and DOM/WebIDL pieces; see
`libxml-link-unresolved.json`. The archive is not linked into a runnable
browser. File access, external entities, memory limits and concurrency have
not been audited or tested; the configuration alone is not a sandbox.

The separate `libxml_runtime_build.py` and `libxml_runtime_utm.py` build and
run a diskless, networkless Microkit fixture with the native archive, explicit
deny-only file hooks and an explicit deny-only libxml external-entity loader.
In one disposable UTM runtime boot, a simple XML document parsed, malformed
XML was rejected, and local-file and HTTPS external DTD attempts were each
intercepted by the loader; the file hooks recorded zero calls. The test
deliberately enabled DTD loading to exercise the deny loader. Its XML API
usage and hooks are fixture-specific: they do not test Ladybird's parser
wrapper, all entity expansion cases, resource limits, concurrency or browser
integration. In particular, `XML_PARSE_NONET` alone is not a file sandbox.

With `LADYBIRD_XML_WRAPPER_TEST=1 LADYBIRD_XML_WRAPPER_LINK=1`, the same
diskless fixture also compiles and invokes upstream `XML::Parser` and its
listener. In disposable UTM it delivered element and text callbacks for a
valid document, rejected malformed XML, and parsed a document naming an
external DTD without calling the loader or file hooks. A separate external
entity reference returned a parse error, delivered no entity text and made no
file-hook calls. The fixture's deny-only loader remained installed, and the
VM had no disk or network device. This tests the default wrapper options, not
concurrent parsing, comprehensive expansion limits or the browser's policy
and lifecycle integration.

An extended run exercised the XHTML named-entity callback with a controlled
resolver and verified that `&nbsp;` reached the listener. It also checked the
upstream wrapper's own 5,000-element nesting limit: 5,000 levels parsed and
5,001 were rejected. A small nested internal-entity fixture expanded to 1,000
bytes. These are individual observations, not proof of a general resource
bound; concurrent access to the upstream static named-entity result and
adversarial entity-expansion limits remain unverified. The fixture stayed
diskless and networkless with the deny-only loader installed.

A further nested-entity fixture in the same disposable runtime was rejected by
the upstream parser's amplification check, after the listener had already
received 300,000 bytes of expanded text. A fresh subsequent parser instance
successfully parsed a normal document. The listener callbacks are incremental:
this result does not show that a document builder rolls back partial changes
on failure, and integration must explicitly handle that case. One payload is
not proof of a comprehensive memory or time bound.

Source inspection shows upstream `XMLFragmentParser` creates a separate XML
document and only returns its children after `parse_with_listener` succeeds;
it reports a syntax error on parser failure. The standalone diskless UTM
fixture additionally exercised the distinct upstream `XML::Parser::parse()`
tree-returning API: a valid tree was returned, eight amplification attempts
each returned errors rather than trees, and a subsequent valid tree parsed.
This does not exercise `XMLFragmentParser`, `XMLDocumentBuilder`, or mutation
of a real Web DOM in UTM, and repeated success does not prove absence of
leaks or side effects. Those integration checks remain outstanding.

## Upstream `insertAdjacentHTML` integration boundary

The upstream `Element::insert_adjacent_html` implementation and its call to
the real HTML fragment parser are already present in the compiled DOM object;
the ordinary candidate does not expose the method, so that code path is
discarded from the linked image. The opt-in WebIDL profile generates the real
binding, but its link then retains Trusted Types and XML-fragment paths and
has 12 unresolved symbols. The inventory separates into file/time calls
retained by the XML fragment path (`open`, `dup`, `stat`, `gettimeofday`),
Fetch/CSP reporting calls used by Trusted Types enforcement, and SVG script
processing reached from XML document construction. Adding dummy definitions
would hide missing policy and platform behavior, so this experiment does not
do that.

The native browser currently accepts HTML documents and dispatches resource
loads through its bounded HTTPS worker. The upstream DOM method is available in
the separate CSP-report candidate described below, without replacing its parser
or mutation algorithm. Broader work remains to finish the upstream Fetch route
through the native `ResourceLoader`:
`Fetch::Fetching::nonstandard_resource_loader_file_or_http_network_fetch()`
already builds a `LoadRequest` and calls `ResourceLoader::load()`, and the
current candidate's `ResourceLoader` forwards that to the bounded HTTPS
worker. The missing layer is linking and exercising the upstream Fetch/CSP
algorithms around that seam, retaining the worker's origin, redirect,
response-size, cancellation and certificate constraints. XML fragment
handling must either receive an explicit native implementation with deny-only
external access or fail explicitly for XML documents; it must not fall through
to host filesystem calls. The CSP-report candidate remains opt-in.

### Current opt-in CSP/Trusted Types status (2026-12-02)

The separate CSP report candidate now links upstream `insertAdjacentHTML`,
Trusted Types sink checks, `SecurityPolicyViolationEvent`, and upstream CSP
report serialization. It installs response CSP headers before parsing and
replaces only the final report transport with a bounded HTTPS POST through the
isolated worker. The request is limited to 16 KiB, uses the fixed
`application/csp-report` content type, carries no Origin or Cookie, and rejects
redirect responses. The worker's upload page is writable by the browser and
read-only to the worker.

Disposable UTM observed inline-script and external-script CSP reports, plus a
`require-trusted-types-for 'script'` violation from `insertAdjacentHTML`; the
inline and external scripts were blocked before execution/network dispatch, the
Trusted Types sink stayed blocked, violation events ran, and the server
received serialized reports. A 307 endpoint was not followed. The native
classic-script adapter constructs an upstream Fetch request with the document's
policy container, destination, nonce, integrity metadata, parser metadata, and
CORS mode before it hands an external script to the native transport. This is
still an adapter check, not full upstream Fetch integration. The guest fixture
deleted its disposable bundle and did not use the saved-data VM. Host tests
cover malformed command metadata and empty/oversized report payload lengths
using the same validator as the worker. This remains an opt-in candidate and a
focused security-path test, not full CSP, Trusted Types, Reporting API, or
general browser conformance.

The SRI parser adapter also preserves empty metadata components when splitting
on `?` and `-`, so malformed leading/repeated separators are rejected without
unsafe token handling. Canonical SHA vectors, precedence, and malformed
separator patterns passed in the diskless UTM probe; this does not establish
full subresource-integrity behavior across every resource loader path.

The combined malformed-metadata browser fixture now covers scripts and
stylesheets in one diskless UTM run. It verifies that a separator-only entry
does not fault, that a recognized mismatching digest remains blocked even
when malformed metadata is present, and that a valid stylesheet is installed
while its mismatching peer is not. This candidate uses the 512 KiB stylesheet
response cap, so its build must also enable `LADYBIRD_LARGE_CSS_CANDIDATE`;
the composer rejects a mismatched profile and resolves replacement objects
from the active link manifest. The original 64 KiB script and image limits
remain in force. This is still focused coverage, not full SRI conformance.

### CSP inline-script adapter verification (2026-12-02)

The current CSP-report candidate now patches the completion-stage
`HTMLScriptElement` object actually used by the browser. Before compiling an
inline classic script, the adapter calls upstream
`should_elements_inline_type_behavior_be_blocked_by_content_security_policy`;
blocked code returns before parsing or execution. The candidate builder also
compiles that exact-stage object and replaces the matching link input, keeping
the completion profile's script scheduling changes intact. The no-Window
headless parser adapter uses the same upstream check.

Disposable UTM verified that the allowed hash-authorized violation listener
runs, a disallowed inline script produces no resource side effect, and upstream
emits the bounded `application/csp-report` POST without Origin or Cookie. The
307 report destination was not followed. The Trusted Types `insertAdjacentHTML`
sink remained blocked and produced its report. The focused malformed-SRI
script-and-style regression also passed on the same composed image. See
[`docs/ladybird-native-csp-report-verification.json`](../../docs/ladybird-native-csp-report-verification.json).

The candidate also constructs upstream Fetch request metadata for external
classic scripts and calls upstream `should_request_be_blocked_by_content_security_policy`
before dispatching to the native transport. A script denied by `script-src`
generated `securitypolicyviolation` / `script-src-elem`, caused no GET, and
produced no script side effect. This remains a narrow adapter check: the request
does not yet traverse Ladybird's complete Fetch pipeline.

The same candidate now applies the upstream request check before native
stylesheet and image dispatch. In disposable UTM, `style-src 'none'` and
`img-src 'none'` each blocked before a network GET, dispatched the violation
event, delivered `style-src-elem` / `img-src` reports, and fired the stylesheet
and image error handlers. This closes the three native subresource paths in
this adapter; it does not add complete Fetch integration.

The candidate DOM factory now constructs `HTMLMetaElement` for `<meta>`. Its
small candidate adapter implements the upstream meta CSP insertion algorithm
and links the generated `HTMLMetaElement` binding/prototype. A meta-only
disposable UTM page blocked stylesheet and image requests, fired violation and
error events, and emitted no `report-uri` POST because that directive is
removed for meta-delivered policies. Other meta pragmas remain unsupported.
The disposable fixture also inserts a second CSP meta element through the DOM,
then confirms its policy blocks a subsequently created image before transport
dispatch. This exercises the insertion path independently of parser-created
meta elements.

This verifies a narrow response-header inline-script CSP and Trusted Types
path plus external classic-script, stylesheet, and image request guards, and
the meta-delivered subresource policy path; it does not make CSP or Fetch
generally complete. Navigation modes, module and worker scripts, full Fetch/CORS
integration, other meta pragmas, and broad conformance remain outside this
candidate's proof.

### Upstream `insertAdjacentHTML` runtime probe (2026-12-02)

The cookie/adjacent-HTML candidate now exercises upstream
`HTMLParser::parse_html_fragment` against a controlled HTTPS fixture. The
original failure was the native parser owner guard: it admitted only the
active page parser, so Ladybird's temporary fragment parser consumed no input.
The adapter now gives fragment parsing a bounded, temporary GC-rooted owner
state, accounts its parser callbacks against the same configured page byte
limit, and retires that state when parsing ends. The parser adapter also leaves
scripts in fragments inert and lets upstream fragment processing handle them.

The candidate build now copies the active base's `page_limits.h` into its
staging directory, keeping the parser object and native bridge on the same
configured limit. In disposable UTM, all five non-empty insertion cases now
pass, including the four `insertAdjacentHTML` positions, invalid-position
`SyntaxError`, detached-element `NoModificationAllowedError`, and inert
inserted script. The same run passed the 128 KiB page, exact 1 MiB page,
three repeated 1 MiB comment navigations, and over-limit rejection. The report
is [`docs/ladybird-native-insert-adjacent-html-verification.json`](../../docs/ladybird-native-insert-adjacent-html-verification.json).

This remains an opt-in candidate, not part of the normal browser profile or a
claim of full HTML fragment conformance. The controlled run used no saved data
or regular VM storage, did not touch Pixel Wi-Fi, and deleted its disposable
fixture.

### Bounded 2,048-node profile and live-site follow-up (2026-12-02)

The isolated 1 MiB candidate now has an explicit 2,048-node variant paired with
a separately bounded 64 MiB GC pool. Raising the node limit without increasing
the pool previously faulted at the existing 32 MiB guard. The larger profile
replaces that guard and the Microkit pool together; it does not change the
default image. The candidate record reports the selected heap size, and small
profile tests check that the code guard and Microkit region stay matched.

Disposable UTM passed ten successive 1,500-node page loads, recoverable
rejection of a 2,200-node page, the 1 MiB document-boundary checks, and the
existing HTTPS and navigation regressions. SVG namespace DOM creation still
passes in its focused run. A browser-only selector adapter also changes the
unsupported pseudo-class denial from a guest abort to a non-match, so the
candidate can continue inspecting modern site styles safely.

The Mozilla live-site probe advanced past the earlier SVG/MathML and
unsupported-pseudo-class aborts, but faulted after a later external script
request started with `VERIFY(m_ptr)` in
`AK::RefPtr::as_nonnull_ptr()`. The page is not considered loaded successfully,
and this trace does not establish which operation supplied the null reference.
The next investigation should capture a usable caller trace before widening
resource or node budgets further. These 1 MiB/2,048-node/64 MiB and
selector-recovery changes remain opt-in experiments. Disposable runs used no
saved wallet or chat data, did not touch the regular VM or Pixel Wi-Fi, and
removed their fixtures after exit.

### Upstream `URLSearchParams` in the isolated site profile (2026-12-02)

The candidate now links the upstream `LibWeb/DOMURL/URLSearchParams.cpp`, its
iterator implementation, and generated WebIDL bindings. The generated
`URLSearchParams` constructor is exposed only in the opt-in candidate. A
disposable UTM page verified duplicate-key lookup, `+` form decoding,
`append`, `set`, `delete`, and canonical serialization. The focused run passed
and removed its disposable fixture. The build metadata marks this API as
candidate-only; the normal browser image is unchanged.

The follow-up Mozilla HTTPS probe no longer reports the previous
`URLSearchParams is not defined` JavaScript exception. A later probe found that
Mozilla's script also calls `document.getElementsByTagName`, which the
generated binding had omitted even though the upstream `ParentNode`
implementation is available.

The initial prototype-chain check was evaluating `document.body` from a script
inside `<head>`, before the parser had created the body. A corrected body-time
test exposed the actual issue: the vendored generated `Document` binding did
not expose the upstream IDL's `body` attribute. The isolated candidate now
installs a getter backed by upstream `Document::body()` and
`getElementsByTagName()` backed by upstream `ParentNode::get_elements_by_tag_name()`
and `HTMLCollection`. UTM verified the body property, tag name, collection
contents, and `instanceof Node`/`Element` checks for parser-created nodes and
`createElement()` results. These candidate-only binding adaptations do not
alter the normal browser image. A writable `Document.body` setter is still not
implemented in this candidate.

To keep the successor's newer selector methods, the candidate starts from its
generated `Document` binding and adds only the missing `body` getter. A focused
disposable UTM page verifies `querySelector()` identity,
`querySelectorAll()` count and `Element` wrapping alongside the body and
collection checks. The updated Mozilla probe no longer reports the missing
`URLSearchParams`, `body`, or `getElementsByTagName` APIs and progressed through
layout and 23 HTTPS resources without a guest fault. It still did not reach a
settled/load state within the 120-second bound, so this is diagnostic progress
rather than a successful real-site load. The next JavaScript/page-settlement
blocker remains unresolved. The candidate also now exposes the writable
`Document.body` attribute through a thin binding adapter that delegates to
upstream `Document::set_body()`. A focused disposable UTM test verifies valid
body replacement and upstream `HierarchyRequestError` behavior for a `div` or
`null`, including that rejected assignments leave the document unchanged.
This remains opt-in and does not change the regular browser image. Evidence is
in `docs/ladybird-native-document-body-setter-verification.json`.

### Bounded SVG image paths in the native image pipeline (2026-12-02)

The upstream `SVGDecodedImageData` implementation compiles, but linking it
into this profile pulls in broad page navigation, fetch, CSS, and display-list
dependencies. The isolated image candidate therefore uses a small raster
adapter that preserves the existing decoded-image and paint path. The current
source accepts static SVG documents containing up to 32 `<rect>` or `<path>`
elements, including nested `<g>` fill inheritance, one inline `fill` style,
one simple class rule such as `.logo{fill:#fff}`, and up to eight local
`<linearGradient>` paint servers with up to eight monotonic color stops each.
Gradient paint supports bounded `objectBoundingBox` coordinates and
`userSpaceOnUse` gradients with four explicit numeric endpoints. A single local `<symbol>` with up to eight paths can be drawn once
with a matching `<use xlink:href="#id">`; its width and height must match the
symbol viewBox and the only accepted transform is `translate(x y)`. Colors
may use `#RGB` or `#RRGGBB`; `fill="none"` is transparent. Root metadata and a
numeric `viewBox` are accepted, with source coordinates fitted into a 128×128
raster. Larger declared dimensions are downscaled to that bound. Encoded data
is capped at 64 KiB, path instructions at 256, and source coordinates at 4096. `<path d>` is
parsed with upstream `SVG::AttributeParser::parse_path_data`, converted through
bounded move/line/curve/arc commands, and rasterized by the no-std tiny-skia
bridge. The scanout fixture covers line, cubic, quadratic, smooth-curve and
elliptical-arc commands. The
accepted SVG attributes are explicitly allowlisted. Script, DTD/entity,
external references, event handlers, unsupported stylesheet rules, unknown
elements/attributes, and oversized content are rejected. This remains a
deliberately narrow static image subset, not full SVG support; the shipping
profile is unchanged.

The path subset also supports bounded solid-color `stroke` and positive
`stroke-width` attributes on `<path>` elements. A focused phone scanout test
loads a 32×32 SVG over the disposable HTTPS fixture and confirms the stroke in
the final 1080×2340 framebuffer; the captured scanout contained 675 magenta
pixels. See
`docs/ladybird-native-svg-stroke-mobile-verification.json`. This does not add
SVG DOM painting or imply broad SVG compatibility.

Disposable UTM passed the image request, intrinsic dimensions, bounded
viewBox scaling, group inheritance, short-hex colors, inline fill styling,
class fill styling and scanout checks. A two-stop local linear gradient was
also confirmed at both ends of the scanout, and an external URL paint reference
was rejected without decoding or fetching it. The run also confirmed rejection
of scripts, event attributes and a `file:` reference, while a 129-pixel source
was safely reduced to 128 pixels.

A follow-up disposable UTM run fetched the current Firefox Monitor SVG source
from Mozilla over verified HTTPS, served those exact bytes through the isolated
HTTPS fixture, and verified its six user-space gradients, fractional stop
opacity, six symbol paths, local `xlink:href`, translation and scanout pixels.
The asset bytes are identified in the verification JSON by SHA-256 and are not
checked into the repository. The bounded full-page Mozilla probe now executes
the site's initial external scripts and decodes its supported SVG logos without
guest faults, but it does not settle within the 90-second window. It completed 18 HTTPS
resource responses before the timeout. This remains a partial real-site smoke probe,
not a compatibility pass. The serial HTTPS resource worker and full-page recapture
after resource arrival are visible costs in that run. Radial gradients, gradient
inheritance, clipping, general transforms and text remain unsupported; this
candidate is not enabled in the shipping profile. See
`docs/ladybird-native-svg-image-verification.json` for evidence and limits.

### Element selector methods

The isolated generated-binding candidate now exposes upstream
`Element.matches()` and `Element.closest()`. A disposable UTM page confirmed a
positive and negative selector match, ancestor lookup returning the same
wrapped element, and `null` when no ancestor matched. The test first failed on
the prior candidate because both methods were absent. This only changes the
candidate image; the shipping browser profile remains unchanged.

The follow-up selector regression passes malformed selectors to both methods,
checks that upstream WebIDL exception conversion produces `SyntaxError`, then
performs valid matching again in the same page. This confirms selector errors
remain catchable and do not poison later DOM work. It is still isolated to the
candidate profile.

### Live class collections

The isolated candidate now exposes upstream `ParentNode.getElementsByClassName()`
on both `Document` and `Element`. A disposable UTM page verified an exact
multi-class match, the empty-class result, indexed access, and live updates when
an element changes class or a new matching element is inserted. The test first
failed on the previous candidate because `document.getElementsByClassName` was
not callable. The change is candidate-only; the shipping browser profile is
unchanged. See `docs/ladybird-native-class-collections-verification.json`.

### Element tag-name collections

The isolated candidate now also exposes upstream
`Element.getElementsByTagName()`. The UTM regression verified case-insensitive
HTML tag matching, descendant-only scope, wildcard matching, indexed access and
a live collection after a matching node is inserted. Before the binding was
added, the same page failed because `root.getElementsByTagName` was not
callable. This remains candidate-only and does not change the shipping profile.
See `docs/ladybird-native-element-tag-collections-verification.json`.

### Namespace-aware tag-name collections

The isolated candidate now exposes upstream
`Document.getElementsByTagNameNS()` and `Element.getElementsByTagNameNS()`.
The disposable UTM fixture verified SVG namespace selection from both document
and element scope, namespace and local-name wildcards, `null` namespace
matching, and live membership after removing and reinserting an SVG node. The
test first failed because `Document.getElementsByTagNameNS` was not callable.
The generated bindings delegate to Ladybird's existing `ParentNode` method;
this remains candidate-only and leaves the shipping profile unchanged. See
`docs/ladybird-native-namespace-tag-collections-verification.json`.

### Live named-element lists

The isolated candidate also exposes upstream `Document.getElementsByName()`.
The UTM fixture confirmed exact case-sensitive matching, indexed and `item()`
access, then verified that the returned `NodeList` reflects removal, a `name`
attribute change, and insertion without being recreated. The first run failed
on the expected missing binding; later fixture adjustments avoided unrelated
unsupported convenience methods. The wrapper delegates to Ladybird's existing
`Document::get_elements_by_name()` and leaves the shipping profile unchanged.
See `docs/ladybird-native-get-elements-by-name-verification.json`.

### Document collection properties

The isolated candidate now exposes Ladybird's upstream `Document` collection
getters for `applets`, `anchors`, `images`, `embeds`, `plugins`, `links`,
`forms`, and `scripts`. The disposable UTM fixture verified that every
property exists, each returns its stable `SameObject` value, initial filtering
matches the fixture, and the live collections update as forms, images,
anchors, links, and embeds are inserted. The native factory now preserves the
upstream `HTMLEmbedElement` type so the embed/plugin collections can work; it
does not load or execute embedded content. This is candidate-only and leaves
the shipping profile unchanged. See
`docs/ladybird-native-document-collections-verification.json`.

### Element attribute-name snapshots

The isolated candidate now binds upstream `Element::get_attribute_names()`
through the WebIDL-facing `Element.getAttributeNames()` method. A disposable
UTM fixture verified that the result is an array in attribute-list order, is a
fresh snapshot, reflects later attribute removal and addition on subsequent
calls, and is empty for an element with no attributes. The fixture first failed
because the method was undefined; the connected wrapper delegates to Ladybird's
existing DOM implementation. The candidate profile is opt-in and leaves the
shipping profile unchanged. See
`docs/ladybird-native-attribute-names-verification.json`.

The same candidate now exposes upstream-backed `hasAttributes()`,
`hasAttribute()`, `getAttributeNS()`, `hasAttributeNS()`, `removeAttributeNS()`,
and `toggleAttribute()`. UTM checks covered empty versus nonempty elements,
namespaced and null-namespace lookup, namespace removal, toggle return values
and forced states, and the upstream `InvalidCharacterError` for an invalid
toggle name. The fixture does not exercise custom-element reaction callbacks,
so this is not evidence for that part of the WebIDL contract. The opt-in
candidate still leaves the shipping profile unchanged. See
`docs/ladybird-native-element-attribute-methods-verification.json`.

### Document node factories

The isolated candidate now exposes upstream `Document.createDocumentFragment()`
and `createComment()` methods. A disposable UTM check confirms the fragment and
comment node types, appending the comment to the fragment, transferring its
child into the document, and the resulting connected state. The opt-in profile
leaves the shipping browser unchanged. See
`docs/ladybird-native-document-node-factories-verification.json`.

### Namespace-aware element creation

The isolated candidate exposes upstream `Document.createElementNS()` and
`Element.namespaceURI`, `prefix`, and `localName` metadata through the native
bindings. The DOM operation performs Ladybird's namespace and qualified-name
validation; the NexatrodeOS element factory now preserves prefixes and creates
generic upstream `Element` nodes for non-HTML namespaces. A disposable UTM
fixture checked SVG and arbitrary namespace metadata, null namespaces, and the
`NamespaceError` case. The small native factory still does not instantiate
SVG-specific subclasses or custom elements, and this candidate does not yet
implement the optional `ElementCreationOptions` dictionary. See
`docs/ladybird-native-document-element-namespace-verification.json`.

The complete structural regression fixture later exposed an adapter mismatch:
upstream passes the document's default `CustomElementRegistry` when creating
ordinary elements, but the platform factory had treated any non-null registry
as a custom-element request. The factory now rejects only unsupported
customized built-ins and hyphenated custom names. With the namespace-aware
attribute callback enabled in the candidate, null-namespace creation and
prefixed/default namespace lookup now pass in the full structural fixture. The
shipping profile remains unchanged. See
`docs/ladybird-native-default-registry-creation-verification.json`.

### Core Node methods

The candidate binds upstream `Node.isEqualNode()`, `isSameNode()`,
`getRootNode()`, `normalize()`, `compareDocumentPosition()`, `lookupPrefix()`,
`lookupNamespaceURI()`, and `isDefaultNamespace()`. `contains()` uses
Ladybird's upstream position algorithm and the DOM-defined contained-by flag,
with the standard false results for self and null. Disposable UTM checks cover
structural equality, roots before and after insertion, adjacent and empty text
normalization, self/ancestor/descendant/sibling/disconnected position flags,
containment, required arguments, and prefixed/default namespace declarations.
The earlier structural-only profile could not link `cloneNode()` because its
upstream clone hooks retained broader document, CSS invalidation, animation,
XML, and Trusted Types dependencies. A later combined DOM candidate closed
that dependency set without replacing clone semantics: the upstream
`Node.cloneNode()` binding now passes shallow/deep copy, attribute,
`ownerDocument`, descendant-copy, and source-independence checks in disposable
UTM. The same combined candidate passed namespace-aware creation, structural
Node behavior, and CharacterData/Text mutations. It remains an opt-in profile;
this does not mean the shipping browser has changed. See
`docs/ladybird-native-node-clone-dependency-investigation.json` and
`docs/ladybird-native-node-structural-verification.json`.

### Node relationship properties

The isolated candidate binds upstream `Node.parentElement`, `lastChild`, and
`previousSibling` to the existing Ladybird node relationship accessors. A
disposable UTM fixture checked detached roots, element and text children,
previous-sibling order and null at the beginning of a sibling list, then checked
the relationships again after insertion into the document. This only adds
WebIDL-facing platform glue; Ladybird continues to own the DOM behavior. The
candidate remains opt-in. The full Node structural fixture also passes with the
default-registry and namespace adapter fixes described above. See
`docs/ladybird-native-node-relationships-verification.json`.

### Document attribute factories

The isolated candidate now exposes upstream `Document.createAttribute()` and
`createAttributeNS()` implementations through the native Document binding.
UTM checks cover detached `Attr` objects, HTML name normalization, namespace
and prefix extraction, mutable values, and upstream `InvalidCharacterError`
and `NamespaceError` behavior. The opt-in candidate still leaves the shipping
profile unchanged. See
`docs/ladybird-native-document-attribute-factories-verification.json`.

### CharacterData mutation methods

The opt-in binding profile exposes Ladybird's upstream `CharacterData.substringData()`,
`appendData()`, `insertData()`, `deleteData()`, and `replaceData()` methods. The thin
JavaScript adapters use the existing upstream DOM algorithms and exception conversion.
A disposable UTM check verifies the mutation results and the `IndexSizeError` for an
out-of-range offset. The candidate does not alter the shipping profile. See
`docs/ladybird-native-character-data-methods-verification.json`.

### Text methods

The opt-in profile exposes Ladybird's upstream `Text.splitText()` and `Text.wholeText`
implementations. The bindings delegate splitting, sibling insertion, and adjacent text
aggregation to LibWeb. A disposable UTM fixture checks the split data, sibling ordering,
combined text, and `IndexSizeError` behavior. The candidate remains separate from the
shipping profile. See `docs/ladybird-native-text-methods-verification.json`.

### Mutation observers

The opt-in native profile connects Ladybird's upstream `MutationObserver`,
`MutationRecord`, DOM mutation notifications, and microtask checkpoint to the
NexatrodeOS headless runtime. A thin adapter exposes `MutationRecord` properties
through Ladybird's existing DOM getters because this build's generated binding
does not emit those accessors. Disposable UTM checks cover child-list changes,
filtered subtree attributes, character-data old values, callback/promise
ordering, mutations made from callbacks, `takeRecords()`, `disconnect()`, and
invalid observer options. The shipping profile is unchanged. See
`docs/ladybird-native-mutation-observer-verification.json`.

### Element attribute maps

The isolated candidate binds `Element.attributes` to Ladybird's upstream
`NamedNodeMap`, including live numeric and name-based properties, explicit
lookup, removal and insertion methods. `Attr` exposes its namespace metadata,
owner, specified state, name, and a mutable value. A disposable UTM fixture
verified ordering, SameObject identity, live updates, namespace-aware
replacement, detached ownership, `NotFoundError`, and `InUseAttributeError`.
This relies on Ladybird's upstream legacy-platform-object behavior rather than
reimplementing property access in the NexatrodeOS adapter. The candidate is
opt-in; the shipping profile is unchanged. See
`docs/ladybird-native-named-node-map-verification.json`.

### Native wall-clock bridge

The browser and standalone LibJS VM now share the read-only PL031 clock
adapter. `CLOCK_REALTIME`, `CLOCK_REALTIME_COARSE`, and `gettimeofday()` read
the mapped RTC seconds; monotonic clock calls continue to use the existing
counter-based timer. A disposable UTM page verified `Date.now()`, `new Date()`,
and wall-clock advancement while a JavaScript timer fired. The bridge also
resolved the cloneNode candidate's upstream `gettimeofday` link dependency;
the clone candidate still has 94 unrelated unresolved symbols, so it has not
yet reached runtime testing. See
`docs/ladybird-native-clock-bridge-verification.json`.

### ParentNode and ChildNode interfaces

The isolated WebIDL profile exposes Ladybird's upstream `ParentNode` methods
(`append`, `prepend`, and `replaceChildren`) on `Element`, `Document`, and
`DocumentFragment`, and `ChildNode` methods (`before`, `after`, `replaceWith`,
and `remove`) on `Element`, `CharacterData`, and `DocumentType`. The generated
bindings call the existing DOM mixins; the candidate links upstream
`NodeOperations` for string-to-text-node conversion. Disposable UTM checks
verified ordering, parent links, replacement, removal, and detached-node
behavior across those interfaces. The `DocumentType` fixture exercises all
four methods on an attached doctype, replacing it with a comment and then
removing it. `Document.replaceChildren()` was checked with no arguments;
passing the existing doctype and root together exposes an upstream
`HierarchyRequestError` while it builds the intermediate fragment, so that
separate upstream behavior remains a known issue. The Element fragment
regression and 23-check controlled HTTPS/browser suite also passed against
this candidate image. The binding profile remains opt-in and does not change
the shipping browser. See `docs/ladybird-native-child-node-verification.json`.

### Web Storage candidate

An opt-in profile exposes upstream `Window.sessionStorage`, `Window.localStorage`,
`Storage`, and `StorageEvent` WebIDL and LibWeb implementations. A disposable
UTM run checked SameObject identity, ordered keys and values, missing-key
`null`, writes, `removeItem()`, and `clear()` for both APIs. It also navigated
within one tab, checked that session data followed the tab, checked that local
data was isolated across two origins on different TLS ports, and returned to
verify the original origin's data was still present. The HTTPS document also
reported `window.isSecureContext === true` and serialized `window.origin` to
its trusted HTTPS origin through Ladybird's upstream Window mixin methods.

The session path uses Ladybird's traversable storage shed. The local path calls
the host through upstream `PageClient` storage callbacks and an origin-keyed
in-process map with Ladybird's 5 MiB quota. That bridge is volatile: it does not
survive browser-process restart and is not connected to the OS vault or a
filesystem service. The test therefore confirms the Web Storage API and origin
separation during one process lifetime, not the persistent `localStorage`
contract across restarts. A durable, encrypted storage service and its crash
recovery policy are still NexatrodeOS services to design and connect. This is
the same kind of OS boundary exposed by the secure-context check: Ladybird
supplies web-platform semantics, while NexatrodeOS must provide the durable
origin-scoped storage service. The candidate is opt-in; the shipping profile
remains unchanged.
See `docs/ladybird-native-session-storage-verification.json`.

A separate opt-in candidate now routes `localStorage` through the browser-only
encrypted vault. Its 256 KiB serialized-profile bound was exercised in
disposable UTM: a 262,144-character write raised upstream `QuotaExceededError`,
left no partial key, preserved the previous value, and remained rejected after
a cold restart. The same run repeated the origin, cookie-recovery, injected
commit-failure, and corrupted-record checks. This does not replace the volatile
candidate above or change the shipping profile. It also does not cover OS
lock-time browser-memory eviction, production key provisioning, compaction, or
power loss during a record append. See
`docs/ladybird-native-storage-quota-verification.json` and
[`docs/ladybird-native-storage-service.md`](../../docs/ladybird-native-storage-service.md).
The vault ownership, disk-layout constraints, and implementation sequence are
recorded in [`docs/ladybird-native-storage-service.md`](../../docs/ladybird-native-storage-service.md).

### Element HTML fragment mutation candidates

The isolated upstream DOM profile now exposes `Element.innerHTML` and
`Element.outerHTML` through Ladybird's fragment parser and serializer.
Disposable UTM fixtures verified nested fragment parsing and serialization,
child and attached-element replacement, sibling preservation, detached-element
no-op behavior, rejection of document-root replacement, inertness of inserted
scripts, and the legacy `null` conversions for both setters. The `innerHTML`
candidate also completed the 1 MiB parser boundary and HTTPS regressions; the
shipping profile remains unchanged. A selector-definition guard in the
candidate builder was fixed so `matches()` and `closest()` are compiled only
when that dependency is explicitly enabled. See
`docs/ladybird-native-inner-html-verification.json`.
