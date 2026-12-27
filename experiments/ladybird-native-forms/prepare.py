#!/usr/bin/env python3
"""Isolated native DOM events and text-only form controls; no external authority."""
import sys
import hashlib,json,shutil,importlib.util,sys,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-input';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-forms'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
    m=json.loads((BASE/'build.json').read_text())
    for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):assert not m[k]
    for group in ('inputs','port_sources'):
        for p,h in m[group].items():assert sha(resolve_pinned_tool(Path(p),h))==h,p
    for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
    return m
def main():
    validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
    STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
    for name in ('source','generated'):
        if not (STAGE/name).exists():shutil.copytree(BASE/name,STAGE/name)
    shutil.copytree(LAYOUT/'profile',STAGE/'profile',dirs_exist_ok=True)
    shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)
    shutil.copyfile(BASE/'input_handoff.h',STAGE/'input_handoff.h')
    spec=importlib.util.spec_from_file_location('forms_generate',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
    g.PROFILES.pop('DOM/EventTarget')
    listener_idl=STAGE/'source/Libraries/LibWeb/DOM/EventTarget.idl'
    listener_idl.write_text(listener_idl.read_text().replace('    AbortSignal signal;','    // AbortSignal is not exposed by this native profile.'))
    g.PROFILES['DOM/Document']+=' readonly attribute Element? activeElement;'
    g.PROFILES['HTML/HTMLAnchorElement']='attribute USVString href;'
    g.PROFILES['HTML/HTMLInputElement']='attribute Utf16DOMString value; [Reflect] attribute boolean disabled; [Reflect] attribute boolean readOnly; readonly attribute HTMLFormElement? form;'
    g.PROFILES['HTML/HTMLButtonElement']='[Reflect] attribute boolean disabled; [ImplementedAs=type_for_bindings] attribute DOMString type; readonly attribute HTMLFormElement? form;'
    g.PROFILES['HTML/HTMLFormElement']='undefined reset();'
    g.STAGE=STAGE;g.HERE=HERE;g.main()
    sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
    from extend import patch
    from adapt import function
    web=STAGE/'source/Libraries/LibWeb';profile=STAGE/'profile'
    # Restore actual upstream event dispatch. User-activation notification requires
    # a Window; this realm is deliberately a native Object, not a fake Window.
    events=(web/'DOM/EventTarget.cpp').read_text()
    events=patch(events,'bool EventTarget::dispatch_event(Event& event)','return EventDispatcher::dispatch(*this,event);')
    events=events.replace('        if (add_event_listener_options.signal)\n            signal = add_event_listener_options.signal;','        // AbortSignal is not exposed by the native binding profile.')
    events=events.replace('    if (listener.signal && listener.signal->aborted())\n        return;','    VERIFY(!listener.signal);')
    start=events.index('    if (listener.signal) {',events.index('void EventTarget::add_an_event_listener('));end=events.index('\n    }',start)+6
    events=events[:start]+'    VERIFY(!listener.signal); // No AbortSignal service.'+events[end:]
    events=patch(events,'static void invalidate_compositor_wheel_event_listener_state(', 'VERIFY(!is_blocking_wheel_event_listener(listener)); // Native host has no compositor wheel-listener optimisation.')
    (profile/'EventTarget.cpp').write_text(events)
    # Real dispatcher propagation/listener/default-action algorithms, with native
    # exception reporting for our real non-Window global.
    dispatcher=(web/'DOM/EventDispatcher.cpp').read_text()
    dispatcher=dispatcher.replace('auto& window_or_worker = as<HTML::WindowOrWorkerGlobalScopeMixin>(global);\n            window_or_worker.report_an_exception(result.release_error().value());','printf("FORMS|HANDLER-EXCEPTION\\n");\n            (void)result.release_error();')
    start=dispatcher.index('        if (is<HTML::Window>(global)) {');end=dispatcher.index('\n        // 9.',start)
    dispatcher=dispatcher[:start]+'        VERIFY(!is<HTML::Window>(global)); // Real native Object global, not Window.\n'+dispatcher[end:]
    start=dispatcher.index('        if (is<HTML::Window>(global)) {');end=dispatcher.index('\n        // 14.',start)
    dispatcher=dispatcher[:start]+'        VERIFY(!is<HTML::Window>(global));\n'+dispatcher[end:]
    dispatcher=dispatcher.replace('VERIFY(is<HTML::HTMLSlotElement>(parent));','VERIFY_NOT_REACHED(); // Shadow slots are not exposed by the native DOM profile.')
    (profile/'EventDispatcher.cpp').write_text(dispatcher)
    event=(web/'DOM/Event.cpp').read_text()
    event=patch(event,'GC::Ptr<EventTarget> Event::current_target_for_bindings() const','VERIFY(!as_if<HTML::Window>(m_current_target.ptr()));return m_current_target;')
    (profile/'Event.cpp').write_text(event)
    # Retain the navigation-capable Document methods introduced by the input
    # predecessor, then layer the real form focus/active-element behavior on
    # top. Starting again from layout's headless Document would restore its
    # no-Navigable assertion and make reload/local links abort.
    document=(BASE/'profile/Document.cpp').read_text()
    document=patch(document,'void Document::set_focused_area(','''if(m_focused_area==node)return;
if(auto* old=as_if<Element>(m_focused_area.ptr()))old->did_lose_focus();
m_focused_area=node;auto* next=as_if<Element>(node.ptr());
if(next)next->did_receive_focus();set_active_element(next);
set_needs_style_update(true);set_needs_repaint(); // Native host dispatches focus events and scrolls.''')
    document=patch(document,'GC::Ptr<DOM::Position> Document::cursor_position() const','VERIFY(!focused_area() || is<HTML::HTMLInputElement>(focused_area().ptr()) || is<HTML::HTMLButtonElement>(focused_area().ptr()));return nullptr; // Native widget has no DOM shadow-text cursor.')
    (profile/'Document.cpp').write_text('#include <LibWeb/HTML/HTMLButtonElement.h>\n'+document)
    html=(LAYOUT/'profile/HTMLElement.cpp').read_text()
    html=patch(html,'void HTMLElement::attribute_changed(','''Base::attribute_changed(name,old_value,value,namespace_);
if(is_form_associated_element()){form_node_attribute_changed(name,value);form_associated_element_attribute_changed(name,old_value,value,namespace_);}''')
    html=patch(html,'void HTMLElement::inserted()', 'Base::inserted();if(is_form_associated_element()){form_node_was_inserted();form_associated_element_was_inserted();}')
    html=patch(html,'void HTMLElement::removed_from(', 'VERIFY(m_popover_visibility_state==PopoverVisibilityState::Hidden);Base::removed_from(is_subtree_root,old_ancestor,old_root);if(is_form_associated_element()){form_node_was_removed();form_associated_element_was_removed(old_ancestor);}')
    html=patch(html,'void HTMLElement::moved_from(', 'Base::moved_from(is_subtree_root,old_ancestor);if(is_form_associated_element()){form_node_was_moved();form_associated_element_was_moved(old_ancestor);}')
    for signature in ('void HTMLElement::did_receive_focus()', 'void HTMLElement::did_lose_focus()'):
        html=patch(html,signature,'// Native host renders focus feedback; no contenteditable or popover service.\nVERIFY(!is_content_editable());')
    (profile/'HTMLElement.cpp').write_text(html)
    factory=(BASE/'profile/ElementFactory.cpp').read_text()
    for name,tag in [('HTMLInputElement','input'),('HTMLButtonElement','button'),('HTMLFormElement','form')]:
        factory='#include <LibWeb/HTML/'+name+'.h>\n'+factory
        needle='    if(NativeLayout::real_elements_enabled()) {'
        factory=factory.replace(needle,needle+'\n        if(local=="'+tag+'"sv)return document.realm().create<HTML::'+name+'>(document,move(name));')
    (profile/'ElementFactory.cpp').write_text(factory)
    # Only text controls are admitted. Preserve genuine cells, fields, bindings,
    # lifetime and value algorithms; native widgets paint without a shadow tree.
    text=(web/'HTML/HTMLInputElement.cpp').read_text()
    policies={
      'void HTMLInputElement::form_associated_element_was_inserted()':'VERIFY(type_state()==TypeAttributeState::Text);FormAssociatedElement::form_associated_element_was_inserted();',
      'void HTMLInputElement::form_associated_element_attribute_changed(':'VERIFY(!get_attribute(HTML::AttributeNames::type).has_value() || get_attribute_value(HTML::AttributeNames::type)=="text"sv);FormAssociatedElement::form_associated_element_attribute_changed(name,old_value,value,namespace_);if(name==HTML::AttributeNames::value && !m_dirty_value)m_value=value_sanitization_algorithm(Utf16String::from_utf8(value.value_or(String{})));',
      'void HTMLInputElement::computed_properties_changed()':'VERIFY(type_state()==TypeAttributeState::Text);',
      'GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(':'VERIFY(type_state()==TypeAttributeState::Text);return Element::create_layout_node_for_display_type(document(),style->display(),style,this);',
      'void HTMLInputElement::create_shadow_tree_if_needed()':'VERIFY(type_state()==TypeAttributeState::Text); // Native text widgets keep their value in the real input element, without an internal editable shadow tree.',
      'void HTMLInputElement::update_shadow_tree()':'VERIFY(type_state()==TypeAttributeState::Text); // No shadow editor is exposed by this native text-control profile.',
      'void HTMLInputElement::did_receive_focus()':'VERIFY(type_state()==TypeAttributeState::Text);',
      'void HTMLInputElement::did_lose_focus()':'VERIFY(type_state()==TypeAttributeState::Text);',
      'Utf16String HTMLInputElement::value() const':'VERIFY(type_state()==TypeAttributeState::Text);return m_value;',
      'Utf16String HTMLInputElement::value_sanitization_algorithm(':'VERIFY(type_state()==TypeAttributeState::Text);return Infra::strip_newlines(value);',
      'bool HTMLInputElement::has_activation_behavior() const':'VERIFY(type_state()==TypeAttributeState::Text);return false; // Text field has no picker, checkbox or submit activation.',
      'bool HTMLInputElement::is_focusable() const':'return enabled() && meets_focusable_area_rendering_requirements();',
      'bool HTMLInputElement::is_button() const':function(text,'bool HTMLInputElement::is_button() const').split('{',1)[1].rsplit('}',1)[0],
      'bool HTMLInputElement::is_submit_button() const':function(text,'bool HTMLInputElement::is_submit_button() const').split('{',1)[1].rsplit('}',1)[0],
      'void HTMLInputElement::reset_algorithm()':'VERIFY(type_state()==TypeAttributeState::Text);m_dirty_value=false;m_value=value_sanitization_algorithm(Utf16String::from_utf8(default_value()));',
      'bool HTMLInputElement::suffering_from_being_missing() const':'VERIFY(type_state()==TypeAttributeState::Text);return has_attribute(HTML::AttributeNames::required)&&m_value.is_empty();',
      'bool HTMLInputElement::suffering_from_a_type_mismatch() const':'VERIFY(type_state()==TypeAttributeState::Text);return false;',
      'bool HTMLInputElement::suffering_from_an_underflow() const':'VERIFY(type_state()==TypeAttributeState::Text);return false;',
      'bool HTMLInputElement::suffering_from_an_overflow() const':'VERIFY(type_state()==TypeAttributeState::Text);return false;',
      'bool HTMLInputElement::suffering_from_a_step_mismatch() const':'VERIFY(type_state()==TypeAttributeState::Text);return false;',
      'bool HTMLInputElement::suffering_from_bad_input() const':'VERIFY(type_state()==TypeAttributeState::Text);return false;',
    }
    pattern=function(text,'bool HTMLInputElement::suffering_from_a_pattern_mismatch() const')
    policies['bool HTMLInputElement::suffering_from_a_pattern_mismatch() const']='VERIFY(type_state()==TypeAttributeState::Text);\n'+pattern[pattern.index('{')+1:pattern.rindex('}')]
    sanitiser=function(text,'Utf16String HTMLInputElement::value_sanitization_algorithm(')
    policies['Utf16String HTMLInputElement::value_sanitization_algorithm(']='VERIFY(type_state()==TypeAttributeState::Text);\n'+sanitiser[sanitiser.index('    auto strip_newlines ='):sanitiser.index('    auto strip_newlines_and_trim')]+ 'return strip_newlines();'
    # Keep core text algorithms. Every unprovided specialised control service is
    # an explicit denial, never a fabricated successful result.
    keep=('HTMLInputElement::HTMLInputElement(', 'HTMLInputElement::~HTMLInputElement()', 'void HTMLInputElement::initialize(', 'void HTMLInputElement::visit_edges(', 'WebIDL::ExceptionOr<void> HTMLInputElement::set_value(', 'Utf16String HTMLInputElement::value_sanitization_algorithm(', 'HTMLInputElement::ValueAttributeMode HTMLInputElement::value_attribute_mode_for_type_state(', 'HTMLInputElement::ValueAttributeMode HTMLInputElement::value_attribute_mode()', 'StringView HTMLInputElement::type() const', 'HTMLInputElement::TypeAttributeState HTMLInputElement::parse_type_attribute(', 'bool HTMLInputElement::is_mutable() const', 'bool HTMLInputElement::can_have_text_editing_cursor() const', 'i32 HTMLInputElement::default_tab_index_value() const', 'bool HTMLInputElement::is_allowed_to_be_readonly() const', 'bool HTMLInputElement::uses_button_layout() const', 'bool HTMLInputElement::is_single_line() const', 'void HTMLInputElement::adjust_computed_style(')
    for match in reversed(list(re.finditer(r'^[^\n;{}]*HTMLInputElement::[~\w]+\([^;{}]*?\)\s*(?:const\s*)?\n\{',text,re.M))):
        signature=match.group(0)[:-1].strip()
        if any(signature.startswith(k) for k in keep) and not any(signature.startswith(k) for k in policies):continue
        body=next((body for key,body in policies.items() if signature.startswith(key)), 'printf("FORMS|DENY|specialised-input-service\\n");VERIFY_NOT_REACHED();')
        text=patch(text,signature,body)
    (profile/'HTMLInputElement.cpp').write_text(text)
    form=(web/'HTML/HTMLFormElement.cpp').read_text()
    # Local submit is cancelable; absent cancellation the unavailable navigation
    # service is rejected. No form values can escape this fixture.
    form=patch(form,'WebIDL::ExceptionOr<void> HTMLFormElement::submit_form(','''Bindings::SubmitEventInit init;init.bubbles=true;init.cancelable=true;init.submitter=submitter;
auto event=SubmitEvent::create(realm(),EventNames::submit,init);
if(!dispatch_event(*event))return {};
printf("FORMS|SUBMISSION-BLOCKED|no-network\\n");return {};''')
    # Form named/indexed collections are not part of this profile.
    ctor=function(form,'HTMLFormElement::HTMLFormElement(')
    form=form.replace(ctor,ctor[:ctor.index('{')]+'{ }')
    for signature in ('Optional<JS::Value> HTMLFormElement::item_value(', 'JS::Value HTMLFormElement::named_item_value(', 'bool HTMLFormElement::is_supported_property_name(', 'Vector<FlyString> HTMLFormElement::supported_property_names()'):
        form=patch(form,signature,'printf("FORMS|DENY|form-named-collection\\n");VERIFY_NOT_REACHED();')
    for signature in ('JS::ThrowCompletionOr<Optional<JS::PropertyDescriptor>> HTMLFormElement::internal_get_own_property(',):
        if signature in form:form=patch(form,signature,'return Base::internal_get_own_property(property_key);')
    (profile/'HTMLFormElement.cpp').write_text(form)
    button=(web/'HTML/HTMLButtonElement.cpp').read_text()
    activation=function(button,'void HTMLButtonElement::activation_behavior(')
    native=activation[:activation.index('    // 4. Let target')]+'''    VERIFY(!has_attribute(AttributeNames::command) && !has_attribute(AttributeNames::commandfor) && !has_attribute(AttributeNames::popovertarget));
}'''
    button=button.replace(activation,native)
    button=patch(button,'void HTMLButtonElement::form_associated_element_attribute_changed(', 'VERIFY(name!=AttributeNames::popovertarget && name!=AttributeNames::popovertargetaction);FormAssociatedElement::form_associated_element_attribute_changed(name,{},value,namespace_);')
    (profile/'HTMLButtonElement.cpp').write_text(button)
    associated=(web/'HTML/FormAssociatedElement.cpp').read_text()
    associated=patch(associated,'bool FormAssociatedElement::enabled() const','''auto const& element=form_associated_element_to_html_element();
VERIFY(is<HTMLInputElement>(element)||is<HTMLButtonElement>(element));
for(auto parent=element.parent_element();parent;parent=parent->parent_element())VERIFY(parent->local_name()!="fieldset"sv);
return !element.has_attribute(HTML::AttributeNames::disabled);''')
    for match in reversed(list(re.finditer(r'^[^\n;{}]*FormAssociatedTextControlElement::[~\w]+\([^;{}]*?\)\s*(?:const\s*)?\n\{',associated,re.M))):
        signature=match.group(0)[:-1].strip()
        if '::relevant_value_was_changed(' in signature or '::as_cell(' in signature:continue
        associated=patch(associated,signature,'printf("FORMS|DENY|shadow-text-selection-service\\n");VERIFY_NOT_REACHED();')
    (profile/'FormAssociatedElement.cpp').write_text(associated)
    def extract(name,namespace,signatures):
        original=(web/name).read_text()
        return original[:original.index('namespace '+namespace)]+ 'namespace '+namespace+' {\n'+'\n'.join(function(original,s) for s in signatures)+'\n}\n'
    resources=extract('HTML/PopoverTargetAttributes.cpp','Web::HTML',['void PopoverTargetAttributes::visit_edges('])
    resources+=extract('DOM/Utils.cpp','Web::DOM',['EventTarget* retarget('])
    resources+=extract('HTML/UserNavigationInvolvement.cpp','Web::HTML',['UserNavigationInvolvement user_navigation_involvement('])
    (profile/'FormResources.cpp').write_text(resources)
    formatting=(LAYOUT/'profile/FormattingContext.cpp').read_text()
    formatting=patch(formatting,'static Optional<CSS::SizeWithAspectRatio> appearance_none_text_input_auto_content_box_size(', 'return {}; // Native text widget uses explicit CSS dimensions.')
    (profile/'FormattingContext.cpp').write_text(formatting)
    tree=(LAYOUT/'profile/TreeBuilder.cpp').read_text()
    tree=patch(tree,'void TreeBuilder::wrap_in_button_layout_tree_if_needed(', 'if(auto* element=as_if<HTML::HTMLElement>(dom_node);element && element->uses_button_layout())VERIFY(is<HTML::HTMLButtonElement>(*element)); // Native button paints with explicit block CSS; no flex/anonymous widget wrapper.')
    tree='#include <LibWeb/HTML/HTMLButtonElement.h>\n'+tree
    (profile/'TreeBuilder.cpp').write_text(tree)
    print('PASS isolated native forms preparation')
if __name__=='__main__':main()
