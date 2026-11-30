/* SPDX-License-Identifier: BSD-2-Clause */
static void setup_link_checks(Web::DOM::Document& doc){
 auto check=JS::NativeFunction::create(doc.realm(),"__linkCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  VERIFY(vm.argument(0).is_int32() && vm.argument(1).to_boolean());auto step=vm.argument(0).as_i32();
  struct Expected{char const* rgb;unsigned sheets;};
  static Expected expected[]={{"rgb(68, 85, 102)",2},{"rgb(17, 34, 51)",1},{"rgb(68, 85, 102)",2},{"rgb(170, 51, 119)",2},{"rgb(17, 34, 51)",1},{"rgb(170, 51, 119)",2},{"rgb(17, 136, 85)",3},{"rgb(170, 51, 119)",3},{"rgb(170, 51, 119)",2},{"rgb(170, 51, 119)",2},{"rgb(17, 34, 51)",1},{"rgb(17, 34, 51)",1},{"rgb(68, 85, 102)",2},{"rgb(17, 34, 51)",2},{"rgb(68, 85, 102)",2},{"rgb(68, 85, 102)",2}};
  VERIFY(step>=0 && size_t(step)<sizeof(expected)/sizeof(expected[0]));auto& doc=*active_document;
  NativeCSS::flush(doc);auto probe=doc.get_element_by_id("sheet-probe"_fly_string);VERIFY(probe && probe->computed_properties());
  auto actual=probe->computed_properties()->property(Web::CSS::PropertyID::Color).to_string(Web::CSS::SerializationMode::Normal);
  printf("LINK|STYLE|step=%d|sheets=%zu|color=%s\n",step,doc.style_sheets().length(),actual.to_byte_string().characters());
  VERIFY(actual==StringView{expected[step].rgb,__builtin_strlen(expected[step].rgb)} && doc.style_sheets().length()==expected[step].sheets);
  unsigned links=0;doc.for_each_in_inclusive_subtree_of_type<Web::DOM::Element>([&](auto& e){if(e.local_name()=="link"sv){VERIFY(is<Web::HTML::HTMLLinkElement>(e));++links;}return Web::TraversalDecision::Continue;});VERIFY(links>=3);
  if(step==15){status_text="Upstream stylesheets and JavaScript updates passed.";MUST(doc.get_element_by_id("stylesheet-status"_fly_string)->set_text_content("Upstream stylesheets and JavaScript updates passed."_utf16));printf("LINK|CHECK|all-16-lifecycle-stages-passed\n");}
  return JS::js_undefined();
 });
 doc.realm().global_object().define_direct_property("__linkCheck"_utf16_fly_string,check,0);
 auto regression=JS::NativeFunction::create(doc.realm(),"__linkRegressionCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto stage=vm.argument(0).as_i32();auto& doc=*active_document;
  if(!vm.argument(1).to_boolean()){printf("LINK|REGRESSION-FAIL|stage=%d|JS-invariant\n",stage);VERIFY_NOT_REACHED();}
  VERIFY(stage>=0 && stage<6);bool waiting=stage==2||stage==4;
  if(waiting && (!doc.anything_is_delaying_the_load_event() || NativeLinks::pending()!=1)){printf("LINK|REGRESSION-FAIL|stage=%d|replacement-load-guard\n",stage);VERIFY_NOT_REACHED();}
  NativeCSS::flush(doc);auto element=doc.get_element_by_id("sheet-probe"_fly_string);VERIFY(element&&element->computed_properties());
  auto actual=element->computed_properties()->property(Web::CSS::PropertyID::Color).to_string(Web::CSS::SerializationMode::Normal);
  char const* colors[]={"rgb(68, 85, 102)","rgb(17, 136, 85)","rgb(17, 34, 51)","rgb(170, 51, 119)","rgb(17, 34, 51)","rgb(170, 51, 119)"};
  VERIFY(actual==StringView{colors[stage],__builtin_strlen(colors[stage])} && doc.style_sheets().length()==(waiting?1:2));
  printf("LINK|REGRESSION|stage=%d|delayed=%u|pending=%u|sheets=%zu|color=%s\n",stage,doc.anything_is_delaying_the_load_event(),NativeLinks::pending(),doc.style_sheets().length(),actual.to_byte_string().characters());
  if(stage==5){VERIFY(!doc.anything_is_delaying_the_load_event() && !NativeLinks::pending());printf("LINK|CHECK|rel-and-reentrant-load-error-regressions-passed\n");}
  return JS::js_undefined();
 });
 doc.realm().global_object().define_direct_property("__linkRegressionCheck"_utf16_fly_string,regression,0);
 auto deferred=JS::NativeFunction::create(doc.realm(),"__linkRegressionDefer"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto phase=vm.argument(0).as_i32();VERIFY(phase==2||phase==4);
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(active_document->heap(),[doc=GC::Ref{*active_document},phase]{
   VERIFY(doc.ptr()==active_document.ptr());
   script(*doc,phase==2?"(__linkRegressionCheck(2,true),true)"sv:"(__linkRegressionCheck(4,true),true)"sv);
  }));
  return JS::js_undefined();
 });
 doc.realm().global_object().define_direct_property("__linkRegressionDefer"_utf16_fly_string,deferred,0);
}
static void run_link_checks(Web::DOM::Document& doc){
 script(doc,R"JS(
 (()=>{
 let theme=document.getElementById('theme'),over=document.getElementById('override'),parent=theme.parentNode;
 let loaded=(link,action,success=true)=>new Promise(resolve=>{
  link.addEventListener(success?'load':'error',function done(){link.removeEventListener(success?'load':'error',done);resolve(true)});action();
 });
 __linkCheck(0,theme.sheet!==null && over.sheet!==null && document.styleSheets.length===2 && document.styleSheets.item(0)===theme.sheet && document.styleSheets.item(1)===over.sheet);
 over.disabled=true;__linkCheck(1,over.sheet===null);
 loaded(over,()=>over.disabled=false).then(ok=>{
  __linkCheck(2,ok);return loaded(over,()=>over.href='assets/swap.css');
 }).then(ok=>{
  __linkCheck(3,ok);over.rel='';__linkCheck(4,over.sheet===null);return loaded(over,()=>over.rel='STYLESHEET');
 }).then(ok=>{
  __linkCheck(5,ok);globalThis.dynamicSheet=document.createElement('link');dynamicSheet.rel='stylesheet';dynamicSheet.href='assets/green.css';return loaded(dynamicSheet,()=>parent.appendChild(dynamicSheet));
 }).then(ok=>{
  __linkCheck(6,ok);return loaded(dynamicSheet,()=>parent.insertBefore(dynamicSheet,theme));
 }).then(ok=>{
  __linkCheck(7,ok && document.styleSheets.item(0)===dynamicSheet.sheet);parent.removeChild(dynamicSheet);__linkCheck(8,dynamicSheet.sheet===null);globalThis.dynamicSheet=null;
  return loaded(over,()=>{over.href='assets/green.css';over.href='assets/swap.css'});
 }).then(ok=>{
  __linkCheck(9,ok);return loaded(over,()=>over.href='assets/missing.css',false);
 }).then(ok=>{
  __linkCheck(10,ok && over.sheet===null);return loaded(over,()=>over.href='assets/first.js',false);
 }).then(ok=>{
  __linkCheck(11,ok && over.sheet===null);return loaded(over,()=>over.href='assets/override.css');
 }).then(ok=>{
  __linkCheck(12,ok);over.media='not all';__linkCheck(13,true);over.media='';__linkCheck(14,true);
  let gone=document.createElement('link');gone.rel='stylesheet';gone.href='assets/green.css';gone.addEventListener('load',__fixtureStale);gone.addEventListener('error',__fixtureStale);parent.appendChild(gone);parent.removeChild(gone);
  setTimeout(()=>__linkCheck(15,true),60);
 });return true;
 })()
 )JS"sv);
 printf("LINK|TEST-STARTED\n");
}

