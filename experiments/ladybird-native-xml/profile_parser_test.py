#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Regression checks for candidate-only XML parser resource bounds."""
from pathlib import Path
from tempfile import TemporaryDirectory

from profile_parser import MAX_INPUT_BYTES, MAX_TREE_DEPTH, prepare


def main() -> None:
    upstream = Path(__file__).resolve().parents[2] / "build/ladybird-native-sites/source/Libraries/LibXML/Parser/Parser.cpp"
    with TemporaryDirectory(prefix="nexatrode-xml-profile-") as temporary:
        test_source = Path(temporary) / "Parser.cpp"
        pristine = upstream.read_text()
        pristine = pristine.replace(
            f"// NEXATRODEOS_BOUNDED_XML_PROFILE\nstatic constexpr size_t MAX_NATIVE_XML_INPUT_BYTES = {MAX_INPUT_BYTES};\nstatic constexpr int MAX_XML_TREE_DEPTH = {MAX_TREE_DEPTH};",
            "static constexpr int MAX_XML_TREE_DEPTH = 5000;",
        )
        pristine = pristine.replace(
            '\n    if (m_source.length() > MAX_NATIVE_XML_INPUT_BYTES)\n'
            '        return ParseError { {}, ByteString("XML input exceeds native profile limit") };\n',
            "\n",
        )
        assert "NEXATRODEOS_BOUNDED_XML_PROFILE" not in pristine
        assert "MAX_NATIVE_XML_INPUT_BYTES" not in pristine
        test_source.write_text(pristine)
        prepare(test_source)
        first = test_source.read_text()
        assert f"MAX_NATIVE_XML_INPUT_BYTES = {MAX_INPUT_BYTES}" in first
        assert f"MAX_XML_TREE_DEPTH = {MAX_TREE_DEPTH}" in first
        assert first.count("XML input exceeds native profile limit") == 2
        assert first.index("XML input exceeds native profile limit") < first.index("listener.set_source")
        prepare(test_source)
        assert test_source.read_text() == first
    print("PASS bounded XML profile patch and idempotence")


if __name__ == "__main__":
    main()
