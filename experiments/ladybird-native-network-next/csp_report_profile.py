"""Add a narrow native HTTPS transport for upstream CSP report-uri POSTs."""


def _replace_once(source: str, old: str, new: str, marker: str) -> str:
    count = source.count(old)
    assert count == 1, f"broker request marker {marker!r} occurred {count} times"
    return source.replace(old, new)


def https_report_profile(source: str) -> str:
    """Extend the current cookie-aware broker with a bounded report POST command."""
    if "job&&job->csp_report?3:command" in source:
        for marker in ("uintptr_t https_request,https_response,https_upload",
                       "r->cookie_length=job->request_body.size()",
                       "NHTTPS|REPORT-REDIRECT-DENIED",
                       "memset(reinterpret_cast<void*>(https_upload),0,16384)"):
            assert marker in source, f"broker request marker {marker!r} missing from profiled source"
        return source
    source = _replace_once(
        source,
        "char cookie[1000];};",
        "char cookie[1000];};",
        "request layout",
    )
    source = _replace_once(
        source,
        'extern "C" {uintptr_t https_request,https_response;void https_notify();}',
        'extern "C" {uintptr_t https_request,https_response,https_upload;void https_notify();}',
        "upload mapping",
    )
    source = _replace_once(
        source,
        "bool snapshot=false;bool navigation=false;bool tainted=false;bool cookie_allowed=false;ByteString request_origin;",
        "bool snapshot=false;bool navigation=false;bool tainted=false;bool cookie_allowed=false;bool csp_report=false;ByteBuffer request_body;ByteString request_origin;",
        "report job fields",
    )
    source = _replace_once(
        source,
        "r->magic=magic;r->command=command;r->length=0;r->origin_length=0;r->cookie_length=0;",
        "r->magic=magic;r->command=job&&job->csp_report?3:command;r->length=0;r->origin_length=0;r->cookie_length=0;if(command==2)__builtin_memset(reinterpret_cast<void*>(https_upload),0,16384);",
        "report command and body length",
    )
    source = _replace_once(
        source,
        "if(job->cookie_allowed&&same_origin(job->initial,job->url)){auto cookie=NativeWeb::cookie_request_value(job->url);r->cookie_length=cookie.byte_count();__builtin_memcpy(r->cookie,cookie.bytes().data(),r->cookie_length);}job->seq=seq;",
        "if(job->csp_report){VERIFY(job->request_body.size()<=16384);r->cookie_length=job->request_body.size();__builtin_memcpy(reinterpret_cast<void*>(https_upload),job->request_body.bytes().data(),r->cookie_length);}else if(job->cookie_allowed&&same_origin(job->initial,job->url)){auto cookie=NativeWeb::cookie_request_value(job->url);r->cookie_length=cookie.byte_count();__builtin_memcpy(r->cookie,cookie.bytes().data(),r->cookie_length);}job->seq=seq;",
        "copy report body",
    )
    source = _replace_once(
        source,
        "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback){return fetch_impl(move(url),cap,callback,false,{});}",
        "unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback){return fetch_impl(move(url),cap,callback,false,{});}\n"
        "unsigned post_csp_report(URL::URL url,ReadonlyBytes body,GC::Ref<Completion> callback){\n"
        " if(url.scheme()!=\"https\"sv||body.is_empty()||body.size()>16384||!allowed(url)||pending()>=16){auto h=HTTP::HeaderList::create();callback->function()(false,url,*h,{},0);return 0;}\n"
        " auto keep=GC::make_root(callback);auto id=++tickets;VERIFY(id);auto job=callback->heap().allocate<Job>(id,move(url),65536,callback,false,ByteString{});MUST(job->request_body.try_append(body));job->csp_report=true;queue.append(GC::make_root(job));return id;\n"
        "}",
        "report POST API",
    )
    source = _replace_once(
        source,
        "  if(HTTPSPolicy::redirect(r->status)){",
        '  if(job->csp_report&&HTTPSPolicy::redirect(r->status)){printf("NHTTPS|REPORT-REDIRECT-DENIED\\n");finish(false);return;}\n  if(HTTPSPolicy::redirect(r->status)){',
        "report redirect rejection",
    )
    source = _replace_once(
        source,
        " auto job=active;VERIFY(job);active=nullptr;",
        " auto job=active;VERIFY(job);active=nullptr;if(job->csp_report)__builtin_memset(reinterpret_cast<void*>(https_upload),0,16384);",
        "report payload cleanup",
    )
    return source


def broker_report_profile(source: str) -> str:
    if "post_csp_report(URL::URL,ReadonlyBytes,GC::Ref<Completion>)" in source:
        return source
    return _replace_once(
        source,
        "bool response_cookie_allowed();",
        "bool response_cookie_allowed();\nunsigned post_csp_report(URL::URL,ReadonlyBytes,GC::Ref<Completion>);",
        "declaration",
    )
