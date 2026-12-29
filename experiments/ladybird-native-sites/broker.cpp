// SPDX-License-Identifier: BSD-2-Clause
#include "broker.h"
#include "policy.h"
#include "fixture_config.h"
#include "linked_resource_limits.h"
#include <AK/TemporaryChange.h>
#include <AK/Time.h>
#include <AK/Vector.h>
#include <AK/StringBuilder.h>
#include <LibGC/Root.h>
#include <LibJS/Runtime/VM.h>
#include <LibURL/Parser.h>
#include <stdio.h>
extern "C" {uintptr_t https_request,https_response;void https_notify();
#if defined(NATIVE_FETCH_API_CANDIDATE) || defined(NATIVE_INNER_HTML_CANDIDATE)
// Preserve Microkit's build-time setvar_vaddr patch across component startup.
uintptr_t https_upload = 1;
#endif
}
namespace NativeHTTPS {
static constexpr unsigned magic=0x31535448;
struct Request {unsigned magic,seq,command,length,body_length,reserved;char url[2048];};
struct Reply {unsigned magic,seq,state,error,status,headers_len,body_len,reserved;unsigned char headers[16384],body[2*1024*1024];};
static_assert(sizeof(Request)<=4096 && sizeof(Reply)<=0x205000);
class Job final:public JS::Cell {
 GC_CELL(Job,JS::Cell);GC_DECLARE_ALLOCATOR(Job);
public:
 Job(unsigned ticket,URL::URL u,size_t c,GC::Ref<Completion> f,Optional<ByteString> o,bool navigation=false):id(ticket),url(move(u)),initial(url),cap(c),done(f),origin(move(o)),method("GET"),request_headers(),top_level_navigation(navigation){}
 Job(unsigned ticket,URL::URL u,size_t c,GC::Ref<Completion> f,Optional<ByteString> o,StringView m,ByteString h,ReadonlyBytes request_body = {},bool navigation=false):id(ticket),url(move(u)),initial(url),cap(c),done(f),origin(move(o)),method(m),request_headers(move(h)),top_level_navigation(navigation){if(!request_body.is_empty())MUST(this->request_body.try_append(request_body));}
 unsigned id;URL::URL url,initial;size_t cap;GC::Ref<Completion> done;Optional<ByteString> origin;ByteString method;ByteString request_headers;ByteBuffer request_body;ByteBuffer body;NonnullRefPtr<HTTP::HeaderList> headers=HTTP::HeaderList::create();unsigned seq=0,hops=0,length=0;unsigned status=0;bool snapshot=false;bool csp_report=false;bool top_level_navigation=false;
#ifndef NATIVE_WORKER_BROKER
 MonotonicTime enqueued { MonotonicTime::now() };
 MonotonicTime dispatched { enqueued };
#endif
#ifdef NATIVE_WORKER_BROKER
 GC::Ptr<WorkerRedirectCheck> worker_redirect_check;
 bool worker_single_response { false };
#endif
private:
 void visit_edges(Visitor& v) override
 {
  Base::visit_edges(v);
  v.visit(done);
#ifdef NATIVE_WORKER_BROKER
  v.visit(worker_redirect_check);
#endif
 }
};
GC_DEFINE_ALLOCATOR(Job);
static Vector<GC::Root<Job>> queue;
static GC::Root<Job> active;
static bool canceling_all;
static unsigned serial,tickets;
static Optional<URL::URL> delivering_url;
static void wipe_request_body(Job& job,bool wipe_shared=false){
#if defined(NATIVE_FETCH_API_CANDIDATE) || defined(NATIVE_INNER_HTML_CANDIDATE)
 if(wipe_shared&&!job.request_body.is_empty())__builtin_memset(reinterpret_cast<void*>(https_upload),0,16384);
#endif
 if(!job.request_body.is_empty())__builtin_memset(job.request_body.data(),0,job.request_body.size());job.request_body.clear();
}
static bool is_request_body_header(StringView name){
 return name.equals_ignoring_ascii_case("Content-Encoding"sv)
  ||name.equals_ignoring_ascii_case("Content-Language"sv)
  ||name.equals_ignoring_ascii_case("Content-Location"sv)
  ||name.equals_ignoring_ascii_case("Content-Type"sv)
  ||name.equals_ignoring_ascii_case("Content-Length"sv);
}
static void remove_request_body_headers(Job& job){
 StringBuilder kept;auto const* bytes=job.request_headers.characters();size_t length=job.request_headers.length(),offset=0;
 while(offset<length){
  size_t end=offset;while(end<length&&bytes[end]!='\n')++end;
  auto line=StringView(bytes+offset,end-offset).trim_whitespace();auto colon=line.find(':');
  if(colon.has_value()&&!is_request_body_header(line.substring_view(0,*colon).trim_whitespace())){kept.append(line);kept.append("\r\n"sv);}
  offset=end+1;
 }
 job.request_headers=kept.to_byte_string();
}
Optional<URL::URL> response_url(){return delivering_url;}
bool allowed(URL::URL const& u){auto s=u.serialize().to_byte_string();return HTTPSPolicy::allowed(s.characters(),HTTPS_GOOD_PORT,HTTPS_BAD_PORT,HTTPS_CORS_PORT);}
bool same_origin(URL::URL const& a,URL::URL const& b){auto x=a.serialize().to_byte_string(),y=b.serialize().to_byte_string();return HTTPSPolicy::same_origin(x.characters(),y.characters());}
unsigned pending(){return queue.size()+(active?1:0);}
static bool can_queue_resource()
{
#ifdef NATIVE_WORKER_BROKER
 return !canceling_all && pending()<NativeResourceLimits::worker_requests;
#else
 return !canceling_all && pending()<NativeResourceLimits::browser_requests;
#endif
}
static void send(unsigned command,Job* job=nullptr){
 auto* r=reinterpret_cast<Request*>(https_request);auto seq=++serial;VERIFY(seq);
 r->magic=magic;r->command=command;r->length=0;r->body_length=0;r->reserved=0;
 if(job){auto s=job->url.serialize().to_byte_string();auto origin=job->origin.value_or(ByteString{});auto method=job->method;auto headers=job->request_headers;size_t metadata_length=origin.length()+1+method.length()+1+headers.length();VERIFY(s.length()<=2047&&metadata_length<=2047&&s.length()+metadata_length<=2047);char metadata[2047];size_t offset=0;if(!origin.is_empty()){__builtin_memcpy(metadata+offset,origin.characters(),origin.length());offset+=origin.length();}metadata[offset++]=0;__builtin_memcpy(metadata+offset,method.characters(),method.length());offset+=method.length();metadata[offset++]=0;if(!headers.is_empty())__builtin_memcpy(metadata+offset,headers.characters(),headers.length());r->length=s.length();r->reserved=metadata_length;__builtin_memcpy(r->url,s.characters(),s.length());__builtin_memcpy(r->url+s.length(),metadata,metadata_length);job->seq=seq;job->snapshot=false;job->body={};job->headers=HTTP::HeaderList::create();
#if defined(NATIVE_FETCH_API_CANDIDATE) || defined(NATIVE_INNER_HTML_CANDIDATE)
 if(command==1&&!job->request_body.is_empty()){VERIFY(job->request_body.size()<=16384);r->body_length=job->request_body.size();__builtin_memset(reinterpret_cast<void*>(https_upload),0,16384);__builtin_memcpy(reinterpret_cast<void*>(https_upload),job->request_body.data(),r->body_length);}
#else
 VERIFY(job->request_body.is_empty());
#endif
 }
 __atomic_store_n(&r->seq,seq,__ATOMIC_RELEASE);https_notify();
}
static void finish(bool success){
 auto job=active;VERIFY(job);active=nullptr;
 wipe_request_body(*job,true);
#ifndef NATIVE_WORKER_BROKER
 auto completed=MonotonicTime::now();
 printf("NHTTPS|TIMING|seq=%u|queued_us=%lld|active_us=%lld|waiting=%zu\n",
     job->seq, static_cast<long long>((job->dispatched-job->enqueued).to_microseconds()),
     static_cast<long long>((completed-job->dispatched).to_microseconds()), queue.size());
#endif
 printf("NHTTPS|COMPLETE|seq=%u|ok=%u|bytes=%zu|url=%s\n",job->seq,success,job->body.size(),job->url.serialize().to_byte_string().characters());
 // Keep the whole callback/job graph rooted across synchronous DOM navigation/GC.
 auto previous=delivering_url;delivering_url=job->url;job->done->function()(success,job->url,*job->headers,job->body.bytes(),job->status);delivering_url=move(previous);
}
unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){
 auto keep=GC::make_root(callback);
 auto serialized=url.serialize().to_byte_string();auto origin_length=origin.has_value()?origin->length():0;
 if(!allowed(url)||cap>MAX_RESPONSE_BYTES||!can_queue_resource()||request_body.size()>16384||serialized.length()+origin_length+method.length()+headers.length()+2>2047){auto h=HTTP::HeaderList::create();callback->function()(false,url,*h,{},0);return 0;}
 auto id=++tickets;VERIFY(id);queue.append(GC::make_root(callback->heap().allocate<Job>(id,move(url),cap,callback,move(origin),method,move(headers),request_body)));return id;
}
#ifdef NATIVE_WORKER_BROKER
// Worker CSP enforcement uses the same upstream violation code as the page.
// The worker script transport has no report upload channel.
unsigned post_csp_report(URL::URL url, ReadonlyBytes, GC::Ref<Completion> callback)
{
 auto keep = GC::make_root(callback);
 auto headers = HTTP::HeaderList::create();
 callback->function()(false, url, *headers, {}, 0);
 return 0;
}

