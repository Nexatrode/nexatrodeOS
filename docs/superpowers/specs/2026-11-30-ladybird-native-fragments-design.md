# Native same-page fragment navigation

Add native same-document fragment navigation over immutable native-completion.
Use real upstream Location hash parsing/security checks, HashChangeEvent class/
bindings and Document indicated-part resolution. Native URL/history and viewport
adapters remain explicit platform boundaries; do not claim full upstream
Navigation API, traversable/session-history stack or paintable scroll trees.

Same-page links, address URLs, location.hash, empty/#top/missing/percent-decoded
and Unicode IDs update the actual Document URL, visible address, history and
native viewport. Same document and Window/JS state persist; no duplicate load,
DCL/pageshow or page request. Unchanged hash setters are no-ops. Hashchange is a
real queued event with oldURL/newURL and post-setter ordering; event callbacks
can navigate, Stop or enqueue another fragment safely. Retired documents cannot
receive stale events or retain authority.

Keep32entry URL/scroll history and tag entries with current document identity.
Back/Forward within that live document restores saved scroll without reloading.
Cross-document traversal retains existing reload behavior. Reload is always a
real replacement. Initial fragments scroll after real parsing/layout/completion;
late images/styles must not restore stale geometry. Explicit user scroll/focus
cancels automatic movement without canceling readiness. No new network/storage
permissions, origin expansion, saved data or general POSIX/Linux services.

Bound URLs2048bytes, HTML/DOM64KiB/512nodes, existing script/resource/layout/input
bounds. Reject overlong URL changes before committing any state. Expose only
Window.location, Location read-only href and hash setter plus real HashChangeEvent
constructor; broader location navigation/History API remain later work.

Test immutable predecessor genuinely missing location/fragments, then native
links/hash/event identity/order/initial fragments/Back/Forward/exact no-refetch,
Unicode/missing/empty targets, DOM mutation, delayed CSS/images, Stop/Reload,
reentrant callbacks and GC/retirement. Retain136host checks and all128 inherited
native groups/167scanouts. Two full diskless4vCPU/HVF2GiB cold boots using UTM's
installed runtime,1600x1000/2x real VirtIO input and raw scanouts; exact source,
authority and cleanup audit. No manual testing or unlock prompts.

Keep existing separate worktree, every predecessor source/build/evidence, saved
wallet/chats/regular VMs, shared main and Pixel/Wi-Fi untouched. No staging,
commit or push in this implementation request. Continue inline under standing
delegation. One fresh final read-only reviewer, one RED/GREEN fix pass.
