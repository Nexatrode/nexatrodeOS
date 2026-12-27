/* SPDX-License-Identifier: BSD-2-Clause */
// Platform boundary: bounded static decoding and packaged byte transport.
#include "images.h"
#include "scripts.h"
#include "image_decode_client.h"
#include "image_decode_shared.h"
#include <AK/ByteBuffer.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/Event.h>
#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/HTMLPictureElement.h>
#include <LibWeb/HTML/HTMLSourceElement.h>
#include <LibWeb/HTML/ImageRequest.h>
#include <LibWeb/HTML/SharedResourceRequest.h>
#include <LibWeb/HTML/DecodedImageData.h>
#include <LibWeb/Painting/DisplayListRecordingContext.h>
#include <LibWeb/Painting/DisplayListRecorder.h>
#include <LibWeb/Bindings/HTMLImageElement.h>
#include <LibWeb/Bindings/HTMLPictureElement.h>
#include <LibWeb/Bindings/HTMLSourceElement.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <stdio.h>
#include <stdlib.h>
extern "C" unsigned char* package_decode_png(unsigned char const*,size_t,int*,int*);
extern "C" void package_free_png(void*);
extern "C" void paint_rgba(float,float,float,float,uint32_t const*,unsigned,unsigned);
namespace NativeImages {
using namespace Web;
static size_t live_bytes;
static unsigned outstanding;
static unsigned decode_pending;
static uint32_t active_decode_id;
static Vector<GC::Weak<HTML::HTMLImageElement>> elements;
static Vector<GC::Weak<HTML::HTMLImageElement>> retired_elements;
static Vector<GC::Weak<HTML::SharedResourceRequest>> retired_requests;
class FrameBacking final:public AtomicRefCounted<FrameBacking>{
public:
 explicit FrameBacking(ByteBuffer bytes):bytes(move(bytes)){}
 ByteBuffer bytes;
 void wipe(){volatile uint8_t* p=bytes.data();for(size_t i=0;i<bytes.size();++i)p[i]=0;}
};
class Pixels final:public HTML::DecodedImageData {
 GC_CELL(Pixels,HTML::DecodedImageData);GC_DECLARE_ALLOCATOR(Pixels);
public:
 Pixels(ByteBuffer bytes,unsigned w,unsigned h):data(move(bytes)),width(w),height(h){live_bytes+=data.size();}
 ~Pixels(){clear();}
 void clear(){auto owned=data.size();VERIFY(live_bytes>=owned);live_bytes-=owned;data={};cached_frame.clear();}
 mutable ByteBuffer data;unsigned width,height;
 mutable Optional<Gfx::DecodedImageFrame> cached_frame;
 Optional<Gfx::IntRect> frame_rect(size_t)const override{return Gfx::IntRect{0,0,int(width),int(height)};}
 void paint(DisplayListRecordingContext& context,size_t frame_index,Gfx::IntRect dst_rect,Gfx::IntRect clip_rect,Gfx::ScalingMode scaling_mode)const override{
  if(frame_index!=0)return;
  auto decoded=frame(frame_index,dst_rect.size());
  if(!decoded.has_value())return;
  context.display_list_recorder().draw_scaled_decoded_image_frame(dst_rect,clip_rect,decoded.release_value(),scaling_mode);
 }
 Optional<Gfx::DecodedImageFrame> frame(size_t,Gfx::IntSize)const override{
  if(cached_frame.has_value())return cached_frame.value();
  if(data.is_empty()||width==0||height==0)return {};
  auto frame_bytes=data.size();
  if(live_bytes>2*1024*1024||frame_bytes>live_bytes){printf("IMAGE|LIMIT|frame-bytes\n");return {};}
  // The converted word buffer is AARRGGBB, which is BGRA byte order on this
  // little-endian ARM target. This frame is owned in-process by Ladybird's
  // display lists; its destruction callback keeps the global image cap correct
  // even if a recorded frame outlives the decoded-image GC cell. Move the
  // existing bounded pixel allocation into the frame instead of duplicating it.
  auto backing_result=AK::adopt_nonnull_ref_or_enomem(new(nothrow) FrameBacking(move(data)));
  if(backing_result.is_error())return {};
  auto backing=backing_result.release_value();
  auto* frame_data=backing->bytes.data();
  auto bitmap=Gfx::Bitmap::create_wrapper(Gfx::BitmapFormat::BGRA8888,Gfx::AlphaType::Unpremultiplied,{int(width),int(height)},size_t(width)*4,frame_data,[backing,frame_bytes]{
   backing->wipe();VERIFY(live_bytes>=frame_bytes);live_bytes-=frame_bytes;
  });
  if(bitmap.is_error()){
   data=move(backing->bytes);return {};
  }
  cached_frame=Gfx::DecodedImageFrame(*bitmap.value());
  return cached_frame.value();
 }
 int frame_duration(size_t)const override{return 0;}
 size_t frame_count()const override{return 1;}
 size_t loop_count()const override{return 0;}
 bool is_animated()const override{return false;}
 Optional<CSSPixels> intrinsic_width()const override{return CSSPixels::nearest_value_for(float(width));}
 Optional<CSSPixels> intrinsic_height()const override{return CSSPixels::nearest_value_for(float(height));}
 Optional<CSSPixelFraction> intrinsic_aspect_ratio()const override{return CSSPixelFraction{CSSPixels::nearest_value_for(float(width)),CSSPixels::nearest_value_for(float(height))};}
 size_t external_memory_size()const override{return data.size()+(cached_frame.has_value()?cached_frame->bitmap().data_size():0);}
};
GC_DEFINE_ALLOCATOR(Pixels);
static Vector<GC::Weak<Pixels>> decoded;
bool active(DOM::Document const& doc){return NativeScripts::active(doc);}
size_t decoded_bytes(){return live_bytes;}
unsigned pending(){return outstanding+decode_pending;}
bool admit(HTML::HTMLImageElement& el){
 for(auto const& p:elements)if(p.ptr()==&el)return true;
 for(auto& p:elements)if(!p){p=GC::Weak<HTML::HTMLImageElement>(el);return true;}
 if(elements.size()>=32){printf("IMAGE|LIMIT|elements\n");el.native_limit();return false;}
 elements.append(GC::Weak<HTML::HTMLImageElement>(el));return true;
}
void initialize(DOM::Document& doc){
 doc.realm().global_object().define_intrinsic_accessor("HTMLImageElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLImageElementPrototype>(realm,"HTMLImageElement"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("Image"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLImageElementPrototype>(realm,"Image"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("HTMLPictureElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLPictureElementPrototype>(realm,"HTMLPictureElement"_fly_string);});
 doc.realm().global_object().define_intrinsic_accessor("HTMLSourceElement"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::HTMLSourceElementPrototype>(realm,"HTMLSourceElement"_fly_string);});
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
 // A display-list frame can outlive its decoded-image cell. Its Bitmap
 // destruction callback keeps live_bytes charged until the final frame copy
 // is released, so navigation never lies about memory usage or aborts merely
 // because the renderer still holds a frame reference.
 printf("IMAGE|RETIRED|decoded-bytes=%zu|outstanding=%u\n",live_bytes,outstanding);
}
void audit(JS::VM& vm){
 // A navigation audit runs after the replacement page has started. Its image
 // requests may still be live, so only retired objects are required to have
 // disappeared here. The single-flight decoder can finish current-page work
 // after this collection without retaining the retired document.
 vm.heap().collect_garbage();vm.heap().collect_garbage();
 for(auto const& el:retired_elements)VERIFY(!el);for(auto const& req:retired_requests)VERIFY(!req);
 printf("IMAGE|CHECK|retired-elements-requests-collected|elements=%zu|requests=%zu|live-bytes=%zu|outstanding=%u|decode-pending=%u\n",retired_elements.size(),retired_requests.size(),live_bytes,outstanding,decode_pending);retired_elements.clear();retired_requests.clear();
}
int index(DOM::Element const& el){for(size_t i=0;i<elements.size();++i)if(elements[i].ptr()==&el && elements[i]->decoded_image_data())return int(i);return -1;}
void paint(unsigned i,float x,float y,float w,float h){
 if(i>=elements.size() || !elements[i] || w<=0 || h<=0)return;auto data=elements[i]->decoded_image_data();if(!data)return;
 auto& p=static_cast<Pixels&>(*data);auto frame=p.frame(0,{int(w),int(h)});if(!frame.has_value())return;auto const& bitmap=frame->bitmap();paint_rgba(x,y,w,h,bitmap.begin(),unsigned(bitmap.width()),unsigned(bitmap.height()));
}
class Load final:public JS::Cell {
 GC_CELL(Load,JS::Cell);GC_DECLARE_ALLOCATOR(Load);
public:
 Load(HTML::SharedResourceRequest& r):request(r){}
 GC::Ref<HTML::SharedResourceRequest> request;ByteBuffer body;ByteString mime;uint32_t decode_id=0;bool over=false;bool decoding=false;
private:
 void visit_edges(Visitor& v)override{Base::visit_edges(v);v.visit(request);}
};
GC_DEFINE_ALLOCATOR(Load);
static Vector<GC::Weak<Load>> decode_queue;
static GC::Weak<Load> active_decode;
static uint8_t decode_output[IMAGE_DECODE_RGBA_CAPACITY];
static void clear_decode_output(){volatile uint8_t* p=decode_output;for(size_t i=0;i<sizeof(decode_output);++i)p[i]=0;}
static void clear_encoded(ByteBuffer& body){volatile uint8_t* p=body.data();for(size_t i=0;i<body.size();++i)p[i]=0;body={};}
static GC::Ptr<Pixels> pixels_from_rgba(JS::Realm& realm,uint8_t const* rgba,size_t pixel_bytes,unsigned width,unsigned height){
 if(!rgba||!width||!height||width>512||height>512||pixel_bytes!=size_t(width)*height*4||pixel_bytes>2*1024*1024-live_bytes)return nullptr;
 auto result=ByteBuffer::create_uninitialized(pixel_bytes);if(result.is_error())return nullptr;auto data=result.release_value();auto* argb=reinterpret_cast<uint32_t*>(data.data());
 for(size_t p=0;p<pixel_bytes/4;++p)argb[p]=(uint32_t(rgba[p*4+3])<<24)|(uint32_t(rgba[p*4])<<16)|(uint32_t(rgba[p*4+1])<<8)|rgba[p*4+2];
 auto cell=realm.heap().allocate<Pixels>(move(data),width,height);decoded.remove_all_matching([](auto const& p){return !p;});decoded.append(GC::Weak<Pixels>(cell));return cell;
}
static void finish_decode(Load& load,GC::Ptr<Pixels> pixels){
 auto request=load.request;
 if(load.decoding){VERIFY(decode_pending);--decode_pending;load.decoding=false;}
 if(request->native_load_state().ptr()==&load)request->set_native_load_state(nullptr);
 if(pixels)printf("IMAGE|DECODE|mime=%s|width=%u|height=%u|live=%zu\n",load.mime.characters(),pixels->width,pixels->height,live_bytes);
 else printf("IMAGE|ERROR|decode-or-dimensions|mime=%s\n",load.mime.characters());
 request->native_complete(pixels);
}
void pump(){
 if(active_decode_id){
  uint16_t width=0,height=0;size_t pixel_bytes=0;int result=image_decode_client_poll(active_decode_id,decode_output,sizeof(decode_output),&width,&height,&pixel_bytes);
  if(result==0)return;
  auto load=active_decode.ptr();active_decode=nullptr;active_decode_id=0;
  if(load && load->decoding){
   GC::Ptr<Pixels> pixels;
   auto document=load->request->native_document();
  if(result==1 && load->request->native_load_state().ptr()==load.ptr() && document && active(*document))pixels=pixels_from_rgba(document->realm(),decode_output,pixel_bytes,width,height);
   clear_decode_output();finish_decode(*load,pixels);
  }else clear_decode_output();
 }
 while(!decode_queue.is_empty()){
  auto load=decode_queue.first().ptr();
  if(!load || !load->decoding || load->request->native_load_state().ptr()!=load){decode_queue.remove(0);continue;}
  // SVG is handled locally by the bounded decoder when the profile enables it.
  if(load->mime=="image/svg+xml"sv){
   decode_queue.remove(0);
   auto document=load->request->native_document();
   GC::Ptr<Pixels> pixels;
   if(document && active(*document)){
    auto image=decode(document->realm(),load->mime,ReadonlyBytes{load->body.data(),load->body.size()});
    if(image)pixels=static_cast<Pixels*>(image.ptr());
   }
   clear_encoded(load->body);finish_decode(*load,pixels);continue;
  }
  // Reject unsupported formats in the browser boundary instead of submitting
  // an unknown MIME id to the PNG/JPEG-only protection-domain service.
  if(load->mime!="image/png"sv && load->mime!="image/jpeg"sv){
   decode_queue.remove(0);clear_encoded(load->body);finish_decode(*load,nullptr);continue;
  }
  auto mime=load->mime=="image/png"sv?1u:load->mime=="image/jpeg"sv?2u:0u;
  uint32_t id=0;int accepted=image_decode_client_submit(load->body.data(),load->body.size(),mime,0,0,IMAGE_DECODE_RGBA_CAPACITY,&id);
  if(accepted==1)return;
  decode_queue.remove(0);
  if(accepted<0){finish_decode(*load,nullptr);continue;}
  clear_encoded(load->body);load->decode_id=id;active_decode=GC::Weak<Load>(*load);active_decode_id=id;return;
 }
}
void cancel_request(HTML::SharedResourceRequest& request){
 auto cell=request.native_load_state().ptr();if(!cell)return;auto* load=static_cast<Load*>(cell);
 if(!load->decoding)return;
 if(load->decode_id && load->decode_id==active_decode_id)image_decode_client_cancel(load->decode_id);
 load->decoding=false;VERIFY(decode_pending);--decode_pending;request.set_native_load_state(nullptr);
}
}
namespace NativeImages {
void pump();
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
 set_native_load_state(state.ptr());
 LoadRequest req(HTTP::HeaderList::create());req.set_url(m_url);req.set_page(m_page);req.set_source_url(m_document->url());req.set_request_mode(m_native_cors_mode?Fetch::Infrastructure::Request::Mode::CORS:Fetch::Infrastructure::Request::Mode::NoCORS);req.set_include_credentials(m_native_credentials?HTTP::Cookie::IncludeCredentials::Yes:HTTP::Cookie::IncludeCredentials::No);
 (void)ResourceLoader::the().load(req,
 GC::make_root(GC::create_function(heap(),[state](HTTP::HeaderList const& headers,Optional<u32>,Optional<String> const&,Optional<Core::ImmutableBytes>,Optional<u64>){state->mime=headers.get("Content-Type"sv).value_or(ByteString{});})),
 GC::make_root(GC::create_function(heap(),[state](Requests::ResponseData data){if(state->body.size()+data.bytes().size()>65536){state->over=true;return;}if(state->body.try_append(data.bytes()).is_error())state->over=true;})),
 GC::make_root(GC::create_function(heap(),[](Core::ImmutableBytes){VERIFY_NOT_REACHED();})),
 GC::make_root(GC::create_function(heap(),[state](bool ok,Requests::RequestTimingInfo const&,Optional<StringView>){
  auto finish=GC::create_function(state->heap(),[state,ok]{VERIFY(NativeImages::outstanding);--NativeImages::outstanding;auto self=state->request;
   if(!self->m_document || !NativeImages::active(*self->m_document)){printf("IMAGE|STALE-COMPLETION-SUPPRESSED\n");return;}
   if(ok&&!state->over){state->decoding=true;++NativeImages::decode_pending;NativeImages::decode_queue.append(GC::Weak<NativeImages::Load>(*state));NativeImages::pump();}
   else self->native_complete(nullptr);
  });
  Platform::EventLoopPlugin::the().deferred_invoke(finish);
 })));
}
}
