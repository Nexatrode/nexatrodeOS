# Upstream Rust tree-construction candidate

This file records a compile-only integration step for newer upstream HTML tree
construction. It is an experiment input, not part of the pinned browser build.

## Candidate source and scope

The candidate source snapshot is `708db256c2e248d2bab224cb889fe726ac5ee22c`.
It is under ignored `build/ladybird-parser-migration-review/port/` and is not
used by `prepare.py`, `build.py`, or any desktop/mobile runtime manifest. The
production browser remains pinned to the revision recorded in
`experiments/ladybird-native-dom/prepare.py`.

`native_tree_ffi_candidate.rs` exposes the upstream Rust `TreeConstruction`
object through C ABI operations for creation, document runs, fragment setup,
sanitizer configuration, script/meta handoff, stop-parsing state, stack cleanup,
and GC edge visitation. It deliberately does not implement the C++ `TreeHost`
callback table or connect this parser to the current native `Document`.

## ABI and reentrancy contract

Upstream `TreeConstruction::run` accepts raw pointers because DOM callbacks can
execute script and reenter parser work. The wrapper therefore keeps raw parser
and tokenizer pointers across that call instead of creating Rust `&mut`
references that would alias under reentry. `TreeHost` must have static lifetime,
and callers must serialize access to the parser and tokenizer except for the
specific upstream-supported callback reentry.

The C++ callback table must match the generated header for the selected upstream
revision exactly. A future adapter needs to map the table to live
`Web::DOM::Document`, `Node`, `Element`, template/shadow-root, and parser state
operations. It must preserve GC tracing and the current bounded input/node
admission policy. It also needs to bridge parser-blocking script, SVG script,
meta processing, insertion-point resume, abort, and EOF behavior.

## Evidence collected

The candidate `libweb_html_tokenizer` crate cross-compiles for the configured
AArch64 Nexatrode target with `cargo +nightly-2026-09-25`, and the generated
`HTMLTokenizerRustFFI.h` passes a C++23 syntax-only ABI smoke check. The check
includes the current upstream `TreeHost` declaration and opaque parser handles.

This is compile/ABI evidence only. It does not prove that the wrapper links into
the current Ladybird profile, that the callback table is implemented, or that
HTML parsing runs against the native DOM. No browser pin or UTM VM was changed.

## Newly confirmed integration gap

A source scan found eight parser lifecycle references in
`Libraries/LibWeb/HTML/Parser/HTMLParser.cpp`. The candidate now exports the
create/destroy, run, script handoff, open-element cleanup and GC-visitation
operations, and the generated opaque type is named
`RustFfiHtmlParserHandle`, matching the C++ forward declaration. The current source audit finds all eight lifecycle names, including fragment
setup. However, the `run_document` and fragment signatures intentionally use
the new Rust API: they take the `TreeHost` table, tokenizer handle, UTF-16
context and policy flags, while the existing C++ calls still use the old
argument lists. Those call sites must be updated together with the actual host
table.

The C++ file does contain DOM operation helpers, but its UTF-8 pointer-based
helper signatures do not directly match the newer Rust `TreeHost` UTF-16-view
and parser-attribute callback signatures. The next code integration must either
provide a deliberate conversion/adaptation layer and the expected parser
lifecycle exports, or update the C++ parser to call a matching generated ABI.
Until that boundary is implemented, the candidate cannot be described as a
linked or runnable parser port.

The source boundary can be rechecked with
`python3 experiments/ladybird-native-dom/parser_ffi_audit.py`. Its JSON report
is written only when redirected by the caller; it compares the C++ lifecycle
references, Rust `extern "C"` exports, and `TreeHost` fields. On the inspected
candidate it currently finds definitions for all eight lifecycle names, 31
callback fields versus 25 existing C++ helper symbols, and one unhandled stop
reason. It checks symbol presence and result names, not ABI arity, type
compatibility or runtime behavior; those remain part of integration.

The existing C++ call sites have additional argument drift beyond missing
symbols. `HTMLParser::run()` supplies the tokenizer, parser context, scripting
flag and stop-at-insertion-point flag, while upstream `TreeConstruction::run`
also requires the declarative-shadow-root policy. The C++ fragment call passes
UTF-8 name/namespace buffers and byte-structured attributes; the new Rust API
expects UTF-16 context data, `Utf16FlyString` identities, and a different
attribute structure, plus explicit fragment policy flags. A lifecycle shim
must preserve those semantics or update the C++ call sites; treating the
missing functions as simple aliases would silently change parsing behavior.

