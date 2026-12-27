#!/usr/bin/env python3
"""Add hidden input behavior to the isolated text/search profile."""
from search_input_profile import adapt as search

def adapt(source):
 s=search(source)
 def once(old,new):
  nonlocal s
  assert s.count(old)==1,old
  s=s.replace(old,new,1)
 supported='(type_state()==TypeAttributeState::Text || type_state()==TypeAttributeState::Search)'
 once('parsed_type!=TypeAttributeState::Text && parsed_type!=TypeAttributeState::Search','parsed_type!=TypeAttributeState::Text && parsed_type!=TypeAttributeState::Search && parsed_type!=TypeAttributeState::Hidden')
 once('if(name==HTML::AttributeNames::type){m_type=parsed_type;set_needs_style_update(true);}', '''if(name==HTML::AttributeNames::type){
 auto previous=m_type;m_type=parsed_type;
 if(previous!=TypeAttributeState::Hidden && parsed_type==TypeAttributeState::Hidden && !m_value.is_empty())set_attribute_value(HTML::AttributeNames::value,m_value.to_utf8_but_should_be_ported_to_utf16());
 if(previous==TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Hidden){m_value=value_sanitization_algorithm(Utf16String::from_utf8(get_attribute_value(HTML::AttributeNames::value)));m_dirty_value=false;update_shadow_tree();}
 set_needs_style_update(true);
}''')
 once('if(name==HTML::AttributeNames::value && !m_dirty_value){','if(name==HTML::AttributeNames::value && type_state()!=TypeAttributeState::Hidden && !m_dirty_value){')
 once('''GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(GC::Ref<CSS::ComputedProperties> style)
{
''','''GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node(GC::Ref<CSS::ComputedProperties> style)
{
 if(type_state()==TypeAttributeState::Hidden)return nullptr;
''')
 once('''Utf16String HTMLInputElement::value() const
{
''','''Utf16String HTMLInputElement::value() const
{
 if(type_state()==TypeAttributeState::Hidden)return Utf16String::from_utf8(get_attribute_value(HTML::AttributeNames::value));
''')
 once('''void HTMLInputElement::update_shadow_tree()
{
''','''void HTMLInputElement::update_shadow_tree()
{
 if(type_state()==TypeAttributeState::Hidden)return;
''')
 once('''void HTMLInputElement::computed_properties_changed()
{
''','''void HTMLInputElement::computed_properties_changed()
{
 if(type_state()==TypeAttributeState::Hidden)return;
''')
 once('''void HTMLInputElement::reset_algorithm()
{
''','''void HTMLInputElement::reset_algorithm()
{
 if(type_state()==TypeAttributeState::Hidden)return;
''')
 once('''bool HTMLInputElement::suffering_from_being_missing() const
{
''','''bool HTMLInputElement::suffering_from_being_missing() const
{
 if(type_state()==TypeAttributeState::Hidden)return false;
''')
 once('''void HTMLInputElement::form_associated_element_was_inserted()
{
VERIFY('''+supported+''');''','''void HTMLInputElement::form_associated_element_was_inserted()
{
VERIFY('''+supported+''' || type_state()==TypeAttributeState::Hidden);''')
 once('''return enabled() && meets_focusable_area_rendering_requirements();''','''return type_state()!=TypeAttributeState::Hidden && enabled() && meets_focusable_area_rendering_requirements();''')
 once('''i32 HTMLInputElement::default_tab_index_value() const
{
''','''i32 HTMLInputElement::default_tab_index_value() const
{
    if(type_state()==TypeAttributeState::Hidden)return -1;
''')
 return s
