/* SPDX-License-Identifier: BSD-2-Clause */
// Platform boundary: bounded static decoding and packaged byte transport.
#include "images.h"
#include "scripts.h"
#include <AK/ByteBuffer.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/ImageRequest.h>
#include <LibWeb/HTML/SharedResourceRequest.h>
#include <LibWeb/HTML/DecodedImageData.h>
#include <LibWeb/Bindings/HTMLImageElement.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <stdio.h>
extern "C" unsigned char* package_decode_png(unsigned char const*,size_t,int*,int*);
extern "C" void package_free_png(void*);
extern "C" void paint_rgba(float,float,float,float,uint32_t const*,unsigned,unsigned);
namespace NativeImages {
using namespace Web;
static size_t live_bytes;
static unsigned outstanding;
static Vector<GC::Weak<HTML::HTMLImageElement>> elements;
static Vector<GC::Weak<HTML::HTMLImageElement>> retired_elements;
static Vector<GC::Weak<HTML::SharedResourceRequest>> retired_requests;
class Pixels final:public HTML::DecodedImageData {
 GC_CELL(Pixels,HTML::DecodedImageData);GC_DECLARE_ALLOCATOR(Pixels);
public:
 Pixels(ByteBuffer bytes,unsigned w,unsigned h):data(move(bytes)),width(w),height(h){live_bytes+=data.size();}
 ~Pixels(){clear();}
 void clear(){VERIFY(live_bytes>=data.size());live_bytes-=data.size();data={};}
 ByteBuffer data;unsigned width,height;
 Optional<Gfx::IntRect> frame_rect(size_t)const override{return Gfx::IntRect{0,0,int(width),int(height)};}
 void paint(DisplayListRecordingContext&,size_t,Gfx::IntRect,Gfx::IntRect,Gfx::ScalingMode)const override{VERIFY_NOT_REACHED();}
 Optional<Gfx::DecodedImageFrame> frame(size_t,Gfx::IntSize)const override{return {};}// Native CPU painter consumes bounded pixels directly.
 int frame_duration(size_t)const override{return 0;}
 size_t frame_count()const override{return 1;}
 size_t loop_count()const override{return 0;}
 bool is_animated()const override{return false;}
 Optional<CSSPixels> intrinsic_width()const override{return CSSPixels::nearest_value_for(float(width));}
 Optional<CSSPixels> intrinsic_height()const override{return CSSPixels::nearest_value_for(float(height));}
 Optional<CSSPixelFraction> intrinsic_aspect_ratio()const override{return CSSPixelFraction{CSSPixels::nearest_value_for(float(width)),CSSPixels::nearest_value_for(float(height))};}
 size_t external_memory_size()const override{return data.size();}
};
GC_DEFINE_ALLOCATOR(Pixels);
static Vector<GC::Weak<Pixels>> decoded;
bool active(DOM::Document const& doc){return NativeScripts::active(doc);}
size_t decoded_bytes(){return live_bytes;}
unsigned pending(){return outstanding;}
bool admit(HTML::HTMLImageElement& el){
 for(auto const& p:elements)if(p.ptr()==&el)return true;
 for(auto& p:elements)if(!p){p=GC::Weak<HTML::HTMLImageElement>(el);return true;}
 if(elements.size()>=32){printf("IMAGE|LIMIT|elements\n");el.native_limit();return false;}
 elements.append(GC::Weak<HTML::HTMLImageElement>(el));return true;
}
void initialize(DOM::Document& doc){
 doc.realm().global_object().define_intrinsic_accessor("HTMLImageElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLImageElementPrototype>(realm,"HTMLImageElement"_fly_string);});
}
GC::Ptr<HTML::DecodedImageData> decode(JS::Realm& realm,StringView mime,ReadonlyBytes bytes){
 if(mime!="image/png"sv && mime!="image/jpeg"sv){printf("IMAGE|ERROR|mime\n");return nullptr;}
 // Do not allow a declared supported type to smuggle an unrelated decoder format.
 bool png=bytes.size()>=8 && __builtin_memcmp(bytes.data(),"\x89PNG\r\n\x1a\n",8)==0;
 bool jpeg=bytes.size()>=2 && bytes[0]==0xff && bytes[1]==0xd8;
 if((mime=="image/png"sv && !png)||(mime=="image/jpeg"sv && !jpeg))return nullptr;
 int w=0,h=0;auto* rgba=package_decode_png(bytes.data(),bytes.size(),&w,&h);
 if(!rgba){printf("IMAGE|ERROR|decode-or-dimensions\n");return nullptr;}
 size_t size=size_t(w)*size_t(h)*4;
 if(size>2*1024*1024-live_bytes){package_free_png(rgba);printf("IMAGE|LIMIT|decoded-bytes\n");return nullptr;}
 auto pixels=ByteBuffer::create_uninitialized(size);if(pixels.is_error()){package_free_png(rgba);return nullptr;}
 auto data=pixels.release_value();auto* argb=reinterpret_cast<uint32_t*>(data.data());
 for(size_t p=0;p<size/4;++p)argb[p]=(uint32_t(rgba[p*4+3])<<24)|(uint32_t(rgba[p*4])<<16)|(uint32_t(rgba[p*4+1])<<8)|rgba[p*4+2];
 package_free_png(rgba);auto cell=realm.heap().allocate<Pixels>(move(data),w,h);decoded.remove_all_matching([](auto const& p){return !p;});decoded.append(GC::Weak<Pixels>(cell));
 printf("IMAGE|DECODE|mime=%.*s|width=%d|height=%d|live=%zu\n",int(mime.length()),mime.characters_without_null_termination(),w,h,live_bytes);return cell;
}
void fetch(HTML::ImageRequest& request,JS::Realm& realm){const_cast<HTML::SharedResourceRequest*>(request.shared_resource_request().ptr())->native_fetch(realm);}
void dispatch(HTML::HTMLImageElement& el,GC::Ref<DOM::Event> e){
 if(!active(el.document()))return;
 el.set_attribute_value("data-state"_fly_string,e->type()=="load"sv?"loaded"_string:"failed"_string);
 el.dispatch_event(e);
}
void retire(DOM::Document& doc){
 for(auto const& el:elements)if(el){el->native_retire();retired_elements.append(el);}elements.clear();
 for(auto const& it:doc.shared_resource_requests()){retired_requests.append(GC::Weak<HTML::SharedResourceRequest>(*it.value));it.value->native_retire();}
 doc.shared_resource_requests().clear();
 for(auto const& p:decoded)if(p)p->clear();decoded.clear();
 printf("IMAGE|RETIRED|decoded-bytes=%zu|outstanding=%u\n",live_bytes,outstanding);VERIFY(!live_bytes);
}
void audit(JS::VM& vm){
 VERIFY(!outstanding);vm.heap().collect_garbage();vm.heap().collect_garbage();
 for(auto const& el:retired_elements)VERIFY(!el);for(auto const& req:retired_requests)VERIFY(!req);
 printf("IMAGE|CHECK|retired-elements-requests-collected|elements=%zu|requests=%zu|live-bytes=%zu\n",retired_elements.size(),retired_requests.size(),live_bytes);retired_elements.clear();retired_requests.clear();
}
int index(DOM::Element const& el){for(size_t i=0;i<elements.size();++i)if(elements[i].ptr()==&el && elements[i]->decoded_image_data())return int(i);return -1;}
void paint(unsigned i,float x,float y,float w,float h){
 if(i>=elements.size() || !elements[i])return;auto data=elements[i]->decoded_image_data();if(!data)return;auto& p=static_cast<Pixels&>(*data);if(p.data.is_empty())return;paint_rgba(x,y,w,h,reinterpret_cast<uint32_t const*>(p.data.data()),p.width,p.height);
}
class Load final:public JS::Cell {
 GC_CELL(Load,JS::Cell);GC_DECLARE_ALLOCATOR(Load);
public:
 Load(HTML::SharedResourceRequest& r):request(r){}
 GC::Ref<HTML::SharedResourceRequest> request;ByteBuffer body;ByteString mime;bool over=false;
private:
 void visit_edges(Visitor& v)override{Base::visit_edges(v);v.visit(request);}
};
GC_DEFINE_ALLOCATOR(Load);
}
namespace Web::HTML {
void SharedResourceRequest::native_fetch(JS::Realm& realm){
 if(m_state!=State::New)return;
 m_state=State::Fetching;
 if(!m_document->shared_resource_requests().contains(m_url) || NativeImages::outstanding>=16 || ResourceLoader::the().pending_loads()>=32){
  Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(heap(),[self=GC::Ref{*this}]{if(self->m_document && NativeImages::active(*self->m_document)){auto& cache=self->m_document->shared_resource_requests();auto it=cache.find(self->m_url);if(it!=cache.end() && it->value.ptr()==self.ptr())cache.remove(it);self->handle_failed_fetch();}}));printf("IMAGE|LIMIT|outstanding\n");return;
 }
 ++NativeImages::outstanding;m_load_event_delayer.emplace(*m_document);
 auto state=realm.heap().allocate<NativeImages::Load>(*this);
 LoadRequest req(HTTP::HeaderList::create());req.set_url(m_url);req.set_page(m_page);req.set_source_url(m_document->url());
 (void)ResourceLoader::the().load(req,
 GC::make_root(GC::create_function(heap(),[state](HTTP::HeaderList const& headers,Optional<u32>,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){state->mime=headers.get("Content-Type"sv).value_or(ByteString{});})),
 GC::make_root(GC::create_function(heap(),[state](Requests::ResponseData data){if(state->body.size()+data.bytes().size()>65536){state->over=true;return;}if(state->body.try_append(data.bytes()).is_error())state->over=true;})),
 GC::make_root(GC::create_function(heap(),[](Core::ImmutableBytes){VERIFY_NOT_REACHED();})),
 GC::make_root(GC::create_function(heap(),[state](bool ok,Requests::RequestTimingInfo const&,Optional<StringView>){
  auto finish=GC::create_function(state->heap(),[state,ok]{VERIFY(NativeImages::outstanding);--NativeImages::outstanding;auto self=state->request;
   if(!self->m_document || !NativeImages::active(*self->m_document)){printf("IMAGE|STALE-COMPLETION-SUPPRESSED\n");return;}
   if(ok&&!state->over)self->handle_successful_fetch(self->m_url,state->mime,move(state->body));else self->handle_failed_fetch();
  });
  Platform::EventLoopPlugin::the().deferred_invoke(finish);
 })));
}
}
