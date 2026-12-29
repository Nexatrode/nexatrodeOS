/* SPDX-License-Identifier: BSD-2-Clause */
// Only the package transport boundary is native. No network Fetch claim.
#include "link_transport.h"
#include "broker.h"
#include "linked_resource_limits.h"
#include "package_backend.h"
#include <LibCore/EventLoop.h>
#include <LibGC/WeakHashMap.h>
#include <LibHTTP/Cookie/IncludeCredentials.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#ifdef NATIVE_INNER_HTML_CANDIDATE
#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>
#endif
#include <stdio.h>
namespace NativeLinks {
bool reserve_stylesheet_source(Web::DOM::Document const& document, size_t size, bool https)
{
 // Count admitted source over the lifetime of this document, including
 // replacements and imports. Weak keys let navigation retire the budget.
 static GC::WeakHashMap<Web::DOM::Document, size_t> admitted_bytes;
 if (size > NativeResourceLimits::stylesheet_bytes(https))
  return false;
 auto& used = admitted_bytes.ensure(document);
 if (!NativeResourceLimits::can_append_linked_bytes(used, size, NativeResourceLimits::document_stylesheet_bytes)) {
  printf("LINK|DOCUMENT-STYLESHEET-LIMIT|limit=%zu\n", NativeResourceLimits::document_stylesheet_bytes);
  return false;
 }
 used += size;
 return true;
}

bool csp_allows_resource(Web::DOM::Document& doc,URL::URL const& url,Web::Fetch::Infrastructure::Request::Destination destination){
 // Packaged resources are a local application capability. Do not let a page
 // reached over HTTPS (or another resource package) probe the OS browser's
 // bundled assets merely because no CSP header was supplied.
 bool is_packaged_document=doc.url().scheme()=="resource"sv && doc.url().serialized_host()=="ladybird-demo"sv;
 if(url.scheme()=="resource"sv && (!is_packaged_document || url.serialized_host()!="ladybird-demo"sv)){
  printf("CSP|PACKAGE-ORIGIN-DENY|destination=%u\n",static_cast<unsigned>(destination));
  return false;
 }
#ifdef NATIVE_INNER_HTML_CANDIDATE
 auto request=Web::Fetch::Infrastructure::Request::create(doc.vm());
 request->set_url(url);
 request->set_client(&doc.relevant_settings_object());
 request->set_origin(doc.origin());
 request->set_policy_container(GC::Ref{doc.policy_container()});
 request->set_destination(destination);
 request->set_mode(Web::Fetch::Infrastructure::Request::Mode::NoCORS);
 request->set_initiator_type(destination==Web::Fetch::Infrastructure::Request::Destination::Script?Web::Fetch::Infrastructure::Request::InitiatorType::Script:destination==Web::Fetch::Infrastructure::Request::Destination::Style?Web::Fetch::Infrastructure::Request::InitiatorType::Link:Web::Fetch::Infrastructure::Request::InitiatorType::IMG);
 auto allowed=Web::ContentSecurityPolicy::should_request_be_blocked_by_content_security_policy(doc.realm(),request)==Web::ContentSecurityPolicy::Directives::Directive::Result::Allowed;
 printf("CSP|RESOURCE|destination=%u|allowed=%u\n",static_cast<unsigned>(destination),allowed);
 return allowed;
#else
 (void)doc;(void)url;(void)destination;return true;
#endif
}
class Load final:public JS::Cell {
 GC_CELL(Load,JS::Cell);GC_DECLARE_ALLOCATOR(Load);
public:
 Load(GC::Ref<Completion> done,GC::Ref<Web::Fetch::Infrastructure::Response> r,size_t limit):completion(done),response(r),limit(limit){}
 GC::Ref<Completion> completion;GC::Ref<Web::Fetch::Infrastructure::Response> response;ByteBuffer body;size_t const limit;bool over=false;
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
 auto destination=script_request?Web::Fetch::Infrastructure::Request::Destination::Script:Web::Fetch::Infrastructure::Request::Destination::Style;
 if(!csp_allows_resource(doc,url,destination)){
  auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(doc.heap(),[done,response]{done->function()(false,*response,{});}));
  printf("CSP|BLOCK|destination=%u\n",static_cast<unsigned>(destination));return;
 }
 if(!script_request && outstanding>=NativeResourceLimits::browser_requests){
  auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});response->set_status(503);
  Web::Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(doc.heap(),[done,response]{done->function()(false,*response,{});}));
  printf("SCRIPT|LIMIT|link-requests\n");return;
 }
 if(!script_request)++outstanding;
 bool delayed=url.basename()=="theme.css"sv || url.basename()=="swap.css"sv || url.basename().ends_with("slow.js"sv);
 auto response=Web::Fetch::Infrastructure::Response::create(doc.vm());response->set_url_list({url});
 auto limit=script_request?NativeResourceLimits::script_bytes:NativeResourceLimits::stylesheet_bytes(url.scheme()=="https"sv);
 auto state=doc.heap().allocate<Load>(done,response,limit);
 auto request_headers=HTTP::HeaderList::create();
 bool cross_origin=!NativeHTTPS::same_origin(url,doc.url());
 if(cors_request&&cross_origin)request_headers->set({"Origin"sv,doc.url().origin().serialize().to_byte_string()});
 Web::LoadRequest request(move(request_headers));request.set_url(move(url));request.set_page(doc.page());request.set_source_url(doc.url());
 request.set_destination(destination);
 if(cors_request){request.set_request_mode(Web::Fetch::Infrastructure::Request::Mode::CORS);request.set_include_credentials(cross_origin&&!include_credentials?HTTP::Cookie::IncludeCredentials::No:HTTP::Cookie::IncludeCredentials::Yes);}
 (void)Web::ResourceLoader::the().load(request,
  GC::make_root(GC::create_function(doc.heap(),[state](HTTP::HeaderList const& headers,Optional<u32> status,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){auto response_headers=HTTP::HeaderList::create(headers.headers());auto resource_url=state->response->url_list().first();if(resource_url.scheme()=="resource"sv)response_headers->set({"Content-Type"sv,NativePackage::mime_for_path(resource_url.basename())});state->response->set_header_list(move(response_headers));if(status.has_value())state->response->set_status(*status);if(auto final=NativeHTTPS::response_url();final.has_value())state->response->set_url_list({*final});})),
  GC::make_root(GC::create_function(doc.heap(),[state](Requests::ResponseData data){
   if(state->over)return;
   if(NativeResourceLimits::can_append_linked_bytes(state->body.size(),data.bytes().size(),state->limit)
      && !state->body.try_append(data.bytes()).is_error())return;
   printf("LINK|BODY-REJECTED|limit=%zu\n",state->limit);
   state->over=true;
   state->body={};
  })),
  GC::make_root(GC::create_function(doc.heap(),[](Core::ImmutableBytes){VERIFY_NOT_REACHED();})),
  GC::make_root(GC::create_function(doc.heap(),[state,delayed,script_request](bool success,Requests::RequestTimingInfo const&,Optional<StringView>){
   auto finish=GC::create_function(state->heap(),[state,success,script_request]{if(!script_request){VERIFY(outstanding);--outstanding;}if(!success||state->over)state->response->set_status(404);else if(state->response->status()==0)state->response->set_status(200);printf("LINK|COMPLETE|url=%s|ok=%u\n",state->response->url_list().first().serialize().to_byte_string().characters(),success&&!state->over);state->completion->function()(success&&!state->over,*state->response,state->body.bytes());});
   // Deliberately complete the first sheet after later sheets to exercise DOM
   // order, rather than accidentally relying on transport completion order.
   if(delayed)Web::Platform::EventLoopPlugin::the().deferred_invoke(finish);else finish->function()();
  })));
}
}
