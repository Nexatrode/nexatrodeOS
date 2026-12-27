# Native Ladybird XML parser dependency

This stage cross-builds Ladybird's existing libxml2 dependency as a freestanding
AArch64 static archive. It uses the GNOME release source `libxml2-2.15.4`, pinned
by SHA-256, and disables networking, threading, dynamic modules, optional
readers/writers, schema languages, and command-line programs. It is not yet
enabled in the default browser image.

Libxml2 normally seeds its parser hash-table randomizer from platform entropy,
then has a time/address fallback on platforms without `getentropy`. The target
patch removes that fallback: the seed must come from NexatrodeOS's protected
browser entropy RPC, and initialization aborts if the service fails. The
resulting `libxml2.a` intentionally retains an unresolved
`native_browser_entropy16` symbol for the browser's existing entropy bridge.

The upstream `LibXML::Parser` profile uses push parsing and does not request
external DTD loading or entity substitution. Its `XML_PARSE_NONET` policy and
external-entity callback remain in place. Before enabling this path by default,
the XML wrapper receives an explicit candidate budget of at most 4 MiB of source
and 256 nested elements. Both `parse()` and `parse_with_listener()` reject input
over the budget before invoking SAX callbacks. The profile transform and its
idempotence have a regression check. A disposable guest runtime regression is
still required. The candidate build currently compiles the real upstream
`LibXML::Parser` and passes the strict native link with the XML archive; it has
not yet been composed into or run from a guest image.

Expat was considered and rejected for this browser path: its maintainers list
multiple unresolved parser security issues in [issue #1160](https://github.com/libexpat/libexpat/issues/1160).

## Build

From the repository root:

```sh
python3 experiments/ladybird-native-xml/prepare.py
python3 experiments/ladybird-native-xml/build.py
python3 experiments/ladybird-native-xml/profile_parser_test.py
```

The generated source, compiler outputs, archive, and provenance stay in the
ignored `build/ladybird-native-xml/` directory.