The audit also compares tree-builder stop reasons with the C++ run loop. The
upstream tree builder can stop for `ProcessMetaElement`, and its state exposes
the pending meta element and stop-parsing request. The inspected C++ loop only
handles `Ok`, `ExecuteScript`, and `ExecuteSvgScript`, then treats any other
result as unreachable. That path needs an explicit meta-element handoff before
the newer tree builder can replace the current parser safely.

The existing upstream encoding helper is
`HTMLEncodingDetection::extract_character_encoding_from_meta_element()` in
`Libraries/LibWeb/HTML/Parser/HTMLEncodingDetection.cpp`. The new tree builder
stores a pending meta node and returns `ProcessMetaElement` so its caller can
inspect the inserted node at the parser boundary. The inspected C++ run loop
has no such branch, and the new Rust crate in this snapshot has no outer parser
controller to perform it. Porting this result requires restoring that caller
responsibility (including the encoding-confidence/restart decision), not just
continuing the token loop.

## Candidate helper implementations

`tree_host_missing_callbacks_candidate.cpp.inc` now sketches the nine callback
operations absent from the upstream `HTMLParser.cpp` helper set: srcdoc
identification, insertion-cycle/document-child checks, node indexing and
reinsertion, shadow-host detection, indexed child lookup, declarative shadow
root attribute flags, parser script text setup, and sanitizer action. The
source audit reports all nine as candidate coverage. The sanitizer callback can
only return `Keep` for the current C++ API, which carries no sanitizer
configuration; it is not sufficient to expose parser sanitization.

These helpers have not yet been included in or compiled with the candidate
upstream C++ source, and there is no complete `TreeHost` initializer yet. The
existing 22 same-named helpers also still need signature and UTF-16/string
identity adaptation. The real integration work therefore remains open.

## C++ compile boundary

A syntax-only compile of the candidate `HTMLParser.cpp` with the candidate Rust
header now reaches the C++ integration and fails before the new helper snippet
can be validated. The first source-level failures are broader upstream C++ API
drift: for example, `DOM/Document.h`, `HTML/HTMLElement.h`, `HTML/HTMLLinkElement.h`,
and `HTML/HTMLImageElement.h` still initialize/accept `FlyString` where the
candidate `HTML/TagNames.h` now exposes `Utf16FlyString`. The parser's existing
`run_document`, `visit_edges`, and `pop_all_open_elements` calls also have the
old arity relative to the new wrapper ABI.

This means the nine callback snippets are source candidates only; they have not
passed a C++ compile. A real upstream port needs to resolve the C++ UTF-16 string
migration (or build a consistent upstream revision), then update the parser
callers and compile the complete callback table before runtime validation.

## Current upstream comparison

The comparison snapshot above is no longer current. I fetched upstream master
metadata and inspected commit
`7922dddbba0a3a8f0a4a18b3f8e4ca8ab6593fb3` without checking it out or changing
the pinned browser source. Its Rust tree builder still has the same four stop
reasons (`Ok`, `ExecuteScript`, `ExecuteSvgScript`, `ProcessMetaElement`) and
nearly the same host contract: 30 `TreeHost` fields instead of 31, with
`visit_node` removed. The C++ parser source now references 10 lifecycle exports,
down from 26 in the earlier snapshot, so several previously identified glue
gaps have already changed upstream.

The old C++ compile failure around `FlyString` versus `Utf16FlyString` was
observed against the older mixed snapshot. Current upstream `Document.h` already
uses `Utf16FlyString` for its content-type API, so that error is not evidence
that current Ladybird itself has an inconsistent string API. The wrapper and
helper candidates in this directory therefore remain historical experiment
inputs; they must be regenerated or rebased against one coherent current
upstream revision before they can be treated as an implementation candidate.

This revision check does not change the production pin, build manifests, or
runtime. The immediate porting step is to stage a coherent current upstream
parser source set, then regenerate the ABI header and compare the exact Rust
exports, C++ lifecycle calls, and host callbacks before attempting integration.

I started that stage in ignored `build/ladybird-current-parser-review/` and
copied the current parser, allocator, and AK Rust sources there. The first
compile attempt did not reach parser type checking: the staged tree lacked
`Meta/static-fly-string-sources.txt` and the full inputs required by AK's build
script to generate `utf16_static_fly_strings.rs`. That is an incomplete-source
stage issue, not a reported parser source error. The production source and pin
remain untouched.

