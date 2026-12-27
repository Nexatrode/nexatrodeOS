/* SPDX-License-Identifier: BSD-2-Clause */
#include "package_backend.h"
#include <LibCore/ResourceImplementation.h>
#include <LibCore/Resource.h>
#include <stdio.h>
namespace NativePackage {
bool allowed_url(URL::URL const& url){
 return url.scheme()=="resource"sv && url.host().has_value() && url.serialized_host()=="ladybird-demo"sv && url.username().is_empty() && url.password().is_empty() && !url.port().has_value() && !url.query().has_value() && !url.fragment().has_value();
}
StringView mime_for_path(StringView path){
 if(path.ends_with(".css"sv))return "text/css"sv;
 if(path.ends_with(".js"sv))return "text/javascript"sv;
 if(path.ends_with(".json"sv))return "application/json"sv;
 if(path.ends_with(".jpg"sv))return "image/jpeg"sv;
 if(path.ends_with(".png"sv))return "image/png"sv;
 return "application/octet-stream"sv;
}
class Backend final:public Core::ResourceImplementation{
 ErrorOr<NonnullRefPtr<Core::Resource>> load_from_resource_scheme_uri(StringView uri) override{
  for(size_t i=0;i<asset_count;++i)if(assets[i].uri==uri){
   if(assets[i].bytes.size()>65536)return Error::from_string_literal("Package asset over limit");
   return make_resource(TRY(String::from_utf8(uri.substring_view(11))),TRY(ByteBuffer::copy(assets[i].bytes)),0);
  }
  return Error::from_string_literal("Package asset not found");
 }
 Vector<String> child_names_for_resource_scheme(Core::Resource const&) override{return {};}
 String filesystem_path_for_resource_scheme(String const&) override{printf("RES|DENY|filesystem-path-unprovided\n");VERIFY_NOT_REACHED();}
};
void install(){Core::ResourceImplementation::install(make<Backend>());}
}
