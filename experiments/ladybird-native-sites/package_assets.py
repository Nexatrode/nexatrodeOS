# SPDX-License-Identifier: BSD-2-Clause
"""Regenerate the bounded native-sites package table from staged fixtures."""
import json
from pathlib import Path


def generate(stage: Path) -> None:
    asset_root = stage / "assets"
    # These large scripts belong to the earlier image-stage resource-limit
    # fixture. The integrated sites fixture has its own response-budget
    # coverage and does not reference either packaged file; keeping them in
    # the final browser image wastes over 128 KiB and breaks this stage's
    # deliberately bounded package table.
    inherited_oversize_fixtures = {"exact-limit.js", "over-limit.js"}
    items = {
        path.relative_to(asset_root).as_posix(): path.read_bytes()
        for path in sorted(asset_root.rglob("*"))
        if path.is_file() and path.relative_to(asset_root).as_posix() not in inherited_oversize_fixtures
    }
    assert len(items) <= 64 and sum(map(len, items.values())) < 163840
    cpp = ['// Generated from public synthetic fixture assets.\n#include "package_backend.h"\nnamespace NativePackage {\n']
    for index, (name, data) in enumerate(items.items()):
        cpp.append(f"static unsigned char const a{index}[]={{" + ",".join(map(str, data)) + "};\n")
    cpp.append("Asset const assets[]={\n")
    for index, (name, data) in enumerate(items.items()):
        mime = "text/css" if name.endswith(".css") else "text/javascript" if name.endswith(".js") else "application/json" if name.endswith(".json") else "image/jpeg" if name.endswith(".jpg") else "image/png"
        cpp.append(f'{{"resource://ladybird-demo/assets/{name}"sv,"{mime}"sv,{{a{index},sizeof(a{index})}}}},\n')
    cpp.append("};\nsize_t const asset_count=sizeof(assets)/sizeof(assets[0]);\n}\n")
    (stage / "Assets.cpp").write_text("".join(cpp))
    (stage / "assets-manifest.json").write_text(
        json.dumps({name: {"size": len(data)} for name, data in items.items()}, indent=2) + "\n"
    )
