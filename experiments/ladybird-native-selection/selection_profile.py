# SPDX-License-Identifier: BSD-2-Clause
"""Restore genuine upstream range algorithms over the native TextInputBox host."""
import importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
CONTROLS=ROOT/'experiments/ladybird-native-controls';BASE=ROOT/'build/ladybird-native-controls'
for path in (CONTROLS,ROOT/'experiments/ladybird-native-flex',ROOT/'experiments/ladybird-native-inline-style',ROOT/'experiments/ladybird-native-history',ROOT/'experiments/ladybird-native-sites'):
 if str(path) not in sys.path:sys.path.append(str(path))
spec=importlib.util.spec_from_file_location('selection_controls_generator',CONTROLS/'controls_profile.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
extract=parent.extract;replace=parent.replace;sha=parent.sha;WEB=parent.WEB
ASSOCIATED=ROOT/'build/ladybird-native-forms/profile/FormAssociatedElement.cpp';UPSTREAM_ASSOCIATED=WEB/'HTML/FormAssociatedElement.cpp'
INPUT=BASE/'HTMLInputElement.cpp';UPSTREAM_INPUT=WEB/'HTML/HTMLInputElement.cpp'
DISPATCH=WEB/'DOM/SelectionchangeEventDispatching.h'
FOCUS=WEB/'HTML/HTMLOrSVGOrMathMLElement.cpp'
RANGE_METHODS=(
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::select()',
 'Optional<WebIDL::UnsignedLong> FormAssociatedTextControlElement::selection_start_binding() const',
 'WebIDL::UnsignedLong FormAssociatedTextControlElement::selection_start() const',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_start_binding(',
 'Optional<WebIDL::UnsignedLong> FormAssociatedTextControlElement::selection_end_binding() const',
 'WebIDL::UnsignedLong FormAssociatedTextControlElement::selection_end() const',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_end_binding(',
 'Optional<String> FormAssociatedTextControlElement::selection_direction() const',
 'void FormAssociatedTextControlElement::set_selection_direction(',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_direction_binding(',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_range_text_binding(Utf16String const& replacement)',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_range_text_binding(Utf16String const& replacement,',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_range_text(',
 'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_range(',
 'void FormAssociatedTextControlElement::set_the_selection_range(',
)
INPUT_METHODS=tuple('bool HTMLInputElement::'+name for name in ('select_applies() const','selection_or_range_applies() const','selection_direction_applies() const','has_selectable_text() const','selection_or_range_applies_for_type_state('))
def associated_overlay(original):
 upstream=UPSTREAM_ASSOCIATED.read_text();text=original
 for signature in RANGE_METHODS:text=replace(text,signature,extract(upstream,signature))
 signature='void FormAssociatedTextControlElement::relevant_value_was_changed()'
 body=extract(upstream,signature);end=body.rindex('}')
 body=body[:end]+'''    // The native backend has no shadow text node to repair the collapsed
    // end after value shrink. Keep both stored endpoints within the value.
    if (m_selection_end > relevant_value_length)
        m_selection_end = relevant_value_length;
'''+body[end:]
 text=replace(text,signature,body)
 signature='void FormAssociatedTextControlElement::selection_was_changed('
 body=extract(upstream,signature);declaration=body[:body.index('{')]
 text=replace(text,signature,declaration+'''{
 auto& element=text_control_to_html_element();
 VERIFY(is<HTMLInputElement>(element));
 DOM::schedule_a_selectionchange_event(static_cast<HTMLInputElement&>(element),element.document());
 NativeSelection::changed(element);
}''')
 return '#include "selection_repaint.h"\n'+text
def dispatch_overlay(original):
 signature='void fire_a_selectionchange_event(T& target, Document& document)'
 body=extract(original,signature)
 marker='    // AD-HOC: When the selection changes, inform the UI to update the primary pasteboard.'
 assert body.count(marker)==1
 # This platform grants no primary-paste bridge. Preserve the actual queued
 # event algorithm, without linking a clipboard/visible-text backend for it.
 return replace(original,signature,body[:body.index(marker)]+'}')
def input_overlay(original):
 upstream=UPSTREAM_INPUT.read_text();text=original
 for signature in INPUT_METHODS:text=replace(text,signature,extract(upstream,signature))
 signature='WebIDL::ExceptionOr<void> HTMLInputElement::set_value(';body=extract(text,signature)
 marker='                set_the_selection_range(m_text_node->length(), m_text_node->length());';assert body.count(marker)==1;body=body.replace(marker,'')
 marker='            update_shadow_tree();';assert body.count(marker)==1
 body=body.replace(marker,'            set_the_selection_range(m_value.length_in_code_units(),m_value.length_in_code_units());\n'+marker)
 text=replace(text,signature,body)
 signature='void HTMLInputElement::update_shadow_tree()';body=extract(text,signature);marker='VERIFY(type_state()==TypeAttributeState::Text && !m_text_node && !shadow_root());';assert body.count(marker)==1
 text=replace(text,signature,body.replace(marker,marker+'\nNativeSelection::changed(*this);NativeSelection::value_changed(*this);'))
 signature='void HTMLInputElement::form_associated_element_attribute_changed(';body=extract(text,signature)
 marker='if(name==HTML::AttributeNames::value && !m_dirty_value)m_value=value_sanitization_algorithm(Utf16String::from_utf8(value.value_or(String{})));';assert body.count(marker)==1
 body=body.replace(marker,'''if(name==HTML::AttributeNames::value && !m_dirty_value){
 auto old_value=move(m_value);m_value=value_sanitization_algorithm(Utf16String::from_utf8(value.value_or(String{})));
 if(m_value!=old_value)relevant_value_was_changed();update_shadow_tree();
}''');text=replace(text,signature,body)
 signature='void HTMLInputElement::reset_algorithm()';body=extract(text,signature);marker='VERIFY(type_state()==TypeAttributeState::Text);m_dirty_value=false;m_value=value_sanitization_algorithm(Utf16String::from_utf8(default_value()));';assert body.count(marker)==1
 body=body.replace(marker,'''VERIFY(type_state()==TypeAttributeState::Text);m_dirty_value=false;
 auto old_value=move(m_value);m_value=value_sanitization_algorithm(Utf16String::from_utf8(default_value()));
 if(m_value!=old_value)relevant_value_was_changed();update_shadow_tree();''');text=replace(text,signature,body)
 return '#include "selection_repaint.h"\n'+text
def selection_idl():
 original=(WEB/'HTML/HTMLInputElement.idl').read_text();start=original.index('    undefined select();');end=original.index('\n\n',original.index('    undefined setSelectionRange(',start));return original[start:end]
def focus_overlay(original):
 text=original
 for marker,replacement in (
  ('run_focusing_steps(static_cast<ElementBase*>(this), nullptr, FocusTrigger::Script);','NativeFocus::request(*static_cast<ElementBase*>(this),false);'),
  ('run_unfocusing_steps(static_cast<ElementBase*>(this));','NativeFocus::request(*static_cast<ElementBase*>(this),true);')):
  assert text.count(marker)==1;text=text.replace(marker,replacement)
 return '#include "native_focus.h"\n'+text

def prepare(stage):
 record=parent.prepare(stage)
 spec=importlib.util.spec_from_file_location('selection_binding_generator',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.STAGE=stage;g.PROFILES=json.loads((stage/'binding-profile.json').read_text())['interfaces'];g.PROFILES['HTML/HTMLInputElement']+='\n'+selection_idl()
 mixin=(WEB/'HTML/HTMLOrSVGOrMathMLElement.idl').read_text()
 for method in ('    undefined focus();','    undefined blur();'):
  assert mixin.count(method)==1;g.PROFILES['HTML/HTMLElement']+='\n'+method
 g.main()
 outputs={stage/'HTMLInputElement.cpp':input_overlay(INPUT.read_text()),stage/'FormAssociatedElement.cpp':associated_overlay(ASSOCIATED.read_text()),stage/'HTMLOrSVGOrMathMLElement.cpp':focus_overlay(FOCUS.read_text()),stage/'overrides/LibWeb/DOM/SelectionchangeEventDispatching.h':dispatch_overlay(DISPATCH.read_text())}
 for path,text in outputs.items():path.parent.mkdir(parents=True,exist_ok=True);path.write_text(text)
 for group in ('inputs','outputs'):
  for name in record[group]:
   if Path(name).is_relative_to(stage):record[group][name]=sha(Path(name))
 for path in (Path(__file__),HERE/'selection_repaint.h',INPUT,ASSOCIATED,UPSTREAM_INPUT,UPSTREAM_ASSOCIATED,DISPATCH,FOCUS,HERE/'native_focus.h',WEB/'HTML/HTMLOrSVGOrMathMLElement.idl',WEB/'HTML/HTMLInputElement.idl'):record['inputs'][str(path)]=sha(path)
 for path in [*outputs,stage/'generated/LibWeb/Bindings/HTMLInputElement.cpp',stage/'binding-profile.json',*list((stage/'idl').rglob('*.idl'))]:record['outputs'][str(path)]=sha(path)
 (stage/'generated-inputs.json').write_text(json.dumps(record,indent=2)+'\n');return record
validate=parent.validate
