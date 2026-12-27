#!/usr/bin/env python3
"""Checkbox drawing and input routing for the isolated software painter."""

def one(source,old,new):
 assert source.count(old)==1,old
 return source.replace(old,new,1)

def forms(source):
 source=one(source,'focus_value=input->value();editing_view(*input).follow=true;','focus_value=input->value();if(input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox)editing_view(*input).follow=true;')
 source=one(source,'editing_view(*input).follow=false;point_input(*input,pointer_x-52);','if(input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox){editing_view(*input).follow=false;point_input(*input,pointer_x-52);}')
 old='if(code==28){auto save=control("save"sv);if(save)click_control(*save);return true;}'
 return one(source,old,'if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox){if(code==57){mouse_event(*input,"click"_fly_string,false);if(document==active_document)refresh_forms();}return true;}'+old)

def painter(source):
 old='  if(auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr())){\n   auto clip=NativeControls::intersect'
 new='  if(auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr())){\n   if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox){bool marked=input->checked()||input->indeterminate();page_rect(hit.cx,hit.cy,hit.cw,hit.ch,marked?0xff148991:0xffffffff);if(input->indeterminate())page_rect(hit.cx+3,hit.cy+hit.ch/2-1,max(1.f,hit.cw-6),2,0xffffffff);else if(input->checked()){page_rect(hit.cx+3,hit.cy+hit.ch/2,3,2,0xffffffff);page_rect(hit.cx+5,hit.cy+hit.ch/2-2,max(1.f,hit.cw-8),2,0xffffffff);}return;}\n   auto clip=NativeControls::intersect'
 return one(source,old,new)

def css(source):
 old='combined.append(css);combined.append(StringView{NativeControls::ua_css,sizeof(NativeControls::ua_css)-1});'
 return one(source,old,old+'combined.append("input[type=checkbox]{width:13px;height:13px;min-height:0;}"sv);')
