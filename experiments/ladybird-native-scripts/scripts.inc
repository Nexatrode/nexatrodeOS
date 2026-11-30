/* SPDX-License-Identifier: BSD-2-Clause */
// Guest assertions are deliberately written before the native script profile.
static unsigned script_trial;
static bool script_navigation;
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
 globalThis.reentrant=0;
 let first=document.createElement('script');first.setAttribute('src','assets/noop.js');first.addEventListener('load',()=>{let next=document.createElement('script');next.setAttribute('src','assets/reentrant-slow.js');document.documentElement.appendChild(next);});document.documentElement.appendChild(first);
 addEventListener('load',()=>__scriptCheck('reentrant-load-keeps-document-guard',reentrant===1));return true;
})())JS"sv);
 if(script_trial==7)script(doc,R"JS((()=>{
 addEventListener('error',()=>{throw new Error('listener failure');});
 let s=document.createElement('script');s.setAttribute('src','assets/throw.js');s.addEventListener('load',()=>__scriptCheck('throwing-error-listener-bounded',scriptErrors===1));document.documentElement.appendChild(s);return true;
})())JS"sv);
}
