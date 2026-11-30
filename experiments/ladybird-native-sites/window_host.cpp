/* SPDX-License-Identifier: BSD-2-Clause */
#include "window_host.h"
#include "headless_page.h"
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
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/HTML/WindowProxy.h>
#include <LibWeb/HTML/BrowsingContext.h>
#include <LibWeb/HTML/TraversableNavigable.h>
#include <LibWeb/HTML/PolicyContainers.h>
#include <LibWeb/HTML/Scripting/WindowEnvironmentSettingsObject.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/Bindings/PrincipalHostDefined.h>
#include <LibWeb/Page/Page.h>
#include <LibURL/Parser.h>
#include <stdio.h>
namespace NativeWindow {
static unsigned realms;
static Vector<GC::Weak<Web::HTML::Window>> retired;
GC::Ref<Web::DOM::Document> replace(Web::DOM::Document& previous,char const* address){
 using namespace Web;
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
 auto client=realm.heap().allocate<NativeWeb::HeadlessPageClient>();auto page=Page::create(vm,client);client->attach(*page);
 auto url=URL::Parser::basic_parse(StringView{address,__builtin_strlen(address)});VERIFY(url.has_value());
 auto origin=url->scheme()=="https"sv?url->origin():URL::Origin::create_opaque();
 HTML::WindowEnvironmentSettingsObject::setup(*page,*url,execution->copy(),nullptr,*url,origin);
 auto document=GC::make_root(DOM::Document::create(realm,*url));
 auto& window=as<HTML::Window>(realm.global_object());document->set_window(window);window.set_associated_document(*document);
 document->set_origin(origin);document->set_policy_container(realm.heap().allocate<HTML::PolicyContainer>(realm.heap()));
 auto bc=GC::make_root(HTML::BrowsingContext::create_native_layout_context(page,*document));
 bc->set_window_proxy(as<HTML::WindowProxy>(realm.global_environment().global_this_value()));
 auto nav=GC::make_root(HTML::TraversableNavigable::create_native_layout_viewport(page,*document));
 nav->set_viewport_size({696,346});HTML::principal_realm_settings_object(realm).execution_ready=true;
 auto stale=JS::NativeFunction::create(realm,"__fixtureStale"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{printf("WINDOW|STALE-CALLBACK|FAIL\n");VERIFY_NOT_REACHED();});
 auto done=JS::NativeFunction::create(realm,"__fixtureDone"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{VERIFY(vm.argument(0).to_boolean());printf("WINDOW|CHECK|timers-Promise-microtask-order-and-cancellation\n");return JS::js_undefined();});
 window.define_direct_property("__fixtureStale"_utf16_fly_string,stale,0);
 window.define_direct_property("__fixtureDone"_utf16_fly_string,done,0);
 VERIFY(document->window()==&window && window.document().ptr()==document.ptr() && nav->active_window()==&window);
 vm.pop_execution_context(); // The settings object owns a copy; no per-navigation VM stack leak.
 ++realms;printf("WINDOW|REALM|generation=%u|actual-Window-WindowProxy-and-settings\n",realms);
 return *document;
}
void audit_retired(JS::VM& vm){
 VERIFY(!retired.is_empty());
 vm.heap().collect_garbage();vm.heap().collect_garbage();
 unsigned count=0;for(auto const& weak:retired){VERIFY(!weak);++count;}
 retired.clear();printf("WINDOW|CHECK|retired-realms-collected|count=%u\n",count);
}
void install_jobs(JS::VM& vm){
 // HTML-style Promise jobs share the same queue as queueMicrotask. Preserve
 // each job's realm/script and suppress callbacks belonging to retired realms.
 vm.host_enqueue_promise_job=[&vm](GC::Ref<GC::Function<JS::ThrowCompletionOr<JS::Value>()>> job,JS::Realm* realm){
  VERIFY(realm);GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings=&Web::HTML::principal_realm_settings_object(*realm);
  auto script_or_module=vm.get_active_script_or_module();
  Web::HTML::queue_a_microtask(settings->responsible_document().ptr(),GC::create_function(vm.heap(),[settings,job,script_or_module,&vm]{
   if(settings->discarded()){printf("WINDOW|RETIRED-JOB-SUPPRESSED\n");return;}
   Web::HTML::TemporaryExecutionContext context{*settings,Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
   settings->realm_execution_context().script_or_module=script_or_module;
   auto result=job->function()();settings->realm_execution_context().script_or_module=Empty{};
   if(result.is_error()){auto document=settings->responsible_document();VERIFY(document && document->window());document->window()->report_an_exception(result.release_error().value());printf("SITE|SCRIPT-ERROR|job\n");}
  }));
 };
 vm.host_promise_job_queue_is_empty=[](){return Web::HTML::main_thread_event_loop().microtask_queue_empty();};
}
}
