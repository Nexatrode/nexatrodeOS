// Candidate implementations for TreeHost callbacks not present in the current
// HTMLParser.cpp helper set. Include inside Web::HTML after the node/parser FFI
// accessors are available. These functions are not part of the pinned build.

extern "C" bool ladybird_html_parser_document_is_iframe_srcdoc_document(void* parser)
{
    auto const& document = parser_from_html_parser_ffi(parser).document();
    return url_matches_about_srcdoc(document.url());
}

extern "C" bool ladybird_html_parser_element_cannot_be_inserted(size_t target_parent, size_t element)
{
    auto& parent = node_from_html_parser_ffi(target_parent);
    auto& child = node_from_html_parser_ffi(element);
    if (child.parent() || child.is_host_including_inclusive_ancestor_of(parent))
        return true;
    return parent.is_document() && as<DOM::Document>(parent).document_element();
}

extern "C" size_t ladybird_html_parser_node_index(size_t node)
{
    auto& child = node_from_html_parser_ffi(node);
    auto* parent = child.parent();
    if (!parent)
        return 0;
    auto children = parent->children_as_vector();
    for (size_t index = 0; index < children.size(); ++index) {
        if (children[index].ptr() == &child)
            return index;
    }
    return children.size();
}

extern "C" void ladybird_html_parser_reinsert_last_node(size_t parent, size_t offset, size_t last_node)
{
    auto& parent_node = node_from_html_parser_ffi(parent);
    auto& child_node = node_from_html_parser_ffi(last_node);
    auto children = parent_node.children_as_vector();
    if (offset >= children.size()) {
        MUST(parent_node.append_child(child_node));
        return;
    }
    parent_node.insert_before(child_node, children[offset].ptr(), false);
}

extern "C" bool ladybird_html_parser_is_shadow_host(size_t node)
{
    auto* element = as_if<DOM::Element>(node_from_html_parser_ffi(node));
    return element && element->is_shadow_host();
}

extern "C" size_t ladybird_html_parser_child_at_index(size_t parent, size_t index)
{
    auto children = node_from_html_parser_ffi(parent).children_as_vector();
    return index < children.size() ? reinterpret_cast<size_t>(children[index].ptr()) : 0;
}

extern "C" u32 ladybird_html_parser_declarative_shadow_root_attributes(size_t element)
{
    auto const& template_element = as<HTMLTemplateElement>(node_from_html_parser_ffi(element));
    u32 flags = 0;
    if (template_element.get_attribute_value(HTML::AttributeNames::shadowrootmode) == "open"sv)
        flags |= 1; // SHADOW_ROOT_MODE_OPEN
    if (template_element.get_attribute_value(HTML::AttributeNames::shadowrootmode) == "closed"sv)
        flags |= 1 << 1; // SHADOW_ROOT_MODE_CLOSED
    if (template_element.has_attribute(HTML::AttributeNames::shadowrootdelegatesfocus))
        flags |= 1 << 2;
    if (template_element.has_attribute(HTML::AttributeNames::shadowrootserializable))
        flags |= 1 << 3;
    if (template_element.get_attribute_value(HTML::AttributeNames::shadowrootslotassignment) == "manual"sv)
        flags |= 1 << 4;
    if (template_element.has_attribute(HTML::AttributeNames::shadowrootclonable))
        flags |= 1 << 5;
    if (template_element.has_attribute(HTML::AttributeNames::shadowrootcustomelementregistry))
        flags |= 1 << 6;
    return flags;
}

extern "C" void ladybird_html_parser_set_script_text_from_parser(size_t element)
{
    if (auto* script = as_if<HTML::HTMLScriptElement>(node_from_html_parser_ffi(element)))
        script->set_string_text(script->child_text_content());
}

// The C++ HTMLParser API in this source snapshot has no Sanitizer configuration
// to pass to tree construction. The Rust tree builder only calls this when its
// own sanitizing flag is enabled, which currently has no C++ entry point. Keep
// non-sanitizing parser behavior explicit; wire a real Sanitizer policy before
// exposing parser sanitization through this callback.
extern "C" u8 ladybird_html_parser_sanitizer_action(void*, size_t)
{
    return 0; // SanitizerAction::Keep when no parser sanitizer is configured.
}
