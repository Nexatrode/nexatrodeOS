# SPDX-License-Identifier: BSD-2-Clause
"""Carry native request destinations to the upstream loader boundary."""
from pathlib import Path

def one(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new)

def emit(root: Path,stage: Path):
    site=root/'experiments/ladybird-native-sites'
    images=root/'experiments/ladybird-native-images'
    link=(site/'link_transport.cpp').read_text()
    link=one(link,'request.set_source_url(doc.url());','request.set_source_url(doc.url());request.set_destination(script_request ? Web::Fetch::Infrastructure::Request::Destination::Script : Web::Fetch::Infrastructure::Request::Destination::Style);')
    header=(images/'link_transport.h').read_text()
    header=one(header, 'void fetch(Web::DOM::Document&,URL::URL,GC::Ref<Completion>,bool script_request=false);', 'void fetch(Web::DOM::Document&,URL::URL,GC::Ref<Completion>,bool script_request=false);\nvoid fetch_with_cors(Web::DOM::Document&,URL::URL,GC::Ref<Completion>,bool script_request,bool cors,bool credentialed);')
    (stage/'link_transport.h').write_text(header)
    link=one(link, 'void fetch(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request){', 'void fetch_with_cors(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request,bool cors,bool credentialed){')
    link=one(link, 'request.set_source_url(doc.url());', 'request.set_source_url(doc.url());if(cors){request.set_request_mode(Web::Fetch::Infrastructure::Request::Mode::CORS);request.set_include_credentials(credentialed?HTTP::Cookie::IncludeCredentials::Yes:HTTP::Cookie::IncludeCredentials::No);}')
    link=one(link, '\n}\n}', '\n}\nvoid fetch(Web::DOM::Document& doc,URL::URL url,GC::Ref<Completion> done,bool script_request){fetch_with_cors(doc,move(url),done,script_request,false,false); }\n}')
    (stage/'LinkTransport.cpp').write_text(link)
    script=(root/'build/ladybird-native-fragments/Scripts.cpp').read_text()
    script=one(script, '#include <LibWeb/HTML/HTMLScriptElement.h>', '#include <LibWeb/HTML/HTMLScriptElement.h>\n#include <LibWeb/HTML/AttributeNames.h>')
    script=one(script, 'NativeLinks::fetch(el.document(),', 'auto cors_attribute=el.attribute(HTML::AttributeNames::crossorigin);\n NativeLinks::fetch_with_cors(el.document(),')
    script=one(script, ' }),true);', ' }),true,el.has_attribute(HTML::AttributeNames::crossorigin),(cors_attribute.has_value()&&cors_attribute->bytes_as_string_view().equals_ignoring_ascii_case("use-credentials"sv)));')
    (stage/'Scripts.cpp').write_text(script)
    html_link=(root/'build/ladybird-native-sites/profile/HTMLLinkElement.cpp').read_text()
    html_link=one(html_link, 'NativeLinks::fetch(document(),', 'auto cors_attribute=attribute(AttributeNames::crossorigin);\nNativeLinks::fetch_with_cors(document(),')
    html_link=one(html_link, ' self->process_stylesheet_resource(success,response,bytes);\n}));', ' self->process_stylesheet_resource(success,response,bytes);\n}),false,has_attribute(AttributeNames::crossorigin),(cors_attribute.has_value()&&cors_attribute->bytes_as_string_view().equals_ignoring_ascii_case("use-credentials"sv)));')
    (stage/'HTMLLinkElement.cpp').write_text(html_link)
    image=(images/'images.cpp').read_text()
    image=one(image,'req.set_source_url(m_document->url());','req.set_source_url(m_document->url());req.set_destination(Web::Fetch::Infrastructure::Request::Destination::Image);')
    (stage/'Images.cpp').write_text(image)
    loader=(root/'build/ladybird-native-sites/profile/ResourceLoader.cpp').read_text()
    if 'm_user_agent("Ladybird-NexatrodeOS/0.1"_string)' not in loader:
        loader=one(loader,'m_user_agent("NexatrodeOS packaged fixture"_string)','m_user_agent("Ladybird-NexatrodeOS/0.1"_string)')
    needle=' VERIFY(request.url().has_value());if(m_pending_loads>=32){'
    addition=''' VERIFY(request.url().has_value());
 if(request.destination().has_value()){
  using Destination=Fetch::Infrastructure::Request::Destination;
  auto d=*request.destination();
  if(d==Destination::Image)printf("RESOURCE|DESTINATION|image\\n");
  else if(d==Destination::Style)printf("RESOURCE|DESTINATION|style\\n");
  else if(d==Destination::Script)printf("RESOURCE|DESTINATION|script\\n");
  if(request.request_mode()==Fetch::Infrastructure::Request::Mode::CORS){
   if(d==Destination::Style)printf("RESOURCE|MODE|style|cors\\n");
   else if(d==Destination::Script)printf("RESOURCE|MODE|script|cors\\n");
  }
 }
 if(m_pending_loads>=32){'''
    loader=one(loader,needle,addition)
    loader=one(loader, '  NativeHTTPS::fetch(*request.url(),65536,GC::create_function(m_heap,[this,', '  auto cors=request.request_mode()==Fetch::Infrastructure::Request::Mode::CORS;\n  auto origin=request.source_url()->origin().serialize().to_byte_string();\n  auto callback=GC::create_function(m_heap,[this,')
    loader=one(loader, '  }));return nullptr;\n }', '  });\n  if(cors)NativeHTTPS::fetch_cors(*request.url(),65536,callback,origin);else NativeHTTPS::fetch(*request.url(),65536,callback);return nullptr;\n }')
    loader=one(loader, '#include "broker.h"', '#include "broker.h"\n#include "cors_policy.h"')
    loader=one(loader, 'if(request.source_url().has_value() && request.source_url()->scheme()=="https"sv && !NativeHTTPS::same_origin(*request.url(),*request.source_url())){', 'if(request.source_url().has_value() && request.source_url()->scheme()=="https"sv && request.url()->scheme()!="https"sv){')
    loader=one(loader, '  if(request.method()!="GET"sv || !request.source_url().has_value() || !NativeHTTPS::same_origin(*request.url(),*request.source_url())){fail();return nullptr;}', '  if(request.method()!="GET"sv || !request.source_url().has_value()){fail();return nullptr;}\n  bool cross=!NativeHTTPS::same_origin(*request.url(),*request.source_url());\n  bool cors_mode=request.request_mode()==Fetch::Infrastructure::Request::Mode::CORS;\n  bool allowed_kind=request.destination().has_value()&&(*request.destination()==Fetch::Infrastructure::Request::Destination::Style||*request.destination()==Fetch::Infrastructure::Request::Destination::Script||*request.destination()==Fetch::Infrastructure::Request::Destination::Image);\n  if(cross&&(!cors_mode||!allowed_kind||request.include_credentials()==HTTP::Cookie::IncludeCredentials::Yes)){fail();return nullptr;}')
    loader=one(loader, '  auto callback=GC::create_function(m_heap,[this,on_headers_received=', '  auto callback=GC::create_function(m_heap,[this,cross,cors,origin,on_headers_received=')
    loader=one(loader, '   --m_pending_loads;\n   if(ok){on_headers_received', '   --m_pending_loads;\n   auto effective=NativeHTTPS::response_cors_origin().value_or(origin);if(ok&&(cross||(cors&&(final.origin().serialize().to_byte_string()!=origin||effective!=origin)))){auto allow=headers.get("Access-Control-Allow-Origin"sv);ok=allow.has_value()&&NativeCORS::allow(allow->characters(),effective.characters(),false,nullptr);printf("RESOURCE|CORS|%s\\n",ok?"allowed":"denied");}\n   if(ok){on_headers_received')
    # Complete immediate policy failures on the event loop. Parser-inserted
    # scripts must first establish their paused state before the completion runs.
    loader=one(loader, '  --m_pending_loads;on_complete->function()(false,{},"HTTPS document origin denied"sv);return nullptr;', '  --m_pending_loads;Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(m_heap,[on_complete]{on_complete->function()(false,{},"HTTPS document origin denied"sv);}));return nullptr;')
    loader=one(loader, '  auto fail=[&]{--m_pending_loads;on_complete->function()(false,{},"HTTPS origin or method denied"sv);};', '  auto fail=[&]{--m_pending_loads;Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(m_heap,[on_complete]{on_complete->function()(false,{},"HTTPS origin or method denied"sv);}));};')
    (stage/'ResourceLoader.cpp').write_text(loader)
