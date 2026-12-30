# Native Ladybird layout and input checks

The desktop and mobile guests use the same layout host. An eligible local
style change on an existing leaf marks a subtree for upstream TreeBuilder.
Changes to structure, inherited styles outside that case, complex selector
dependencies, and missing layout nodes retain the full rebuild path.
Formatting, capture and paint commit still run over the page. Scrolling a
settled page can reuse the capture and skip translating a display list
that filled the native command buffer.

Input dispatch stays outside LibWeb. The host checks the input ring
between tasks, layout and frame publication. It can defer two consecutive
frames for input before permitting progress. A running script, synchronous
geometry read, stylesheet parse or shared-frame paint can still block input.

## Reproduction

Use the two existing disposable unified guests and the native HTTPS fixture
server. Keep serial traces local. On each guest load `large-text.html` and
`large-tree.html`. For each page wait for idle, press End, wait for the
matching frame, then press Home and wait for the top frame. Load
`queue-check.html` separately to check local checkbox state and geometry.

On mobile, while Wikipedia or MDN is loading, press PageDown once after
the page has scrollable content. Tap the address field, type five letters,
then tap Stop and scroll again. On desktop use Ctrl+L for focus and Escape
to leave editing followed by Escape to stop loading. Use a separate trace
for each live navigation and for the checkbox check.

```sh
python3 tests/ladybird_full_page_trace.py long-pages.log
python3 tests/ladybird_full_page_trace.py --local-layout checkbox.log
python3 tests/ladybird_full_page_trace.py --loading-input mobile-page.log
```

## Observations in disposable UTM

Each time below is one host-observed input-to-serial-marker interval in
milliseconds. The host key injection and polling delays are included.
These runs used live pages and did not control host load or network timing.

| Guest and page | PageDown before | PageDown after | Address focus before | Address focus after | Stop before | Stop after |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Desktop Wikipedia | 972 | 1509 | 322 | 166 | 846 | 368 |
| Desktop MDN | 333 | 325 | 327 | 168 | 532 | 371 |
| Mobile Wikipedia | 9318 | 3151 | 9983 | 241 | 875 | 239 |
| Mobile MDN | 2819 | 191 | 5065 | 244 | 701 | 244 |

Wikipedia used the English search for “kernel operating system”. MDN used
the Worker API page. Both mobile traces showed address input handled
without another page capture. Desktop Wikipedia's first scroll was slower
in this run. The longest remaining delay was the first mobile Wikipedia
scroll.

The long-text and large-tree fixtures reached offsets 7598 and 37974 on
desktop, and 15224 and 37680 on mobile. Both guests replayed visible
glyphs without another layout capture or display-list recording. Desktop
frame hashes returned to their original values after Home. Mobile emits
a frame revision and scroll offset only. The checkbox check used partial
layout on both guests. Both guests also passed selector, shadow stylesheet,
ResizeObserver and intrinsic PNG sizing checks.
