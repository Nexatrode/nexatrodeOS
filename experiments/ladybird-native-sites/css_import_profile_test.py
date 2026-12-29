#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import unittest

from css_import_profile import MAX_CSS_IMPORT_DEPTH, adapt


def upstream_fixture():
    return '''void CSSImportRule::fetch() {
    auto response = get_response();
    auto strong_this = this;
    auto parent_style_sheet = *parentStyleSheet();
    if (m_supports && !m_supports->matches())
        return;
    // AD-HOC: Track pending import rules to block rendering until they are done.
            auto content_type = "text/css"sv;

            // 3. If content type is not "text/css", return.
            if (content_type != "text/css"sv) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Rejecting loaded style sheet; content type isn't text/css; is: '{}'", content_type);
                return;
            }
            auto url = response->unsafe_response()->url().value();
            if (auto extracted_mime_type = Fetch::Infrastructure::extract_mime_type(response->header_list()); extracted_mime_type.has_value()) {
                if (auto charset = extracted_mime_type->parameters().get("charset"sv); charset.has_value())
                    mime_type_charset = charset.value();
            }
            auto decoded_or_error = decode();
            if (decoded_or_error.is_error()) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Failed to decode CSS file: {}", url);
                return;
            }
            auto decoded = decoded_or_error.release_value();
}
'''


class CSSImportProfileTest(unittest.TestCase):
    def test_bounds_import_depth_before_network_fetch(self):
        result = adapt(upstream_fixture())
        self.assertIn(f"> {MAX_CSS_IMPORT_DEPTH}", result)
        self.assertIn("set_loading_state(CSSStyleSheet::LoadingState::Error);", result)
        marker = "// AD-HOC: Track pending import rules"
        self.assertLess(result.index("import_depth"), result.index(marker))

    def test_rejects_upstream_source_drift(self):
        with self.assertRaises(AssertionError):
            adapt("void CSSImportRule::fetch() {}\n")

    def test_checks_response_mime_and_fails_invalid_import_closed(self):
        result = adapt(upstream_fixture())
        self.assertIn('extract_mime_type(response->header_list())', result)
        self.assertIn('strong_this->m_document->in_quirks_mode() && !response->is_cors_cross_origin()', result)
        self.assertIn('strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);', result)
        self.assertIn('if (decoded_or_error.is_error()) {', result)

    def test_charset_comes_from_extracted_response_mime(self):
        result = adapt(upstream_fixture())
        self.assertIn('if (extracted_mime_type.has_value()) {', result)
        self.assertIn('extracted_mime_type->parameters().get("charset"sv)', result)

    def test_decode_failure_finishes_import_in_error_state(self):
        result = adapt(upstream_fixture())
        decode_error = result.index('if (decoded_or_error.is_error()) {')
        self.assertIn('strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);', result[decode_error:])

    def test_import_checks_response_before_decode_and_charges_shared_budget_after_decode(self):
        result = adapt(upstream_fixture())
        decode = result.index('auto decoded_or_error =')
        self.assertLess(result.index('NativeResourceLimits::stylesheet_bytes'), decode)
        self.assertGreater(result.index('NativeLinks::reserve_stylesheet_source'), decode)
        self.assertIn('max(byte_stream->bytes().size(), decoded.bytes_as_string_view().length())', result)

    def test_rejects_mime_and_decode_source_drift(self):
        source = upstream_fixture().replace('auto content_type = "text/css"sv;', 'auto content_type = "application/octet-stream"sv;')
        with self.assertRaises(AssertionError):
            adapt(source)


if __name__ == "__main__":
    unittest.main()
