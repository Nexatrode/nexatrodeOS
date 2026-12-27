# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("inline_parser_profile", HERE / "profile.py")
profile = importlib.util.module_from_spec(spec)
spec.loader.exec_module(profile)


class UpstreamParserProvider(unittest.TestCase):
    def test_accepts_the_current_upstream_boundary_and_lifecycle(self):
        source = """struct ParserState {};
struct StateScope { explicit StateScope(ParserState&) {} };
Optional<Web::HTML::TemporaryExecutionContext> context;
namespace NativeParser {
bool live(Web::HTML::HTMLParser& parser) { return NativeScripts::active(parser.document()); }
}
char const* try_parse(Web::DOM::Document& document, AK::StringView html, bool scripting) {
    ParserState local;
    StateScope state_scope(local);
    parser->run();
    bool retired = !NativeParser::live(*parser);
}
"""
        with tempfile.TemporaryDirectory(prefix="ladybird-inline-parser-") as directory:
            base = Path(directory)
            (base / "ParserBoundary.cpp").write_text(source)
            (base / "ParserBridge.cpp").write_text("stale provider must be ignored")
            result = profile.require_parser_provider(base)
            self.assertEqual(result, source)

    def test_rejects_the_obsolete_parserbridge_provider(self):
        with tempfile.TemporaryDirectory(prefix="ladybird-inline-parser-drift-") as directory:
            base = Path(directory)
            (base / "ParserBridge.cpp").write_text("stale parser bridge")
            with self.assertRaises(AssertionError):
                profile.require_parser_provider(base)


if __name__ == "__main__":
    unittest.main()
