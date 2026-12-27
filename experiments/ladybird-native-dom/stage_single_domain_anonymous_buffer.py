#!/usr/bin/env python3
"""Stage the single-domain AnonymousBuffer candidate into the 7922 review tree."""

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PORT = ROOT / "build/ladybird-fullweb-review/port"
SOURCE = ROOT / "experiments/ladybird-native-dom/anonymous_buffer_single_domain_candidate.rs"
DEST = PORT / "Libraries/LibCore/Rust/src/anonymous_buffer_nexatrode.rs"
LIB = PORT / "Libraries/LibCore/Rust/src/lib.rs"
REVISION = "7922dddbba0a3a8f0a4a18b3f8e4ca8ab6593fb3"


def main() -> None:
    source = SOURCE.read_bytes()
    lib = LIB.read_text()
    new = '''#[cfg(target_os = "none")]
#[path = "anonymous_buffer_nexatrode.rs"]
pub mod anonymous_buffer;
#[cfg(not(target_os = "none"))]
pub mod anonymous_buffer;'''
    # Canonicalize every old or previously staged declaration. This is
    # deliberately idempotent: repeated candidate builds must not nest cfg/path
    # attributes or create duplicate modules in the ignored source stage.
    declaration = re.compile(
        r'(?m)(?:#\[(?:cfg\(target_os = "none"\)|'
        r'cfg\(not\(target_os = "none"\)\)|'
        r'path = "anonymous_buffer_nexatrode.rs")\]\n)*'
        r'pub mod anonymous_buffer;\n?'
    )
    lib, declarations = declaration.subn("", lib)
    if declarations == 0 and new not in LIB.read_text():
        raise SystemExit("LibCore anonymous_buffer module declaration changed; review the target patch")
    marker = '#[cfg(target_os = "none")]\n#[macro_use]\nextern crate std;'
    if marker not in lib:
        raise SystemExit("LibCore std compatibility module moved; review the target patch")
    lib = lib.replace(marker, marker + "\n\n" + new, 1)
    DEST.write_bytes(source)
    LIB.write_text(lib)
    manifest = {
        "upstream_commit": REVISION,
        "candidate_source": str(SOURCE.relative_to(ROOT)),
        "candidate_sha256": hashlib.sha256(source).hexdigest(),
        "scope": "single-mutator browser protection domain only",
        "cross_domain_transfer": "unsupported",
    }
    (PORT.parent / "single-domain-anonymous-buffer-candidate.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    print("staged single-domain AnonymousBuffer candidate")


if __name__ == "__main__":
    main()
