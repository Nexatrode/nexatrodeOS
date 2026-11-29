/* SPDX-License-Identifier: BSD-2-Clause
 * Native, bounded subresource consumer. ResourceLoader supplies genuine headers,
 * bytes and completion callbacks; full HTML fetch-element state machines remain
 * a later milestone. No placeholder Web classes or virtual tables are supplied.
 */
#include "resources.h"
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
extern "C" unsigned char* package_decode_png(unsigned char const*,size_t,int*,int*);
extern "C" void package_free_png(void*);
extern "C" void paint_rgba(float,float,float,float,uint32_t const*,unsigned,unsigned);
namespace NativeResources {
using namespace Web;
enum class Kind{Style,Script,Image,Probe};
struct Job{Kind kind;GC::Ptr<DOM::Element> element;URL::URL url;ByteBuffer body,pixels;ByteString mime;bool done=false,failed=false,consumed=false;int width=0,height=0;};
class Session final:public JS::Cell{
 GC_CELL(Session,JS::Cell);GC_DECLARE_ALLOCATOR(Session);
public:
 explicit Session(DOM::Document& doc):document(&doc){}
 virtual ~Session() override=default;
 GC::Ptr<DOM::Document> document;Vector<Job> jobs;size_t pending=0;bool retired=false;unsigned styles_pending=0,next_script=0;unsigned style_ok=0,script_ok=0,image_ok=0,policy_ok=0;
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
static bool execute(Session& s,Job& job){
 auto& doc=*s.document;HTML::TemporaryExecutionContext context{doc.realm(),HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};
 auto source=StringView{reinterpret_cast<char const*>(job.body.data()),job.body.size()};
 auto url=job.url.serialize();auto parsed=JS::Script::parse(source,doc.realm(),url.bytes_as_string_view());
 if(parsed.is_error()){printf("RES|LOAD-ERROR|script-syntax\n");return false;}
 auto result=doc.vm().run(*parsed.release_value());
 if(result.is_error()){printf("RES|FAIL|unexpected-script-exception\n");VERIFY_NOT_REACHED();}
 return true;
}
static void consume_scripts(Session& s){
 if(s.retired || s.styles_pending)return;
 for(unsigned i=s.next_script;i<s.jobs.size();++i){
  auto& j=s.jobs[i];if(j.kind!=Kind::Script){s.next_script=i+1;continue;}
  if(!j.done)return;
  if(!j.failed){j.failed=!execute(s,j);if(!j.failed)++s.script_ok;}
  j.consumed=true;j.body={};event(j,!j.failed);s.next_script=i+1;
 }
}
static void consume(Session& s,unsigned index,bool success){
 VERIFY(index<s.jobs.size() && s.pending);--s.pending;
 if(s.retired){printf("RES|RETIRED-COMPLETION-SUPPRESSED\n");return;}
 auto& j=s.jobs[index];j.done=true;j.failed=!success;
 auto expected=j.kind==Kind::Style?"text/css"sv:j.kind==Kind::Script?"text/javascript"sv:"image/png"sv;
 if(j.kind!=Kind::Probe && success && j.mime!=expected){j.failed=true;printf("RES|LOAD-ERROR|mime-mismatch\n");}
 if(j.kind==Kind::Probe){VERIFY(!success);++s.policy_ok;printf("RES|CHECK|blocked-or-missing-package-request\n");return;}
 if(j.kind==Kind::Style){
  VERIFY(s.styles_pending);--s.styles_pending;
  if(!j.failed){NativeCSS::install(*s.document,{reinterpret_cast<char const*>(j.body.data()),j.body.size()});++s.style_ok;}
  j.body={};j.consumed=true;event(j,!j.failed);
 }else if(j.kind==Kind::Image){
  if(!j.failed){
   auto* rgba=package_decode_png(j.body.data(),j.body.size(),&j.width,&j.height);
   if(!rgba){j.failed=true;printf("RES|LOAD-ERROR|PNG-invalid-or-over-limit\n");}
   else{
    VERIFY(j.width>0&&j.height>0&&size_t(j.width)*size_t(j.height)<=65536);
    j.pixels=MUST(ByteBuffer::create_uninitialized(size_t(j.width)*size_t(j.height)*4));
    auto* argb=reinterpret_cast<uint32_t*>(j.pixels.data());
    for(size_t p=0;p<size_t(j.width)*size_t(j.height);++p)argb[p]=(uint32_t(rgba[p*4+3])<<24)|(uint32_t(rgba[p*4])<<16)|(uint32_t(rgba[p*4+1])<<8)|rgba[p*4+2];
    package_free_png(rgba);++s.image_ok;
    printf("RES|IMAGE|width=%d|height=%d|pixels=%zu\n",j.width,j.height,j.pixels.size()/4);
   }
  }
  j.body={};j.consumed=true;event(j,!j.failed);s.document->set_needs_full_layout_tree_update(true);
 }
 consume_scripts(s);
}
static void request(GC::Ref<Session> s,Kind kind,GC::Ptr<DOM::Element> el,URL::URL url){
 VERIFY(s->document && s->jobs.size()<16);auto index=s->jobs.size();
 s->jobs.append({kind,el,move(url)});++s->pending;if(kind==Kind::Style)++s->styles_pending;
 LoadRequest req(HTTP::HeaderList::create());req.set_url(s->jobs[index].url);req.set_page(s->document->page());req.set_source_url(s->document->url());
 auto& heap=s->heap();
 ResourceLoader::the().load(req,
  GC::make_root(GC::create_function(heap,[s,index](HTTP::HeaderList const& headers,Optional<u32>,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){if(!s->retired)s->jobs[index].mime=headers.get("Content-Type"sv).value_or(ByteString{});})),
  GC::make_root(GC::create_function(heap,[s,index](Requests::ResponseData data){if(!s->retired){auto& body=s->jobs[index].body;VERIFY(body.size()+data.bytes().size()<=65536);MUST(body.try_append(data.bytes()));}})),
  GC::make_root(GC::create_function(heap,[](Core::ImmutableBytes){printf("RES|DENY|cached-fd-body-unprovided\n");VERIFY_NOT_REACHED();})),
  GC::make_root(GC::create_function(heap,[s,index](bool ok,Requests::RequestTimingInfo const&,Optional<StringView>){consume(*s,index,ok);})));
}
static URL::URL url(char const* text){auto u=URL::Parser::basic_parse({text,__builtin_strlen(text)});VERIFY(u.has_value());return u.release_value();}
bool style_ready(){return current && !current->styles_pending && current->style_ok==1;}
void start(DOM::Document& doc){
 VERIFY(!current);static bool installed=false;
 if(!installed){static auto* plugin=new Platform::EventLoopPlugin;Platform::EventLoopPlugin::install(*plugin);NativePackage::install();ResourceLoader::initialize_packaged(doc.heap());installed=true;}
 auto s=doc.heap().allocate<Session>(doc);current=s;
 auto ready=JS::NativeFunction::create(doc.realm(),"__packageReady"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  VERIFY(current && current->document && !current->retired && current->document->realm().vm().current_realm()==&current->document->realm());
  auto& s=*current;VERIFY(vm.argument(0).to_boolean());VERIFY(s.pending==0 && ResourceLoader::the().pending_loads()==0);
  VERIFY(s.style_ok==1&&s.script_ok==2&&s.image_ok==2&&s.policy_ok==3);
  printf("RES|READY|styles=1|scripts=2|images=2|policy-denials=3\n");return JS::js_undefined();
 });
 doc.realm().global_object().define_direct_property("__packageReady"_utf16_fly_string,ready,0);
 // This native consumer explicitly supports stylesheet links, ordered deferred
 // classic scripts and PNG img elements after parsing. It is not full Fetch.
 doc.for_each_in_inclusive_subtree_of_type<DOM::Element>([&](auto& el){
  auto tag=el.local_name();Optional<String> value;Kind kind;
  if(tag=="link"sv && el.attribute("rel"_fly_string)=="stylesheet"sv){kind=Kind::Style;value=el.attribute("href"_fly_string);}
  else if(tag=="script"sv && el.has_attribute("src"_fly_string) && el.has_attribute("defer"_fly_string)){kind=Kind::Script;value=el.attribute("src"_fly_string);}
  else if(tag=="img"sv){kind=Kind::Image;value=el.attribute("src"_fly_string);}
  else return TraversalDecision::Continue;
  VERIFY(value.has_value());auto parsed=URL::Parser::basic_parse(value->bytes_as_string_view(),doc.url());VERIFY(parsed.has_value());request(s,kind,&el,parsed.release_value());return TraversalDecision::Continue;
 });
 for(auto* denied:{"https://not-a-network-test.invalid/asset.js","file:///disposable-no-file-access","resource://ladybird-demo/assets/%2e%2e/not-packaged.css"})request(s,Kind::Probe,nullptr,url(denied));
 printf("RES|START|requests=%zu|deferred-no-network-or-disk\n",s->jobs.size());
}
void retire(){
 if(!current)return;auto s=current;retired.append(GC::Weak<Session>(*s));s->retired=true;
 size_t bytes=0;for(auto& j:s->jobs){bytes+=j.pixels.size();j.pixels={};j.body={};j.element=nullptr;}
 s->document=nullptr;current=nullptr;printf("RES|RELEASED|decoded-bytes=%zu\n",bytes);
}
void retirement_probe(){VERIFY(current&&current->document);request(*current,Kind::Script,nullptr,url("resource://ladybird-demo/assets/stale.js"));printf("RES|RETIREMENT-ARMED\n");}
void audit(){
 VERIFY(current && !current->pending && ResourceLoader::the().pending_loads()==0);auto& vm=current->vm();vm.heap().collect_garbage();vm.heap().collect_garbage();
 unsigned n=0;for(auto const& weak:retired){VERIFY(!weak);++n;}retired.clear();printf("RES|CHECK|retired-sessions-collected|count=%u|pending=0\n",n);
}
int image_index(DOM::Element const& el){if(!current)return -1;for(size_t i=0;i<current->jobs.size();++i){auto& j=current->jobs[i];if(j.kind==Kind::Image && j.element.ptr()==&el && !j.pixels.is_empty())return int(i);}return -1;}
void paint_image(unsigned i,float x,float y,float w,float h){VERIFY(current&&i<current->jobs.size());auto& j=current->jobs[i];VERIFY(!j.pixels.is_empty());paint_rgba(x,y,w,h,reinterpret_cast<uint32_t const*>(j.pixels.data()),j.width,j.height);}
}
