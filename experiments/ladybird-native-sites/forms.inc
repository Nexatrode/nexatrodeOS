/* SPDX-License-Identifier: BSD-2-Clause
 * Native single-document interaction policy over genuine upstream DOM objects.
 * Included inside NativePaint after the renderer and key-map helpers.
 */
#include <LibWeb/Bindings/ExceptionOrUtils.h>
#include <LibWeb/HTML/Numbers.h>
static GC::Ptr<Web::DOM::Element> control(StringView id){return active_document->get_element_by_id(MUST(FlyString::from_utf8(id)));}
static bool control_enabled(Web::DOM::Element& element){return !element.is_actually_disabled()&&!element.is_inert();}
static bool current_document_control(Web::DOM::Element& element){return active_document&&element.is_connected()&&element.owner_document()==active_document.ptr();}
static void refresh_forms(){
 // Focus and value changes can update the form controls without invalidating
 // style or layout. Do not force a second full upstream layout pass from the
 // input path when the document is already clean.
 if(!https_document && !active_document->layout_is_up_to_date())
  active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 if(!https_document && page_id==0){
  script(*active_document,"formState.bad===0"sv);
  script(*active_document,"scheduleState.bad===0"sv);
  script(*active_document,"scheduleState.focus>=formState.focus"sv);
  script(*active_document,"window.event===undefined"sv);
  script(*active_document,"document.getElementById('fixed').value==='Read only'"sv);
  script(*active_document,"document.getElementById('name').form===document.getElementById('entry')"sv);
 }
 request_redraw();
}
static bool focus_event(Web::DOM::Element& target,FlyString type,bool bubbles,Web::DOM::Element* related){
 Web::Bindings::FocusEventInit init;init.bubbles=bubbles;init.related_target=related;
 auto event=Web::UIEvents::FocusEvent::create(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static Utf16String focus_value;
static Web::DOM::Element* native_focused_control;
static GC::Root<Web::HTML::HTMLInputElement> range_drag_target;
static Utf16String range_drag_start,range_drag_last;
static GC::Root<Web::HTML::HTMLInputElement> range_key_target;
static Utf16String range_key_start;
static bool update_range_from_pointer();
static void finish_range_drag();
static void finish_range_keyboard();
static size_t text_anchor,text_cursor;
static void retire_form_focus(){
 // native_focused_control is a raw observer into the active document. Drop it
 // before navigation retires that document; key input may arrive immediately
 // after a new upstream Document becomes active.
 native_focused_control=nullptr;range_drag_target=nullptr;range_key_target=nullptr;
 range_drag_start={};range_drag_last={};range_key_start={};focus_value={};text_anchor=text_cursor=0;
 open_select=nullptr;select_popup_press_consumed=false;
}
static void sync_text_selection(Web::DOM::Element& element){
 auto* control=as_if<Web::HTML::FormAssociatedTextControlElement>(&element);if(!control)return;
 auto direction=text_anchor<text_cursor?Web::HTML::SelectionDirection::Forward:text_cursor<text_anchor?Web::HTML::SelectionDirection::Backward:Web::HTML::SelectionDirection::None;
 control->set_the_selection_range(static_cast<Web::WebIDL::UnsignedLong>(min(text_anchor,text_cursor)),static_cast<Web::WebIDL::UnsignedLong>(max(text_anchor,text_cursor)),direction,Web::HTML::SelectionSource::UI);
}
static size_t text_index_at_pointer(Web::DOM::Element& element,float x,float y){
 auto* input=as_if<Web::HTML::HTMLInputElement>(&element);auto* textarea=as_if<Web::HTML::HTMLTextAreaElement>(&element);
 if(!input&&!textarea)return 0;
 auto value=input?input->value():textarea->value();
 ControlHit const* hit=nullptr;for(auto const& box:controls)if(box.target.ptr()==&element){hit=&box;break;}
 if(!hit)return value.length_in_code_units();
 float local_x=max(0.f,x-hit->x-8.f);size_t line_start=0;
 if(textarea){auto line=static_cast<size_t>(max(0.f,y-hit->y-6.f)/19.f);for(size_t i=0;i<value.length_in_code_units()&&line;++i)if(value.code_unit_at(i)=='\n'){line_start=i+1;--line;}}
 auto display=value;
 if(textarea){StringBuilder line_text(StringBuilder::Mode::UTF16);for(size_t i=line_start;i<value.length_in_code_units()&&value.code_unit_at(i)!='\n';++i)line_text.append_code_unit(value.code_unit_at(i));display=line_text.to_utf16_string();}
 if(input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Password){auto masked=password_mask(value);display=Utf16String::from_utf8(StringView{masked.characters(),masked.length()});}
 auto font=Web::Platform::FontPlugin::the().default_font(11.25f);
 auto run=Gfx::shape_text({},0,display.utf16_view(),*font,Gfx::GlyphRun::TextType::Ltr);
 size_t display_offset=0,source_offset=line_start;Vector<size_t> password_offsets;
 if(input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Password){
  for(size_t i=0;i<value.length_in_code_units();++i){password_offsets.append(i);if(value.code_unit_at(i)>=0xd800&&value.code_unit_at(i)<=0xdbff&&i+1<value.length_in_code_units()&&value.code_unit_at(i+1)>=0xdc00&&value.code_unit_at(i+1)<=0xdfff)++i;}
 }
 for(auto const& glyph:run->glyphs()){
  if(local_x<glyph.position.x()+glyph.glyph_width/2.f){
   if(!password_offsets.is_empty())return display_offset<password_offsets.size()?password_offsets[display_offset]:value.length_in_code_units();
   return min(source_offset,value.length_in_code_units());
  }
  display_offset+=glyph.length_in_code_units;source_offset+=glyph.length_in_code_units;
 }
 return min(source_offset,value.length_in_code_units());
}
static void update_text_selection_from_pointer(float x,float y,bool extend){
 if(!active_document)return;
 auto* focused=const_cast<Web::DOM::Element*>(active_document->active_element());
 if(!focused||(!is<Web::HTML::HTMLInputElement>(*focused)&&!is<Web::HTML::HTMLTextAreaElement>(*focused)))return;
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(focused);input&&!input->has_selectable_text())return;
 auto index=text_index_at_pointer(*focused,x,y);text_cursor=index;if(!extend)text_anchor=index;sync_text_selection(*focused);
}
static void position_text_selection_from_pointer(bool extend){
#ifdef LADYBIRD_MOBILE_WINDOW
 update_text_selection_from_pointer(pointer_x,pointer_y-mobile_toolbar_height+scroll_y,extend);
#else
 update_text_selection_from_pointer(pointer_x-52,pointer_y-92+scroll_y,extend);
#endif
}
static void reveal_control(Web::DOM::Element* target){
 if(!target)return;
#ifdef LADYBIRD_MOBILE_WINDOW
 auto visible_height=content_height();
#else
 constexpr float visible_height=346.f;
#endif
 for(auto const& box:controls)if(box.target.ptr()==target){
  if(box.viewport_fixed)return;
  scroll_y=NativeHistory::reveal(scroll_y,maximum_scroll,visible_height,box.y,box.h);
  printf("HISTORY|FOCUS-REVEAL|y=%.0f|h=%.0f|scroll=%.0f|id=%s\n",box.y,box.h,scroll_y,box.id.to_byte_string().characters());
  break;
 }
}
static void focus_control(Web::DOM::Element* target){
 cancel_scroll_restore();
 auto& doc=*active_document;GC::Root<Web::DOM::Element> previous=const_cast<Web::DOM::Element*>(doc.active_element());
 GC::Root<Web::DOM::Element> next=target;if(next && !control_enabled(*next))return;if(previous.ptr()==next.ptr()){reveal_control(next.ptr());return;}
 if(open_select&&open_select.ptr()!=next.ptr())open_select=nullptr;
 auto previous_value=previous&&is<Web::HTML::HTMLInputElement>(*previous)?as<Web::HTML::HTMLInputElement>(*previous).value():previous&&is<Web::HTML::HTMLTextAreaElement>(*previous)?as<Web::HTML::HTMLTextAreaElement>(*previous).value():Utf16String{};
 if(previous && is<Web::HTML::HTMLInputElement>(*previous) && previous_value!=focus_value){Web::Bindings::EventInit init;init.bubbles=true;auto change=Web::DOM::Event::create(doc.realm(),"change"_fly_string,init);change->set_is_trusted(true);previous->dispatch_event(*change);}
 doc.set_focused_area(nullptr);
 if(previous){focus_event(*previous,"blur"_fly_string,false,next.ptr());focus_event(*previous,"focusout"_fly_string,true,next.ptr());}
 doc.set_focused_area(next.ptr());
 native_focused_control=next.ptr();
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(next.ptr())){focus_value=input->value();text_cursor=focus_value.length_in_code_units();text_anchor=text_cursor;sync_text_selection(*input);}
 else if(auto* textarea=as_if<Web::HTML::HTMLTextAreaElement>(next.ptr())){focus_value=textarea->value();text_cursor=focus_value.length_in_code_units();text_anchor=text_cursor;sync_text_selection(*textarea);}
 else focus_value={};
 if(next){focus_event(*next,"focus"_fly_string,false,previous.ptr());focus_event(*next,"focusin"_fly_string,true,previous.ptr());}
 reveal_control(next.ptr());
 printf("FORMS|FOCUS\n");
}
static void tab_focus(bool reverse){
 if(!active_document||control_tab_order.is_empty())return;
 int index=-1;
 for(size_t i=0;i<control_tab_order.size();++i)
  if(controls[control_tab_order[i]].target.ptr()==active_document->active_element())index=static_cast<int>(i);
 printf("FORMS|TAB-STATE|count=%zu|index=%d|reverse=%u|active=%s\n",control_tab_order.size(),index,reverse?1u:0u,active_document->active_element()&&active_document->active_element()->id().has_value()?active_document->active_element()->id()->bytes_as_string_view().characters_without_null_termination():"none");
 // With no focused control, forward Tab starts before the first control;
 // reverse Tab starts after the last. Use the DOM-derived painted-control
 // order for both packaged/local pages and HTTPS documents.
 if(reverse&&index<0)index=0;
 auto count=static_cast<int>(control_tab_order.size());
 for(int step=1;step<=count;++step){
  auto candidate=(index+(reverse?-step:step)+count*2)%count;
  auto next=controls[control_tab_order[static_cast<size_t>(candidate)]].target;
  printf("FORMS|TAB-CANDIDATE|index=%d|id=%s|enabled=%u\n",candidate,next&&next->id().has_value()?next->id()->bytes_as_string_view().characters_without_null_termination():"none",next&&control_enabled(*next)?1u:0u);
  if(next&&control_enabled(*next)){focus_control(next.ptr());return;}
 }
}
static bool mouse_event(Web::DOM::Element& target,FlyString type,bool down){
 Web::Bindings::MouseEventInit init;init.bubbles=true;init.cancelable=true;init.button=0;init.buttons=down?1:0;
 init.client_x=pointer_x-52;init.client_y=pointer_y-92;
 auto event=Web::UIEvents::MouseEvent::create(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static void press_control(Web::DOM::Element& target){
 mouse_down_target=nullptr;
 if(!control_enabled(target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 mouse_down_target=&target;if(mouse_event(target,"mousedown"_fly_string,true)&&current_document_control(target)){focus_control(&target);if(auto* input=as_if<Web::HTML::HTMLInputElement>(&target);input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Range){range_drag_target=input;range_drag_start=input->value();range_drag_last=range_drag_start;update_range_from_pointer();}else position_text_selection_from_pointer(false);}refresh_forms();
}
static void release_control(Web::DOM::Element* target){
 auto down=mouse_down_target;mouse_down_target=nullptr;if(!down)return;
 mouse_event(*down,"mouseup"_fly_string,false);
 if(down.ptr()==target && current_document_control(*down) && control_enabled(*down)){
  mouse_event(*down,"click"_fly_string,false);
  mouse_control_click_dispatched=true;
  if(auto* select=as_if<Web::HTML::HTMLSelectElement>(down.ptr());select&&current_document_control(*down))open_select_picker(*select);
 }
 if(range_drag_target&&range_drag_target.ptr()==down.ptr())finish_range_drag();
 printf("FORMS|CLICK\n");refresh_forms();
}
static void click_control(Web::DOM::Element& target){
 if(!control_enabled(target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 GC::Root<Web::DOM::Element> keep=&target;
 GC::Root<Web::DOM::Document> click_document=active_document;
 mouse_event(target,"mousedown"_fly_string,true);if(click_document.ptr()!=active_document.ptr()||!current_document_control(target))return;focus_control(&target);
 mouse_event(target,"mouseup"_fly_string,false);if(click_document.ptr()!=active_document.ptr()||!current_document_control(target))return;mouse_event(target,"click"_fly_string,false);
 if(auto* select=as_if<Web::HTML::HTMLSelectElement>(&target);select&&current_document_control(target))open_select_picker(*select);
 printf("FORMS|CLICK\n");refresh_forms();
}
static bool input_event(Web::DOM::Element& target,FlyString type,FlyString input_type,Optional<Utf16String> data,bool cancelable){
 Web::Bindings::InputEventInit init;init.bubbles=true;init.cancelable=cancelable;init.input_type=input_type.to_string();init.data=move(data);
 auto event=Web::UIEvents::InputEvent::create_from_platform_event(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static bool update_range_from_pointer(){
 if(!range_drag_target||!current_document_control(*range_drag_target))return false;
 ControlHit const* hit=nullptr;for(auto const& box:controls)if(box.target.ptr()==range_drag_target.ptr()){hit=&box;break;}if(!hit)return false;
#ifdef LADYBIRD_MOBILE_WINDOW
 float x=pointer_x,y=pointer_y-mobile_toolbar_height+scroll_y;
#else
 float x=pointer_x-52,y=pointer_y-92+scroll_y;
#endif
 (void)y;
 auto min_text=range_drag_target->get_attribute_value(Web::HTML::AttributeNames::min);auto max_text=range_drag_target->get_attribute_value(Web::HTML::AttributeNames::max);auto step_text=range_drag_target->get_attribute_value(Web::HTML::AttributeNames::step);
 double minimum=Web::HTML::is_valid_floating_point_number(min_text)?Web::HTML::parse_floating_point_number(min_text).value_or(0):0;
 double maximum=Web::HTML::is_valid_floating_point_number(max_text)?Web::HTML::parse_floating_point_number(max_text).value_or(100):100;
 if(maximum<=minimum||hit->w<=0)return false;
 double fraction=clamp((static_cast<double>(x-hit->x-8.f))/max(1.f,hit->w-16.f),0.0,1.0);
 double step=Web::HTML::is_valid_floating_point_number(step_text)&&Web::HTML::parse_floating_point_number(step_text).value_or(0)>0?Web::HTML::parse_floating_point_number(step_text).value_or(1):1;
 double base=minimum;if(auto value_text=range_drag_target->get_attribute_value(Web::HTML::AttributeNames::value);Web::HTML::is_valid_floating_point_number(value_text))base=Web::HTML::parse_floating_point_number(value_text).value_or(minimum);
 double value=clamp(base+round((minimum+fraction*(maximum-minimum)-base)/step)*step,minimum,maximum);
 auto updated=range_drag_target->set_value_as_number(value);if(updated.is_exception())return false;
 auto next=range_drag_target->value();if(next==range_drag_last)return false;
 range_drag_last=next;
 input_event(*range_drag_target,"input"_fly_string,"insertText"_fly_string,{},false);
 return true;
}
static void finish_range_drag(){
 if(!range_drag_target)return;
 if(range_drag_target->value()!=range_drag_start&&current_document_control(*range_drag_target)){
  Web::Bindings::EventInit init;init.bubbles=true;auto change=Web::DOM::Event::create(range_drag_target->realm(),"change"_fly_string,init);change->set_is_trusted(true);range_drag_target->dispatch_event(*change);
 }
 range_drag_target=nullptr;range_drag_start={};range_drag_last={};
}
static void finish_range_keyboard(){
 if(!range_key_target)return;
 if(range_key_target->value()!=range_key_start&&current_document_control(*range_key_target)){
  Web::Bindings::EventInit init;init.bubbles=true;auto change=Web::DOM::Event::create(range_key_target->realm(),"change"_fly_string,init);change->set_is_trusted(true);range_key_target->dispatch_event(*change);
 }
 range_key_target=nullptr;range_key_start={};
}
static void insert_unicode_text(uint32_t codepoint){
 if(codepoint<0x80||codepoint>0x10ffff||(codepoint>=0xd800&&codepoint<=0xdfff)||!active_document)return;
 GC::Root<Web::DOM::Document> document=active_document;
 GC::Root<Web::DOM::Element> target=const_cast<Web::DOM::Element*>(document->active_element());
 if(!target||(!is<Web::HTML::HTMLInputElement>(*target)&&!is<Web::HTML::HTMLTextAreaElement>(*target)))return;
 auto* input=as_if<Web::HTML::HTMLInputElement>(target.ptr());
 auto* textarea=as_if<Web::HTML::HTMLTextAreaElement>(target.ptr());
 if(input&&!input->can_have_text_editing_cursor())return;
 if(!control_enabled(*target)||target->has_attribute(Web::HTML::AttributeNames::readonly))return;
 auto old=input?input->value():textarea->value();
 size_t length=old.length_in_code_units();
 text_cursor=min(text_cursor,length);
 if(text_cursor&&text_cursor<length&&old.code_unit_at(text_cursor)>=0xdc00&&old.code_unit_at(text_cursor)<=0xdfff&&old.code_unit_at(text_cursor-1)>=0xd800&&old.code_unit_at(text_cursor-1)<=0xdbff)++text_cursor;
 size_t start=min(text_anchor,text_cursor),end=max(text_anchor,text_cursor);
 StringBuilder inserted(StringBuilder::Mode::UTF16);
 if(codepoint<=0xffff)inserted.append_code_unit(static_cast<char16_t>(codepoint));
 else{auto value=codepoint-0x10000;inserted.append_code_unit(static_cast<char16_t>(0xd800+(value>>10)));inserted.append_code_unit(static_cast<char16_t>(0xdc00+(value&0x3ff)));}
 auto data=inserted.to_utf16_string();
 auto maximum_length=input?input->max_length():textarea->max_length();
 size_t edit_limit=maximum_length<0?96:min(size_t(96),size_t(maximum_length));
 if(length-(end-start)+data.length_in_code_units()>edit_limit)return;
 if(!input_event(*target,"beforeinput"_fly_string,"insertText"_fly_string,data,true)){refresh_forms();return;}
 if(active_document.ptr()!=document.ptr()||!current_document_control(*target)||!control_enabled(*target)||
    target->has_attribute(Web::HTML::AttributeNames::readonly)||(input&&!input->can_have_text_editing_cursor()))return;
 StringBuilder next(StringBuilder::Mode::UTF16);
 for(size_t i=0;i<start;++i)next.append_code_unit(old.code_unit_at(i));
 for(size_t i=0;i<data.length_in_code_units();++i)next.append_code_unit(data.code_unit_at(i));
 text_cursor=start+data.length_in_code_units();text_anchor=text_cursor;
 for(size_t i=end;i<length;++i)next.append_code_unit(old.code_unit_at(i));
 auto edited_value=next.to_utf16_string();
 if(input){
  if(input->set_value(edited_value).is_exception())return;
 }else textarea->set_value(edited_value);
 sync_text_selection(*target);
 input_event(*target,"input"_fly_string,"insertText"_fly_string,data,false);
 if(!input||input->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::Password)
  printf("FORMS|UNICODE-TEXT|codepoint=%u|units=%zu\n",codepoint,data.length_in_code_units());
 refresh_forms();
}
static bool dispatch_select_input_change(Web::HTML::HTMLSelectElement& select,Web::DOM::Document& doc){
 Web::Bindings::EventInit init;init.bubbles=true;
 auto input=Web::DOM::Event::create(doc.realm(),"input"_fly_string,init);input->set_is_trusted(true);select.dispatch_event(*input);
 if(active_document.ptr()!=&doc||!current_document_control(select))return false;
 auto change=Web::DOM::Event::create(doc.realm(),"change"_fly_string,init);change->set_is_trusted(true);select.dispatch_event(*change);
 return active_document.ptr()==&doc&&current_document_control(select);
}
static void choose_select_popup_option(size_t index){
 if(!open_select)return;
 select_popup_press_consumed=true;
 GC::Root<Web::HTML::HTMLSelectElement> select=open_select;auto& doc=*active_document;auto options=select->list_of_options();
 if(index>=options.size()||options[index]->disabled()){open_select=nullptr;refresh_forms();return;}
 bool multiple=select->has_attribute(Web::HTML::AttributeNames::multiple);
 bool changed=multiple?!options[index]->selected():select->selected_index()!=static_cast<Web::WebIDL::Long>(index);
 select_popup_active=index;
 if(changed){
  if(multiple)options[index]->set_selected(!options[index]->selected());
  else{auto result=select->set_selected_index(static_cast<Web::WebIDL::Long>(index));if(result.is_exception()){open_select=nullptr;refresh_forms();return;}}
  if(!dispatch_select_input_change(*select,doc)){open_select=nullptr;return;}
 }
 if(!multiple)open_select=nullptr;printf("FORMS|SELECT-POINTER|index=%zu|multiple=%u\n",index,multiple);refresh_forms();
}
static bool form_key(unsigned code,int value,int flags){
 auto& doc=*active_document;GC::Root<Web::DOM::Element> target=native_focused_control&&current_document_control(*native_focused_control)?native_focused_control:const_cast<Web::DOM::Element*>(doc.active_element());
#ifdef LADYBIRD_NATIVE_DIALOGS
 if(auto* modal=NativeDialogs::active_modal(doc);modal&&(!target||target->is_inert()))
  target=const_cast<Web::HTML::HTMLDialogElement*>(modal);
#endif
 if(!target || target==doc.body())target=doc.document_element();
 if(!target)return false;
 char c=ascii(code,flags&1);String key=c?MUST(String::from_utf8(StringView{&c,1})):"Unidentified"_string;
 if(code==1)key="Escape"_string;else if(code==15)key="Tab"_string;else if(code==14)key="Backspace"_string;else if(code==28)key="Enter"_string;else if(code==57)key=" "_string;else if(code==103)key="ArrowUp"_string;else if(code==108)key="ArrowDown"_string;else if(code==105)key="ArrowLeft"_string;else if(code==106)key="ArrowRight"_string;else if(code==102)key="Home"_string;else if(code==107)key="End"_string;else if(code==111)key="Delete"_string;
 Web::Bindings::KeyboardEventInit init;init.bubbles=true;init.cancelable=true;init.key=key;init.shift_key=flags&1;init.ctrl_key=flags&2;init.alt_key=flags&4;init.repeat=value==2;
 auto event=Web::UIEvents::KeyboardEvent::create(doc.realm(),value?"keydown"_fly_string:"keyup"_fly_string,init);
 event->set_is_trusted(true);bool proceed=target->dispatch_event(*event);
 // The phone input service can report a key press without a matching release.
 // Committing when focus moves keeps range change events reliable on both
 // keyboard adapters; a normal keyup still commits immediately below.
 if(value&&range_key_target&&(code!=103&&code!=108&&code!=105&&code!=106&&code!=102&&code!=107))finish_range_keyboard();
 if(value&&(code==103||code==108)){auto* input=as_if<Web::HTML::HTMLInputElement>(target.ptr());printf("FORMS|ARROW-KEY|code=%u|number=%u|enabled=%u\n",code,input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Number,control_enabled(*target));}
 if(auto* range=as_if<Web::HTML::HTMLInputElement>(target.ptr());range&&range->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Range&&(code==103||code==108||code==105||code==106||code==102||code==107)){
  if(value){if(!proceed||!control_enabled(*target))return true;if(!range_key_target||range_key_target.ptr()!=range){range_key_target=range;range_key_start=range->value();}auto old=range->value();Web::WebIDL::ExceptionOr<void> stepped=(code==103||code==106||code==102)?range->step_up():range->step_down();if(!stepped.is_exception()&&range->value()!=old){input_event(*range,"input"_fly_string,"insertText"_fly_string,{},false);printf("FORMS|RANGE-STEP|value=%s\n",range->value().to_byte_string().characters());refresh_forms();}return true;}
  if(range_key_target&&range_key_target.ptr()==range){finish_range_keyboard();refresh_forms();}return true;
 }
 if(!value)return true;
 if(!target->is_connected())return true;
 if(!proceed){printf("FORMS|KEY-CANCELLED\n");refresh_forms();return true;}
 if(code==15){open_select=nullptr;tab_focus(flags&1);refresh_forms();return true;}
 if(!control_enabled(*target))return true;
 if(auto* select=as_if<Web::HTML::HTMLSelectElement>(target.ptr())){
  if(code==1&&open_select.ptr()==select){open_select=nullptr;refresh_forms();return true;}
  bool multiple=select->has_attribute(Web::HTML::AttributeNames::multiple);
  if(code==28||code==57){
   if(open_select.ptr()==select){
    if(code==57&&multiple){auto options=select->list_of_options();if(select_popup_active<options.size()&&!options[select_popup_active]->disabled()){options[select_popup_active]->set_selected(!options[select_popup_active]->selected());if(!dispatch_select_input_change(*select,doc)){open_select=nullptr;return true;}}refresh_forms();return true;}
    open_select=nullptr;
   }else open_select_picker(*select);
   refresh_forms();return true;
  }
  if((code==103||code==108||code==102||code==107)&&multiple){
   if(open_select.ptr()!=select)open_select_picker(*select);
   auto options=select->list_of_options();if(options.is_empty())return true;
   int direction=code==103||code==102?-1:1;int candidate=select_popup_active;
   if(code==102){candidate=-1;direction=1;}else if(code==107){candidate=0;direction=-1;}
   for(size_t step=0;step<options.size();++step){candidate=(candidate+direction+static_cast<int>(options.size()))%static_cast<int>(options.size());if(!options[candidate]->disabled())break;}
   if(candidate<0||static_cast<size_t>(candidate)>=options.size()||options[candidate]->disabled())return true;
   select_popup_active=candidate;auto rows=min(select_popup_rows,options.size());
   if(static_cast<size_t>(candidate)<select_popup_first)select_popup_first=candidate;
   else if(static_cast<size_t>(candidate)>=select_popup_first+rows)select_popup_first=static_cast<size_t>(candidate)-rows+1;
   refresh_forms();return true;
  }
  if((code==103||code==108||code==102||code==107)&&!multiple){
   auto options=select->list_of_options();if(options.is_empty())return true;
   auto old_index=select->selected_index();int direction=code==103?-1:1;
   int candidate=old_index;
   if(code==102)candidate=-1;else if(code==107){candidate=0;direction=-1;}else if(candidate<0)candidate=direction>0?-1:static_cast<int>(options.size());
   for(size_t step=0;step<options.size();++step){candidate=(candidate+direction+static_cast<int>(options.size()))%static_cast<int>(options.size());if(!options[candidate]->disabled())break;}
   if(candidate<0||static_cast<size_t>(candidate)>=options.size()||options[candidate]->disabled()||candidate==old_index)return true;
   auto changed=select->set_selected_index(candidate);if(changed.is_exception())return true;
   if(open_select.ptr()==select){select_popup_active=candidate;auto rows=min(select_popup_rows,options.size());if(candidate<static_cast<int>(select_popup_first))select_popup_first=candidate;else if(static_cast<size_t>(candidate)>=select_popup_first+rows)select_popup_first=static_cast<size_t>(candidate)-rows+1;}
   if(!dispatch_select_input_change(*select,doc))return true;
   printf("FORMS|SELECT-KEYBOARD|index=%d\n",select->selected_index());refresh_forms();return true;
  }
  if(c&&!(flags&6)){
   auto options=select->list_of_options();if(options.is_empty())return true;
   char wanted=c>='A'&&c<='Z'?c+('a'-'A'):c;
   auto current=select->selected_index();size_t start=current<0?options.size()-1:static_cast<size_t>(current);
   for(size_t step=1;step<=options.size();++step){auto index=(start+step)%options.size();auto& option=*options[index];if(option.disabled())continue;
   auto option_label=option.label();auto label=option_label.bytes_as_string_view();size_t first=0;while(first<label.length()&&(label[first]==' '||label[first]=='\t'||label[first]=='\n'||label[first]=='\r'))++first;if(first>=label.length())continue;
    char initial=label[first];if(initial>='A'&&initial<='Z')initial+=('a'-'A');if(initial!=wanted)continue;
    if(multiple){if(open_select.ptr()!=select)open_select_picker(*select);select_popup_active=index;auto rows=min(select_popup_rows,options.size());if(index<select_popup_first)select_popup_first=index;else if(index>=select_popup_first+rows)select_popup_first=index-rows+1;refresh_forms();return true;}
    if(select->selected_index()!=static_cast<Web::WebIDL::Long>(index)){auto changed=select->set_selected_index(static_cast<Web::WebIDL::Long>(index));if(changed.is_exception())return true;if(!dispatch_select_input_change(*select,doc))return true;printf("FORMS|SELECT-TYPEAHEAD|index=%zu\n",index);refresh_forms();}
    return true;
   }
   return true;
  }
  return false;
 }
 auto* input=as_if<Web::HTML::HTMLInputElement>(target.ptr());
 if(input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Number&&(code==103||code==108)){
  auto old_value=input->value();
  auto stepped=code==103?input->step_up():input->step_down();
  if(stepped.is_exception())return true;
  auto new_value=input->value();
  if(new_value!=old_value){
   GC::Root<Web::DOM::Document> step_document=active_document;
   auto restored=input->set_value(old_value);if(restored.is_exception())return true;
   auto data=Utf16String::from_utf8(new_value.to_byte_string());
   if(!input_event(*input,"beforeinput"_fly_string,"insertText"_fly_string,data,true))return true;
   if(step_document.ptr()!=active_document.ptr()||!current_document_control(*input))return true;
   auto committed=input->set_value(new_value);if(committed.is_exception())return true;
   input_event(*input,"input"_fly_string,"insertText"_fly_string,data,false);
   if(step_document.ptr()!=active_document.ptr()||!current_document_control(*input))return true;
   Web::Bindings::EventInit change_init;change_init.bubbles=true;
   auto change=Web::DOM::Event::create(step_document->realm(),"change"_fly_string,change_init);change->set_is_trusted(true);input->dispatch_event(*change);
   if(step_document.ptr()==active_document.ptr()&&current_document_control(*input))focus_value=input->value();
   printf("FORMS|NUMBER-STEP|direction=%s|value=%s\n",code==103?"up":"down",new_value.to_byte_string().characters());
   refresh_forms();
  }
  return true;
 }
 if(input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton&&(code==103||code==108||code==105||code==106)){
  auto name=input->get_attribute_value(Web::HTML::AttributeNames::name);if(name.is_empty())return true;
  auto named=doc.get_elements_by_name(MUST(FlyString::from_utf8(name.bytes_as_string_view())));
  Vector<GC::Root<Web::HTML::HTMLInputElement>> radios;
  size_t current=0;
  for(u32 index=0;index<named->length();++index){auto* node=const_cast<Web::DOM::Node*>(named->item(index));auto* radio=as_if<Web::HTML::HTMLInputElement>(node);
   if(!radio||radio->type_state()!=Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton||radio->form()!=input->form())continue;
   if(radio==input)current=radios.size();radios.append(GC::make_root(*radio));
  }
  if(radios.size()<2)return true;
  int direction=code==103||code==105?-1:1;GC::Root<Web::HTML::HTMLInputElement> next;size_t next_index=current;
  for(size_t step=1;step<radios.size();++step){auto index=(static_cast<int>(current)+static_cast<int>(radios.size())+direction*static_cast<int>(step))%static_cast<int>(radios.size());if(control_enabled(*radios[index])){next=radios[index];next_index=index;break;}}
  if(next){GC::Root<Web::DOM::Document> key_document=active_document;mouse_event(*next,"click"_fly_string,false);if(key_document.ptr()==active_document.ptr()&&current_document_control(*next))focus_control(next.ptr());printf("FORMS|RADIO-ARROW|index=%zu\n",next_index);refresh_forms();return true;}
 }
 if(input && (input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox ||
              input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton)){
  if(code==57){mouse_event(*input,"click"_fly_string,false);printf("FORMS|TOGGLE-KEYBOARD|checked=%u\n",input->checked());refresh_forms();}
  return code==57;
 }
 if(input&&input->is_button()){
  if(code==28||code==57){click_control(*input);return true;}
  return false;
 }
 auto* textarea=as_if<Web::HTML::HTMLTextAreaElement>(target.ptr());
 if((input&&input->can_have_text_editing_cursor())||textarea){
  auto old=input?input->value():textarea->value();
  auto length=old.length_in_code_units();
  text_cursor=min(text_cursor,length);
  if(text_cursor && text_cursor<length && old.code_unit_at(text_cursor)>=0xdc00 && old.code_unit_at(text_cursor)<=0xdfff && old.code_unit_at(text_cursor-1)>=0xd800 && old.code_unit_at(text_cursor-1)<=0xdbff)++text_cursor;
  if(code==105||code==106||code==102||code==107){
   if(!(flags&1)&&text_anchor!=text_cursor){text_cursor=code==105?min(text_anchor,text_cursor):max(text_anchor,text_cursor);text_anchor=text_cursor;}
   else if(code==105&&text_cursor){--text_cursor;if(text_cursor&&old.code_unit_at(text_cursor)>=0xdc00&&old.code_unit_at(text_cursor)<=0xdfff&&old.code_unit_at(text_cursor-1)>=0xd800&&old.code_unit_at(text_cursor-1)<=0xdbff)--text_cursor;}
   else if(code==106&&text_cursor<length){++text_cursor;if(text_cursor<length&&old.code_unit_at(text_cursor)>=0xdc00&&old.code_unit_at(text_cursor)<=0xdfff)++text_cursor;}
   else if(code==102)text_cursor=0;
   else if(code==107)text_cursor=length;
   if(!(flags&1))text_anchor=text_cursor;
   sync_text_selection(*target);
   return true;
  }
  if(code==28){
   if(textarea){
    if(flags&6)return true;
   }else if(auto* form=input->form()){
    if(auto* default_button=form->default_button()){
     auto& default_button_element=default_button->form_associated_element_to_html_element();
     if(default_button_element.has_activation_behavior() && default_button->enabled()){
      mouse_event(default_button_element,"click"_fly_string,false);
      printf("FORMS|IMPLICIT-SUBMIT|trusted-default-button\n");
      if(page_id==0 && !https_document)
       script(doc,"formState.clicks===1 && formState.submitted===1 && formState.bad===0"sv);
      refresh_forms();
      return true;
     }
    }
    auto submitted=form->implicitly_submit_form();
    if(submitted.is_exception()){
     auto exception=Web::Bindings::exception_to_throw_completion(doc.vm(),submitted.release_error());
     if(auto window=doc.window())window->report_an_exception(exception.release_value());
     printf("FORMS|SUBMIT-ERROR\n");
     refresh_forms();
     return true;
    }
    printf("FORMS|IMPLICIT-SUBMIT|upstream\n");
    refresh_forms();
   }
   if(!textarea)return true;
  }
  if(flags&6)return true;
  bool line_break=textarea&&code==28;
  bool delete_forward=code==111;
  if(code!=14 && !delete_forward && !c && !line_break)return false;
  auto& text_target=*target;
  if(!control_enabled(text_target) || text_target.has_attribute(Web::HTML::AttributeNames::readonly)){printf("FORMS|READONLY-EDIT-IGNORED\n");return true;}
  auto maximum_length=input?input->max_length():textarea->max_length();
  auto edit_limit=maximum_length<0?size_t(96):min(size_t(96),size_t(maximum_length));
  auto old_length=old.length_in_code_units();
  auto selection_start=min(text_anchor,text_cursor),selection_end=max(text_anchor,text_cursor);
  if(code==14&&selection_start==selection_end&&!text_cursor)return true;
  if(delete_forward&&selection_start==selection_end&&text_cursor>=old_length)return true;
  if(code!=14&&!delete_forward&&old_length-(selection_end-selection_start)>=edit_limit){printf("FORMS|EDIT-LIMIT\n");return true;}
  auto input_type=code==14?"deleteContentBackward"_fly_string:delete_forward?"deleteContentForward"_fly_string:line_break?"insertLineBreak"_fly_string:"insertText"_fly_string;
  Optional<Utf16String> data=(code==14||delete_forward)?Optional<Utf16String>{}:line_break?Optional<Utf16String>{Utf16String::from_utf8("\n"sv)}:Utf16String::from_utf8(StringView{&c,1});
  if(!input_event(text_target,"beforeinput"_fly_string,input_type,data,true)){printf("FORMS|BEFOREINPUT-CANCELLED\n");refresh_forms();return true;}
  if(active_document.ptr()!=&doc||!current_document_control(text_target)||!control_enabled(text_target)||
     text_target.has_attribute(Web::HTML::AttributeNames::readonly)||(input&&!input->can_have_text_editing_cursor()))return true;
  auto erase_start=selection_start,erase_end=selection_end;
  if(selection_start==selection_end&&code==14){--erase_start;if(erase_start&&old.code_unit_at(erase_start)>=0xdc00&&old.code_unit_at(erase_start)<=0xdfff&&old.code_unit_at(erase_start-1)>=0xd800&&old.code_unit_at(erase_start-1)<=0xdbff)--erase_start;}
  else if(selection_start==selection_end&&delete_forward){++erase_end;if(erase_end<old_length&&old.code_unit_at(erase_end-1)>=0xd800&&old.code_unit_at(erase_end-1)<=0xdbff&&old.code_unit_at(erase_end)>=0xdc00&&old.code_unit_at(erase_end)<=0xdfff)++erase_end;}
  StringBuilder next(StringBuilder::Mode::UTF16);for(size_t i=0;i<erase_start;++i)next.append_code_unit(old.code_unit_at(i));
  if(line_break){next.append_code_unit('\n');text_cursor=erase_start+1;}else if(code!=14&&!delete_forward){next.append_code_unit(c);text_cursor=erase_start+1;}
  else text_cursor=erase_start;
  text_anchor=text_cursor;
  for(size_t i=erase_end;i<old_length;++i)next.append_code_unit(old.code_unit_at(i));
  auto edited_value=next.to_utf16_string();
  if(input){
   if(input->set_value(edited_value).is_exception())return true;
  }else textarea->set_value(edited_value);
  sync_text_selection(text_target);
  input_event(text_target,"input"_fly_string,input_type,data,false);
  if(input&&input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Password)printf("FORMS|EDIT|password\n");
  else printf("FORMS|EDIT|length=%zu\n",(input?input->value():textarea->value()).length_in_code_units());
  refresh_forms();return true;
 }
 if(is<Web::HTML::HTMLButtonElement>(*target) && (code==28||code==57)){click_control(*target);return true;}
 return false;
}
static void setup_forms(Web::DOM::Document& doc){
 mouse_down_target=nullptr;
 doc.realm().global_object().define_direct_property(JS::PropertyKey("Event"_utf16),&Web::Bindings::ensure_web_constructor<Web::Bindings::EventPrototype>(doc.realm(),"Event"_fly_string),JS::Attribute::Configurable);
 doc.realm().global_object().define_direct_property(JS::PropertyKey("MouseEvent"_utf16),&Web::Bindings::ensure_web_constructor<Web::Bindings::MouseEventPrototype>(doc.realm(),"MouseEvent"_fly_string),JS::Attribute::Configurable);
 script(doc,R"JS(
 globalThis.formState={bad:0,typed:0,submitted:0,focus:0,once:0,removed:0,order:[],clicks:0};
 var form=document.getElementById('entry'),field=document.getElementById('name'),city=document.getElementById('city'),result=document.getElementById('result');
 function verify(e){if(!e.target || !e.currentTarget || !e.isTrusted)formState.bad++;}
 form.addEventListener('probe',()=>formState.order.push('capture'),true);
 field.addEventListener('probe',()=>formState.order.push('target'));
 form.addEventListener('probe',()=>formState.order.push('bubble'));
 field.addEventListener('once',()=>formState.once++,{once:true});
 function removed(){formState.removed++}field.addEventListener('once',removed);field.removeEventListener('once',removed);
 for(var el of [field,city,document.getElementById('fixed')]){
  el.addEventListener('keydown',e=>{verify(e);if(e.key==='x')e.preventDefault()});
  el.addEventListener('keyup',verify);el.addEventListener('change',verify);
  el.addEventListener('beforeinput',e=>{verify(e);if(e.data==='!')e.preventDefault()});
  el.addEventListener('input',e=>{verify(e);formState.typed++;result.textContent='Editing local form.'});
  el.addEventListener('focus',e=>{verify(e);if(document.activeElement!==e.target)formState.bad++;formState.focus++});
 }
 document.getElementById('save').addEventListener('click',e=>{verify(e);formState.clicks++});
 document.getElementById('locked').addEventListener('click',()=>formState.bad++);
 form.addEventListener('submit',e=>{verify(e);if(e.submitter!==document.getElementById('save'))formState.bad++;e.preventDefault();formState.submitted++;result.textContent='Saved '+field.value+' in '+city.value+'.'});
 form.addEventListener('reset',e=>{verify(e);result.textContent='Form reset.'});
 field.dispatchEvent(new Event('probe',{bubbles:true}));field.dispatchEvent(new Event('once'));field.dispatchEvent(new Event('once'));
 true
 )JS"sv);
 script(doc,"formState.order.join(',')==='capture,target,bubble'"sv);
 script(doc,"formState.once===1"sv);script(doc,"formState.removed===0"sv);
 script(doc,"(field.value='temp\\ntext',field.value==='temptext' && formState.typed===0)"sv);
 script(doc,"(field.value='Ada',true)"sv);
 doc.heap().collect_garbage();
 script(doc,"document.getElementById('name').value==='Ada' && document.getElementById('city').value==='Paris' && formState.bad===0"sv);
 printf("FORMS|CHECK|propagation-once-remove-GC-and-real-values\n");
}
