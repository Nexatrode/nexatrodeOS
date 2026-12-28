/* SPDX-License-Identifier: BSD-2-Clause */
#include "window_host.h"
#include "headless_page.h"
#include "parser_bridge.h"
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <AK/Vector.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/VM.h>
#include <LibJS/Runtime/GlobalEnvironment.h>
#include <LibJS/Runtime/ExecutionContext.h>
#include <LibWeb/Bindings/Element.h>
#include <LibWeb/Bindings/HTMLElement.h>
#include <LibWeb/Bindings/CustomElementRegistry.h>
#include <LibWeb/Bindings/InterfaceObject.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/HTML/CustomElements/CustomElementRegistry.h>
#include <LibWeb/HTML/History.h>
#include <LibWeb/WebIDL/AbstractOperations.h>
#include <LibWeb/WebIDL/CallbackType.h>
#include <LibWeb/HTML/WindowProxy.h>
#include <LibWeb/HTML/BrowsingContext.h>
#include <LibWeb/HTML/TraversableNavigable.h>
#include <LibWeb/HTML/DocumentState.h>
#include <LibWeb/HTML/SessionHistoryEntry.h>
#include <LibWeb/HTML/PolicyContainers.h>
#include <LibWeb/ContentSecurityPolicy/PolicyList.h>
#include <LibWeb/HTML/Scripting/WindowEnvironmentSettingsObject.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/Bindings/PrincipalHostDefined.h>
#include <LibWeb/Page/Page.h>
#include <LibURL/Parser.h>
#include <stdio.h>
namespace NativeWindow {
extern "C" void native_browser_document_created(Web::DOM::Document*);
extern "C" void native_worker_browser_retire_document(Web::DOM::Document&) __attribute__((weak));
static unsigned realms;
static Vector<GC::Weak<Web::HTML::Window>> retired;
static GC::Weak<Web::DOM::Document> active_document;
static GC::Root<NativeWeb::HeadlessPageClient> active_client;
static unsigned consumed_frame_requests;
static GC::Root<Web::ContentSecurityPolicy::PolicyList> pending_response_policy;
// The mobile shell can move this single browser tab behind another app while
// its Window remains alive. Keep the host's visibility source across document
// replacement so pages activated in the background do not resume as visible.
static Web::HTML::VisibilityState system_visibility_state = Web::HTML::VisibilityState::Visible;
static char pending_response_url[2048];
bool has_pending_animation_frame_callbacks()
{
 auto document=active_document.ptr();
 auto window=document?document->window():nullptr;
 return window&&window->has_animation_frame_callbacks();
}
bool consume_frame_request()
{
 if (!active_client || active_client->frame_requests == consumed_frame_requests)
  return false;
 consumed_frame_requests = active_client->frame_requests;
 return true;
}
static void install_animation_frame_api(Web::HTML::Window& window);
static void active_document_changed(Web::DOM::Document& document)
{
 if(auto previous=active_document.ptr();previous&&previous!=&document&&native_worker_browser_retire_document)
  native_worker_browser_retire_document(*previous);
 active_document=GC::Weak<Web::DOM::Document>{document};
 // Keep upstream's traversable visibility source and the activated Document
 // in sync before parser callbacks or requestAnimationFrame work can run.
 if(auto navigable=document.navigable())if(auto traversable=navigable->traversable_navigable())
  traversable->set_system_visibility_state(system_visibility_state);
 document.set_initial_visibility_state(system_visibility_state);
 printf("WINDOW|SYSTEM-VISIBILITY|%s\n",system_visibility_state==Web::HTML::VisibilityState::Visible?"visible":"hidden");
 apply_pending_response_policy(document);
 if(auto window=document.window())install_animation_frame_api(*window);
 printf("WINDOW|ACTIVE-DOCUMENT|url=%s\n",document.url().serialize().to_byte_string().characters());
 native_browser_document_created(&document);
}
void expect_response_policy(char const* url,GC::Ref<Web::ContentSecurityPolicy::PolicyList> policy)
{
 VERIFY(url&&__builtin_strlen(url)<sizeof(pending_response_url));
 __builtin_strcpy(pending_response_url,url);
 pending_response_policy=GC::Root<Web::ContentSecurityPolicy::PolicyList>{policy};
}
void apply_pending_response_policy(Web::DOM::Document& document)
{
 if(!pending_response_policy)return;
 auto active_url=document.url().serialize().to_byte_string();
 if(active_url==pending_response_url){
  document.policy_container()->csp_list=*pending_response_policy;
  printf("CSP|RESPONSE-POLICY-ATTACHED|policies=%zu|url=%s\n",pending_response_policy->policies().size(),pending_response_url);
 }else{
  printf("CSP|STALE-RESPONSE-POLICY-DROPPED|url=%s\n",pending_response_url);
 }
 pending_response_policy={};pending_response_url[0]='\0';
}
extern "C" void native_browser_document_activated(Web::DOM::Document* document)
{
 if(document)active_document_changed(*document);
}
extern "C" void native_browser_set_system_visibility(unsigned visible)
{
 system_visibility_state=visible?Web::HTML::VisibilityState::Visible:Web::HTML::VisibilityState::Hidden;
 if(auto document=active_document.ptr())
  if(auto navigable=document->navigable())
   if(auto traversable=navigable->traversable_navigable())
    traversable->set_system_visibility_state(system_visibility_state);
 printf("WINDOW|SYSTEM-VISIBILITY|%s|source=mobile-app-switch\n",visible?"visible":"hidden");
}
static void new_document_created(Web::DOM::Document& document)
{
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 // A history navigation may construct its Document well before the navigation
 // commits. Let the active-document callback hand it to the browser host;
 // starting host workers here can attach them to a provisional document.
 (void)document;
 printf("WINDOW|NEW-DOCUMENT|deferred-until-activation\n");
#else
 native_browser_document_created(&document);
#endif
}
static void install_animation_frame_api(Web::HTML::Window& window)
{
 static Vector<GC::Weak<Web::HTML::Window>> installed_windows;
 for(auto const& installed:installed_windows)if(installed.ptr()==&window)return;
 auto& realm=window.realm();
 auto request=JS::NativeFunction::create(realm,"requestAnimationFrame"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto callback_value=vm.argument(0);
  if(!callback_value.is_function())return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAFunction,callback_value);
  auto& current_window=as<Web::HTML::Window>(vm.current_realm()->global_object());
  auto callback=vm.heap().allocate<Web::WebIDL::CallbackType>(callback_value.as_object(),Web::HTML::incumbent_realm());
  auto handle=current_window.request_animation_frame(callback);
  return JS::Value(static_cast<Web::WebIDL::UnsignedLong>(handle));
 });
 auto cancel=JS::NativeFunction::create(realm,"cancelAnimationFrame"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto handle=TRY(Web::WebIDL::convert_to_int<Web::WebIDL::UnsignedLong>(vm,vm.argument(0),Web::WebIDL::EnforceRange::No,Web::WebIDL::Clamp::No));
  auto& current_window=as<Web::HTML::Window>(vm.current_realm()->global_object());
  current_window.cancel_animation_frame(handle);
  return JS::js_undefined();
 });
 window.define_direct_property("requestAnimationFrame"_utf16_fly_string,request,JS::Attribute::Configurable|JS::Attribute::Writable);
 window.define_direct_property("cancelAnimationFrame"_utf16_fly_string,cancel,JS::Attribute::Configurable|JS::Attribute::Writable);
 // The constrained intrinsic profile constructs a real upstream Window but
 // does not install all HTML globals. Expose the two bindings needed by the
 // upstream autonomous custom-element path on each newly created realm.
 auto& html_element_constructor=Web::Bindings::ensure_web_constructor<Web::Bindings::HTMLElementPrototype>(realm,"HTMLElement"_fly_string);
 window.define_direct_property("HTMLElement"_utf16_fly_string,&html_element_constructor,JS::Attribute::Configurable|JS::Attribute::Writable);
 auto custom_elements_getter=JS::NativeFunction::create(realm,"customElements"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto& current_window=as<Web::HTML::Window>(vm.current_realm()->global_object());
  return JS::Value(current_window.custom_elements());
 });
 window.define_direct_accessor("customElements"_utf16_fly_string,custom_elements_getter,nullptr,JS::Attribute::Configurable|JS::Attribute::Enumerable);
 installed_windows.append(GC::Weak<Web::HTML::Window>{window});
 printf("WINDOW|ANIMATION-FRAME-API|installed=1\n");
}
#ifdef NATIVE_SESSION_STORAGE_TAB_CONTEXT
// The headless candidate models one browser tab. Keep its browsing context
// alive while replacing Documents so upstream TraversableNavigable continues
// to own the same session-storage shed across address-bar navigations.
static Vector<GC::Root<Web::Page>> tab_pages;
static Vector<GC::Root<Web::HTML::BrowsingContext>> tab_contexts;
static Vector<GC::Root<Web::HTML::TraversableNavigable>> tab_navigables;
#endif
GC::Ref<Web::DOM::Document> replace(Web::DOM::Document& previous,char const* address){
 using namespace Web;
 if(native_worker_browser_retire_document)native_worker_browser_retire_document(previous);
 // Traversal can replace a provisional or failed page before its asynchronous
 // parser completion runs. Release that parser's rooted session before the
 // new Document is installed, otherwise repeated Back/Reload cycles consume
 // the native parser quota.
 NativeHTML::cancel(previous);
 // Run Ladybird's document teardown before detaching the old browsing context.
 // In particular, destroy() removes document-scoped event-loop tasks and
 // performs unloading cleanup, which disconnects observers that can otherwise
 // keep retired image elements alive across navigation.
 // The bootstrap document can be replaced before a Window has been associated
 // with it. Upstream unloading cleanup requires the relevant global to be a
 // Window; defer that cleanup for this provisional document rather than
 // asserting while the first real page is being created.
 if(previous.window()&&!previous.has_been_destroyed())previous.destroy();
 if(active_client){active_client->set_active_document_callback(nullptr);active_client->set_new_document_callback(nullptr);}
 auto& vm=previous.vm();
 if(auto window=previous.window()){
  retired.append(GC::Weak<Web::HTML::Window>(*window));
  window->clear_map_of_active_timers();
  HTML::relevant_settings_object(*window).discard_environment();
  previous.set_focused_area(nullptr);previous.set_navigable(nullptr);
  printf("WINDOW|RETIRED|timers-cleared-and-settings-discarded\n");
 }
 GC::Root<HTML::Window> created_window;
 auto context=JS::Realm::initialize_host_defined_realm(vm,
  [&](JS::Realm& realm)->JS::Object*{created_window=HTML::Window::create(realm);return created_window.ptr();},
  [&](JS::Realm& realm)->JS::Object*{VERIFY(created_window);auto proxy=realm.create<HTML::WindowProxy>(realm);proxy->set_window(*created_window);return proxy.ptr();});
 VERIFY(!context.is_error());auto execution=context.release_value();auto& realm=*execution->realm;
#ifdef NATIVE_SESSION_STORAGE_TAB_CONTEXT
 GC::Ref<Page> page = [&]() -> GC::Ref<Page> {
  if(!tab_pages.is_empty())return *tab_pages.first();
  auto client=realm.heap().allocate<NativeWeb::HeadlessPageClient>();
  active_client=GC::Root<NativeWeb::HeadlessPageClient>{*client};
  auto created=Page::create(vm,client);client->attach(*created);tab_pages.append(GC::Root<Page>(*created));return created;
 }();
#else
 auto client=realm.heap().allocate<NativeWeb::HeadlessPageClient>();active_client=GC::Root<NativeWeb::HeadlessPageClient>{*client};auto page=Page::create(vm,client);client->attach(*page);
#endif
 auto url=URL::Parser::basic_parse(StringView{address,__builtin_strlen(address)});VERIFY(url.has_value());
 auto origin=url->scheme()=="https"sv?url->origin():URL::Origin::create_opaque();
 HTML::WindowEnvironmentSettingsObject::setup(*page,*url,execution->copy(),nullptr,*url,origin);
 auto document=GC::make_root(DOM::Document::create(realm,*url));
 active_document=GC::Weak<DOM::Document>{*document};
 auto& window=as<HTML::Window>(realm.global_object());document->set_window(window);window.set_associated_document(*document);
 install_animation_frame_api(window);
 document->set_origin(origin);document->set_policy_container(realm.heap().allocate<HTML::PolicyContainer>(realm.heap()));document->set_allow_declarative_shadow_roots(true);
#ifdef NATIVE_SESSION_STORAGE_TAB_CONTEXT
 GC::Root<HTML::BrowsingContext> bc;
 GC::Root<HTML::TraversableNavigable> nav;
 auto& proxy=as<HTML::WindowProxy>(realm.global_environment().global_this_value());
 if(tab_contexts.is_empty()){
  bc=GC::make_root(HTML::BrowsingContext::create_native_layout_context(page,*document));
  bc->set_window_proxy(proxy);
  nav=GC::make_root(HTML::TraversableNavigable::create_native_layout_viewport(page,*document));
  tab_contexts.append(bc);tab_navigables.append(nav);
  printf("WINDOW|TAB-CONTEXT|CREATED\n");
 }else{
  bc=*tab_contexts.first();nav=*tab_navigables.first();
  auto state=HTML::DocumentState::create();state->set_origin(origin);state->set_about_base_url(*url);state->set_document_id(document->unique_id());state->set_ever_populated(true);
  auto entry=nav->active_session_history_entry();VERIFY(entry);
  entry->set_url(*url);entry->set_document_state(state);document->set_latest_entry(entry);
  bc->set_active_document(*document);document->set_browsing_context(*bc);bc->set_window_proxy(proxy);
  nav->set_active_document(*document);
  printf("WINDOW|TAB-CONTEXT|REUSED\n");
 }
#else
 auto bc=GC::make_root(HTML::BrowsingContext::create_native_layout_context(page,*document));
 bc->set_window_proxy(as<HTML::WindowProxy>(realm.global_environment().global_this_value()));
 auto nav=GC::make_root(HTML::TraversableNavigable::create_native_layout_viewport(page,*document));
#endif
 nav->set_viewport_size({696,346});HTML::principal_realm_settings_object(realm).execution_ready=true;
 // Documents start hidden until a browser host establishes the active tab's
 // visibility. This native shell has one foreground top-level tab, so publish
 // that state before scripts can schedule rendering callbacks.
 document->set_initial_visibility_state(HTML::VisibilityState::Visible);
 auto stale=JS::NativeFunction::create(realm,"__fixtureStale"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{printf("WINDOW|STALE-CALLBACK|FAIL\n");VERIFY_NOT_REACHED();});
 auto done=JS::NativeFunction::create(realm,"__fixtureDone"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{VERIFY(vm.argument(0).to_boolean());printf("WINDOW|CHECK|timers-Promise-microtask-order-and-cancellation\n");return JS::js_undefined();});
 auto page_transition=JS::NativeFunction::create(realm,"__fixturePageTransitionCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{bool valid=vm.argument(0).to_boolean();printf("WINDOW|CHECK|native-pageshow-PageTransitionEvent|ok=%u\n",valid?1:0);VERIFY(valid);return JS::js_undefined();});
 window.define_direct_property("__fixtureStale"_utf16_fly_string,stale,0);
 window.define_direct_property("__fixtureDone"_utf16_fly_string,done,0);
 window.define_direct_property("__fixturePageTransitionCheck"_utf16_fly_string,page_transition,0);
 VERIFY(document->window()==&window && window.document().ptr()==document.ptr() && nav->active_window()==&window);
 vm.pop_execution_context(); // The settings object owns a copy; no per-navigation VM stack leak.
 VERIFY(active_client);active_client->set_active_document_callback(&active_document_changed);active_client->set_new_document_callback(&new_document_created);
 ++realms;printf("WINDOW|REALM|generation=%u|actual-Window-WindowProxy-and-settings\n",realms);
 return *document;
}
GC::Ptr<Web::DOM::Document> current_document(){return active_document.ptr();}
bool history_can_traverse(int direction){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if((direction!=-1&&direction!=1)||tab_navigables.is_empty())return false;
 auto traversable=tab_navigables.first().ptr();auto steps=traversable->get_all_used_history_steps();
 auto current=steps.find_first_index(traversable->current_session_history_step());
 return current.has_value()&&((direction<0&&current.value()>0)||(direction>0&&current.value()+1<steps.size()));
#else
 (void)direction;return false;
#endif
}
int current_history_step(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(tab_navigables.is_empty())return -1;
 return tab_navigables.first()->current_session_history_step();
#else
 return -1;
#endif
}
int current_history_api_index(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(!active_document)return -1;
 auto history=active_document->history();
 return static_cast<int>(history->m_index);
#else
 return -1;
#endif
}
bool current_history_auto_scroll_restoration(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(!active_document)return true;
 auto mode=active_document->history()->scroll_restoration();
 if(mode.is_error())return true;
 return mode.release_value()==Web::Bindings::ScrollRestoration::Auto;
#else
 return true;
#endif
}
bool current_history_entry_ever_populated(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(tab_navigables.is_empty())return false;
 auto entry=tab_navigables.first()->current_session_history_entry();
 return entry&&entry->document_state()->ever_populated();
#else
 return true;
#endif
}
bool traverse_by_delta(int delta){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(!delta||tab_navigables.is_empty()||!active_document)return false;
 auto traversable=tab_navigables.first().ptr();auto steps=traversable->get_all_used_history_steps();
 auto current=steps.find_first_index(traversable->current_session_history_step());
 if(!current.has_value())return false;
 auto target=static_cast<long long>(current.value())+delta;
 if(target<0||target>=static_cast<long long>(steps.size()))return false;
 traversable->traverse_the_history_by_delta(delta,active_document.ptr());
 printf("WINDOW|HISTORY-DELTA|delta=%d|from=%d|to=%d\n",delta,traversable->current_session_history_step(),steps[static_cast<size_t>(target)]);
 return true;
#else
 (void)delta;return false;
#endif
}
bool traverse_to_url(char const* address,int direction){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 using namespace Web;
 if(!address||!address[0]||(direction!=-1&&direction!=1)||tab_navigables.is_empty()||!active_document)return false;
 auto traversable=tab_navigables.first().ptr();
 auto current_step=traversable->current_session_history_step();
 Optional<int> target_step;
 for(auto const& entry:traversable->session_history_entries()){
  if(!entry->step().has<int>())continue;
  auto step=entry->step().get<int>();
  if((direction<0&&step>=current_step)||(direction>0&&step<=current_step))continue;
  if(entry->url().serialize()!=StringView{address,__builtin_strlen(address)})continue;
  if(!target_step.has_value()||(direction<0?step>target_step.value():step<target_step.value()))target_step=step;
 }
 if(!target_step.has_value())return false;
 auto used_steps=traversable->get_all_used_history_steps();
 auto current_index=used_steps.find_first_index(current_step);
 auto target_index=used_steps.find_first_index(target_step.value());
 if(!current_index.has_value()||!target_index.has_value()||current_index.value()==target_index.value())return false;
 auto delta=static_cast<int>(target_index.value())-static_cast<int>(current_index.value());
 traversable->traverse_the_history_by_delta(delta,active_document.ptr());
 printf("WINDOW|HISTORY-TRAVERSE|delta=%d|url=%s\n",delta,address);
 return true;
#else
 (void)address;(void)direction;
 return false;
#endif
}
void audit_retired(JS::VM& vm){
 if(retired.is_empty()){printf("WINDOW|CHECK|retired-realms-collected|count=0|history-retained=0\n");return;}
 vm.heap().collect_garbage();vm.heap().collect_garbage();
 unsigned count=0,history_retained=0;
 for(auto const& weak:retired){
  if(!weak){++count;continue;}
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
  // Native history traversal can legitimately keep a prior Document alive
  // for restoration. Accept that only when an entry explicitly names that
  // Document; an unowned live Window is still a leak.
  auto document_id=weak->associated_document().unique_id();bool owned_by_history=false;
  if(!tab_navigables.is_empty())for(auto const& entry:tab_navigables.first()->get_session_history_entries()){
   auto state=entry->document_state();if(state&&state->document_id().has_value()&&state->document_id().value()==document_id){owned_by_history=true;break;}
  }
  VERIFY(owned_by_history);++history_retained;
#else
  VERIFY(!weak);
#endif
 }
 // This one-tab native profile keeps only a bounded number of BFCache-like
 // Documents alive; all other retired realms must collect.
 VERIFY(history_retained<=8);
 retired.clear();printf("WINDOW|CHECK|retired-realms-collected|count=%u|history-retained=%u\n",count,history_retained);
}
void install_jobs(JS::VM& vm){
 // HTML-style Promise jobs share the same queue as queueMicrotask. Preserve
 // each job's realm/script and suppress callbacks belonging to retired realms.
 vm.host_enqueue_promise_job=[&vm](GC::Ref<GC::Function<JS::ThrowCompletionOr<JS::Value>()>> job,JS::Realm* realm){
  // HostEnqueuePromiseJob permits a null realm. Keep it null for execution;
  // the active document is only a routing/lifetime hint for this single-page
  // browser profile, matching upstream's implied-document fallback.
  GC::Ptr<Web::HTML::EnvironmentSettingsObject> job_settings;
  if(realm)job_settings=&Web::HTML::principal_realm_settings_object(*realm);
  GC::Ptr<Web::HTML::EnvironmentSettingsObject> owner_settings=job_settings;
  if(!owner_settings){auto document=active_document.ptr();if(document)owner_settings=&Web::HTML::principal_realm_settings_object(document->realm());}
  auto* queue_document=owner_settings?owner_settings->responsible_document().ptr():nullptr;
  auto script_or_module=vm.get_active_script_or_module();
  Web::HTML::queue_a_microtask(queue_document,GC::create_function(vm.heap(),[job_settings,owner_settings,job,script_or_module,&vm]{
   if(owner_settings&&owner_settings->discarded()){printf("WINDOW|RETIRED-JOB-SUPPRESSED\n");return;}
   if(job_settings){
    Web::HTML::TemporaryExecutionContext context{*job_settings,Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
    job_settings->realm_execution_context().script_or_module=script_or_module;
    auto result=job->function()();job_settings->realm_execution_context().script_or_module=Empty{};
    if(result.is_error()){auto document=job_settings->responsible_document();if(document&&document->window())document->window()->report_an_exception(result.release_error().value());printf("SITE|SCRIPT-ERROR|job\n");}
   }else{
    // With a null realm the VM may not have a running context. Upstream uses
    // a dummy one so NativeFunction jobs still have a valid caller context.
    auto dummy=JS::ExecutionContext::create(0,ReadonlySpan<JS::Value>{},0);
    dummy->script_or_module=script_or_module;vm.push_execution_context(*dummy);
    auto result=job->function()();vm.pop_execution_context();
    if(result.is_error()){auto document=owner_settings?owner_settings->responsible_document():nullptr;if(document&&document->window())document->window()->report_an_exception(result.release_error().value());printf("SITE|SCRIPT-ERROR|job\n");}
   }
  }));
 };
 vm.host_promise_job_queue_is_empty=[](){return Web::HTML::main_thread_event_loop().microtask_queue_empty();};
}
}
