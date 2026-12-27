/* SPDX-License-Identifier: BSD-2-Clause */
// Only the package transport boundary is native. No network Fetch claim.
#include "link_transport.h"
#include "package_backend.h"
#include <LibCore/EventLoop.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <stdio.h>
namespace NativeLinks {
class Load final:public JS::Cell {
 GC_CELL(Load,JS::Cell);GC_DECLARE_ALLOCATOR(Load);
public:
 Load(GC::Ref<Completion> done,GC::Ref<Web::Fetch::Infrastructure::Response> r):completion(done),response(r){}
 GC::Ref<Completion> completion;GC::Ref<Web::Fetch::Infrastructure::Response> response;ByteBuffer body;bool over=false;
private:
 void visit_edges(Visitor& visitor) override{Base::visit_edges(visitor);visitor.visit(completion);visitor.visit(response);}
};
GC_DEFINE_ALLOCATOR(Load);
static unsigned outstanding;
unsigned pending(){return outstanding;}
void initialize(Web::DOM::Document& doc){
 static bool installed=false;if(installed)return;installed=true;
 static auto* plugin=new Web::Platform::EventLoopPlugin;Web::Platform::EventLoopPlugin::install(*plugin);
 NativePackage::install();Web::ResourceLoader::initialize_packaged(doc.heap());
}
void fetch(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request,bool cors_request,bool include_credentials){
 if(!script_request && outstanding>=16){
  auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});response->set_status(503);
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(doc.heap(),[done,response]{done->function()(false,*response,{});}));
  printf("SCRIPT|LIMIT|link-requests\n");return;
 }
 if(!script_request)++outstanding;
 bool delayed=url.basename()=="theme.css"sv || url.basename()=="swap.css"sv || url.basename().ends_with("slow.js"sv);
 auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});
 auto state=doc.heap().allocate<Load>(done,response);
 Web::LoadRequest request(HTTP::HeaderList::create());request.set_url(move(url));request.set_page(doc.page());request.set_source_url(doc.url());request.set_request_mode(cors_request?Web::Fetch::Infrastructure::Request::Mode::CORS:Web::Fetch::Infrastructure::Request::Mode::NoCORS);request.set_include_credentials((include_credentials||!cors_request)?HTTP::Cookie::IncludeCredentials::Yes:HTTP::Cookie::IncludeCredentials::No);
 (void)Web::ResourceLoader::the().load(request,
  GC::make_root(GC::create_function(doc.heap(),[state](HTTP::HeaderList const& headers,Optional<u32>,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){state->response->set_header_list(HTTP::HeaderList::create(headers.headers()));})),
  GC::make_root(GC::create_function(doc.heap(),[state](Requests::ResponseData data){if(state->body.size()+data.bytes().size()>65536){state->over=true;return;}MUST(state->body.try_append(data.bytes()));})),
  GC::make_root(GC::create_function(doc.heap(),[](Core::ImmutableBytes){VERIFY_NOT_REACHED();})),
  GC::make_root(GC::create_function(doc.heap(),[state,delayed,script_request](bool success,Requests::RequestTimingInfo const&,Optional<StringView>){
   auto finish=GC::create_function(state->heap(),[state,success,script_request]{if(!script_request){VERIFY(outstanding);--outstanding;}state->response->set_status(success&&!state->over?200:404);printf("LINK|COMPLETE|url=%s|ok=%u\n",state->response->url_list().first().serialize().to_byte_string().characters(),success&&!state->over);state->completion->function()(success&&!state->over,*state->response,state->body.bytes());});
   // Deliberately complete the first sheet after later sheets to exercise DOM
   // order, rather than accidentally relying on transport completion order.
   if(delayed)Web::Platform::EventLoopPlugin::the().deferred_invoke(finish);else finish->function()();
  })));
}
}
