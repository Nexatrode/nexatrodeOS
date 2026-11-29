#!/usr/bin/env python3
"""Headless boundaries for DOM integration; keep mutation algorithms upstream."""
import json
from prepare import ROOT,STAGE
from adapt import function

def patch(text,signature,body):
    original=function(text,signature)
    return text.replace(original,signature+'\n{\n'+body+'\n}')
def main():
    profile=STAGE/'profile';doc=(profile/'Document.cpp').read_text()
    doc=patch(doc,'void Document::update_style()', 'if (navigable()) { printf("LIBWEB|DENY|headless-style-computation\\n");VERIFY_NOT_REACHED(); }')
    signature='WebIDL::ExceptionOr<Document::RegistryAndIs> Document::flatten_element_creation_options(Variant<String, Bindings::ElementCreationOptions> const& options) const'
    doc=patch(doc,signature,'''if ((options.has<String>() && !options.get<String>().is_empty()) || (options.has<Bindings::ElementCreationOptions>() && (options.get<Bindings::ElementCreationOptions>().is.has_value() || options.get<Bindings::ElementCreationOptions>().custom_element_registry.has_value())))
    return WebIDL::NotSupportedError::create(realm(),"Custom elements unavailable in the inert profile"_utf16);
return RegistryAndIs {nullptr,{}};''')
    # This factory never constructs form-associated controls. Keep actual ID-map
    # maintenance and assert the unsupported dependent-control list is empty.
    doc=doc.replace('    for (auto* form_associated_element : m_form_associated_elements_with_form_attribute)\n        form_associated_element->element_id_changed({});','    VERIFY(m_form_associated_elements_with_form_attribute.is_empty());')
    doc=doc.replace('    for (auto* form_associated_element : m_form_associated_elements_with_form_attribute)\n        form_associated_element->element_with_id_was_added_or_removed({});','    VERIFY(m_form_associated_elements_with_form_attribute.is_empty());')
    doc=patch(doc,'bool Document::layout_is_up_to_date() const','VERIFY(!navigable());return true;')
    (profile/'Document.cpp').write_text(doc)
    el=(STAGE/'source/Libraries/LibWeb/DOM/Element.cpp').read_text()
    el=patch(el,'bool Element::is_focusable() const','if (document().navigable()) { printf("LIBWEB|DENY|headless-focus\\n");VERIFY_NOT_REACHED(); } return false;')
    el=patch(el,'bool Element::exclude_from_accessibility_tree() const','if (layout_node()) { printf("LIBWEB|DENY|headless-accessibility-layout\\n");VERIFY_NOT_REACHED(); } return true;')
    el=patch(el,'bool Element::include_in_accessibility_tree() const','if (layout_node()) { printf("LIBWEB|DENY|headless-accessibility-layout\\n");VERIFY_NOT_REACHED(); } return false;')
    sig='void Element::attribute_changed(FlyString const& local_name, Optional<String> const& old_value, Optional<String> const& value, Optional<FlyString> const& namespace_)'
    original=function(el,sig)
    begin=original.index('    auto value_or_empty = value.value_or(String {});')
    end=original.index(' else if (local_name == HTML::AttributeNames::style)',begin)
    body='if(namespace_.has_value()){printf("LIBWEB|DENY|attribute-namespace-unported\\n");VERIFY_NOT_REACHED();}\n'+original[begin:end]+'\n'
    body+='if(local_name==HTML::AttributeNames::style){printf("LIBWEB|DENY|style-attributes-unported\\n");VERIFY_NOT_REACHED();}\n'
    el=patch(el,sig,body)
    (profile/'Element.cpp').write_text(el)
    el=patch(el,'GC::Ptr<Layout::Node> Element::create_layout_node(GC::Ref<CSS::ComputedProperties> style)','printf("LIBWEB|DENY|headless-element-layout\\n");VERIFY_NOT_REACHED();')
    el=patch(el,'void Element::play_or_cancel_animations_after_display_property_change()','VERIFY(!has_css_defined_animations());')
    el=patch(el,'void Element::maybe_invalidate_ordinals_for_list_owner(Optional<Element*> skip_node)','VERIFY(!m_computed_properties && !unsafe_layout_node());')
    el=patch(el,'void Element::exit_fullscreen_on_element_removal()','for_each_in_inclusive_subtree_of_type<Element>([](Element& element){VERIFY(!element.is_fullscreen_element());return TraversalDecision::Continue;});')
    el=patch(el,'static void invalidate_content_blocker_style_if_needed(Element& element)','VERIFY(!element.document().navigable());')
    el=patch(el,'void Element::removed_from(IsSubtreeRoot is_subtree_root, Node* old_ancestor, Node& old_root)','''VERIFY(!m_computed_properties && !old_root.is_shadow_root());
Base::removed_from(is_subtree_root,old_ancestor,old_root);
if(old_root.is_connected()) {
    if(m_id.has_value())document().element_with_id_was_removed({},*this);
    if(m_name.has_value())document().element_with_name_was_removed({},*this);
}
play_or_cancel_animations_after_display_property_change();exit_fullscreen_on_element_removal();''')
    (profile/'Element.cpp').write_text(el)
    node=(STAGE/'source/Libraries/LibWeb/DOM/Node.cpp').read_text()
    node=patch(node,'void Node::set_needs_layout_update(SetNeedsLayoutReason reason)','VERIFY(!unsafe_layout_node());')
    (profile/'Node.cpp').write_text(node)
    data=(STAGE/'source/Libraries/LibWeb/DOM/CharacterData.cpp').read_text()
    sig='WebIDL::ExceptionOr<void> CharacterData::replace_data(size_t offset, size_t count, Utf16View const& data)'
    original=function(data,sig)
    begin=original.index('    // NB: Called during DOM text mutation, layout is stale.')
    end=original.index('    document().bump_character_data_version();',begin)
    adapted=original[:begin]+'    VERIFY(!unsafe_layout_node());\n'+original[end:]
    adapted=adapted.replace('    CSS::Invalidation::invalidate_style_after_text_directionality_change(*this);','    invalidate_style(StyleInvalidationReason::NodeSetTextContent);')
    data=data.replace(original,adapted);(profile/'CharacterData.cpp').write_text(data)
    ranges=(STAGE/'source/Libraries/LibWeb/DOM/Range.cpp').read_text()
    ranges=patch(ranges,'void Range::update_associated_selection()','VERIFY(!m_associated_selection && !m_start_container->document().unsafe_paintable());')
    (profile/'Range.cpp').write_text(ranges)
    env=(profile/'Environments.cpp').read_text()
    original=(STAGE/'source/Libraries/LibWeb/HTML/Scripting/Environments.cpp').read_text()
    extra=['JS::Realm& incumbent_realm()', 'EnvironmentSettingsObject& incumbent_settings_object()', 'EnvironmentSettingsObject& relevant_settings_object(DOM::Node const& node)']
    env+='\nnamespace Web::HTML {\n'+'\n'.join(function(original,f) for f in extra)+'\n}\n'
    (profile/'Environments.cpp').write_text(env)
    abstract=(STAGE/'source/Libraries/LibWeb/WebIDL/AbstractOperations.cpp').read_text()
    original='''            auto& window_or_worker = as<HTML::WindowOrWorkerGlobalScopeMixin>(relevant_realm.global_object());
            window_or_worker.report_an_exception(completion.release_value());'''
    assert original in abstract
    abstract=abstract.replace(original,'            printf("LIBWEB|DENY|callback-reporting-unprovided\\n");VERIFY_NOT_REACHED();')
    (profile/'AbstractOperations.cpp').write_text(abstract)
    loop=(profile/'HTMLLoop.cpp').read_text()
    source=(STAGE/'source/Libraries/LibWeb/HTML/EventLoop/EventLoop.cpp').read_text()
    loop+='\nnamespace Web::HTML {\n'+function(source,'void queue_a_microtask(')+'\n}\n'
    (profile/'HTMLLoop.cpp').write_text(loop)

    node=patch(node,'bool Node::is_scripting_disabled() const','VERIFY(!document().browsing_context());return true;')
    node=patch(node,'void Node::update_inside_blocking_wheel_event_handler_state()','''VERIFY(!has_blocking_wheel_event_listener());
m_inside_blocking_wheel_event_handler=false;
if(auto* parent=parent_or_shadow_host_node())m_inside_blocking_wheel_event_handler=parent->inside_blocking_wheel_event_handler();''')
    node=patch(node,'void Node::update_inside_blocking_wheel_event_handler_state_for_subtree()','for_each_in_inclusive_subtree([](Node& node){VERIFY(!node.is_shadow_root());node.update_inside_blocking_wheel_event_handler_state();return TraversalDecision::Continue;});')
    node=patch(node,'void Node::set_needs_layout_tree_update(bool value, SetNeedsLayoutTreeUpdateReason reason)','''VERIFY(!unsafe_layout_node() && !is_shadow_root());
m_needs_layout_tree_update=value;
if(value) for(auto* ancestor=parent();ancestor;ancestor=ancestor->parent())ancestor->m_child_needs_layout_tree_update=true;''')
    old='''        if (unsafe_layout_node() && unsafe_layout_node()->display().is_contents() && parent_element()) {
            parent_element()->set_needs_layout_tree_update(true, SetNeedsLayoutTreeUpdateReason::NodeInsertBeforeWithDisplayContents);
        }'''
    assert old in node;node=node.replace(old,'        VERIFY(!unsafe_layout_node());')
    (profile/'Node.cpp').write_text(node)
if __name__=='__main__':main()
