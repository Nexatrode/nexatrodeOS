#!/usr/bin/env python3
"""Extend the isolated native text-input profile to upstream search state."""
from pathlib import Path

def adapt(s):
    text='type_state()==TypeAttributeState::Text'
    supported='(type_state()==TypeAttributeState::Text || type_state()==TypeAttributeState::Search)'
    assert s.count(text)>=10
    s=s.replace(text,supported)
    before='auto type_value=get_attribute_value(HTML::AttributeNames::type);if(parse_type_attribute(type_value.bytes_as_string_view())!=TypeAttributeState::Text){NativePage::fail("This input type is not supported yet");return;}'
    after='auto type_value=get_attribute_value(HTML::AttributeNames::type);auto parsed_type=parse_type_attribute(type_value.bytes_as_string_view());if(parsed_type!=TypeAttributeState::Text && parsed_type!=TypeAttributeState::Search){NativePage::fail("This input type is not supported yet");return;}if(name==HTML::AttributeNames::type){m_type=parsed_type;set_needs_style_update(true);}'
    assert s.count(before)==1;s=s.replace(before,after)
    return s

def main():
    root=Path(__file__).resolve().parents[2]
    source=root/'build/ladybird-native-selection/HTMLInputElement.cpp'
    out=root/'build/ladybird-tokenizer-candidate/SearchHTMLInputElement.cpp'
    out.write_text(adapt(source.read_text()))
if __name__=='__main__':main()
