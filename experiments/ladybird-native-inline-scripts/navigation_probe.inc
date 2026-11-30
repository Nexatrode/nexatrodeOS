/* SPDX-License-Identifier: BSD-2-Clause */
// Native test utility: exercise existing synchronous navigation inside a real
// Window ErrorEvent callback; no JavaScript navigation API is added.
static GC::Root<Web::DOM::Document> inline_navigation_document;
static bool inline_navigation_finished;
static bool inline_parser_navigation_armed;
static void install_inline_navigation_probe(Web::DOM::Document& doc){
 VERIFY(https_document && active_document && !inline_navigation_document);
 inline_navigation_document=active_document;inline_navigation_finished=false;
 auto callback=JS::NativeFunction::create(doc.realm(),"nativeInlineErrorNavigation"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  VERIFY(inline_navigation_document && inline_navigation_document.ptr()==active_document.ptr());
  auto current=inline_navigation_document->current_script();VERIFY(current && current->id()=="navigate-error"sv);
  auto& event=as<Web::DOM::Event>(vm.argument(0).as_object());event.prevent_default();
  load_page(0,false,NavKind::Push);inline_navigation_finished=true;
  printf("INLINE|NAVIGATION|new-document-active-inside-error-listener\n");return JS::js_undefined();
 });
 auto listener=doc.heap().allocate<Web::WebIDL::CallbackType>(*callback,doc.realm());
 doc.window()->add_event_listener_without_options("error"_fly_string,Web::DOM::IDLEventListener::create(doc.realm(),listener));
 script(doc,"(window.addEventListener('error',__fixtureStale),setTimeout(__fixtureStale,60000),true)"sv);
 printf("INLINE|NAVIGATION-PROBE|armed\n");
}
static void arm_inline_navigation_probe(){install_inline_navigation_probe(*active_document);}
static void install_inline_parser_navigation_probe(Web::DOM::Document& doc){
 if(!inline_parser_navigation_armed)return;
 inline_parser_navigation_armed=false;install_inline_navigation_probe(doc);
 printf("INLINE|PARSE-NAVIGATION-PROBE|installed-before-parser\n");
}
static void check_inline_navigation_probe(){
 if(!inline_navigation_finished)return;
 VERIFY(inline_navigation_document && inline_navigation_document.ptr()!=active_document.ptr() && !inline_navigation_document->current_script());
 inline_navigation_document=nullptr;inline_navigation_finished=false;
 printf("INLINE|CHECK|error-navigation-restored-old-currentScript-and-released-probe\n");
}
