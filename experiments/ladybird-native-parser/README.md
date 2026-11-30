# Native upstream HTML parser controller

The pinned upstream HTML::HTMLParser and HTMLTokenizer now own native tree
construction, tokenizer state, script handoffs and parser GC edges. The former
direct Rust host is replaced by a native admission/frontend boundary. Real
Document parser attachment and resume scheduling are enabled without changing
inherited class layouts. Inline ErrorEvents retain HTML source-line offsets;
an active browser uses Normal scripting mode, keeping noscript fallback inert.

Native node/text/depth/attribute/formatting limits remain. Script source is
collected by the existing bounded preparation path. Retired parsers stop before
the next token; headless baseline callers retain the generic-element evaluator.
Optional speculative prefetch is disabled. Unsupported SVG/template/shadow/media
services remain explicitly excluded by admission and fail-closed boundaries.
Native admission failures return recoverable page errors. Customized built-in
elements are rejected before subsequent parsing/script execution, and generic
headless links remain inert without an unsafe concrete-element cast. The
initial native baseline tests that headless path before enabling real elements.

NativeScripts still coordinates readiness and resource completion. Full
HTMLParserEndState, asynchronous parser-blocking external scripts, document.write
and fragment integration remain future work; this does not claim complete HTML
loading semantics or production browser security.

Run prepare.py, build.py, compose.py, verify.py, runtime_utm.py and record.py.
LADYBIRD_PARSER_FOCUSED=1 is diagnostic only; publishing requires two complete
normal cold boots with every inherited regression and the new parser checks.
The diskless disposable UTM QEMU/HVF fixtures have no saved data or regular VM
access. Shared main and Pixel/Wi-Fi are not changed. Work stays uncommitted.
