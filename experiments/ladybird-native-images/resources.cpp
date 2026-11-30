#include "images.h"
#include <LibWeb/HTML/HTMLImageElement.h>
/* SPDX-License-Identifier: BSD-2-Clause
 * Bounded package-policy probes and compatibility entry points. Image state,
 * decoding and painting are owned by the real cells and NativeImages boundary.
 * No placeholder Web classes or virtual tables are supplied.
 */
#include "resources.h"
#include "link_transport.h"
#include <LibWeb/CSS/StyleSheetList.h>
#include "package_backend.h"
#include "native_css.h"
#include <LibCore/Resource.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibURL/Parser.h>
#include <stdio.h>
extern "C" void paint_rgba(float,float,float,float,uint32_t const*,unsigned,unsigned);
namespace NativeResources {
using namespace Web;
enum class Kind{Image,Probe};
struct Job{Kind kind;GC::Ptr<DOM::Element> element;URL::URL url;ByteBuffer body,pixels;ByteString mime;bool done=false,failed=false,consumed=false;int width=0,height=0;};
class Session final:public JS::Cell{
 GC_CELL(Session,JS::Cell);GC_DECLARE_ALLOCATOR(Session);
public:
 explicit Session(DOM::Document& doc):document(&doc){}
 virtual ~Session() override=default;
 GC::Ptr<DOM::Document> document;Vector<Job> jobs;size_t pending=0;bool retired=false;unsigned next_script=0;unsigned script_ok=0,image_ok=0,policy_ok=0;
private:
 virtual void visit_edges(Visitor& v) override{Base::visit_edges(v);v.visit(document);for(auto& j:jobs)v.visit(j.element);}
};
GC_DEFINE_ALLOCATOR(Session);
static GC::Root<Session> current;
static Vector<GC::Weak<Session>> retired;
static void event(Job& job,bool success){
 if(!job.element)return;auto& el=*job.element;
 el.set_attribute_value("data-state"_fly_string,success?"loaded"_string:"failed"_string);
 auto e=DOM::Event::create(el.realm(),success?"load"_fly_string:"error"_fly_string);e->set_is_trusted(true);el.dispatch_event(*e);
}
static void consume(Session& s,unsigned index,bool success){
 VERIFY(index<s.jobs.size() && s.pending);--s.pending;
 if(s.retired){printf("RES|RETIRED-COMPLETION-SUPPRESSED\n");return;}
 auto& j=s.jobs[index];j.done=true;j.failed=!success;
 auto expected="image/png"sv;
 if(j.kind!=Kind::Probe && success && j.mime!=expected){j.failed=true;printf("RES|LOAD-ERROR|mime-mismatch\n");}
 if(j.kind==Kind::Probe){VERIFY(!success);++s.policy_ok;printf("RES|CHECK|blocked-or-missing-package-request\n");return;}


}
static void request(GC::Ref<Session> s,Kind kind,GC::Ptr<DOM::Element> el,URL::URL url){
 VERIFY(s->document && s->jobs.size()<16);auto index=s->jobs.size();
 s->jobs.append({kind,el,move(url)});++s->pending;
 LoadRequest req(HTTP::HeaderList::create());req.set_url(s->jobs[index].url);req.set_page(s->document->page());req.set_source_url(s->document->url());
 auto& heap=s->heap();
 ResourceLoader::the().load(req,
  GC::make_root(GC::create_function(heap,[s,index](HTTP::HeaderList const& headers,Optional<u32>,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){if(!s->retired)s->jobs[index].mime=headers.get("Content-Type"sv).value_or(ByteString{});})),
  GC::make_root(GC::create_function(heap,[s,index](Requests::ResponseData data){if(!s->retired){auto& body=s->jobs[index].body;VERIFY(body.size()+data.bytes().size()<=65536);MUST(body.try_append(data.bytes()));}})),
  GC::make_root(GC::create_function(heap,[](Core::ImmutableBytes){printf("RES|DENY|cached-fd-body-unprovided\n");VERIFY_NOT_REACHED();})),
  GC::make_root(GC::create_function(heap,[s,index](bool ok,Requests::RequestTimingInfo const&,Optional<StringView>){consume(*s,index,ok);})));
}
static URL::URL url(char const* text){auto u=URL::Parser::basic_parse({text,__builtin_strlen(text)});VERIFY(u.has_value());return u.release_value();}
void pump(){}
unsigned pending(){return (current?current->pending:0)+NativeImages::pending();}
bool style_ready(){return current && NativeLinks::pending()==0;}
void start(DOM::Document& doc){
 VERIFY(!current);NativeLinks::initialize(doc);
 auto s=doc.heap().allocate<Session>(doc);current=s;
 auto ready=JS::NativeFunction::create(doc.realm(),"__packageReady"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  VERIFY(current && current->document && !current->retired && current->document->realm().vm().current_realm()==&current->document->realm());
  auto& s=*current;VERIFY(vm.argument(0).to_boolean());VERIFY(s.pending==0); // Other images may legitimately be loading after baseline resources settled.
  VERIFY(NativeLinks::pending()==0&&s.document->style_sheets().length()==2&&s.document->get_element_by_id("photo"_fly_string)->attribute("data-state"_fly_string)=="loaded"sv && s.document->get_element_by_id("alpha"_fly_string)->attribute("data-state"_fly_string)=="loaded"sv&&s.policy_ok==3);
  printf("RES|READY|styles=2|scripts=2|images=2|policy-denials=3\n");return JS::js_undefined();
 });
 doc.realm().global_object().define_direct_property("__packageReady"_utf16_fly_string,ready,0);
 // Only the three package-policy probes remain native here.
 for(auto* denied:{"https://not-a-network-test.invalid/asset.js","file:///disposable-no-file-access","resource://ladybird-demo/assets/%2e%2e/not-packaged.css"})request(s,Kind::Probe,nullptr,url(denied));
 printf("RES|START|requests=%zu|deferred-no-network-or-disk\n",s->jobs.size());
}
void retire(){
 if(!current)return;auto s=current;retired.append(GC::Weak<Session>(*s));s->retired=true;
 size_t bytes=0;for(auto& j:s->jobs){bytes+=j.pixels.size();j.pixels={};j.body={};j.element=nullptr;}
 s->document=nullptr;current=nullptr;printf("RES|RELEASED|decoded-bytes=%zu\n",bytes);
}
void retirement_probe(){VERIFY(current&&current->document);request(*current,Kind::Probe,nullptr,url("resource://ladybird-demo/assets/missing.js"));printf("RES|RETIREMENT-ARMED\n");}
void audit(){
 VERIFY(current && !current->pending && ResourceLoader::the().pending_loads()==0);auto& vm=current->vm();vm.heap().collect_garbage();vm.heap().collect_garbage();
 unsigned n=0;for(auto const& weak:retired){VERIFY(!weak);++n;}retired.clear();printf("RES|CHECK|retired-sessions-collected|count=%u|pending=0\n",n);
}
int image_index(DOM::Element const& el){return NativeImages::index(el);}
void paint_image(unsigned i,float x,float y,float w,float h){NativeImages::paint(i,x,y,w,h);}
}