static void run_link_regressions(Web::DOM::Document& doc){
 script(doc,R"JS(
 (()=>{
 let over=document.getElementById('override'),old=over.sheet;
 over.rel='STYLESHEET extra';__linkRegressionCheck(0,old!==null && over.sheet===old && document.styleSheets.length===2);
 let loaded=(action)=>new Promise(resolve=>{let done=()=>{over.removeEventListener('load',done);resolve(true)};over.addEventListener('load',done);action()});
 let replaceInHandler=(first,second,stage,success)=>new Promise(resolve=>{
  let event=success?'load':'error';
  let firstDone=()=>{
   over.removeEventListener(event,firstDone);
   let secondDone=()=>{over.removeEventListener('load',secondDone);resolve(true)};
   over.addEventListener('load',secondDone);over.href=second;
   __linkRegressionDefer(stage);
  };
  over.addEventListener(event,firstDone);over.href=first;
 });
 loaded(()=>{over.href='assets/green.css';over.rel='extra STYLEsheet'}).then(ok=>{
  __linkRegressionCheck(1,ok);return replaceInHandler('assets/override.css','assets/swap.css',2,true);
 }).then(ok=>{
  __linkRegressionCheck(3,ok);return replaceInHandler('assets/missing.css','assets/swap.css',4,false);
 }).then(ok=>__linkRegressionCheck(5,ok));
 return true;
 })()
 )JS"sv);
}
