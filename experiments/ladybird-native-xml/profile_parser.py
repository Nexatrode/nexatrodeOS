#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Apply explicit resource bounds to Ladybird's candidate XML wrapper."""
from __future__ import annotations

from pathlib import Path

MAX_INPUT_BYTES = 4 * 1024 * 1024
MAX_TREE_DEPTH = 256


def prepare(path: Path) -> None:
    source = path.read_text()
    marker = "// NEXATRODEOS_BOUNDED_XML_PROFILE"
    if marker in source:
        assert f"MAX_XML_TREE_DEPTH = {MAX_TREE_DEPTH}" in source
        assert f"MAX_NATIVE_XML_INPUT_BYTES = {MAX_INPUT_BYTES}" in source
        assert source.count("XML input exceeds native profile limit") == 2
        return

    depth_line = "static constexpr int MAX_XML_TREE_DEPTH = 5000;"
    assert source.count(depth_line) == 1
    source = source.replace(
        depth_line,
        f"// {marker}\n"
        f"static constexpr size_t MAX_NATIVE_XML_INPUT_BYTES = {MAX_INPUT_BYTES};\n"
        f"static constexpr int MAX_XML_TREE_DEPTH = {MAX_TREE_DEPTH};",
        1,
    )

    listener_signature = "ErrorOr<void, ParseError> Parser::parse_with_listener(Listener& listener)\n{"
    assert source.count(listener_signature) == 1
    source = source.replace(
        listener_signature,
        listener_signature
        + '\n    if (m_source.length() > MAX_NATIVE_XML_INPUT_BYTES)\n'
        + '        return ParseError { {}, ByteString("XML input exceeds native profile limit") };\n',
        1,
    )
    document_signature = "ErrorOr<Document, ParseError> Parser::parse()\n{"
    assert source.count(document_signature) == 1
    source = source.replace(
        document_signature,
        document_signature
        + '\n    if (m_source.length() > MAX_NATIVE_XML_INPUT_BYTES)\n'
        + '        return ParseError { {}, ByteString("XML input exceeds native profile limit") };\n',
        1,
    )
    assert source.count("XML input exceeds native profile limit") == 2
    path.write_text(source)


def main() -> None:
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    args = parser.parse_args()
    prepare(args.source)
    print("PASS candidate XML parser bounds: 4 MiB input, 256 nested elements")


if __name__ == "__main__":
    main()
