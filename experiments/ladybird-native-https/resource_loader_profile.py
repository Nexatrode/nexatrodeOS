# SPDX-License-Identifier: BSD-2-Clause
from pathlib import Path
def prepare_loader(stage):
 p=stage/'profile/ResourceLoader.cpp';s=(stage.parent/'ladybird-native-images/profile/ResourceLoader.cpp').read_text().replace('#include "package_backend.h"','#include "package_backend.h"\n#include "broker.h"')
 start=' VERIFY(request.url().has_value());if(m_pending_loads>=32)'
 s=s.replace(start,' VERIFY(request.url().has_value());if(m_pending_loads>=32)')
 needle=' }++m_pending_loads;'
 assert needle in s
 s=s.replace(needle,''' }++m_pending_loads;
 if(request.source_url().has_value() && request.source_url()->scheme()=="https"sv && !NativeHTTPS::same_origin(*request.url(),*request.source_url())){
  --m_pending_loads;on_complete->function()(false,{},"HTTPS document origin denied"sv);return nullptr;
 }
 if(request.url()->scheme()=="https"sv){
  auto fail=[&]{--m_pending_loads;on_complete->function()(false,{},"HTTPS origin or method denied"sv);};
  if(request.method()!="GET"sv || !request.source_url().has_value() || !NativeHTTPS::same_origin(*request.url(),*request.source_url())){fail();return nullptr;}
  NativeHTTPS::fetch(*request.url(),65536,GC::create_function(m_heap,[this,on_headers_received=move(on_headers_received),on_data_received=move(on_data_received),on_complete=move(on_complete)](bool ok,URL::URL const& final,HTTP::HeaderList const& headers,ReadonlyBytes body,unsigned status){
   --m_pending_loads;
   if(ok){on_headers_received->function()(headers,status,{}, {},{});on_data_received->function()(Requests::ResponseData::from_bytes(body));}
   on_complete->function()(ok,{},ok?Optional<StringView>{}:Optional<StringView>{"HTTPS fetch failed"sv});
  }));return nullptr;
 }
''')
 p.write_text(s)
