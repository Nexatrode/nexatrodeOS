#!/usr/bin/env python3
"""Prepare an isolated package-only backend for genuine upstream ResourceLoader."""
import sys
import hashlib,json,shutil,sys,subprocess,tarfile,io
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-window';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-resources'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=json.loads((BASE/'build.json').read_text())
 for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):assert not m[k]
 for group in ('inputs','port_sources'):
  for p,h in m[group].items():assert sha(resolve_pinned_tool(Path(p),h))==h,p
 for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
 return m
def main():
 m=validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 for name in ('source','generated'):
  if not (STAGE/name).exists():shutil.copytree(BASE/name,STAGE/name)
 shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)
 shutil.copyfile(BASE/'input_handoff.h',STAGE/'input_handoff.h')
 # Pin the source revision; the package-only loader exposes no IPC transport.
 for stale in (STAGE/'source/Services',STAGE/'generated/RequestServer'):
  if stale.exists():shutil.rmtree(stale)
 sys.path.append(str(ROOT/'experiments/ladybird-native-layout'));from extend import patch
 from adapt import function
 source=STAGE/'source';web=source/'Libraries/LibWeb';core=source/'Libraries/LibCore';profile=STAGE/'profile'
 header=web/'Loader/ResourceLoader.h';text=header.read_text()
 if 'initialize_packaged' not in text:
  text=text.replace('    static bool is_initialized();','    static void initialize_packaged(GC::Heap&);\n    static bool is_initialized();').replace('    struct FileLoadResult {','    explicit ResourceLoader(GC::Heap&);\n\n    struct FileLoadResult {');header.write_text(text)
 # Explicit native source profile: remove network ownership, not substitute a
 # guessed RequestClient type. Every linked ResourceLoader consumer is rebuilt;
 # the prerequisite image contains no ResourceLoader implementation or callers.
 text=header.read_text()
 for line in ('    RefPtr<Requests::RequestClient>& request_client() { return m_request_client; }\n','    RefPtr<Requests::RequestClient> m_request_client;\n','    HashTable<NonnullRefPtr<Requests::Request>> m_active_requests;\n'):
  text=text.replace(line,'')
 header.write_text(text)
 # Preserve actual resource callback delivery, with a native deferred boundary.
 original=(web/'Loader/ResourceLoader.cpp').read_text()
 load=function(original,'RefPtr<Requests::Request> ResourceLoader::load(')
 branch=load[load.index('    if (url.scheme() == "resource"sv) {'):load.index('\n    if (url.scheme() == "file"sv) {')]
 branch=branch.replace('        return nullptr;','        --m_pending_loads;\n        return;')
 native='''#include "package_backend.h"
#include <LibCore/EventLoop.h>
#include <LibCore/Resource.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <stdio.h>
namespace Web {
static RefPtr<ResourceLoader> s_resource_loader;
void ResourceLoader::initialize_packaged(GC::Heap& heap){VERIFY(!s_resource_loader);s_resource_loader=adopt_ref(*new ResourceLoader(heap));}
bool ResourceLoader::is_initialized(){return s_resource_loader!=nullptr;}
ResourceLoader& ResourceLoader::the(){VERIFY(s_resource_loader);return *s_resource_loader;}
ResourceLoader::ResourceLoader(GC::Heap& heap):m_heap(heap),m_user_agent("NexatrodeOS packaged fixture"_string),m_platform("NexatrodeOS"_string),m_navigator_compatibility_mode(NavigatorCompatibilityMode::Chrome){}
static NonnullRefPtr<HTTP::HeaderList> response_headers_for_file(StringView path, Optional<time_t> const&){
 return HTTP::HeaderList::create({{"Content-Type"sv,NativePackage::mime_for_path(path)},{"Access-Control-Allow-Origin"sv,"null"sv}});
}
'''
 handler=function(original,'void ResourceLoader::handle_resource_load_request(')
 a=handler.index('    // When resource URI');b=handler.index('    // FIXME: Implement timing',a)
 handler=handler[:a]+'''    if(resource_value->is_directory()){on_error("Package directories are unavailable"sv);return;}
'''+handler[b:]
 native+='template<typename ResourceHandler, typename ErrorHandler>\n'+handler+'\n'
 signature=load[:load.index('\n{')]
 native+=signature+'''\n{
 VERIFY(request.url().has_value());VERIFY(m_pending_loads<32);++m_pending_loads;
 Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(m_heap,[this,request,on_headers_received=move(on_headers_received),on_data_received=move(on_data_received),on_complete=move(on_complete)]() mutable {
    auto const& url=request.url().value();
    if(request.method()!="GET"sv || !NativePackage::allowed_url(url)){
      on_complete->function()(false,{},"Package URL or method unavailable"sv);--m_pending_loads;return;
    }
'''+branch+'''    VERIFY_NOT_REACHED();
 }));
 return nullptr;
}
}
'''
 (profile/'ResourceLoader.cpp').write_text(original[:original.index('#include')]+native)
 resource=(core/'Resource.cpp').read_text().replace('#include <LibCore/System.h>','')
 resource=patch(resource,'ErrorOr<NonnullRefPtr<Resource>> Resource::load_from_filesystem(', 'return Error::from_string_literal("Native filesystem resources unavailable");')
 (profile/'CoreResource.cpp').write_text(resource)
 ri=(core/'ResourceImplementation.cpp').read_text().replace('#include <LibCore/ResourceImplementationFile.h>','').replace('#include <LibCore/DirIterator.h>','').replace('#include <LibCore/System.h>','')
 ri=patch(ri,'ResourceImplementation& ResourceImplementation::the()','VERIFY(s_the);return *s_the;')
 ri=patch(ri,'ErrorOr<NonnullRefPtr<Resource>> ResourceImplementation::load_from_uri(','''if(uri.starts_with("resource://"sv))return load_from_resource_scheme_uri(uri);return Error::from_string_literal("Native filesystem resources unavailable");''')
 ri=patch(ri,'Vector<String> ResourceImplementation::child_names(', 'if(!resource.is_directory())return {};return child_names_for_resource_scheme(resource);')
 ri=patch(ri,'String ResourceImplementation::filesystem_path(', 'return filesystem_path_for_resource_scheme(resource.m_path);')
 (profile/'ResourceImplementation.cpp').write_text(ri)
 er=(core/'EventReceiver.cpp').read_text()
 er=patch(er,'void EventReceiver::start_timer(', 'printf("RES|DENY|EventReceiver-timer-unprovided\\n");VERIFY_NOT_REACHED();')
 er=patch(er,'void EventReceiver::stop_timer()', 'VERIFY(!m_timer_id);')
 (profile/'EventReceiver.cpp').write_text('#include <stdio.h>\n'+er)
 loop=(BASE/'profile/HTMLLoop.cpp').read_text()
 loop='#include <LibGC/RootVector.h>\n'+loop
 before='for(auto& document:m_documents)if(document){NativeCSS::flush(*document);if(document->navigable())NativeLayout::layout(*document);}'
 after='GC::RootVector<GC::Ref<DOM::Document>> documents;\n    for(auto const& weak:m_documents)if(auto document=weak.ptr()){VERIFY(documents.size()<32);documents.append(*document);}\n    for(auto const& document:documents)if(!relevant_settings_object(*document).discarded()){NativeCSS::flush(*document);if(document->navigable())NativeLayout::layout(*document);}'
 assert loop.count(before)==2
 loop=loop.replace(before,after)
 loop=loop.replace('auto tasks=move(m_reached_step_1_tasks);','GC::RootVector<GC::Ref<GC::Function<void()>>> tasks;tasks.extend(m_reached_step_1_tasks);m_reached_step_1_tasks.clear();')
 (profile/'HTMLLoop.cpp').write_text(loop)
 bridge=(ROOT/'experiments/ladybird-native-layout/parser_bridge.cpp').read_text()
 bridge=bridge.replace('if(script.has_attribute("src"_fly_string))deny("external-script");', 'if(script.has_attribute("src"_fly_string)){if(!script.has_attribute("defer"_fly_string)||script.has_attribute("async"_fly_string))deny("unprovided-parser-blocking-or-async-script");state.started[id-1]=true;continue;}')
 (profile/'ParserBridge.cpp').write_text(bridge)
 factory=(BASE/'profile/ElementFactory.cpp').read_text().replace('local!="style"sv','local!="style"sv && local!="link"sv && local!="img"sv')
 (profile/'ElementFactory.cpp').write_text(factory)
 stb=ROOT/'build/netsurf-native/deps/stb/stb_image.h'
 assert sha(stb)=='dfc2aadda6295f67f677587773f25e5bf8c8ad427ed0db7c518525c91e72e020'
 shutil.copyfile(stb,STAGE/'stb_image.h')
 from assets import generate
 generate(STAGE)
 print('PASS isolated package resource preparation')
if __name__=='__main__':main()
