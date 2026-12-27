# SPDX-License-Identifier: BSD-2-Clause
"""Separate top-level navigation redirect authority from subresource fetching."""
from pathlib import Path

def replace_once(source, old, new):
    assert source.count(old) == 1, old
    return source.replace(old, new)

def emit(root: Path, base: Path, stage: Path):
    header=(root/'experiments/ladybird-native-sites/broker.h').read_text()
    # The current native-sites broker has richer overloads than the original
    # fragments profile. Keep those declarations and add the legacy three-
    # argument navigation entry point that this isolated HTTPS adapter builds.
    navigation_declaration = 'unsigned fetch_navigation(URL::URL,size_t,GC::Ref<Completion>);'
    if navigation_declaration not in header:
        marker = 'void cancel(unsigned);'
        assert header.count(marker) == 1, 'broker cancellation declaration'
        header = header.replace(marker, navigation_declaration + '\n' + marker)
    (stage/'broker.h').write_text(header)
    source=(base/'HTTPS.cpp').read_text()
    legacy_job = 'Job(unsigned ticket,URL::URL u,size_t c,GC::Ref<Completion> f):id(ticket),url(move(u)),initial(url),cap(c),done(f){}'
    current_job = 'Job(unsigned ticket,URL::URL u,size_t c,GC::Ref<Completion> f,Optional<ByteString> o,StringView m,ByteString h,ReadonlyBytes request_body = {}):id(ticket),url(move(u)),initial(url),cap(c),done(f),origin(move(o)),method(m),request_headers(move(h)){if(!request_body.is_empty())MUST(this->request_body.try_append(request_body));}'
    if source.count(legacy_job) == 1:
        source = source.replace(legacy_job, legacy_job[:-1] + ',bool nav=false):id(ticket),url(move(u)),initial(url),cap(c),done(f),navigation(nav){}')
        source = replace_once(source, 'unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback){', 'static unsigned fetch_impl(URL::URL url,size_t cap,GC::Ref<Completion> callback,bool navigation){')
        source = replace_once(source, 'allocate<Job>(id,move(url),cap,callback)', 'allocate<Job>(id,move(url),cap,callback,navigation)')
        source = replace_once(source, '\nvoid cancel(unsigned ticket){', '\nunsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback){return fetch_impl(move(url),cap,callback,false);}\nunsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback){return fetch_impl(move(url),cap,callback,true);}\nvoid cancel(unsigned ticket){')
    else:
        adapted_job = current_job.replace('ReadonlyBytes request_body = {}):', 'ReadonlyBytes request_body = {},bool nav=false):').replace('request_headers(move(h)){', 'request_headers(move(h)),navigation(nav){')
        source = replace_once(source, current_job, adapted_job)
        source = replace_once(source, 'bool snapshot=false;bool csp_report=false;', 'bool snapshot=false;bool csp_report=false;bool navigation=false;')
        old_fetch = 'unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){'
        source = replace_once(source, old_fetch, 'static unsigned fetch_impl(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body,bool navigation){')
        source = replace_once(source, 'allocate<Job>(id,move(url),cap,callback,move(origin),method,move(headers),request_body)', 'allocate<Job>(id,move(url),cap,callback,move(origin),method,move(headers),request_body,navigation)')
        marker = '\nunsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin){'
        wrappers = '\nunsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){return fetch_impl(move(url),cap,callback,move(origin),method,move(headers),request_body,false);}\nunsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){return fetch_impl(move(url),cap,callback,move(origin),method,move(headers),request_body,true);}'
        source = replace_once(source, marker, wrappers + marker)
    source = replace_once(source, 'bool snapshot=false;', 'bool snapshot=false;bool navigation=false;') if 'bool navigation=false;' not in source else source
    source=replace_once(source, 'if(!target.has_value()||!allowed(*target)||!same_origin(job->initial,*target)||++job->hops>4)', 'if(!target.has_value()||!allowed(*target)||(!job->navigation&&!same_origin(job->initial,*target))||++job->hops>4)')
    if 'Optional<ByteString> origin' in source and 'ByteString request_origin' not in source:
        # The fragments baseline already has origin-aware Fetch requests. Only
        # add the navigation distinction here; the older CORS adapter below
        # targets a pre-Fetch worker protocol and must not be layered on top.
        source=replace_once(source, 'if(!allowed(url)||cap>65536||pending()>=16', 'if(!allowed(url)||cap>(navigation?262144:65536)||pending()>=16')
        (stage/'HTTPS.cpp').write_text(source)
        painter=(base/'painter.cpp').read_text()
        painter=replace_once(painter,'NativeHTTPS::fetch(move(url),65536,GC::create_function','NativeHTTPS::fetch_navigation(move(url),262144,GC::create_function')
        (stage/'painter.cpp').write_text(painter)
        return
    cors_declaration = 'unsigned fetch_cors(URL::URL,size_t,GC::Ref<Completion>,StringView);'
    if cors_declaration not in header:
        assert header.count(navigation_declaration) == 1, 'navigation fetch declaration'
        header = header.replace(navigation_declaration, navigation_declaration + '\n' + cors_declaration)
    (stage/'broker.h').write_text(header)
    source=replace_once(source, 'char url[2048];};', 'char url[2048];unsigned origin_length;char origin[1024];};')
    source=replace_once(source, 'GC::Ref<Completion> f,bool nav):id(ticket),url(move(u)),initial(url),cap(c),done(f),navigation(nav){}', 'GC::Ref<Completion> f,bool nav,ByteString origin):id(ticket),url(move(u)),initial(url),cap(c),done(f),navigation(nav),request_origin(move(origin)){}')
    source=replace_once(source, 'bool snapshot=false;bool navigation=false;', 'bool snapshot=false;bool navigation=false;ByteString request_origin;')
    source=replace_once(source, 'r->magic=magic;r->command=command;r->length=0;', 'r->magic=magic;r->command=command;r->length=0;r->origin_length=0;')
    source=replace_once(source, 'job->seq=seq;job->snapshot=false;', 'if(!job->request_origin.is_empty()){r->origin_length=job->request_origin.length();__builtin_memcpy(r->origin,job->request_origin.characters(),r->origin_length);}job->seq=seq;job->snapshot=false;')
    source=replace_once(source, 'GC::Ref<Completion> callback,bool navigation){', 'GC::Ref<Completion> callback,bool navigation,ByteString origin){')
    source=replace_once(source, 'if(!allowed(url)||cap>65536||pending()>=16)', 'if(!allowed(url)||origin.length()>1023||cap>65536||pending()>=16)')
    source=replace_once(source, 'allocate<Job>(id,move(url),cap,callback,navigation)', 'allocate<Job>(id,move(url),cap,callback,navigation,move(origin))')
    source=replace_once(source, 'fetch_impl(move(url),cap,callback,false);', 'fetch_impl(move(url),cap,callback,false,{});')
    source=replace_once(source, 'fetch_impl(move(url),cap,callback,true);', 'fetch_impl(move(url),cap,callback,true,{});')
    source=replace_once(source, '\nvoid cancel(unsigned ticket){', '\nunsigned fetch_cors(URL::URL url,size_t cap,GC::Ref<Completion> callback,StringView origin){return fetch_impl(move(url),cap,callback,false,ByteString(origin));}\nvoid cancel(unsigned ticket){')
    source=replace_once(source, '#include "policy.h"', '#include "policy.h"\n#include "cors_policy.h"')
    source=replace_once(source, '  if(HTTPSPolicy::redirect(r->status)){', '  if(HTTPSPolicy::redirect(r->status)){\n   auto hop_origin=job->url.origin().serialize().to_byte_string();\n   if(!job->request_origin.is_empty()&&hop_origin!=job->request_origin){\n    auto allow=job->headers->get("Access-Control-Allow-Origin"sv);\n    if(!allow.has_value()||!NativeCORS::allow(allow->characters(),job->request_origin.characters(),false,nullptr)){printf("NHTTPS|CORS-REDIRECT-DENIED\\n");finish(false);return;}\n   }')
    header=replace_once(header, 'Optional<URL::URL> response_url();', 'Optional<URL::URL> response_url();\nOptional<ByteString> response_cors_origin();')
    (stage/'broker.h').write_text(header)
    source=replace_once(source, 'bool snapshot=false;bool navigation=false;ByteString request_origin;', 'bool snapshot=false;bool navigation=false;bool tainted=false;ByteString request_origin;')
    source=replace_once(source, 'static Optional<URL::URL> delivering_url;', 'static Optional<URL::URL> delivering_url;\nstatic Optional<ByteString> delivering_origin;\nOptional<ByteString> response_cors_origin(){return delivering_origin;}')
    source=replace_once(source, 'auto previous=delivering_url;delivering_url=job->url;job->done->function()(success,job->url,*job->headers,job->body.bytes(),job->status);delivering_url=move(previous);', 'auto previous=delivering_url;auto previous_origin=delivering_origin;delivering_url=job->url;delivering_origin=job->request_origin.is_empty()?Optional<ByteString>{}:Optional<ByteString>{job->tainted?ByteString("null"):job->request_origin};job->done->function()(success,job->url,*job->headers,job->body.bytes(),job->status);delivering_url=move(previous);delivering_origin=move(previous_origin);')
    source=replace_once(source, 'r->origin_length=job->request_origin.length();__builtin_memcpy(r->origin,job->request_origin.characters(),r->origin_length);', 'auto effective=job->tainted?ByteString("null"):job->request_origin;r->origin_length=effective.length();__builtin_memcpy(r->origin,effective.characters(),r->origin_length);')
    source=replace_once(source, 'if(!job->request_origin.is_empty()&&hop_origin!=job->request_origin){', 'if(!job->request_origin.is_empty()&&(job->tainted||hop_origin!=job->request_origin)){')
    source=replace_once(source, 'NativeCORS::allow(allow->characters(),job->request_origin.characters(),false,nullptr)', 'NativeCORS::allow(allow->characters(),job->tainted?"null":job->request_origin.characters(),false,nullptr)')
    source=replace_once(source, 'job->request_origin.is_empty()?same_origin(job->initial,*target):(same_origin(job->url,*target)||hop_origin==job->request_origin)', 'job->request_origin.is_empty()?same_origin(job->initial,*target):true')
    source=replace_once(source, '   job->url=target.release_value();send(1,job.ptr());return;', '   if(!job->request_origin.is_empty()&&!same_origin(job->url,*target)&&hop_origin!=job->request_origin)job->tainted=true;\n   job->url=target.release_value();send(1,job.ptr());return;')
    source=replace_once(source, 'cap>65536', 'cap>(navigation?262144:65536)')
    (stage/'HTTPS.cpp').write_text(source)
    painter=(base/'painter.cpp').read_text()
    painter=replace_once(painter,'NativeHTTPS::fetch(move(url),65536,GC::create_function','NativeHTTPS::fetch_navigation(move(url),262144,GC::create_function')
    (stage/'painter.cpp').write_text(painter)
