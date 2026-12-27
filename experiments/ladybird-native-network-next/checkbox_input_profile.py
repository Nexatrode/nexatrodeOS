#!/usr/bin/env python3
"""Bounded checkbox support on the native text/search/hidden input profile."""
from hidden_input_profile import adapt as hidden

def adapt(source):
 s=hidden(source)
 def once(old,new):
  nonlocal s
  assert s.count(old)==1,old
  s=s.replace(old,new,1)
 def body(signature, replacement):
  nonlocal s
  assert s.count(signature)==1,signature
  start=s.index('{',s.index(signature));depth=1;i=start+1
  while depth:
   if s[i]=='{':depth+=1
   elif s[i]=='}':depth-=1
   i+=1
  s=s[:start]+'{\n'+replacement+'\n}'+s[i:]
 once('parsed_type!=TypeAttributeState::Search && parsed_type!=TypeAttributeState::Hidden','parsed_type!=TypeAttributeState::Search && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox')
 once('previous!=TypeAttributeState::Hidden && parsed_type==TypeAttributeState::Hidden','previous!=TypeAttributeState::Hidden && previous!=TypeAttributeState::Checkbox && (parsed_type==TypeAttributeState::Hidden || parsed_type==TypeAttributeState::Checkbox)')
 once('previous==TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Hidden','(previous==TypeAttributeState::Hidden || previous==TypeAttributeState::Checkbox) && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox')
 once('if(name==HTML::AttributeNames::value && type_state()!=TypeAttributeState::Hidden && !m_dirty_value){','if(name==HTML::AttributeNames::checked && !m_dirty_checkedness){m_checked=value.has_value();set_needs_style_update(true);}if(name==HTML::AttributeNames::value && type_state()!=TypeAttributeState::Hidden && type_state()!=TypeAttributeState::Checkbox && !m_dirty_value){')
 once('if(type_state()==TypeAttributeState::Hidden)return nullptr;','''if(type_state()==TypeAttributeState::Hidden)return nullptr;
 if(type_state()==TypeAttributeState::Checkbox)return Element::create_layout_node_for_display_type(document(),style->display(),style,this);''')
 once('if (type_state() == TypeAttributeState::Hidden || type_state() == TypeAttributeState::SubmitButton', '''if(type_state()==TypeAttributeState::Checkbox && style.display().is_inline_outside() && style.display().is_flow_inside())style.set_property(CSS::PropertyID::Display,CSS::DisplayStyleValue::create(CSS::Display::from_short(CSS::Display::Short::InlineBlock)));
    if (type_state() == TypeAttributeState::Hidden || type_state() == TypeAttributeState::SubmitButton''')
 once('if(type_state()==TypeAttributeState::Hidden)return Utf16String::from_utf8(get_attribute_value(HTML::AttributeNames::value));','''if(type_state()==TypeAttributeState::Hidden)return Utf16String::from_utf8(get_attribute_value(HTML::AttributeNames::value));
 if(type_state()==TypeAttributeState::Checkbox){if(auto value=get_attribute(HTML::AttributeNames::value);value.has_value())return Utf16String::from_utf8(*value);return "on"_utf16;}''')
 for signature in ('void HTMLInputElement::update_shadow_tree()','void HTMLInputElement::computed_properties_changed()'):
  i=s.index(signature);j=s.index('if(type_state()==TypeAttributeState::Hidden)return;',i);s=s[:j]+s[j:].replace('if(type_state()==TypeAttributeState::Hidden)return;','if(type_state()==TypeAttributeState::Hidden || type_state()==TypeAttributeState::Checkbox)return;',1)
 once('''void HTMLInputElement::reset_algorithm()
{
 if(type_state()==TypeAttributeState::Hidden)return;''','''void HTMLInputElement::reset_algorithm()
{
 if(type_state()==TypeAttributeState::Hidden)return;
 if(type_state()==TypeAttributeState::Checkbox){m_dirty_checkedness=false;m_checked=has_attribute(HTML::AttributeNames::checked);set_needs_style_update(true);return;}''')
 once('''bool HTMLInputElement::suffering_from_being_missing() const
{
 if(type_state()==TypeAttributeState::Hidden)return false;''','''bool HTMLInputElement::suffering_from_being_missing() const
{
 if(type_state()==TypeAttributeState::Hidden)return false;
 if(type_state()==TypeAttributeState::Checkbox)return has_attribute(HTML::AttributeNames::required)&&!checked();''')
 once('|| type_state()==TypeAttributeState::Hidden);FormAssociatedElement::form_associated_element_was_inserted();','|| type_state()==TypeAttributeState::Hidden || type_state()==TypeAttributeState::Checkbox);FormAssociatedElement::form_associated_element_was_inserted();')
 for signature in ('void HTMLInputElement::did_receive_focus()','void HTMLInputElement::did_lose_focus()'):
  body(signature,'VERIFY(type_state()==TypeAttributeState::Text || type_state()==TypeAttributeState::Search || type_state()==TypeAttributeState::Checkbox);')
 body('void HTMLInputElement::set_being_activated(bool activated)','Base::set_being_activated(activated);')
 body('void HTMLInputElement::set_checked(bool checked)','m_dirty_checkedness=true;if(m_checked!=checked){m_checked=checked;set_needs_style_update(true);}')
 body('void HTMLInputElement::set_checked_binding(bool checked)','set_checked(checked);')
 body('void HTMLInputElement::set_indeterminate(bool value)','m_indeterminate=value;set_needs_style_update(true);')
 body('bool HTMLInputElement::has_activation_behavior() const','return type_state()==TypeAttributeState::Checkbox;')
 body('void HTMLInputElement::legacy_pre_activation_behavior()','m_before_legacy_pre_activation_behavior_checked=m_checked;m_before_legacy_pre_activation_behavior_indeterminate=m_indeterminate;set_checked(!m_checked);set_indeterminate(false);')
 body('void HTMLInputElement::legacy_cancelled_activation_behavior()','set_checked(m_before_legacy_pre_activation_behavior_checked);set_indeterminate(m_before_legacy_pre_activation_behavior_indeterminate);')
 body('void HTMLInputElement::legacy_cancelled_activation_behavior_was_not_called()','')
 body('void HTMLInputElement::activation_behavior(DOM::Event const& event)','''(void)event;if(!is_connected() || !enabled())return;
 auto input=DOM::Event::create(realm(),HTML::EventNames::input);input->set_bubbles(true);input->set_composed(true);dispatch_event(input);
 if(!is_connected())return;
 auto change=DOM::Event::create(realm(),HTML::EventNames::change);change->set_bubbles(true);dispatch_event(change);''')
 return s
