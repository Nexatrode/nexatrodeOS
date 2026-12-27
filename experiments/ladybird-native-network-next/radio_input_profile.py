#!/usr/bin/env python3
"""Experimental radio behavior layered on the checked checkbox profile."""

def adapt(source, upstream):
    s = source
    def one(old, new):
        nonlocal s
        assert s.count(old) == 1, old
        s = s.replace(old, new, 1)
    def body(text, signature):
        start = text.index('{', text.index(signature)); end = start + 1; depth = 1
        while depth:
            if text[end] == '{': depth += 1
            elif text[end] == '}': depth -= 1
            end += 1
        return start, end
    def use_upstream(signature):
        nonlocal s
        a, b = body(s, signature); c, d = body(upstream, signature)
        s = s[:a] + upstream[c:d] + s[b:]

    one('parsed_type!=TypeAttributeState::Search && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox)', 'parsed_type!=TypeAttributeState::Search && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox && parsed_type!=TypeAttributeState::RadioButton)')
    # Radios share checkbox value, layout, focus and lack of a text editor.
    s = s.replace('type_state()==TypeAttributeState::Checkbox', '(type_state()==TypeAttributeState::Checkbox || type_state()==TypeAttributeState::RadioButton)')
    s = s.replace('type_state()!=TypeAttributeState::Checkbox', '(type_state()!=TypeAttributeState::Checkbox && type_state()!=TypeAttributeState::RadioButton)')
    one('previous!=TypeAttributeState::Checkbox && (parsed_type==TypeAttributeState::Hidden || parsed_type==TypeAttributeState::Checkbox)', 'previous!=TypeAttributeState::Checkbox && previous!=TypeAttributeState::RadioButton && (parsed_type==TypeAttributeState::Hidden || parsed_type==TypeAttributeState::Checkbox || parsed_type==TypeAttributeState::RadioButton)')
    one('(previous==TypeAttributeState::Hidden || previous==TypeAttributeState::Checkbox) && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox', '(previous==TypeAttributeState::Hidden || previous==TypeAttributeState::Checkbox || previous==TypeAttributeState::RadioButton) && parsed_type!=TypeAttributeState::Hidden && parsed_type!=TypeAttributeState::Checkbox && parsed_type!=TypeAttributeState::RadioButton')
    one('void HTMLInputElement::set_checked_binding(bool checked)\n{\nset_checked(checked);\n}', 'void HTMLInputElement::set_checked_binding(bool checked)\n{\nif(type_state()==TypeAttributeState::RadioButton && checked){m_dirty_checkedness=true;set_checked_within_group();}else set_checked(checked);\n}')
    one('if(name==HTML::AttributeNames::checked && !m_dirty_checkedness){m_checked=value.has_value();set_needs_style_update(true);}', '''if(name==HTML::AttributeNames::checked && !m_dirty_checkedness){
 if(type_state()==TypeAttributeState::RadioButton && value.has_value()){m_checked=false;set_checked_within_group();m_dirty_checkedness=false;}
 else {m_checked=value.has_value();set_needs_style_update(true);}
}
if((name==HTML::AttributeNames::name || name==HTML::AttributeNames::type || name==HTML::AttributeNames::form) && type_state()==TypeAttributeState::RadioButton && m_checked){
 bool was_dirty=m_dirty_checkedness;m_checked=false;set_checked_within_group();m_dirty_checkedness=was_dirty;
}''')
    for signature in ('void HTMLInputElement::set_checked_within_group()', 'void HTMLInputElement::legacy_pre_activation_behavior()', 'void HTMLInputElement::legacy_cancelled_activation_behavior()', 'void HTMLInputElement::legacy_cancelled_activation_behavior_was_not_called()'):
        use_upstream(signature)
    one('(void)event;if(!is_connected() || !enabled())return;', '(void)event;if(!is_connected() || !enabled() || (type_state()==TypeAttributeState::RadioButton && m_before_legacy_pre_activation_behavior_checked))return;')
    one('FormAssociatedElement::form_associated_element_was_inserted();', 'FormAssociatedElement::form_associated_element_was_inserted();if(type_state()==TypeAttributeState::RadioButton && m_checked){m_checked=false;set_checked_within_group();m_dirty_checkedness=false;}')
    return s

def forms(source):
    return source.replace('input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox', '(input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox && input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton)').replace('input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox', '(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox || input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton)')

def painter(source):
    before='   if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox){bool marked='
    assert source.count(before)==1
    radio='''   if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton){for(int y=0;y<13;++y)for(int x=0;x<13;++x){int dx=x-6,dy=y-6,d=dx*dx+dy*dy;if(d<=36)page_rect(hit.cx+x,hit.cy+y,1,1,(input->checked()&&d<=9)?0xff148991:0xffffffff);}return;}
'''
    return source.replace(before,radio+before)
