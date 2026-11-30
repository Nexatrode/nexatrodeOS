/* SPDX-License-Identifier: BSD-2-Clause
 * Native test utility. No JavaScript navigation API or new browser authority.
 * Register an actual DOM beforeinput listener whose native callback exercises
 * the existing synchronous host-navigation boundary while form_key is active.
 */
static GC::Root<Web::HTML::HTMLInputElement> callback_probe_input;
static Utf16String callback_probe_value;
static bool callback_probe_navigated;
static void arm_editing_callback_probe(){
 auto element=control("selection-field"sv);auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr());VERIFY(input);
 focus_control(input);script(*active_document,R"JS((()=>{let f=document.getElementById('selection-field');f.value='abc';f.setSelectionRange(2,2);let seen=0;f.addEventListener('keydown',e=>{if(e.repeat&&e.key==='ArrowLeft'&&e.isTrusted)seen++});f.addEventListener('keyup',e=>{if(e.key==='ArrowLeft')__httpsCheck('selection-repeat-keyup',seen===1&&f.selectionStart===1&&f.selectionEnd===1)})})();true)JS"sv);
 VERIFY(form_key(105,2,0));VERIFY(input->selection_start()==1&&input->selection_end()==1);VERIFY(form_key(105,0,0));VERIFY(input->selection_start()==1&&input->selection_end()==1);
 callback_probe_input=input;callback_probe_value=input->value();callback_probe_navigated=false;
 auto callback=JS::NativeFunction::create(input->realm(),"nativeNavigationProbe"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{
  load_page(0,false,NavKind::Push);callback_probe_navigated=true;return JS::js_undefined();
 });
 auto listener=input->heap().allocate<Web::WebIDL::CallbackType>(*callback,input->realm());input->add_event_listener_without_options("beforeinput"_fly_string,Web::DOM::IDLEventListener::create(input->realm(),listener));
 printf("SELECTION|CALLBACK-PROBE|armed\n");
}
static void check_editing_callback_probe(){
 if(!callback_probe_navigated)return;
 VERIFY(callback_probe_input&&&callback_probe_input->document()!=active_document.ptr()&&callback_probe_input->value()==callback_probe_value);
 callback_probe_input=nullptr;callback_probe_value={};callback_probe_navigated=false;
 printf("SELECTION|CHECK|native-beforeinput-navigation-preserved\n");
}
