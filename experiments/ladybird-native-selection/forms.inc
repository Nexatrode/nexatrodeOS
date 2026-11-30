/* SPDX-License-Identifier: BSD-2-Clause
 * Native single-document interaction policy over genuine upstream DOM objects.
 * Included inside NativePaint after the renderer and key-map helpers.
 */
static GC::Ptr<Web::DOM::Element> control(StringView id){return active_document->get_element_by_id(MUST(FlyString::from_utf8(id)));}
static bool control_enabled(Web::DOM::Element& element){return !element.has_attribute(Web::HTML::AttributeNames::disabled);}
static void refresh_forms(){
 auto document=active_document;if(!document||NativePage::failure)return;
 document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 if(active_document!=document||NativePage::failure)return;
 if(!https_document)script(*document,"formState.bad===0 && scheduleState.bad===0 && scheduleState.focus>=formState.focus && window.event===undefined && document.getElementById('fixed').value==='Read only' && document.getElementById('name').form===document.getElementById('entry')"sv);
 if(active_document==document&&!NativePage::failure)render(100,scroll_y);
}
static bool focus_event(Web::DOM::Element& target,FlyString type,bool bubbles,Web::DOM::Element* related){
 Web::Bindings::FocusEventInit init;init.bubbles=bubbles;init.related_target=related;
 auto event=Web::UIEvents::FocusEvent::create(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static Utf16String focus_value;
static void reveal_control(Web::DOM::Element* target){
 if(!target || !target->is_connected())return;
 cancel_scroll_restore();active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 for(auto const& box:controls)if(box.target.ptr()==target){scroll_y=NativeHistory::reveal(scroll_y,maximum_scroll,346,box.y,box.h);printf("HISTORY|FOCUS-REVEAL|y=%.0f|h=%.0f|scroll=%.0f|id=%s\n",box.y,box.h,scroll_y,box.id.to_byte_string().characters());break;}
}
static unsigned focus_epoch;
static bool boxed_control(Web::DOM::Element& element){for(auto const& hit:controls)if(hit.target.ptr()==&element)return true;return false;}
static bool live_control(Web::DOM::Document& document,Web::DOM::Element& element){
 auto current=[&]{return active_document.ptr()==&document&&!NativePage::failure&&&element.document()==&document&&element.is_connected()&&control_enabled(element);};
 if(!current())return false;
 document.update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 return current()&&boxed_control(element);
}

static void focus_control(Web::DOM::Element* target){
 auto document=active_document;if(!document||NativePage::failure)return;
 GC::Root<Web::DOM::Element> previous=const_cast<Web::DOM::Element*>(document->active_element()),next=target;
 document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 if(NativePage::failure||active_document!=document)return;
 if(next&&(&next->document()!=document.ptr()||!next->is_connected()||!control_enabled(*next)||!boxed_control(*next)))return;
 if(previous==next){reveal_control(next.ptr());return;}
 auto epoch=++focus_epoch;
 auto current=[&]{return active_document==document&&focus_epoch==epoch&&!NativePage::failure;};
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(previous.ptr());input&&input->value()!=focus_value){
  focus_value=input->value();Web::Bindings::EventInit init;init.bubbles=true;auto change=Web::DOM::Event::create(document->realm(),"change"_fly_string,init);input->dispatch_event(*change);if(!current())return;
 }
 document->set_focused_area(nullptr);
 if(previous){focus_event(*previous,"blur"_fly_string,false,next.ptr());if(!current())return;focus_event(*previous,"focusout"_fly_string,true,next.ptr());if(!current())return;}
 if(next&&!live_control(*document,*next))return;
 if(!current())return;
 document->set_focused_area(next.ptr());if(auto* input=as_if<Web::HTML::HTMLInputElement>(next.ptr())){focus_value=input->value();editing_view(*input).follow=true;}else focus_value={};
 if(next){focus_event(*next,"focus"_fly_string,false,previous.ptr());if(!current())return;focus_event(*next,"focusin"_fly_string,true,previous.ptr());if(!current())return;}
 if(next&&document->active_element()==next.ptr())reveal_control(next.ptr());printf("FORMS|FOCUS\n");
}
static void tab_focus(bool reverse){
 if(https_document){
  Vector<GC::Root<Web::DOM::Element>> candidates;
  active_document->for_each_in_inclusive_subtree_of_type<Web::DOM::Element>([&](auto& element){
   for(auto const& hit:controls)if(hit.target.ptr()==&element && control_enabled(element)){candidates.append(GC::make_root(element));break;}
   return Web::TraversalDecision::Continue;
  });
  if(candidates.is_empty())return;
  int index=reverse?0:-1;for(size_t i=0;i<candidates.size();++i)if(candidates[i].ptr()==active_document->active_element())index=i;
  auto next=(index+(reverse?-1:1)+int(candidates.size()))%int(candidates.size());focus_control(candidates[next].ptr());return;
 }

 static StringView const order[]={"name"sv,"city"sv,"save"sv,"reset"sv,"fixed"sv};
 int current=reverse?0:-1;for(unsigned i=0;i<5;++i)if(control(order[i]).ptr()==active_document->active_element())current=i;
 for(unsigned step=1;step<=5;++step){unsigned index=(current+(reverse?-int(step):int(step))+10)%5;auto next=control(order[index]);if(next && control_enabled(*next)){focus_control(next.ptr());return;}}
}
static bool mouse_event(Web::DOM::Element& target,FlyString type,bool down){
 Web::Bindings::MouseEventInit init;init.bubbles=true;init.cancelable=true;init.button=0;init.buttons=down?1:0;
 init.client_x=pointer_x-52;init.client_y=pointer_y-92;
 auto event=Web::UIEvents::MouseEvent::create(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static void press_control(Web::DOM::Element& target){
 mouse_down_target=nullptr;auto document=active_document;GC::Root<Web::DOM::Element> keep=&target;
 if(!control_enabled(target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 mouse_down_target=&target;
 if(mouse_event(target,"mousedown"_fly_string,true)&&document==active_document&&target.is_connected()){
  // Compute the pointer default against the actual value window that was
  // visible before focusing. Focus listeners may replace the DOM or range.
  focus_control(&target);
  if(document==active_document&&!NativePage::failure&&document->active_element()==&target&&target.is_connected()){
   document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
   if(!NativePage::failure)if(auto* input=as_if<Web::HTML::HTMLInputElement>(&target)){
    editing_view(*input).follow=false;point_input(*input,pointer_x-52);
   }
  }
 }
 if(document==active_document)refresh_forms();
}
static void release_control(Web::DOM::Element* target){
 auto down=mouse_down_target;mouse_down_target=nullptr;auto document=active_document;
 if(!down||!document||!live_control(*document,*down))return;
 mouse_event(*down,"mouseup"_fly_string,false);
 if(!live_control(*document,*down))return;
 if(down.ptr()==target)mouse_event(*down,"click"_fly_string,false);
 if(active_document!=document||NativePage::failure)return;
 printf("FORMS|CLICK\n");refresh_forms();
}
static void click_control(Web::DOM::Element& target){
 auto document=active_document;GC::Root<Web::DOM::Element> keep=&target;
 if(!document||!live_control(*document,target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 bool focus=mouse_event(target,"mousedown"_fly_string,true);
 if(!live_control(*document,target))return;
 if(focus)focus_control(&target);
 if(!live_control(*document,target))return;
 mouse_event(target,"mouseup"_fly_string,false);
 if(!live_control(*document,target))return;
 mouse_event(target,"click"_fly_string,false);
 if(active_document!=document||NativePage::failure)return;
 printf("FORMS|CLICK\n");refresh_forms();
}
static bool input_event(Web::HTML::HTMLInputElement& input,FlyString type,FlyString input_type,Optional<Utf16String> data,bool cancelable){
 Web::Bindings::InputEventInit init;init.bubbles=true;init.cancelable=cancelable;init.input_type=input_type.to_string();init.data=move(data);
 auto event=Web::UIEvents::InputEvent::create_from_platform_event(input.realm(),type,init);event->set_is_trusted(true);return input.dispatch_event(*event);
}
static bool form_key(unsigned code,int value,int flags){
 auto document=active_document;auto& doc=*document;GC::Root<Web::DOM::Element> original_focus=const_cast<Web::DOM::Element*>(doc.active_element());auto target=original_focus;
 if(!target||target==doc.body())target=doc.document_element();if(!target)return false;
 char c=ascii(code,flags&1);String key=c?MUST(String::from_utf8(StringView{&c,1})):"Unidentified"_string;
 switch(code){case 15:key="Tab"_string;break;case 14:key="Backspace"_string;break;case 28:key="Enter"_string;break;case 105:key="ArrowLeft"_string;break;case 106:key="ArrowRight"_string;break;case 102:key="Home"_string;break;case 107:key="End"_string;break;case 111:key="Delete"_string;break;case 42:case 54:key="Shift"_string;break;case 29:case 97:key="Control"_string;break;}
 Web::Bindings::KeyboardEventInit init;init.bubbles=true;init.cancelable=true;init.key=key;init.shift_key=flags&1;init.ctrl_key=flags&2;init.alt_key=flags&4;init.repeat=value==2;
 auto event=Web::UIEvents::KeyboardEvent::create(doc.realm(),value?"keydown"_fly_string:"keyup"_fly_string,init);event->set_is_trusted(true);bool proceed=target->dispatch_event(*event);
 if(!value)return true;
 auto current=[&]{return active_document==document&&!NativePage::failure&&target->is_connected()&&&target->document()==document.ptr()&&doc.active_element()==original_focus.ptr();};
 if(!current())return true;
 if(!proceed){printf("FORMS|KEY-CANCELLED\n");refresh_forms();return true;}
 if(code==15){tab_focus(flags&1);refresh_forms();return true;}
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(target.ptr())){
  doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);if(!current()||!boxed_control(*target)||!control_enabled(*input))return true;
  if(code==28){auto save=control("save"sv);if(save)click_control(*save);return true;}
  if(flags&4)return true;
  auto& view=editing_view(*input);
  if((flags&2)&&code==30){set_input_range(*input,{0,input->value().length_in_code_units(),false});refresh_forms();return true;}
  if(flags&2)return true;
  bool motion=code==105||code==106||code==102||code==107;
  if(motion){
   if(!editing_boundaries(view,*input))return true;
   auto move=code==105?NativeEditing::Move::Left:code==106?NativeEditing::Move::Right:code==102?NativeEditing::Move::Home:NativeEditing::Move::End;
   set_input_range(*input,NativeEditing::move_range(input_range(*input),view.bounds,move,flags&1));refresh_forms();return true;
  }
  bool deleting=code==14||code==111;if(!deleting&&!c)return false;
  if(input->has_attribute(Web::HTML::AttributeNames::readonly)){printf("FORMS|READONLY-EDIT-IGNORED\n");return true;}
  auto replacement=deleting?Utf16String{}:Utf16String::from_utf8(StringView{&c,1});auto range=input_range(*input);
  if(deleting){if(!editing_boundaries(view,*input))return true;range=NativeEditing::erase_range(range,view.bounds,code==14);}
  if(!NativeEditing::allow_insert(input->value().length_in_code_units(),range,replacement.length_in_code_units())){printf("FORMS|EDIT-LIMIT\n");return true;}
  if(deleting&&range.start==range.end)return true;
  auto input_type=deleting?(code==14?"deleteContentBackward"_fly_string:"deleteContentForward"_fly_string):"insertText"_fly_string;
  Optional<Utf16String> data=deleting?Optional<Utf16String>{}:replacement;
  if(!input_event(*input,"beforeinput"_fly_string,input_type,data,true)){printf("FORMS|BEFOREINPUT-CANCELLED\n");if(document==active_document)refresh_forms();return true;}
  // User handlers can change the value/range, readonly/type, focus or document.
  // Revalidate identity and geometry after callbacks, then read actual DOM state.
  if(!current())return true;doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);
  if(!current()||!boxed_control(*target)||!control_enabled(*input)||input->has_attribute(Web::HTML::AttributeNames::readonly))return true;
  range=input_range(*input);
  if(deleting){auto& updated=editing_view(*input);if(!editing_boundaries(updated,*input))return true;range=NativeEditing::erase_range(range,updated.bounds,code==14);}
  if(!NativeEditing::allow_insert(input->value().length_in_code_units(),range,replacement.length_in_code_units()))return true;
  if(deleting&&range.start==range.end)return true;
  auto edited=input->set_range_text(replacement,range.start,range.end,Web::Bindings::SelectionMode::End);
  if(edited.is_exception()){NativePage::fail("Native input replacement failed");return true;}
  editing_view(*input).follow=true;input_event(*input,"input"_fly_string,input_type,data,false);printf("FORMS|EDIT\n");if(document==active_document)refresh_forms();return true;
 }
 if(is<Web::HTML::HTMLButtonElement>(*target)&&(code==28||code==57)){click_control(*target);return true;}return false;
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
