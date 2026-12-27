/* SPDX-License-Identifier: BSD-2-Clause
 * Native single-document interaction policy over genuine upstream DOM objects.
 * Included inside NativePaint after the renderer and key-map helpers.
 */
static GC::Ptr<Web::DOM::Element> control(StringView id){return active_document->get_element_by_id(MUST(FlyString::from_utf8(id)));}
static bool control_enabled(Web::DOM::Element& element){return !element.has_attribute(Web::HTML::AttributeNames::disabled);}
static void refresh_forms(){
 active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 script(*active_document,"formState.bad===0 && document.getElementById('fixed').value==='Read only' && document.getElementById('name').form===document.getElementById('entry')"sv);
 render(100,scroll_y);
}
static bool focus_event(Web::DOM::Element& target,FlyString type,bool bubbles,Web::DOM::Element* related){
 Web::Bindings::FocusEventInit init;init.bubbles=bubbles;init.related_target=related;
 auto event=Web::UIEvents::FocusEvent::create(target.realm(),type,init);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static Utf16String focus_value;
static void focus_control(Web::DOM::Element* target){
 auto& doc=*active_document;GC::Root<Web::DOM::Element> previous=const_cast<Web::DOM::Element*>(doc.active_element());
 GC::Root<Web::DOM::Element> next=target;if(next && !control_enabled(*next))return;if(previous.ptr()==next.ptr())return;
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(previous.ptr());input && input->value()!=focus_value){Web::Bindings::EventInit init;init.bubbles=true;auto change=Web::DOM::Event::create(doc.realm(),"change"_fly_string,init);input->dispatch_event(*change);}
 doc.set_focused_area(nullptr);
 if(previous){focus_event(*previous,"blur"_fly_string,false,next.ptr());focus_event(*previous,"focusout"_fly_string,true,next.ptr());}
 doc.set_focused_area(next.ptr());if(auto* input=as_if<Web::HTML::HTMLInputElement>(next.ptr()))focus_value=input->value();else focus_value={};
 if(next)for(auto const& box:controls)if(next->id().has_value() && box.id==next->id()->to_string()){
  if(box.y<scroll_y)scroll_y=max(0.f,box.y-8);
  else if(box.y+box.h>scroll_y+346)scroll_y=min(maximum_scroll,box.y+box.h-338);
 }
 if(next){focus_event(*next,"focus"_fly_string,false,previous.ptr());focus_event(*next,"focusin"_fly_string,true,previous.ptr());}
 printf("FORMS|FOCUS\n");
}
static void tab_focus(bool reverse){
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
 mouse_down_target=nullptr;
 if(!control_enabled(target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 mouse_down_target=&target;if(mouse_event(target,"mousedown"_fly_string,true))focus_control(&target);refresh_forms();
}
static void release_control(Web::DOM::Element* target){
 auto down=mouse_down_target;mouse_down_target=nullptr;if(!down)return;
 mouse_event(*down,"mouseup"_fly_string,false);
 if(down.ptr()==target && down->is_connected() && control_enabled(*down)){
  mouse_event(*down,"click"_fly_string,false);
  if(down->id().has_value() && down->id()->to_string()=="reset"_string){
   script(*active_document,"document.getElementById('name').value==='Ada' && document.getElementById('city').value==='Paris' && document.getElementById('result').textContent==='Form reset.'"sv);
   printf("FORMS|RESET-VERIFIED\n");
  }
  if(down->id().has_value() && down->id()->to_string()=="save"_string){
   script(*active_document,"formState.submitted>0 && document.getElementById('result').textContent==='Saved '+document.getElementById('name').value+' in '+document.getElementById('city').value+'.'"sv);
   printf("FORMS|SUBMIT-VERIFIED\n");
  }
 }
 printf("FORMS|CLICK\n");refresh_forms();
}
static void click_control(Web::DOM::Element& target){
 if(!control_enabled(target)){printf("FORMS|DISABLED-CLICK-IGNORED\n");return;}
 GC::Root<Web::DOM::Element> keep=&target;
 mouse_event(target,"mousedown"_fly_string,true);focus_control(&target);mouse_event(target,"mouseup"_fly_string,false);mouse_event(target,"click"_fly_string,false);
 if(target.id().has_value() && target.id()->to_string()=="reset"_string){
  script(*active_document,"document.getElementById('name').value==='Ada' && document.getElementById('city').value==='Paris' && document.getElementById('result').textContent==='Form reset.'"sv);
  printf("FORMS|RESET-VERIFIED\n");
 }
 if(target.id().has_value() && target.id()->to_string()=="save"_string){
  script(*active_document,"formState.submitted>0 && document.getElementById('result').textContent==='Saved '+document.getElementById('name').value+' in '+document.getElementById('city').value+'.'"sv);
  printf("FORMS|SUBMIT-VERIFIED\n");
 }
 printf("FORMS|CLICK\n");refresh_forms();
}
static bool input_event(Web::HTML::HTMLInputElement& input,FlyString type,FlyString input_type,Optional<Utf16String> data,bool cancelable){
 Web::Bindings::InputEventInit init;init.bubbles=true;init.cancelable=cancelable;init.input_type=input_type.to_string();init.data=move(data);
 auto event=Web::UIEvents::InputEvent::create_from_platform_event(input.realm(),type,init);event->set_is_trusted(true);return input.dispatch_event(*event);
}
static bool form_key(unsigned code,int value,int flags){
 auto& doc=*active_document;GC::Root<Web::DOM::Element> target=const_cast<Web::DOM::Element*>(doc.active_element());
 if(!target || target==doc.body())target=doc.document_element();
 if(!target)return false;
 char c=ascii(code,flags&1);String key=c?MUST(String::from_utf8(StringView{&c,1})):"Unidentified"_string;
 if(code==15)key="Tab"_string;else if(code==14)key="Backspace"_string;else if(code==28)key="Enter"_string;else if(code==57)key=" "_string;
 Web::Bindings::KeyboardEventInit init;init.bubbles=true;init.cancelable=true;init.key=key;init.shift_key=flags&1;init.ctrl_key=flags&2;init.alt_key=flags&4;init.repeat=value==2;
 auto event=Web::UIEvents::KeyboardEvent::create(doc.realm(),value?"keydown"_fly_string:"keyup"_fly_string,init);
 event->set_is_trusted(true);bool proceed=target->dispatch_event(*event);
 if(!value)return true;
 if(!target->is_connected())return true;
 if(!proceed){printf("FORMS|KEY-CANCELLED\n");refresh_forms();return true;}
 if(code==15){tab_focus(flags&1);refresh_forms();return true;}
 if(auto* input=as_if<Web::HTML::HTMLInputElement>(target.ptr())){
  if(code==28){auto save=control("save"sv);VERIFY(save);click_control(*save);return true;}
  if(flags&6)return true;
  if(code!=14 && !c)return false;
  if(!control_enabled(*input) || input->has_attribute(Web::HTML::AttributeNames::readonly)){printf("FORMS|READONLY-EDIT-IGNORED\n");return true;}
  if(input->value().length_in_code_units()>=96 && code!=14){printf("FORMS|EDIT-LIMIT\n");return true;}
  auto input_type=code==14?"deleteContentBackward"_fly_string:"insertText"_fly_string;
  Optional<Utf16String> data=code==14?Optional<Utf16String>{}:Utf16String::from_utf8(StringView{&c,1});
  if(!input_event(*input,"beforeinput"_fly_string,input_type,data,true)){printf("FORMS|BEFOREINPUT-CANCELLED\n");refresh_forms();return true;}
  auto old=input->value();auto count=old.length_in_code_units();
  if(code==14 && count){--count;if(count && old.code_unit_at(count)>=0xdc00 && old.code_unit_at(count)<=0xdfff && old.code_unit_at(count-1)>=0xd800 && old.code_unit_at(count-1)<=0xdbff)--count;}
  if(count>=96 && code!=14)return true;
  StringBuilder next(StringBuilder::Mode::UTF16);for(size_t i=0;i<count;++i)next.append_code_unit(old.code_unit_at(i));if(code!=14)next.append_code_unit(c);
  MUST(input->set_value(next.to_utf16_string()));
  input_event(*input,"input"_fly_string,input_type,data,false);printf("FORMS|EDIT\n");refresh_forms();return true;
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