After staging the matching `Libraries/LibWeb`, `Libraries/LibJS/Rust`, `AK/Rust`,
`LibAllocator`, and generator inputs, the current `libweb_html_tokenizer` crate
build succeeds for the host target. The custom AArch64 Nexatrode target still
does not build with the plain upstream dependency graph: it fails before the
parser crate because current `AK/Rust` and `LibAllocator` use `std`, while the
target build supplies only `core`, `alloc`, and `compiler_builtins`. The older
native VM experiment's `rust-compat` shim is the existing adapter to evaluate
here; it will need to cover the current AK API surface (and must not imply that
threads, files, or clocks exist when the OS has not provided them). This makes
the immediate compatibility boundary concrete: port the required Rust runtime
surface, then rebuild this exact current parser crate for the Nexatrode target.

I wired that existing shim into the isolated stage and rebuilt. This exposed
the actual missing surface in current `AK/Rust`: file and console I/O in
`format.rs`/`perf_map.rs`, `Instant` and condition variables in `waiter_list.rs`,
platform clock and memory reservation/commit/decommit/release backends in
`time.rs`/`region.rs`, plus some thread-local and atomic behavior. `perf_map`
and blocking waiters are not necessarily needed by a bounded parser profile,
but `region` allocation is on the path for owned strings. The present shim does
not implement those APIs, and I have not added fake substitutes. The current
target build therefore still fails in AK before reaching the parser. The next
port decision is to provide explicit Microkit-backed region allocation and
clock interfaces, while feature-gating unrelated profiling/blocking facilities
only where the browser profile can prove they are unused.

The repository's Microkit VM runtime provides a bounded 32 MiB `sbrk` heap,
monotonic `native_us()` ticks, and a separate bounded GC pool. Its current
`mmap()` compatibility is only a fixed 16 KiB weak-page mapping; it is not the
arbitrary reserve/commit/decommit contract AK's `Region` expects. The base
runtime's `clock_gettime()` also exposes monotonic time only. A separate
`vm_clock.c` can read realtime from a mapped RTC address, but that address and
AK's monotonic/realtime clock callbacks are not part of this parser profile.
Thus there is an existing bounded allocator and monotonic clock to build on,
but no honest drop-in AK `Region`/clock backend yet. Any current-upstream port
must either extend the Microkit runtime contract with bounded region semantics
and an authorized wall-clock capability, or explicitly configure the relevant
Ladybird features to avoid them.

I added a prototype AK region adapter in
`microkit-region-system-candidate.rs.inc` and its bounded C backing in
`microkit-region-runtime-candidate.c`. The C adapter now defines the four
`AK::Region` system symbols plus Ladybird's three `LibAllocator` heap symbols.
It uses the process's bounded malloc/sbrk heap, validates the 14 heap-domain
ids and requested alignment, tracks up to 64 live region reservations, and
scrubs region ranges on commit, decommit, and release. The C source passes a
strict C11 compile, and its object exports all seven expected ABI symbols.
This is still a fully charged heap reservation: decommit scrubs but does not
unmap pages, and there are no guard pages or demand paging. It requires a
single-mutator caller. Inserted into the isolated current-upstream stage, the
Rust adapter removes the missing
`system::page_size/try_reserve/commit/decommit/release` compile errors. A
staged `nexatrode-html-profile` feature gates AK's file/error formatting,
profiling, blocking waiter, time, stack, and shared-memory modules out of this
parser-only build. With that explicit feature enabled on the parser's AK
dependency, the HTML algorithm crate compiles to an AArch64 Nexatrode rlib.
The C object and Rust rlibs are not yet linked into a Microkit component, so
heap limits, allocation failure, region reuse, and memory scrubbing have not
been exercised on the target. This remains an experiment, not a production
runtime integration.

That rlib is narrower than a browser integration: the
`rust_html_parser_create`, run, fragment, resume, and abort C ABI functions used
by C++ live in `Libraries/LibWeb/Rust/src/html/parser.rs`, not in the
tokenizer/tree-builder crate. The full `libweb_rust` crate has not been built
for Nexatrode and brings many more dependencies, including CSS, bindings,
networking, and media crates. The rlib proves only that the current upstream
HTML algorithm and its minimal AK profile compile for the custom target; it
does not prove that current C++ `HTMLParser` can link or run against
NexatrodeOS's DOM host.
