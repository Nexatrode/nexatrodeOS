/* SPDX-License-Identifier: BSD-2-Clause */
// Guest assertions are deliberately written before the native script profile.
static unsigned script_trial;
static bool script_navigation;
static void budget_probe(GC::Ref<Web::DOM::Document> doc,String label,unsigned turns=0){
 VERIFY(active_document.ptr()==doc.ptr() && NativeScripts::active(*doc));
 if(NativeScripts::pending() || NativeLinks::pending() || NativeResources::pending() || Web::ResourceLoader::the().pending_loads() || doc->anything_is_delaying_the_load_event() || !doc->scripts_to_execute_as_soon_as_possible().is_empty() || !doc->scripts_to_execute_in_order_as_soon_as_possible().is_empty()){
  VERIFY(turns<128);Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(doc->heap(),[doc,label,turns]{budget_probe(doc,label,turns+1);}));return;
 }
 if(label=="styles-do-not-consume-script-budget"sv)VERIFY(doc->style_sheets().length()==8);
 printf("SCRIPT|CHECK|%s\n",label.to_byte_string().characters());
 if(label=="script-outstanding-limit"sv)script(*doc,R"JS((()=>{let s=document.createElement('script');s.setAttribute('src','assets/noop.js');s.addEventListener('load',()=>__scriptBudgetReady('script-budget-recovery',true));s.addEventListener('error',()=>__scriptBudgetReady('script-budget-recovery',false));document.documentElement.appendChild(s);return true})())JS"sv);
}
static void setup_script_checks(Web::DOM::Document& doc){
 auto check=JS::NativeFunction::create(doc.realm(),"__scriptCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=MUST(vm.argument(0).to_string(vm));if(!vm.argument(1).to_boolean()){printf("SCRIPT|FAIL|%s\n",label.to_byte_string().characters());VERIFY_NOT_REACHED();}
  printf("SCRIPT|CHECK|%s\n",label.to_byte_string().characters());return JS::js_undefined();
 });doc.realm().global_object().define_direct_property("__scriptCheck"_utf16_fly_string,check,0);
 auto nav=JS::NativeFunction::create(doc.realm(),"__scriptNavigate"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{script_navigation=true;load_page(0,false);script_navigation=false;printf("SCRIPT|NAVIGATED|same-stack\n");return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__scriptNavigate"_utf16_fly_string,nav,0);
 script(doc,R"JS((()=>{
 __scriptCheck('real-element-identity',document.createElement('script') instanceof HTMLScriptElement);
 globalThis.scriptEvents=[];globalThis.scriptErrors=0;
 addEventListener('error',e=>{__scriptCheck('cancelable-Window-ErrorEvent',e instanceof ErrorEvent&&e.cancelable&&e.error!==undefined);scriptErrors++;e.preventDefault();});
 document.addEventListener('DOMContentLoaded',()=>{scriptEvents.push('dcl');__scriptCheck('DOMContentLoaded-interactive',document.readyState==='interactive');});
 addEventListener('load',()=>{scriptEvents.push('load');__scriptCheck('Window-load-complete',document.readyState==='complete');});
 return true;
})())JS"sv);
 auto burst=JS::NativeFunction::create(doc.realm(),"__scriptBurst"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{
 script_navigation=true;
 for(unsigned n=0;n<7;++n){load_page(1,false);if(n==0)script(*active_document,"(()=>{for(let i=0;i<8;i++){let s=document.createElement('script');s.setAttribute('src','assets/noop.js');document.documentElement.appendChild(s);}return true})()"sv);}
 script_navigation=false;printf("SCRIPT|BURST|queued-navigation\n");return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__scriptBurst"_utf16_fly_string,burst,0);
 auto settled=JS::NativeFunction::create(doc.realm(),"__scriptBudgetReady"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=MUST(vm.argument(0).to_string(vm));if(!vm.argument(1).to_boolean()){printf("SCRIPT|FAIL|%s\n",label.to_byte_string().characters());VERIFY_NOT_REACHED();}
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(active_document->heap(),[doc=GC::Ref{*active_document},label]{budget_probe(doc,label);}));return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__scriptBudgetReady"_utf16_fly_string,settled,0);
 auto budget=JS::NativeFunction::create(doc.realm(),"__scriptBudget"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto mode=vm.argument(0).as_i32();VERIFY(mode==17||mode==18);script_navigation=true;
  for(unsigned n=0;n<2;++n){load_page(1,false);script(*active_document,mode==17?R"JS((()=>{for(let i=0;i<8;i++){let l=document.createElement('link');l.setAttribute('rel','stylesheet');l.setAttribute('href','assets/theme.css');document.documentElement.appendChild(l);}return true})())JS"sv:R"JS((()=>{for(let i=0;i<8;i++){let s=document.createElement('script');s.setAttribute('src','assets/noop.js');document.documentElement.appendChild(s);}return true})())JS"sv);}
  if(mode==18)load_page(1,false);
  script(*active_document,mode==17?R"JS((()=>{let s=document.createElement('script');s.setAttribute('src','assets/noop.js');s.addEventListener('load',()=>__scriptBudgetReady('styles-do-not-consume-script-budget',true));s.addEventListener('error',()=>__scriptBudgetReady('styles-do-not-consume-script-budget',false));document.documentElement.appendChild(s);return true})())JS"sv:R"JS((()=>{let s=document.createElement('script');s.setAttribute('src','assets/noop.js');s.addEventListener('error',()=>__scriptBudgetReady('script-outstanding-limit',true));s.addEventListener('load',()=>__scriptBudgetReady('script-outstanding-limit',false));document.documentElement.appendChild(s);return true})())JS"sv);
  script_navigation=false;return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__scriptBudget"_utf16_fly_string,budget,0);
 if(!script_trial || script_navigation)return;
 if(script_trial==1)script(doc,R"JS((()=>{
 globalThis.dynamicOrder=[];globalThis.dynamicLoads=0;
 function add(src,ordered){let s=document.createElement('script');s.setAttribute('src','assets/'+src);if(ordered)s.async=false;
 s.addEventListener('load',()=>{if(++dynamicLoads===4)__scriptCheck('dynamic-default-and-ordered',dynamicOrder.join(',')==='fast,slow,ordered-slow,ordered-fast');});document.documentElement.appendChild(s);return s;}
 let slow=add('slow.js',false);__scriptCheck('dynamic-async-default',slow.async===true);add('fast.js',false);
 add('ordered-slow.js',true);add('ordered-fast.js',true);
 return true;
})())JS"sv);
 if(script_trial==2)script(doc,R"JS((()=>{
 globalThis.failures=0;globalThis.executionLoads=0;
 function add(src,type){let s=document.createElement('script');if(type)s.setAttribute('type',type);s.setAttribute('src',src);s.addEventListener('error',()=>{failures++;if(failures===5)__scriptCheck('resource-errors-separated',true);});s.addEventListener('load',()=>{executionLoads++;if(executionLoads===2)__scriptCheck('execution-errors-still-load',scriptErrors===2);});document.documentElement.appendChild(s);return s;}
 add('');add('http://[');add('assets/missing.js');add('assets/photo.png');add('assets/over-limit.js');
 add('assets/bad.js');add('assets/throw.js');
 let inert=document.createElement('script');inert.setAttribute('type','application/json');inert.textContent='not javascript';document.documentElement.appendChild(inert);
 __scriptCheck('inert-data-block',inert instanceof HTMLScriptElement);return true;
})())JS"sv);
 if(script_trial==3)script(doc,R"JS((()=>{
 globalThis.stableRuns=0;globalThis.stableLoads=0;
 let s=document.createElement('script');s.async=false;s.setAttribute('src','assets/stable-slow.js');s.addEventListener('load',()=>{
  stableLoads++;__scriptCheck('started-src-detach-reinsert',stableRuns===1&&stableLoads===1);
  s.setAttribute('src','assets/throw.js');s.parentNode.removeChild(s);document.documentElement.appendChild(s);
 });document.documentElement.appendChild(s);s.setAttribute('src','assets/throw.js');s.parentNode.removeChild(s);document.documentElement.appendChild(s);
 let missing=document.createElement('script');document.documentElement.appendChild(missing);__scriptCheck('missing-src-inert',missing.async===true);
 let m=document.createElement('script');m.setAttribute('type','module');m.setAttribute('src','assets/throw.js');m.addEventListener('error',()=>__scriptCheck('unsupported-module-error',true));document.documentElement.appendChild(m);
 let map=document.createElement('script');map.setAttribute('type','importmap');map.textContent='{}';map.addEventListener('error',()=>__scriptCheck('unsupported-importmap-error',true));document.documentElement.appendChild(map);
 let exact=document.createElement('script');exact.setAttribute('src','assets/exact-limit.js');exact.addEventListener('load',()=>__scriptCheck('exact-response-limit',globalThis.exactLimit===1));document.documentElement.appendChild(exact);
 return true;
})())JS"sv);
 if(script_trial==4)script(doc,R"JS((()=>{
 globalThis.quotaLoaded=0;globalThis.quotaFailed=0;
 for(let i=0;i<10;i++){let s=document.createElement('script');s.setAttribute('src','assets/noop.js');s.addEventListener('load',()=>{quotaLoaded++;});s.addEventListener('error',()=>quotaFailed++);document.documentElement.appendChild(s);}
 setTimeout(()=>__scriptCheck('admission-quota-and-usability',quotaLoaded===8&&quotaFailed===2),100);
 return true;
})())JS"sv);
 if(script_trial==5)script(doc,R"JS((()=>{
 let s=document.createElement('script');s.async=false;s.setAttribute('src','assets/noop.js');s.addEventListener('load',()=>{queueMicrotask(__fixtureStale);Promise.resolve().then(__fixtureStale);__scriptNavigate();__scriptCheck('load-navigation-handler-finished',true);});document.documentElement.appendChild(s);
 let later=document.createElement('script');later.async=false;later.setAttribute('src','assets/stale.js');later.addEventListener('load',__fixtureStale);document.documentElement.appendChild(later);return true;
})())JS"sv);
 if(script_trial==6)script(doc,R"JS((()=>{
 let s=document.createElement('script');s.setAttribute('src','assets/missing.js');s.addEventListener('error',()=>{__scriptNavigate();__scriptCheck('error-navigation-handler-finished',true);});document.documentElement.appendChild(s);return true;
})())JS"sv);
 if(script_trial==8)script(doc,R"JS((()=>{
 globalThis.parserOrder=[];
 document.addEventListener('DOMContentLoaded',()=>__scriptCheck('parser-defer-order-and-async-precedence',parserOrder.join(',')==='async,defer-slow,defer-fast'));
 return true;
})())JS"sv);
 if(script_trial==9)script(doc,R"JS((()=>{
 globalThis.asyncFinished=false;
 document.addEventListener('DOMContentLoaded',()=>__scriptCheck('async-does-not-delay-DOMContentLoaded',!asyncFinished));
 addEventListener('load',()=>__scriptCheck('async-delays-Window-load',asyncFinished));return true;
})())JS"sv);
 if(script_trial==10)script(doc,"(setTimeout(__scriptBurst,80),true)"sv);
 if(script_trial==11)script(doc,R"JS((()=>{
 let s=document.createElement('script');s.setAttribute('src','assets/noop.js');s.addEventListener('load',()=>{__scriptNavigate();__scriptCheck('remaining-old-load-listeners-suppressed',true);});s.addEventListener('load',__fixtureStale);document.documentElement.appendChild(s);return true;
})())JS"sv);
 if(script_trial==12)script(doc,R"JS((()=>{
 addEventListener('error',()=>{__scriptNavigate();__scriptCheck('Window-error-navigation-finished',true);});
 let s=document.createElement('script');s.async=false;s.setAttribute('src','assets/throw.js');s.addEventListener('load',__fixtureStale);document.documentElement.appendChild(s);
 let later=document.createElement('script');later.async=false;later.setAttribute('src','assets/stale.js');document.documentElement.appendChild(later);return true;
})())JS"sv);
 if(script_trial==13)script(doc,R"JS((()=>{
 __scriptCheck('parser-data-types-and-inline-classic',globalThis.parserClassic===1 && globalThis.parserData===undefined && globalThis.parserModule===undefined && globalThis.parserMap===undefined);
 let errors=0;for(let id of ['parser-module','parser-map'])document.getElementById(id).addEventListener('error',()=>{if(++errors===2)__scriptCheck('parser-unsupported-types-error',true);});
 let empty=document.getElementById('parser-empty');empty.addEventListener('load',()=>__scriptCheck('parser-empty-becomes-dynamic',true));empty.addEventListener('error',()=>__scriptCheck('parser-empty-becomes-dynamic',false));empty.setAttribute('src','assets/noop.js');return true;
})())JS"sv);
 if(script_trial==14)script(doc,R"JS((()=>{
 let e=document.getElementById('parser-eof');e.addEventListener('load',__fixtureStale);e.addEventListener('error',__fixtureStale);e.setAttribute('src','assets/stale.js');
 setTimeout(()=>__scriptCheck('EOF-marked-script-inert',scriptErrors===0),80);return true;
})())JS"sv);
 if(script_trial==15)script(doc,"(document.getElementById('photo').addEventListener('load',()=>{__scriptNavigate();__scriptCheck('image-load-navigation-finished',true)}),true)"sv);
 if(script_trial==16)script(doc,"(document.getElementById('corrupt').addEventListener('error',()=>{__scriptNavigate();__scriptCheck('image-error-navigation-finished',true)}),true)"sv);
 if(script_trial==17)script(doc,"(setTimeout(()=>__scriptBudget(17),80),true)"sv);
 if(script_trial==18)script(doc,"(setTimeout(()=>__scriptBudget(18),80),true)"sv);
 if(script_trial==19)script(doc,"(document.addEventListener('readystatechange',()=>{if(document.readyState==='interactive'){__scriptNavigate();__scriptCheck('readiness-navigation-finished',true)}}),true)"sv);
 if(script_trial==20)script(doc,"(document.addEventListener('DOMContentLoaded',()=>{__scriptNavigate();__scriptCheck('DOMContentLoaded-navigation-finished',true)}),true)"sv);
 if(script_trial==21)script(doc,R"JS((()=>{
 globalThis.reentrant=0;
 let first=document.createElement('script');first.setAttribute('src','assets/noop.js');first.addEventListener('load',()=>{let next=document.createElement('script');next.setAttribute('src','assets/reentrant-slow.js');document.documentElement.appendChild(next);});document.documentElement.appendChild(first);
 addEventListener('load',()=>__scriptCheck('reentrant-load-keeps-document-guard',reentrant===1));return true;
})())JS"sv);
 if(script_trial==7)script(doc,R"JS((()=>{
 addEventListener('error',()=>{throw new Error('listener failure');});
 let s=document.createElement('script');s.setAttribute('src','assets/throw.js');s.addEventListener('load',()=>__scriptCheck('throwing-error-listener-bounded',scriptErrors===1));document.documentElement.appendChild(s);return true;
})())JS"sv);
}
