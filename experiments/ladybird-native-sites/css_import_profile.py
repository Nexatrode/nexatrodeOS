#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Bound nested CSS @import chains while retaining upstream fetch behavior."""

MAX_CSS_IMPORT_DEPTH = 8


def adapt(source: str) -> str:
    marker = "    // AD-HOC: Track pending import rules to block rendering until they are done."
    assert source.count(marker) == 1, "upstream CSSImportRule fetch changed"
    bounded = (
        "    // The native browser bounds nested imported stylesheets. Keep the ordinary\n"
        "    // upstream fetch path, but fail this rule closed before opening another\n"
        "    // resource once the owner chain reaches the profile limit.\n"
        "    unsigned import_depth = 1;\n"
        "    auto owner_rule = parent_style_sheet.owner_rule();\n"
        "    while (owner_rule && owner_rule->type() == CSSRule::Type::Import) {\n"
        f"        if (++import_depth > {MAX_CSS_IMPORT_DEPTH}) {{\n"
        "            set_loading_state(CSSStyleSheet::LoadingState::Error);\n"
        "            return;\n"
        "        }\n"
        "        auto* ancestor_sheet = owner_rule->parent_style_sheet();\n"
        "        owner_rule = ancestor_sheet ? ancestor_sheet->owner_rule() : nullptr;\n"
        "    }\n\n"
    )
    source = source.replace(marker, bounded + marker, 1)
    mime_block = '''            auto content_type = "text/css"sv;

            // 3. If content type is not "text/css", return.
            if (content_type != "text/css"sv) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Rejecting loaded style sheet; content type isn't text/css; is: '{}'", content_type);
                return;
            }'''
    assert source.count(mime_block) == 1, "upstream CSS import MIME handling changed"
    checked_mime = '''            auto extracted_mime_type = Fetch::Infrastructure::extract_mime_type(response->header_list());
            bool content_type_is_css = extracted_mime_type.has_value() && extracted_mime_type->essence() == "text/css"sv;
            if (!content_type_is_css && strong_this->m_document->in_quirks_mode() && !response->is_cors_cross_origin())
                content_type_is_css = true;
            if (!content_type_is_css) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Rejecting loaded style sheet; response is not text/css");
                strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);
                return;
            }'''
    source = source.replace(mime_block, checked_mime, 1)
    charset_block = '''            if (auto extracted_mime_type = Fetch::Infrastructure::extract_mime_type(response->header_list()); extracted_mime_type.has_value()) {
                if (auto charset = extracted_mime_type->parameters().get("charset"sv); charset.has_value())
                    mime_type_charset = charset.value();
            }'''
    assert source.count(charset_block) == 1, "upstream CSS import charset handling changed"
    source = source.replace(charset_block, '''            if (extracted_mime_type.has_value()) {
                if (auto charset = extracted_mime_type->parameters().get("charset"sv); charset.has_value())
                    mime_type_charset = charset.value();
            }''', 1)
    decode_error = '''            if (decoded_or_error.is_error()) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Failed to decode CSS file: {}", url);
                return;
            }'''
    assert source.count(decode_error) == 1, "upstream CSS import decoder handling changed"
    source = source.replace(decode_error, '''            if (decoded_or_error.is_error()) {
                dbgln_if(CSS_LOADER_DEBUG, "CSSImportRule: Failed to decode CSS file: {}", url);
                strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);
                return;
            }''', 1)
    decoded_marker = "            auto decoded = decoded_or_error.release_value();"
    assert source.count(decoded_marker) == 1, "upstream CSS import decoded value changed"
    source = source.replace(decoded_marker, decoded_marker + '''
            if (!NativeLinks::reserve_stylesheet_source(*strong_this->m_document,
                    max(byte_stream->bytes().size(), decoded.bytes_as_string_view().length()), url.scheme() == "https"sv)) {
                strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);
                return;
            }''', 1)
    decode_marker = "            auto decoded_or_error = "
    assert source.count(decode_marker) == 1, "upstream CSS import decoder changed"
    source = source.replace(decode_marker, '''            if (byte_stream->bytes().size() > NativeResourceLimits::stylesheet_bytes(url.scheme() == "https"sv)) {
                strong_this->set_loading_state(CSSStyleSheet::LoadingState::Error);
                return;
            }
'''+decode_marker, 1)
    return '#include "linked_resource_limits.h"\n' + source
