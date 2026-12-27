/* SPDX-License-Identifier: BSD-2-Clause */
// Native package/parser boundary. Script state and ordering live in LibWeb cells.
#include "scripts.h"
#include "images.h"
#include "link_transport.h"
#include "linked_resource_limits.h"
#include "resources.h"
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/Bindings/Event.h>
#include <LibWeb/Bindings/HTMLScriptElement.h>
#include <LibWeb/Bindings/ErrorEvent.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/HTML/Scripting/ClassicScript.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <stdio.h>
namespace NativeScripts {
using namespace Web;
class Session final:public JS::Cell {
 GC_CELL(Session,JS::Cell);GC_DECLARE_ALLOCATOR(Session);
public:
 explicit Session(DOM::Document& d):document(&d){}
 GC::Ptr<DOM::Document> document;
 unsigned admitted=0,loads=0;bool parsed=false,dcl=false,loaded=false,retired=false;
 Vector<GC::Weak<HTML::HTMLScriptElement>> elements;
private:
 void visit_edges(Visitor& v) override{Base::visit_edges(v);v.visit(document);}
};
GC_DEFINE_ALLOCATOR(Session);
static GC::Root<Session> current;
static unsigned outstanding;
static Vector<GC::Weak<Session>> retired;
static Vector<GC::Weak<HTML::Script>> retired_scripts;
bool active(DOM::Document const& doc){return current && current->document.ptr()==&doc && !current->retired && !HTML::relevant_settings_object(const_cast<DOM::Document&>(doc)).discarded();}
unsigned pending(){return current?current->loads:0;}
void begin(DOM::Document& doc){VERIFY(!current);NativeLinks::initialize(doc);current=doc.heap().allocate<Session>(doc);NativeImages::initialize(doc);doc.realm().global_object().define_intrinsic_accessor("HTMLScriptElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLScriptElementPrototype>(realm,"HTMLScriptElement"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("ErrorEvent"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::ErrorEventPrototype>(realm,"ErrorEvent"_fly_string);});doc.set_ready_to_run_scripts();doc.update_readiness(HTML::DocumentReadyState::Loading);}
void parser_created(HTML::HTMLScriptElement& el){el.native_parser_created();}
bool admit(HTML::HTMLScriptElement& el){
 if(!active(el.document()) || current->admitted==8){printf("SCRIPT|LIMIT|document-admission\n");return false;}
 ++current->admitted;current->elements.append(GC::Weak<HTML::HTMLScriptElement>(el));return true;
}
void error(HTML::HTMLScriptElement& el){
 Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(el.heap(),[self=GC::Ref{el}]{
  if(!active(self->document())){printf("SCRIPT|STALE-TASK-SUPPRESSED\n");return;}
  self->dispatch_event(DOM::Event::create(self->realm(),HTML::EventNames::error));
 }));
}
void fetch(HTML::HTMLScriptElement& el,URL::URL url,GC::Ref<Completion> done){
 VERIFY(active(el.document()));auto session=GC::Ref{*current};
 if(outstanding==16 || ResourceLoader::the().pending_loads()>=32){
  Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(el.heap(),[done]{done->function()(nullptr);}));printf("SCRIPT|LIMIT|outstanding-loads\n");return;
 }
 ++outstanding;++session->loads;
 NativeLinks::fetch(el.document(),move(url),GC::create_function(el.heap(),[session,done,self=GC::Ref{el}](bool ok,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes){
  VERIFY(outstanding && session->loads);--outstanding;--session->loads;
  if(session->retired || !active(self->document())){self->native_retire();printf("SCRIPT|STALE-COMPLETION-SUPPRESSED\n");return;}
  auto mime=response.header_list()->get("Content-Type"sv);
  auto source=String::from_utf8(bytes);
  if(!ok || !mime.has_value() || mime.value()!="text/javascript"sv || !NativeResourceLimits::admits_linked_bytes(bytes.size()) || source.is_error()){
   printf("SCRIPT|RESOURCE-ERROR\n");done->function()(nullptr);return;
  }
  auto address=response.url_list().first();auto script=HTML::ClassicScript::create(address.serialize().to_byte_string(),source.value().bytes_as_string_view(),self->document().relevant_settings_object(),address);
  retired_scripts.append(GC::Weak<HTML::Script>(*script));done->function()(script);
 }),true);
}
void parser_finished(DOM::Document& doc){
 VERIFY(active(doc)); // Preparation happens exactly once at the Rust script-end handoff; EOF markers stay authoritative.
 current->parsed=true;doc.update_readiness(HTML::DocumentReadyState::Interactive);
 if(!active(doc))return; // Readiness listeners may synchronously replace the page.
 pump(); // Queue/dispatch native parse completion before pumping transport callbacks.
}
void pump(){
 if(!current || !current->parsed)return;auto session=GC::Root<Session>{current};auto doc=GC::Root<DOM::Document>{session->document};
 auto& deferred=doc->scripts_to_execute_when_parsing_has_finished();
 // Conservative inherited stylesheet gate, deliberately not full parser/style blocking.
 if(!NativeLinks::pending())while(!deferred.is_empty() && deferred.first()->is_ready_to_be_parser_executed()){
  auto el=GC::Root<HTML::HTMLScriptElement>{deferred.take_first()};el->execute_script();if(!active(*doc))return;
 }
 if(deferred.is_empty() && !session->dcl){
  session->dcl=true;Bindings::EventInit init;init.bubbles=true;doc->dispatch_event(DOM::Event::create(doc->realm(),HTML::EventNames::DOMContentLoaded,init));if(!active(*doc))return;
 }
 if(session->dcl && !session->loaded && !pending() && !NativeResources::pending() && !NativeLinks::pending() && doc->scripts_to_execute_as_soon_as_possible().is_empty() && doc->scripts_to_execute_in_order_as_soon_as_possible().is_empty() && !doc->anything_is_delaying_the_load_event()){
  session->loaded=true;doc->update_readiness(HTML::DocumentReadyState::Complete);if(!active(*doc))return;
  doc->window()->dispatch_event(DOM::Event::create(doc->realm(),HTML::EventNames::load));if(!active(*doc))return;
  printf("SCRIPT|DOCUMENT-COMPLETE|admitted=%u|pending=0|guards=0\n",session->admitted);
 }
}
void retire(){
 if(!current)return;auto s=current;NativeImages::retire(*s->document);s->retired=true;
 for(auto const& el:s->elements)if(el)el->native_retire();
 auto& doc=*s->document;doc.scripts_to_execute_when_parsing_has_finished().clear();doc.scripts_to_execute_as_soon_as_possible().clear();doc.scripts_to_execute_in_order_as_soon_as_possible().clear();
 VERIFY(!doc.current_script() || doc.vm().has_running_execution_context());
 retired.append(GC::Weak<Session>(*s));s->document=nullptr;current=nullptr;
 printf("SCRIPT|RETIRED|queues-cleared\n");
}
void audit(){
 VERIFY(current && !outstanding);current->vm().heap().collect_garbage();current->vm().heap().collect_garbage();
 unsigned sessions=0,records=0;for(auto const& s:retired){VERIFY(!s);++sessions;}retired.clear();
 // Current document's records remain live; count only collected retired records.
 for(auto const& s:retired_scripts)if(!s)++records;
 printf("SCRIPT|CHECK|retired-sessions-collected|count=%u|records=%u|outstanding=0\n",sessions,records);
 retired_scripts.remove_all_matching([](auto const& s){return !s;});
}
}
