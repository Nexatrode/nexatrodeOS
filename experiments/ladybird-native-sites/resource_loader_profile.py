# SPDX-License-Identifier: BSD-2-Clause
from pathlib import Path
def prepare_loader(stage):
 p=stage/'profile/ResourceLoader.cpp';s=(stage.parent/'ladybird-native-images/profile/ResourceLoader.cpp').read_text().replace('#include "package_backend.h"','#include "package_backend.h"\n#include "broker.h"')
 identity='m_user_agent("NexatrodeOS packaged fixture"_string)'
 assert s.count(identity)==1
 s=s.replace(identity,'m_user_agent("Ladybird-NexatrodeOS/0.1"_string)')
 package_failure='''            [on_complete](ByteString const& message) {
                Requests::RequestTimingInfo fixme_implement_timing_info {};
                on_complete->function()(false, fixme_implement_timing_info, StringView(message));
            });'''
 assert s.count(package_failure)==1
 s=s.replace(package_failure,'''            [on_complete](ByteString const& message) {
                printf("RES|PACKAGE-ERROR|%.*s\\n", int(message.length()), message.characters());
                Requests::RequestTimingInfo fixme_implement_timing_info {};
                on_complete->function()(false, fixme_implement_timing_info, StringView(message));
            });''')
 request_marker='''    auto const& url=request.url().value();
    if(request.method()!="GET"sv || !NativePackage::allowed_url(url)){'''
 assert s.count(request_marker)==1
 s=s.replace(request_marker,'''    auto const& url=request.url().value();
    printf("RES|PACKAGE-REQUEST|url=%s|method=%.*s|allowed=%u\\n",url.serialize().to_byte_string().characters(),int(request.method().length()),request.method().characters(),NativePackage::allowed_url(url)?1u:0u);
    if(request.method()!="GET"sv || !NativePackage::allowed_url(url)){''')
 s=s.replace('#include <stdio.h>','#include <stdio.h>\n#include <AK/StringBuilder.h>\n#include <LibJS/Runtime/VM.h>\n#include <LibWeb/Fetch/Infrastructure/URL.h>\n#include "linked_resource_limits.h"')
 state='''namespace {
class NativeRequestTicket final : public JS::Cell {
    GC_CELL(NativeRequestTicket, JS::Cell);
    GC_DECLARE_ALLOCATOR(NativeRequestTicket);
public:
    explicit NativeRequestTicket(unsigned value = 0) : ticket(value) { }
    unsigned ticket { 0 };
    bool cancelled { false };
    RefPtr<Requests::Request> request;
private:
    void visit_edges(Visitor& visitor) override { Base::visit_edges(visitor); }
};
GC_DEFINE_ALLOCATOR(NativeRequestTicket);
}
'''
 assert s.count('namespace Web {')==1
 s=s.replace('namespace Web {','namespace Web {\n'+state,1)
 start=' VERIFY(request.url().has_value());if(m_pending_loads>=32)'
 assert s.count(start)==1
 s=s.replace(start,' VERIFY(request.url().has_value());if(m_pending_loads>=NativeResourceLimits::loader_requests)')
 needle=' }++m_pending_loads;'
 assert needle in s
 s=s.replace(needle,''' }++m_pending_loads;
 #ifdef NATIVE_FETCH_API_CANDIDATE
 // Inline icons are image subresources, after the same CSP check as HTTPS
 // images. Keep data: out of navigations, scripts and other loader callers.
 if(request.url()->scheme()=="data"sv && request.destination()==Fetch::Infrastructure::Request::Destination::Image){
  --m_pending_loads;
  constexpr size_t max_inline_image_bytes=16*1024;
  if(request.method()=="GET"sv && request.url()->serialize(URL::ExcludeFragment::Yes).byte_count()<=max_inline_image_bytes){
   auto image=Fetch::Infrastructure::process_data_url(*request.url());
   if(!image.is_error()){
    auto mime=image.value().mime_type.essence();
    if(mime=="image/svg+xml"sv || mime=="image/png"sv || mime=="image/jpeg"sv){
     auto headers=HTTP::HeaderList::create();
     headers->set({"Content-Type"sv,mime.to_byte_string()});
     on_headers_received->function()(*headers,200,{}, {},{});
     on_data_received->function()(Requests::ResponseData::from_bytes(image.value().body));
     on_complete->function()(true,{},{});
     return nullptr;
    }
   }
  }
  on_complete->function()(false,{},"Unsupported inline image"sv);
  return nullptr;
 }
 #endif
 #ifdef NATIVE_FETCH_API_CANDIDATE
 if(request.url()->scheme()=="https"sv){
  auto target=request.url()->serialize().to_byte_string();
  auto source=request.source_url().has_value()?request.source_url()->serialize().to_byte_string():ByteString("<none>"sv);
  auto method=request.method();
  printf("NFETCH|LOADER|url=%s|source=%s|method=%.*s\\n",target.characters(),source.characters(),int(method.length()),method.characters());
 }
 #endif
 bool cross_origin=request.url()->scheme()=="https"sv && request.source_url().has_value() && !NativeHTTPS::same_origin(*request.url(),*request.source_url());
 Optional<ByteString> cors_origin;
 if(cross_origin && request.request_mode()!=Fetch::Infrastructure::Request::Mode::CORS && request.request_mode()!=Fetch::Infrastructure::Request::Mode::NoCORS){
#ifdef NATIVE_FETCH_API_CANDIDATE
  printf("NFETCH|LOADER-DENIED|cross-origin-policy\\n");
#endif
  --m_pending_loads;on_complete->function()(false,{},"HTTPS document origin denied"sv);return nullptr;
 }
 if(cross_origin && request.request_mode()==Fetch::Infrastructure::Request::Mode::CORS){
  cors_origin=request.headers().get("Origin"sv);
  if(!cors_origin.has_value() || cors_origin->is_empty() || cors_origin->length()>255){
   --m_pending_loads;on_complete->function()(false,{},"CORS request origin unavailable"sv);return nullptr;
  }
 }
 if(request.url()->scheme()=="https"sv){
  auto fail=[&]{
#ifdef NATIVE_FETCH_API_CANDIDATE
   printf("NFETCH|LOADER-DENIED|method-or-source\\n");
#endif
   --m_pending_loads;on_complete->function()(false,{},"HTTPS origin or method denied"sv);};
  if(!request.source_url().has_value() || request.method().length()>16){fail();return nullptr;}
  auto request_body=request.body().bytes();
  if(request_body.size()>16384){fail();return nullptr;}
  StringBuilder forwarded_headers;
  bool blocked_header=false;
  for(auto const& header:request.headers().headers()){
   auto name=header.name.view();
   if(name.equals_ignoring_ascii_case("host"sv)||name.equals_ignoring_ascii_case("origin"sv)||name.equals_ignoring_ascii_case("user-agent"sv)||name.equals_ignoring_ascii_case("accept"sv)||name.equals_ignoring_ascii_case("accept-language"sv)||name.equals_ignoring_ascii_case("accept-encoding"sv)||name.equals_ignoring_ascii_case("connection"sv)||name.equals_ignoring_ascii_case("content-length"sv)||name.equals_ignoring_ascii_case("transfer-encoding"sv))continue;
   if(name.equals_ignoring_ascii_case("cookie"sv)||name.equals_ignoring_ascii_case("cookie2"sv)||name.equals_ignoring_ascii_case("authorization"sv)||name.equals_ignoring_ascii_case("proxy-authorization"sv)){blocked_header=true;break;}
   if(forwarded_headers.length()+header.name.length()+header.value.length()+4>1024){blocked_header=true;break;}
   forwarded_headers.append(header.name);forwarded_headers.append(":"sv);forwarded_headers.append(" "sv);forwarded_headers.append(header.value);forwarded_headers.append("\\r\\n"sv);
  }
  if(blocked_header||forwarded_headers.length()>1024){fail();return nullptr;}
  auto cancel_root=GC::make_root(m_heap.allocate<NativeRequestTicket>());
  auto cancel_state=GC::Ref{*cancel_root};
  auto cancel_request=Requests::Request::create_native_cancelable([state=cancel_state,root=move(cancel_root)]() mutable {
   state->cancelled=true;
   NativeHTTPS::cancel(state->ticket);
   state->request=nullptr;
   return true;
  });
  auto response_cap = request.destination() == Fetch::Infrastructure::Request::Destination::Style
      ? NativeResourceLimits::https_stylesheet_bytes : NativeHTTPS::MAX_RESPONSE_BYTES;
  auto ticket=NativeHTTPS::fetch(*request.url(),response_cap,GC::create_function(m_heap,[this,cancel_state,on_headers_received=move(on_headers_received),on_data_received=move(on_data_received),on_complete=move(on_complete)](bool ok,URL::URL const& final,HTTP::HeaderList const& headers,ReadonlyBytes body,unsigned status){
#ifdef NATIVE_FETCH_API_CANDIDATE
   printf("NFETCH|LOADER-COMPLETE|ok=%u|status=%u|bytes=%zu\\n",ok?1:0,status,body.size());
#endif
   --m_pending_loads;
   cancel_state->request=nullptr;
   if(cancel_state->cancelled)return;
   if(ok){on_headers_received->function()(headers,status,{}, {},{});
#ifdef NATIVE_FETCH_API_CANDIDATE
    printf("NFETCH|LOADER-HEADERS|status=%u\\n",status);
#endif
    on_data_received->function()(Requests::ResponseData::from_bytes(body));
#ifdef NATIVE_FETCH_API_CANDIDATE
    printf("NFETCH|LOADER-DATA|bytes=%zu\\n",body.size());
#endif
   }
   on_complete->function()(ok,{},ok?Optional<StringView>{}:Optional<StringView>{"HTTPS fetch failed"sv});
#ifdef NATIVE_FETCH_API_CANDIDATE
   printf("NFETCH|LOADER-CALLBACKS-RETURNED\\n");
#endif
  }),move(cors_origin),request.method(),forwarded_headers.to_byte_string(),request_body);
  cancel_state->ticket=ticket;
  cancel_state->request=cancel_request;
  return ticket?RefPtr<Requests::Request>{move(cancel_request)}:nullptr;
 }
''')
 p.write_text(s)
