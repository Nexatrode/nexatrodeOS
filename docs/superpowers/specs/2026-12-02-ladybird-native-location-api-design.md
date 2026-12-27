# Same-origin native Location API

Continue the Ladybird port as an immutable successor to the verified same-page
fragment experiment. Expose upstream `Location` URL components and its
`href`, `assign`, `replace`, and `reload` operations through the existing
bounded native navigation adapter. This fills a practical browser gap: pages
can read and change their current URL, navigate to another allowed page, and
reload without inventing a separate application API.

Use upstream URL parsing and Location algorithms. Same-document hash changes
retain the existing Document, script realm, queued `hashchange`, and bounded
history semantics. Other navigation goes through the existing native loader,
which permits only the current fixture service and already-authorized HTTPS
hosts, applies the 2048-byte URL limit, and rejects unsupported destinations
without altering the current document. `replace()` must replace the current
history entry. `reload()` must use the native Reload path. Cross-origin
property access stays fail-closed.

Do not add origins, services, storage, nested contexts, Linux/POSIX support, or
the full Navigation API. Preserve 32 history entries, existing security and
resource limits, and the fragment predecessor unchanged.

Test actual Location attributes and setters, relative URL parsing, same-page
hash identity/no-refetch, allowlisted cross-document `assign` and `replace`,
reload identity, Back/Forward outcomes, malformed/overlong URLs, denied
destinations, reentrant callbacks, and recovery after errors. Run inherited
host checks, native interaction regressions and two clean diskless UTM boots;
keep wallet/chat VMs and Pixel Wi-Fi work untouched.
