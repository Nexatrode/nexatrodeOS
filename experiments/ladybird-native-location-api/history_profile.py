# SPDX-License-Identifier: BSD-2-Clause
"""Expose upstream History with the currently supported native operations."""
from adapt import function

def emit(source, stage):
    text = source.read_text()
    def replace(signature, body):
        nonlocal text
        original = function(text, signature)
        declaration = original[:original.index('{')].rstrip()
        text = text.replace(original, declaration + "\n{\n" + body + "\n}")

    replace('WebIDL::ExceptionOr<u64> History::length() const', r'''
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot perform length on a document that isn't fully active."_utf16);
    return NativeFragments::history_length();
''')
    replace('WebIDL::ExceptionOr<void> History::delta_traverse(', r'''
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot perform go on a document that isn't fully active."_utf16);
    NativeFragments::history_go(document, delta);
    return {};
''')
    replace('WebIDL::ExceptionOr<JS::Value> History::state() const', r'''
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot perform state on a document that isn't fully active."_utf16);
    return NativeFragments::history_state(realm());
''')
    replace('WebIDL::ExceptionOr<void> History::shared_history_push_replace_state(', r'''
    auto& vm = this->vm();
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot perform pushState or replaceState on a document that isn't fully active."_utf16);

    // Serialize before mutating native history. An uncloneable value must not
    // partially change the URL, stack, or current entry state.
    auto serialized_data = TRY(NativeFragments::serialize_history_state(vm, data));
    auto new_url = document.url();
    if (url.has_value() && !url->is_empty()) {
        auto url_input = url->to_byte_string();
        auto parsed_url = URL::Parser::basic_parse(url_input.view(), document.url());
        if (!parsed_url.has_value())
            return WebIDL::SecurityError::create(realm(), "Cannot pushState or replaceState to incompatible URL"_utf16);
        new_url = parsed_url.release_value();
        if (!can_have_its_url_rewritten(document, new_url))
            return WebIDL::SecurityError::create(realm(), "Cannot pushState or replaceState to incompatible URL"_utf16);
    }
    auto serialized_url = new_url.serialize();
    if (serialized_url.bytes_as_string_view().length() >= 2048)
        return WebIDL::NotSupportedError::create(realm(), "Native URL limit exceeded"_utf16);
    return NativeFragments::history_push_replace(document, new_url, move(serialized_data), history_handling == HistoryHandlingBehavior::Replace);
''')
    replace('WebIDL::ExceptionOr<Bindings::ScrollRestoration> History::scroll_restoration() const', r'''
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot obtain scroll restoration mode for a document that isn't fully active."_utf16);
    return NativeFragments::history_auto_scroll_restoration() ? Bindings::ScrollRestoration::Auto : Bindings::ScrollRestoration::Manual;
''')
    replace('WebIDL::ExceptionOr<void> History::set_scroll_restoration(', r'''
    auto& document = as<Window>(relevant_global_object(*this)).associated_document();
    if (!document.is_fully_active())
        return WebIDL::SecurityError::create(realm(), "Cannot set scroll restoration mode for a document that isn't fully active."_utf16);
    NativeFragments::set_history_auto_scroll_restoration(scroll_restoration == Bindings::ScrollRestoration::Auto);
    return {};
''')
    return '#include "fragment.h"\n#include <LibURL/Parser.h>\n' + text