unsigned fetch_worker_script(URL::URL url, size_t cap, GC::Ref<Completion> callback,
    GC::Ref<WorkerRedirectCheck> redirect_check, ByteString headers)
{
 auto guard = GC::make_root(redirect_check);
 auto ticket = fetch(move(url), cap, callback, {}, "GET"sv, move(headers));
 if (ticket) {
  VERIFY(!queue.is_empty() && queue.last()->id == ticket);
  queue.last()->worker_redirect_check = redirect_check;
 }
 return ticket;
}

unsigned fetch_worker_resource(URL::URL url, GC::Ref<Completion> callback,
    Optional<ByteString> origin, StringView method, ByteString headers, ReadonlyBytes body)
{
 auto ticket = fetch(move(url), MAX_RESPONSE_BYTES, callback, move(origin), method, move(headers), body);
 if (ticket) {
  VERIFY(!queue.is_empty() && queue.last()->id == ticket);
  queue.last()->worker_single_response = true;
 }
 return ticket;
}

bool worker_has_ready_work()
{
 if (!active)
  return !queue.is_empty();
 auto const* reply = reinterpret_cast<Reply const*>(https_response);
 return __atomic_load_n(&reply->state, __ATOMIC_ACQUIRE) && reply->seq == active->seq;
}
#endif
unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin){return fetch(move(url),cap,callback,move(origin),"GET"sv,{});}
unsigned fetch_navigation(URL::URL url,size_t cap,GC::Ref<Completion> callback,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes request_body){
 auto keep=GC::make_root(callback);auto serialized=url.serialize().to_byte_string();auto origin_length=origin.has_value()?origin->length():0;
 // Navigation has a reserved slot and is dispatched before waiting assets.
 if(!allowed(url)||cap>MAX_RESPONSE_BYTES||canceling_all||pending()>NativeResourceLimits::browser_requests||request_body.size()>16384||serialized.length()+origin_length+method.length()+headers.length()+2>2047){auto h=HTTP::HeaderList::create();callback->function()(false,url,*h,{},0);return 0;}
 auto id=++tickets;VERIFY(id);queue.prepend(GC::make_root(callback->heap().allocate<Job>(id,move(url),cap,callback,move(origin),method,move(headers),request_body,true)));return id;
}
void cancel(unsigned ticket){
 if(!ticket)return;
 if(active && active->id==ticket){printf("NHTTPS|CANCEL|active|ticket=%u\n",ticket);send(2);finish(false);return;}
 for(size_t i=0;i<queue.size();++i)if(queue[i]->id==ticket){auto job=queue[i];queue.remove(i);wipe_request_body(*job);printf("NHTTPS|CANCEL|queued|ticket=%u\n",ticket);job->done->function()(false,job->url,*job->headers,{},0);return;}
}
void cancel_all(){
 TemporaryChange guard(canceling_all,true);
 // Retire engine sessions first; balancing failure callbacks then cannot execute
 // active content from the retired document. Detach queue before reentrancy.
 auto canceled=move(queue);queue={};auto current=active;active=nullptr;
 if(current){send(2);wipe_request_body(*current,true);canceled.append(move(current));}
 for(auto const& job:canceled){wipe_request_body(*job);job->done->function()(false,job->url,*job->headers,{},0);}
 printf("NHTTPS|CANCELED|count=%zu\n",canceled.size());
}
void poll(){
 if(!active){
  if(queue.is_empty())return;
  active=queue.take_first();
#ifndef NATIVE_WORKER_BROKER
  active->dispatched=MonotonicTime::now();
#endif
  send(1,active.ptr());return;
 }
 auto job=active;auto const* r=reinterpret_cast<Reply const*>(https_response);
 auto state=__atomic_load_n(&r->state,__ATOMIC_ACQUIRE);
 if(!state||r->seq!=job->seq)return;
 if(!job->snapshot){
  if(r->magic!=magic||!HTTPSPolicy::metadata(state,r->seq,job->seq,r->error,r->status,r->headers_len,r->body_len,job->cap)){
   printf("NHTTPS|ERROR|code=%u|status=%u|length=%u\n",r->error,r->status,r->body_len);finish(false);return;
  }
  auto headers=StringView(reinterpret_cast<char const*>(r->headers),r->headers_len);
  for(auto line:headers.split_view('\n')){
   line=line.trim_whitespace();auto colon=line.find(':');if(!colon.has_value())continue;
   auto name=line.substring_view(0,*colon),value=line.substring_view(*colon+1).trim_whitespace();
   if(name.is_empty()||value.contains('\r')){finish(false);return;}
   job->headers->append({name,value});
  }
#ifdef NATIVE_WORKER_BROKER
  if (!job->worker_single_response) {
#endif
  if(HTTPSPolicy::redirect(r->status)){
   auto location=job->headers->get("Location"sv);auto target=location.has_value()?URL::Parser::basic_parse(*location,job->url):Optional<URL::URL>{};
   auto next_hop=job->hops+1;
   if(!target.has_value()||!HTTPSPolicy::redirect_allowed(job->top_level_navigation,target.has_value()&&same_origin(job->initial,*target),target.has_value()&&allowed(*target),next_hop)){printf("NHTTPS|REDIRECT-DENIED\n");finish(false);return;}
#ifdef NATIVE_WORKER_BROKER
   if (job->worker_redirect_check && !job->worker_redirect_check->function()(*target, next_hop)) {
    printf("NHTTPS|WORKER-REDIRECT-POLICY-DENIED\n");finish(false);return;
   }
#endif
   job->hops=next_hop;
   if(HTTPSPolicy::redirect_to_get(r->status,job->method.characters())){
    auto previous=job->method;job->method=ByteString("GET"sv);remove_request_body_headers(*job);wipe_request_body(*job,true);
    printf("NHTTPS|REDIRECT-METHOD|status=%u|from=%s|to=GET\n",r->status,previous.characters());
   }
   job->url=target.release_value();send(1,job.ptr());return;
  }
  if(r->status<200||r->status>=300){printf("NHTTPS|HTTP-ERROR|status=%u\n",r->status);finish(false);return;}
#ifdef NATIVE_WORKER_BROKER
  }
#endif
  job->status=r->status;job->length=r->body_len;job->snapshot=true;
 }
 auto remaining=job->length-job->body.size();auto n=min(size_t(16384),remaining);
 if(job->body.try_append(ReadonlyBytes{r->body+job->body.size(),n}).is_error()){
  printf("NHTTPS|ERROR|response allocation failed\n");finish(false);return;
 }
 if(job->body.size()==job->length)finish(true);
}
}
