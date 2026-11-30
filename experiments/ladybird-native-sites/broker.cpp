// SPDX-License-Identifier: BSD-2-Clause
#include "broker.h"
#include "policy.h"
#include "fixture_config.h"
#include <AK/Vector.h>
#include <LibGC/Root.h>
#include <LibJS/Runtime/VM.h>
#include <LibURL/Parser.h>
#include <stdio.h>
extern "C" {uintptr_t https_request,https_response;void https_notify();}
namespace NativeHTTPS {
static constexpr unsigned magic=0x31535448;
struct Request {unsigned magic,seq,command,length;char url[2048];};
struct Reply {unsigned magic,seq,state,error,status,headers_len,body_len,reserved;unsigned char headers[16384],body[2*1024*1024];};
static_assert(sizeof(Request)<=4096 && sizeof(Reply)<=0x205000);
class Job final:public JS::Cell {
 GC_CELL(Job,JS::Cell);GC_DECLARE_ALLOCATOR(Job);
public:
 Job(unsigned ticket,URL::URL u,size_t c,GC::Ref<Completion> f):id(ticket),url(move(u)),initial(url),cap(c),done(f){}
 unsigned id;URL::URL url,initial;size_t cap;GC::Ref<Completion> done;ByteBuffer body;NonnullRefPtr<HTTP::HeaderList> headers=HTTP::HeaderList::create();unsigned seq=0,hops=0,length=0;unsigned status=0;bool snapshot=false;
private:void visit_edges(Visitor& v)override{Base::visit_edges(v);v.visit(done);}
};
GC_DEFINE_ALLOCATOR(Job);
static Vector<GC::Root<Job>> queue;
static GC::Root<Job> active;
static unsigned serial,tickets;
static Optional<URL::URL> delivering_url;
Optional<URL::URL> response_url(){return delivering_url;}
bool allowed(URL::URL const& u){auto s=u.serialize().to_byte_string();return HTTPSPolicy::allowed(s.characters(),HTTPS_GOOD_PORT,HTTPS_BAD_PORT);}
bool same_origin(URL::URL const& a,URL::URL const& b){auto x=a.serialize().to_byte_string(),y=b.serialize().to_byte_string();return HTTPSPolicy::same_origin(x.characters(),y.characters());}
unsigned pending(){return queue.size()+(active?1:0);}
static void send(unsigned command,Job* job=nullptr){
 auto* r=reinterpret_cast<Request*>(https_request);auto seq=++serial;VERIFY(seq);
 r->magic=magic;r->command=command;r->length=0;
 if(job){auto s=job->url.serialize().to_byte_string();VERIFY(s.length()<=2047);r->length=s.length();__builtin_memcpy(r->url,s.characters(),s.length());job->seq=seq;job->snapshot=false;job->body={};job->headers=HTTP::HeaderList::create();}
 __atomic_store_n(&r->seq,seq,__ATOMIC_RELEASE);https_notify();
}
static void finish(bool success){
 auto job=active;VERIFY(job);active=nullptr;
 printf("NHTTPS|COMPLETE|seq=%u|ok=%u|bytes=%zu|url=%s\n",job->seq,success,job->body.size(),job->url.serialize().to_byte_string().characters());
 // Keep the whole callback/job graph rooted across synchronous DOM navigation/GC.
 auto previous=delivering_url;delivering_url=job->url;job->done->function()(success,job->url,*job->headers,job->body.bytes(),job->status);delivering_url=move(previous);
}
unsigned fetch(URL::URL url,size_t cap,GC::Ref<Completion> callback){
 auto keep=GC::make_root(callback);
 if(!allowed(url)||cap>65536||pending()>=16){auto h=HTTP::HeaderList::create();callback->function()(false,url,*h,{},0);return 0;}
 auto id=++tickets;VERIFY(id);queue.append(GC::make_root(callback->heap().allocate<Job>(id,move(url),cap,callback)));return id;
}
void cancel(unsigned ticket){
 if(!ticket)return;
 if(active && active->id==ticket){send(2);finish(false);return;}
 for(size_t i=0;i<queue.size();++i)if(queue[i]->id==ticket){auto job=queue[i];queue.remove(i);job->done->function()(false,job->url,*job->headers,{},0);return;}
}
void cancel_all(){
 // Retire engine sessions first; balancing failure callbacks then cannot execute
 // active content from the retired document. Detach queue before reentrancy.
 auto canceled=move(queue);queue={};auto current=active;active=nullptr;
 if(current){send(2);canceled.append(move(current));}
 for(auto const& job:canceled)job->done->function()(false,job->url,*job->headers,{},0);
 printf("NHTTPS|CANCELED|count=%zu\n",canceled.size());
}
void poll(){
 if(!active){if(queue.is_empty())return;active=queue.take_first();send(1,active.ptr());return;}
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
  if(HTTPSPolicy::redirect(r->status)){
   auto location=job->headers->get("Location"sv);auto target=location.has_value()?URL::Parser::basic_parse(*location,job->url):Optional<URL::URL>{};
   if(!target.has_value()||!allowed(*target)||!same_origin(job->initial,*target)||++job->hops>4){printf("NHTTPS|REDIRECT-DENIED\n");finish(false);return;}
   job->url=target.release_value();send(1,job.ptr());return;
  }
  if(r->status<200||r->status>=300){printf("NHTTPS|HTTP-ERROR|status=%u\n",r->status);finish(false);return;}
  job->status=r->status;job->length=r->body_len;job->snapshot=true;
 }
 auto remaining=job->length-job->body.size();auto n=min(size_t(16384),remaining);
 MUST(job->body.try_append(ReadonlyBytes{r->body+job->body.size(),n}));
 if(job->body.size()==job->length)finish(true);
}
}
