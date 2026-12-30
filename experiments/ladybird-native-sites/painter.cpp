/* SPDX-License-Identifier: BSD-2-Clause */
#include "paint.h"
#include "broker.h"
#include "page_limits.h"
#include "css_limits.h"
#include "paint_order.h"
#include "../ladybird-native-history/history.h"
#include <LibWeb/MimeSniff/MimeType.h>
#include "fixture_config.h"
#include <AK/TemporaryChange.h>
#include <AK/Time.h>
#include "window_host.h"
#include "resources.h"
namespace JS { class VM; }
namespace NativeResources { void audit(JS::VM&); }
namespace NativeWindow { bool has_pending_animation_frame_callbacks(); bool consume_frame_request(); }
#include "scripts.h"
#include "images.h"
#include "link_transport.h"
#include <LibCore/EventLoop.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/MessagePort.h>
#include <LibWeb/HTML/Numbers.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include "frame.h"
#include "native_css.h"
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
#include "native_display_list.h"
#endif
#include "parser_bridge.h"
#include "native_geometry.h"
#include "../ladybird-native-layout/layout_host.h"
#include <AK/Vector.h>
#include <AK/QuickSort.h>
#include <AK/StringBuilder.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/ElementByIdMap.h>
#include <LibWeb/DOM/NodeList.h>
#ifdef NATIVE_INNER_HTML_CANDIDATE
#include <LibWeb/ContentSecurityPolicy/Policy.h>
#include <LibWeb/ContentSecurityPolicy/PolicyList.h>
#include <LibWeb/HTML/PolicyContainers.h>
#endif
#include <LibWeb/Fetch/Infrastructure/HTTP/Bodies.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>
#include <LibWeb/HTML/HTMLLinkElement.h>
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/CSS/Clip.h>
#include <LibWeb/CSS/StyleValues/ImageStyleValue.h>
#include <LibWeb/CSS/FontFaceSet.h>
#include <LibWeb/CSS/StyleSheetList.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibWeb/HTML/Navigable.h>
#include <LibWeb/HTML/TraversableNavigable.h>
#include <LibWeb/HTML/HTMLAnchorElement.h>
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
#include <LibWeb/Painting/PaintableBox.h>
#endif
#include <LibWeb/HTML/HTMLInputElement.h>
#include <LibWeb/HTML/HTMLSelectElement.h>
#include <LibWeb/HTML/HTMLOptionElement.h>
#include <LibWeb/HTML/HTMLTextAreaElement.h>
#include <LibWeb/HTML/FormAssociatedElement.h>
#include <LibWeb/HTML/HTMLButtonElement.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#ifdef LADYBIRD_NATIVE_DIALOGS
#include <LibWeb/HTML/CloseWatcherManager.h>
#include "modal_dialog.h"
#endif
#include <LibWeb/HTML/DocumentReadyState.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
#include <LibWeb/UIEvents/KeyboardEvent.h>
#include <LibWeb/UIEvents/MouseEvent.h>
#include <LibWeb/UIEvents/WheelEvent.h>
#include <LibWeb/UIEvents/PointerEvent.h>
#include <LibWeb/UIEvents/FocusEvent.h>
#include <LibWeb/UIEvents/InputEvent.h>
#include <LibWeb/Bindings/InputEvent.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/Event.h>
#include <LibWeb/HTML/AttributeNames.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibURL/Parser.h>
#include <LibWeb/Layout/LayoutState.h>
#include <LibWeb/Layout/Node.h>
#include <LibWeb/Layout/Viewport.h>
#include <LibWeb/Layout/Box.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibGfx/TextLayout.h>
#include <stdio.h>
#include "display_list_surface.h"
#include "native_fonts.h"
extern "C" {
void paint_clip(int,int,int,int);void paint_rect(float,float,float,float,uint32_t);
void paint_glyph(float,float,float,unsigned,uint32_t,unsigned,uint8_t const*,uint32_t);void paint_begin();unsigned paint_end();uint64_t paint_hash();
#ifdef LADYBIRD_MOBILE_WINDOW
unsigned paint_end_mobile_toolbar(unsigned);
#endif
void paint_alpha_mask(float,float,float,float,uint32_t,uint32_t const*,unsigned,unsigned);
unsigned paint_present();
int paint_reject_invalid();
void native_browser_pump(void);
bool native_browser_input_pending(void);
bool native_display_list_exhausted(void);
}
namespace NativePaint {
struct Command {unsigned kind;float x,y,w,h;uint32_t color,id;unsigned weight{400};bool viewport_fixed{};uint8_t const* font_data{};uint32_t font_data_size{};RefPtr<Web::CSS::ImageStyleValue const> mask;Optional<Gfx::FloatRect> clip;RefPtr<Gfx::GlyphRun const> run;float first_glyph_y{};};
static unsigned raster_font_style(Gfx::Font const& font)
{
 return NativeDocument::raster_font_id(font.typeface());
}
static Vector<Command> commands;
static bool enabled;
static unsigned capture_count;
#ifdef LADYBIRD_MOBILE_WINDOW
static float viewport_width=360;
static float mobile_height=600;
static float mobile_page_height=600;
static float mobile_painted_height;
static constexpr float mobile_toolbar_height=70;
static bool mobile_keyboard_dismissed;
static bool mobile_rendering_update_pending;
static float content_height(){return max(120.f,mobile_height-mobile_toolbar_height);}
static float page_content_height(){return max(120.f,mobile_page_height-mobile_toolbar_height);}
int mobile_content_height(){return static_cast<int>(content_height());}
#else
static float viewport_width=696;
#endif
struct Hit {float x,y,w,h;String href;bool viewport_fixed{};};
static Vector<Hit> hits;
struct ControlHit {float x,y,w,h;String id;GC::Root<Web::DOM::Element> target;bool viewport_fixed{};Optional<Gfx::FloatRect> clip;};
static Vector<ControlHit> controls;
static Vector<size_t> control_tab_order;
static GC::Root<Web::HTML::HTMLSelectElement> open_select;
static size_t select_popup_first;
static size_t select_popup_rows{8};
static size_t select_popup_active;
static float select_popup_x,select_popup_y,select_popup_width;
static bool select_popup_press_consumed;
struct PointerHit {float x,y,w,h;GC::Ptr<Web::DOM::Element> target;bool inline_fragment;bool viewport_fixed{};};
static Vector<PointerHit> pointer_hits;
static String mouse_down_href;
static int pointer_x=10,pointer_y=10;
static unsigned pointer_buttons;
static void setup_window(Web::DOM::Document&);
static void run_link_regressions(Web::DOM::Document&);
static void setup_link_checks(Web::DOM::Document&);static void run_link_checks(Web::DOM::Document&);
static void setup_forms(Web::DOM::Document&);static void retire_form_focus();static bool form_key(unsigned,int,int);static void click_control(Web::DOM::Element&);static void press_control(Web::DOM::Element&);static void release_control(Web::DOM::Element*);
static GC::Root<Web::DOM::Document> active_document;
static GC::Weak<Web::DOM::Document> css_image_repaint_document;
void css_image_ready(Web::DOM::Document& document)
{
 if (active_document.ptr()==&document)
  css_image_repaint_document=GC::Weak<Web::DOM::Document>(document);
}
static GC::Root<Web::DOM::Element> mouse_down_target;
static GC::Root<Web::DOM::Element> pointer_capture_target;
static GC::Root<Web::DOM::Element> pending_pointer_capture_target;
static GC::Root<Web::DOM::Element> pointer_boundary_target;
static bool pointer_capture_change_pending;
static bool pointer_is_active;
static GC::Root<Web::DOM::Element> mouse_down_element;
static bool mouse_control_click_dispatched;
static NativeHistory::History history;
static NativeHistory::ScrollRestore scroll_restore;
enum class NavKind { None, Push, Replace, Traverse };
static NavKind pending_kind=NavKind::None,retry_kind=NavKind::Replace;
static int pending_target=-1,retry_target=-1;
static float scroll_y;
static float maximum_scroll;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
static bool upstream_navigation_pending;
static bool upstream_traversal_pending;
static bool upstream_document_commit_pending;
static bool upstream_skip_scroll_save;
static bool upstream_error_document_active;
static int upstream_traversal_queued_delta;
static float upstream_navigation_leaving_scroll;
struct UpstreamScrollPosition { int step; float y; };
static Vector<UpstreamScrollPosition> upstream_scroll_positions;
struct UpstreamHistoryPosition { int step; int index; int api_index; };
static Vector<UpstreamHistoryPosition> upstream_history_positions;
static int last_upstream_scroll_step=-1;
static void remember_upstream_scroll(int step,float y){
 if(step<0)return;
 for(auto& position:upstream_scroll_positions)if(position.step==step){position.y=y;return;}
 if(upstream_scroll_positions.size()>=128)upstream_scroll_positions.take_first();
 upstream_scroll_positions.append({step,y});
}
static bool upstream_scroll_for_step(int step,float& y){
 for(auto const& position:upstream_scroll_positions)if(position.step==step){y=position.y;return true;}
 return false;
}
static bool upstream_history_for_step(int step,int& index){
 for(auto const& position:upstream_history_positions)if(position.step==step){index=position.index;return true;}
 return false;
}
static bool active_native_entry_has_upstream_step(){
 if(!active_document||!history.current()||active_document->url().scheme()!="https"sv)return false;
 auto url=active_document->url().serialize().to_byte_string();
 if(__builtin_strcmp(url.characters(),history.current()->url))return false;
 int native_index=-1;
 return upstream_history_for_step(NativeWindow::current_history_step(),native_index)&&native_index==history.index();
}
static bool upstream_api_index_for_native_index(int index,int& api_index){
 for(size_t i=upstream_history_positions.size();i>0;--i)
  if(upstream_history_positions[i-1].index==index){api_index=upstream_history_positions[i-1].api_index;return true;}
 return false;
}
static void upstream_history_record(int step,int index,int api_index,NavKind mode){
 if(step<0||index<0)return;
 if(mode==NavKind::Push){
  for(size_t i=upstream_history_positions.size();i>0;--i)
   if(upstream_history_positions[i-1].index>history.index())upstream_history_positions.remove(i-1);
  if(history.size()==32&&history.index()==31){
   for(size_t i=upstream_history_positions.size();i>0;--i){
    auto& item=upstream_history_positions[i-1];
    if(item.index==0)upstream_history_positions.remove(i-1);else --item.index;
   }
  }
 }
 for(auto& position:upstream_history_positions)if(position.step==step){position.index=index;position.api_index=api_index;return;}
 upstream_history_positions.append({step,index,api_index});
 while(upstream_history_positions.size()>64)upstream_history_positions.take_first();
}
#endif
static void begin_scroll_restore(float wanted){
 scroll_restore.begin(wanted);
 // Zero is the final viewport position regardless of later content height.
 // Complete it immediately: on a mobile page already at y=0 there may be no
 // visual change to request another frame for the normal quiet-pump path.
 if(!__builtin_isfinite(wanted)||wanted<=0){scroll_restore.resolve(0,0,true);printf("HISTORY|SETTLED|scroll=0|index=%d\n",history.index());}
}
static void cancel_scroll_restore(){scroll_restore.cancel();}
static bool can_back(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(NativeWindow::history_can_traverse(-1))return true;
#endif
 return pending_kind==NavKind::Push || (pending_kind==NavKind::Traverse?pending_target:history.index())>0;
}
static bool can_forward(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(NativeWindow::history_can_traverse(1))return true;
#endif
 return (pending_kind==NavKind::Traverse?pending_target:history.index())+1<int(history.size());
}
static void finish_navigation(char const*,NavKind,int,float);
static void forward();
static void traverse_history(int);
static void open_location(char const*,NavKind,int=-1);
static bool page_hit_contains(float x,float y,float left,float top,float width,float height,bool viewport_fixed){
 auto content_y=viewport_fixed?y-scroll_y:y;
 return x>=left&&x<left+width&&content_y>=top&&content_y<top+height;
}
static Web::DOM::Element* pointer_target_at(float x,float y){
 for(size_t i=pointer_hits.size();i>0;--i){auto const& hit=pointer_hits[i-1];if(hit.target&&page_hit_contains(x,y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed))return hit.target->is_inert()?nullptr:hit.target.ptr();}
 return nullptr;
}
bool client_rect(Web::DOM::Element const& element,float& x,float& y,float& width,float& height){
 if(active_document.ptr()!=&element.document()||!element.is_connected()||!element.document().layout_is_up_to_date())return false;
 for(size_t i=pointer_hits.size();i>0;--i){auto const& hit=pointer_hits[i-1];if(hit.target.ptr()==&element&&!hit.inline_fragment){x=hit.x;y=hit.y;width=hit.w;height=hit.h;return true;}}
 for(size_t i=pointer_hits.size();i>0;--i){auto const& hit=pointer_hits[i-1];if(hit.target.ptr()==&element){x=hit.x;y=hit.y;width=hit.w;height=hit.h;return true;}}
 return false;
}
size_t for_each_client_rect(Web::DOM::Element const& element,ClientRectCallback callback,void* context){
 if(!callback)return 0;
 size_t count=0;
 for(auto const& hit:pointer_hits){
  if(hit.target.ptr()!=&element||!hit.inline_fragment||hit.w<0||hit.h<0)continue;
  callback(hit.x,hit.y,hit.w,hit.h,context);
  ++count;
 }
 return count;
}
static void dispatch_pointer(Web::DOM::EventTarget& target,FlyString type,float client_x,float client_y,float page_x,float page_y,float movement_x,float movement_y,unsigned buttons,Web::DOM::EventTarget* related_target=nullptr){
 auto& doc=*active_document;Web::Bindings::PointerEventInit init{};init.bubbles=true;init.cancelable=true;init.composed=true;init.client_x=client_x;init.client_y=client_y;init.screen_x=pointer_x;init.screen_y=pointer_y;init.movement_x=movement_x;init.movement_y=movement_y;init.pointer_id=1;
 init.bubbles=type!="pointerenter"_fly_string&&type!="pointerleave"_fly_string;
 init.cancelable=type!="pointerenter"_fly_string&&type!="pointerleave"_fly_string&&type!="pointercancel"_fly_string;
 init.related_target=related_target;
#ifdef LADYBIRD_MOBILE_WINDOW
 init.pointer_type="touch"_string;
#else
 init.pointer_type="mouse"_string;
#endif
 init.is_primary=true;init.button=0;init.buttons=buttons;init.pressure=buttons?0.5f:0.f;
 auto event=Web::UIEvents::PointerEvent::create(doc.realm(),type,init,page_x,page_y,client_x,client_y);event->set_is_trusted(true);target.dispatch_event(*event);
}
static void update_pointer_boundary(float client_x,float client_y,float page_y);
static void apply_pending_pointer_capture(float client_x,float client_y,float page_y){
 // Capture changes requested by got/lost handlers are applied in a later
 // bounded pass, matching the single active pointer exposed by this host.
 for(unsigned pass=0;pass<2&&pointer_capture_change_pending;++pass){
  GC::Root<Web::DOM::Element> previous=pointer_capture_target;
  pointer_capture_target=pending_pointer_capture_target;
  pending_pointer_capture_target=nullptr;
  pointer_capture_change_pending=false;
  if(previous.ptr()==pointer_capture_target.ptr())continue;
  if(previous)dispatch_pointer(*previous,"lostpointercapture"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons);
  if(pointer_capture_target)dispatch_pointer(*pointer_capture_target,"gotpointercapture"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons);
 }
}
static Web::DOM::EventTarget& pointer_event_target(float client_x,float client_y,float page_y){
 if(pointer_capture_target&&pointer_capture_target->is_connected()&&!pointer_capture_target->is_inert())return *pointer_capture_target;
 auto* target=pointer_target_at(client_x,page_y);
 return target?static_cast<Web::DOM::EventTarget&>(*target):static_cast<Web::DOM::EventTarget&>(*active_document);
}
static void dispatch_pointer_move(float client_x,float client_y,float page_y,float movement_x,float movement_y,unsigned buttons){
 apply_pending_pointer_capture(client_x,client_y,page_y);
 if(!pointer_capture_target)update_pointer_boundary(client_x,client_y,page_y);
 auto& target=pointer_event_target(client_x,client_y,page_y);
 dispatch_pointer(target,"pointermove"_fly_string,client_x,client_y,client_x,page_y,movement_x,movement_y,buttons);
 apply_pending_pointer_capture(client_x,client_y,page_y);
}
static void dispatch_pointer_down(float client_x,float client_y,float page_y){
 pointer_is_active=true;
 pointer_buttons=1;
 if(!pointer_capture_target)update_pointer_boundary(client_x,client_y,page_y);
 auto& target=pointer_event_target(client_x,client_y,page_y);
 dispatch_pointer(target,"pointerdown"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons);
 apply_pending_pointer_capture(client_x,client_y,page_y);
}
static void dispatch_pointer_up(float client_x,float client_y,float page_y){
 apply_pending_pointer_capture(client_x,client_y,page_y);
 pointer_buttons=0;
 dispatch_pointer(pointer_event_target(client_x,client_y,page_y),"pointerup"_fly_string,client_x,client_y,client_x,page_y,0,0,0);
 apply_pending_pointer_capture(client_x,client_y,page_y);
 if(pointer_capture_target){pending_pointer_capture_target=nullptr;pointer_capture_change_pending=true;apply_pending_pointer_capture(client_x,client_y,page_y);}
 pointer_is_active=false;
 update_pointer_boundary(client_x,client_y,page_y);
}
static void dispatch_pointer_cancel(float client_x,float client_y,float page_y){
 if(pointer_is_active){
  pointer_buttons=0;
  dispatch_pointer(pointer_event_target(client_x,client_y,page_y),"pointercancel"_fly_string,client_x,client_y,client_x,page_y,0,0,0);
  pointer_is_active=false;
  pending_pointer_capture_target=nullptr;pointer_capture_change_pending=static_cast<bool>(pointer_capture_target);
  apply_pending_pointer_capture(client_x,client_y,page_y);
 }
 pointer_is_active=false;
 update_pointer_boundary(client_x,client_y,page_y);
}
static bool dispatch_mouse(Web::DOM::Element& target,FlyString type,float client_x,float client_y,float page_x,float page_y,unsigned buttons,Web::DOM::EventTarget* related_target=nullptr){
 Web::Bindings::MouseEventInit init{};init.bubbles=type!="mouseenter"_fly_string&&type!="mouseleave"_fly_string;init.cancelable=init.bubbles;init.composed=true;init.client_x=client_x;init.client_y=client_y;init.screen_x=pointer_x;init.screen_y=pointer_y;init.button=0;init.buttons=buttons;init.related_target=related_target;
 auto event=Web::UIEvents::MouseEvent::create(target.realm(),type,init,page_x,page_y,client_x,client_y);event->set_is_trusted(true);return target.dispatch_event(*event);
}
static void update_pointer_boundary(float client_x,float client_y,float page_y){
 if(!active_document||pointer_capture_target)return;
 auto* next_raw=pointer_target_at(client_x,page_y);
 GC::Root<Web::DOM::Element> next=next_raw?GC::Root<Web::DOM::Element>(*next_raw):GC::Root<Web::DOM::Element>{};
 GC::Root<Web::DOM::Element> previous=pointer_boundary_target;
 if(previous.ptr()==next.ptr())return;
 Vector<GC::Root<Web::DOM::Element>> old_path,new_path;
 for(auto* current=previous.ptr();current&&old_path.size()<64;current=current->parent_element())old_path.append(GC::Root<Web::DOM::Element>(*current));
 for(auto* current=next.ptr();current&&new_path.size()<64;current=current->parent_element())new_path.append(GC::Root<Web::DOM::Element>(*current));
 size_t old_common=old_path.size(),new_common=new_path.size();bool common_found=false;
 for(size_t i=0;i<old_path.size()&&old_common==old_path.size();++i)
  for(size_t j=0;j<new_path.size();++j)if(old_path[i].ptr()==new_path[j].ptr()){old_common=i;new_common=j;common_found=true;break;}
 if(!common_found){old_common=old_path.size();new_common=new_path.size();}
 auto* next_event_target=next?static_cast<Web::DOM::EventTarget*>(next.ptr()):static_cast<Web::DOM::EventTarget*>(active_document.ptr());
 auto* previous_event_target=previous?static_cast<Web::DOM::EventTarget*>(previous.ptr()):static_cast<Web::DOM::EventTarget*>(active_document.ptr());
 if(previous){
  dispatch_pointer(*previous,"pointerout"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons,next_event_target);
#ifndef LADYBIRD_MOBILE_WINDOW
  dispatch_mouse(*previous,"mouseout"_fly_string,client_x,client_y,client_x,page_y,pointer_buttons,next_event_target);
#endif
  for(size_t i=0;i<old_common;++i){
   dispatch_pointer(*old_path[i],"pointerleave"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons,next_event_target);
#ifndef LADYBIRD_MOBILE_WINDOW
   dispatch_mouse(*old_path[i],"mouseleave"_fly_string,client_x,client_y,client_x,page_y,pointer_buttons,next_event_target);
#endif
  }
 }
 if(next){
  dispatch_pointer(*next,"pointerover"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons,previous_event_target);
#ifndef LADYBIRD_MOBILE_WINDOW
  dispatch_mouse(*next,"mouseover"_fly_string,client_x,client_y,client_x,page_y,pointer_buttons,previous_event_target);
#endif
  for(size_t i=new_common;i>0;--i){
   dispatch_pointer(*new_path[i-1],"pointerenter"_fly_string,client_x,client_y,client_x,page_y,0,0,pointer_buttons,previous_event_target);
#ifndef LADYBIRD_MOBILE_WINDOW
   dispatch_mouse(*new_path[i-1],"mouseenter"_fly_string,client_x,client_y,client_x,page_y,pointer_buttons,previous_event_target);
#endif
  }
 }
 pointer_boundary_target=next;
}
static void update_pointer_boundary_after_scroll(){
 if(!active_document||pointer_capture_target)return;
#ifdef LADYBIRD_MOBILE_WINDOW
 auto client_x=static_cast<float>(pointer_x);auto client_y=pointer_y-mobile_toolbar_height;
 if(client_x<0||client_y<0||client_y>=mobile_height-mobile_toolbar_height)return;
#else
 auto client_x=pointer_x-52,client_y=pointer_y-92;
 if(client_x<0||client_x>=696||client_y<0||client_y>=346)return;
#endif
 update_pointer_boundary(client_x,client_y,client_y+scroll_y);
}
static bool dispatch_wheel(float client_x,float client_y,float page_y,float delta_y){
 auto* target=pointer_target_at(client_x,page_y);
 auto& event_target=target?static_cast<Web::DOM::EventTarget&>(*target):static_cast<Web::DOM::EventTarget&>(*active_document);
 Web::Bindings::WheelEventInit init{};init.bubbles=true;init.cancelable=true;init.composed=true;init.client_x=client_x;init.client_y=client_y;init.screen_x=pointer_x;init.screen_y=pointer_y;init.button=0;init.buttons=pointer_buttons;init.delta_y=delta_y;init.delta_mode=Web::UIEvents::WheelDeltaMode::DOM_DELTA_PIXEL;
 auto event=Web::UIEvents::WheelEvent::create(event_target.realm(),"wheel"_fly_string,init,client_x,page_y,client_x,client_y);event->set_is_trusted(true);
 return event_target.dispatch_event(*event);
}
static bool scroll_overflow_ancestor(Web::DOM::Element* target,float delta_y){
 for(auto* element=target;element;element=element->parent_element()){
  auto style=element->computed_properties();
  if(!style||!element->is_scroll_container())continue;
  auto overflow=style->overflow_y();
  if(overflow!=Web::CSS::Overflow::Auto&&overflow!=Web::CSS::Overflow::Scroll)continue;
  auto maximum=max(0,element->scroll_height()-element->client_height());
  auto current=element->scroll_top();
  auto desired=max(0.0,min(static_cast<double>(maximum),current+delta_y));
  if(fabs(desired-current)<0.5)continue;
  element->set_scroll_top(desired);
  printf("BROWSER|ELEMENT-SCROLL|y=%.0f|max=%d\n",desired,maximum);
  return true;
 }
 return false;
}
static Hit const* link_at(float x,float y){for(size_t i=hits.size();i>0;--i){auto const& hit=hits[i-1];if(page_hit_contains(x,y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed))return &hit;}return nullptr;}
static void dispatch_pointer_at(float client_x,float client_y,float page_y,float movement_x,float movement_y,unsigned buttons){
 dispatch_pointer_move(client_x,client_y,page_y,movement_x,movement_y,buttons);
}
static unsigned page_id,generation;
static bool address_focused,select_all,address_escape_keyup;
static int browser_shortcut_keyup=-1;
static bool address_redraw_pending;
static bool input_scroll_redraw_pending;
static unsigned pending_redraw_phase;
static unsigned presented_capture;
static Optional<MonotonicTime> dirty_layout_since;
static Optional<MonotonicTime> last_layout_frame;
static Optional<MonotonicTime> last_input;
static GC::Weak<Web::DOM::Document> scheduled_document;
static GC::Weak<Web::DOM::Document> deferred_layout_document;
static char address_text[2048]="resource://ladybird-demo/first-page";
static unsigned address_debug_keys;
static const char* status_text="Click a link, scroll, or type a local address";
#ifdef LADYBIRD_MOBILE_WINDOW
extern "C" unsigned native_browser_mobile_keyboard_visible(void);
#endif
static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);
static bool https_document;
struct ClickHit { Web::DOM::Element* element; String href; };
static ClickHit click_hit_at(float x,float page_y){
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
 if(https_document&&active_document){
  auto& document=*active_document;
  auto client_y=page_y-scroll_y;
  auto navigable=document.navigable();
  if(!navigable||navigable->active_document()!=&document)return {};
  if(x<0||client_y<0||x>=navigable->viewport_size().width().to_float()
      ||client_y>=navigable->viewport_size().height().to_float())return {};
  if(!document.layout_is_up_to_date())
   document.update_layout(Web::DOM::UpdateLayoutReason::DocumentElementFromPoint);
  if(NativePage::failure||!document.layout_is_up_to_date())return {};
  if(auto root=document.paintable_box()){
   auto hit=root->hit_test({x,client_y},Web::Painting::HitTestType::Exact);
   auto* node=hit.has_value()?hit->dom_node():nullptr;
   auto* element=as_if<Web::DOM::Element>(node);
   if(!element&&node)element=node->parent_element().ptr();
   if(element&&element->is_inert())return {};
   for(auto* current=element;current;current=current->parent_element()){
    if(auto* anchor=as_if<Web::HTML::HTMLAnchorElement>(current))return {element,anchor->href()};
   }
   return {element,{}};
  }
  return {};
 }
#endif
 auto const* link=link_at(x,page_y);
 return {pointer_target_at(x,page_y),link?link->href:String{}};
}
static bool showing_error,resources_loading;
static void show_page_error(URL::URL const&,char const*);
static unsigned navigation_request,navigation_job;
static bool navigation_starting;
static char committed_url[2048],retry_url[2048];
static void setup_script_checks(Web::DOM::Document&);
static void setup_image_checks(Web::DOM::Document&);
static uint32_t color(Gfx::Color c){return uint32_t(c.alpha())<<24|uint32_t(c.red())<<16|uint32_t(c.green())<<8|c.blue();}
static bool capturing_viewport_fixed;
static Optional<Gfx::FloatRect> capture_clip;
static void rect(float x,float y,float w,float h,uint32_t c){if((c>>24) && w>0 && h>0){if(commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return;}Command command{false,x,y,w,h,c,0,400,capturing_viewport_fixed};command.clip=capture_clip;commands.append(move(command));}}
static bool set_page_clip(Gfx::FloatRect const& viewport,Optional<Gfx::FloatRect> const& clip,float scroll)
{
 auto visible=viewport;
 if(clip.has_value()){
  visible.intersect(clip->translated(viewport.x(),viewport.y()-scroll));
  if(visible.is_empty())
   return false;
 }
 auto pixels=Gfx::enclosing_int_rect(visible.scaled(PAINT_SCALE));
 paint_clip(pixels.x(),pixels.y(),pixels.width(),pixels.height());
 return true;
}
static void paint_fallback(Gfx::FloatRect const& viewport,float scroll)
{
 unsigned glyphs=0, runs=0;
 for (auto const& command : commands) {
  auto scroll_offset=command.viewport_fixed?0:scroll;
  // Cull in page coordinates before touching the rasterizer or resolving
  // image frames. Fixed content stays relative to the viewport.
  if(!PageLimits::intersects_vertical_viewport(command.y+command.first_glyph_y,command.h,scroll,viewport.height(),command.viewport_fixed))
   continue;
  if(!set_page_clip(viewport,command.clip,scroll_offset))
   continue;
  auto x=viewport.x()+command.x;
  auto y=viewport.y()+command.y-scroll_offset;
  if (command.mask) {
   if (command.w<=0 || command.h<=0 || !(command.color>>24))
    continue;
   Web::DevicePixelRect destination{0,0,Web::DevicePixels{static_cast<int>(command.w*PAINT_SCALE)},Web::DevicePixels{static_cast<int>(command.h*PAINT_SCALE)}};
   if (auto frame=command.mask->current_frame(destination); frame.has_value()) {
    auto const& bitmap=frame->bitmap();
    paint_alpha_mask(x,y,command.w,command.h,command.color,bitmap.begin(),bitmap.width(),bitmap.height());
   }
  } else if (command.kind==1) {
   ++runs;
   for(auto const& glyph:command.run->glyphs()){
    if(!PageLimits::intersects_vertical_viewport(command.y+glyph.position.y(),command.w,scroll,viewport.height(),command.viewport_fixed))
     continue;
    if(++glyphs>=32768){NativePage::fail("Page painting exceeds the native limit");return;}
    paint_glyph(x+glyph.position.x(),y+glyph.position.y(),command.w,glyph.glyph_id,command.color,command.weight,command.font_data,command.font_data_size);
   }
  } else if (command.kind==2) {
   NativeResources::paint_image(command.id,x,y,command.w,command.h);
  } else {
   paint_rect(x,y,command.w,command.h,command.color);
  }
 }
 if(scroll>0)
  printf("PAINT|REPLAY|capture=%u|scroll=%.0f|runs=%u|glyphs=%u\n",capture_count,scroll,runs,glyphs);
}
template<class Callback> static void boxes_in_paint_order(Web::Layout::Viewport const& viewport,Callback callback){
 Vector<Web::Layout::Node const*> pending;pending.append(&viewport);
 while(!pending.is_empty()){
  auto const* node=pending.take_last();
  if(auto const* box=as_if<Web::Layout::Box>(node);box && callback(*box)==Web::TraversalDecision::Break)return;
  if(auto const* box=as_if<Web::Layout::Box>(node);!box || !box->display().is_flex_inside()){
   for(auto const* child=node->last_child();child;child=child->previous_sibling())pending.append(child);
   continue;
  }
  Vector<Web::Layout::Node const*> children;
  for(auto const* child=node->first_child();child;child=child->next_sibling())children.append(child);
  NativeFlex::stable_order(children,[](auto const* child){auto const* box=as_if<Web::Layout::Box>(child);return box?box->computed_values().order():0;});
  for(size_t i=children.size();i>0;--i)pending.append(children[i-1]);
 }
}
static Web::CSSPixelPoint visual_offset(Web::Layout::LayoutState const& state, Web::Layout::Box const& box)
{
 auto offset = state.get(box).cumulative_offset();
 for (auto const* node = static_cast<Web::Layout::Node const*>(&box); node; node = node->parent()) {
  auto* styled = as_if<Web::Layout::NodeWithStyle>(*node);
  if (!styled || styled->computed_values().position() != Web::CSS::Positioning::Relative)
   continue;
  if (auto* metrics = as_if<Web::Layout::NodeWithStyleAndBoxModelMetrics>(*node)) {
   auto const& used = state.get(*metrics);
   offset.translate_by(used.inset_left, used.inset_top);
  }
 }
 return offset;
}
static Optional<Gfx::FloatRect> css_clip(Web::Layout::LayoutState const& state,Web::Layout::Node const& node)
{
 Optional<Web::CSSPixelRect> clip;
 for(auto const* ancestor=&node;ancestor;ancestor=ancestor->parent()){
  auto const* box=as_if<Web::Layout::Box>(*ancestor);
  if(!box || !box->is_absolutely_positioned())
   continue;
  auto style_clip=box->computed_values().clip();
  if(!style_clip.is_rect())
   continue;
  auto const& used=state.get(*box);
  auto origin=visual_offset(state,*box);
  Web::CSSPixelRect border_box{
   origin.x()-used.border_box_left(),origin.y()-used.border_box_top(),
   used.border_box_width(),used.border_box_height()};
  auto resolved=style_clip.to_rect().resolved(border_box);
  if(resolved.is_empty())
   return Gfx::FloatRect{};
  if(clip.has_value())
   clip->intersect(resolved);
  else
   clip=resolved;
 }
 if(clip.has_value())
  return clip->to_type<float>();
 return {};
}
static Gfx::FloatRect clipped_hit_rect(float x,float y,float w,float h)
{
 Gfx::FloatRect bounds{x,y,w,h};
 if(capture_clip.has_value())
  bounds.intersect(*capture_clip);
 return bounds;
}
static bool is_viewport_fixed(Web::Layout::Node const& node)
{
 for (auto const* current = &node; current; current = current->parent()) {
  auto const* styled = as_if<Web::Layout::NodeWithStyle>(*current);
  if (styled && styled->computed_values().position() == Web::CSS::Positioning::Fixed)
   return true;
 }
 return false;
}
void capture(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport){
 if(!enabled)return;commands.clear();hits.clear();controls.clear();control_tab_order.clear();pointer_hits.clear();unsigned boxes=0,glyphs=0;bool inline_child_reported=false;
#ifdef LADYBIRD_MOBILE_WINDOW
 float bottom=page_content_height();
 float visible_text_height=page_content_height();
#else
 float bottom=346;
 float visible_text_height=346;
#endif
 boxes_in_paint_order(viewport,[&](auto const& box){
  if(++boxes>PageLimits::layout_nodes){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}capturing_viewport_fixed=is_viewport_fixed(box);auto const& used=state.get(box);auto origin=visual_offset(state,box);
  auto x=origin.x().to_float(),y=origin.y().to_float();auto const& style=box.computed_values();
  capture_clip=css_clip(state,box);
  if(capture_clip.has_value() && capture_clip->is_empty())
   return Web::TraversalDecision::Continue;
  float l=(used.border_box_left()-used.padding_left).to_float(),r=(used.border_box_right()-used.padding_right).to_float(),t=(used.border_box_top()-used.padding_top).to_float(),b=(used.border_box_bottom()-used.padding_bottom).to_float();
  float bx=x-used.border_box_left().to_float(),by=y-used.border_box_top().to_float(),bw=used.border_box_width().to_float(),bh=used.border_box_height().to_float();
  bottom=max(bottom,by+bh);
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());element && element->id().has_value()){
   auto id=element->id()->bytes_as_string_view();
   if(id.ends_with("-label"sv))printf("LABEL|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
   if(id.starts_with("table-"sv))printf("TABLE|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
   if(id.starts_with("flex-"sv)||id.starts_with("item-"sv))printf("FLEX|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
   if(id.starts_with("position-"sv))printf("POSITION|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
   if(id.starts_with("grid-"sv)||id.starts_with("cell-"sv)||id.starts_with("media-"sv))printf("GRID|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
  if(id=="box"sv)printf("INLINE|BOX|w=%.0f|h=%.0f|background=%08x|color=%08x\n",bw,bh,color(style.background_color()),color(style.color()));
  if(id=="child"sv)printf("INLINE|CHILD|color=%08x\n",color(style.color()));
  }
  auto bounds=clipped_hit_rect(bx,by,bw,bh);
  auto visible=style.visibility()==Web::CSS::Visibility::Visible;
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());visible&&element&&pointer_hits.size()<512&&!bounds.is_empty())pointer_hits.append({bounds.x(),bounds.y(),bounds.width(),bounds.height(),const_cast<Web::DOM::Element*>(element),false,capturing_viewport_fixed});
  if(style.opacity()==0)
   return Web::TraversalDecision::Continue;
  if(visible){
  if(auto mask=style.mask_image();mask && mask->is_image()){
   if(commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}
   Command masked{3,x-used.padding_left.to_float(),y-used.padding_top.to_float(),used.padding_box_width().to_float(),used.padding_box_height().to_float(),color(style.background_color()),0,400,capturing_viewport_fixed};
   masked.mask=&mask->as_image();
   masked.clip=capture_clip;
   commands.append(move(masked));
  }else{
   rect(bx,by,bw,bh,color(style.background_color()));
  }
  rect(bx,by,bw,t,color(style.border_top().color));rect(bx,by+bh-b,bw,b,color(style.border_bottom().color));
  rect(bx,by,l,bh,color(style.border_left().color));rect(bx+bw-r,by,r,bh,color(style.border_right().color));
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());element && active_document && active_document->active_element()==element && (is<Web::HTML::HTMLInputElement>(*element)||is<Web::HTML::HTMLSelectElement>(*element)||is<Web::HTML::HTMLTextAreaElement>(*element)||is<Web::HTML::HTMLButtonElement>(*element))){
   constexpr uint32_t focus_accent=0xff148991;
   constexpr float focus_outline=2;
   rect(bx,by,bw,focus_outline,focus_accent);
   rect(bx,by+bh-focus_outline,bw,focus_outline,focus_accent);
   rect(bx,by,focus_outline,bh,focus_accent);
   rect(bx+bw-focus_outline,by,focus_outline,bh,focus_accent);
  }
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node())){
   auto image=NativeResources::image_index(*element);
   if(image>=0){
    if(commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}
    Command command{2,bx,by,bw,bh,0,unsigned(image),400,capturing_viewport_fixed};
    command.clip=capture_clip;
    commands.append(move(command));
   }
  }
  }
  for(auto const& line:used.line_boxes)for(auto const& fragment:line.fragments()){
   auto run=fragment.glyph_run();if(!run)continue;if(fragment.writing_mode()!=Web::CSS::WritingMode::HorizontalTb){NativePage::fail("Vertical writing is not supported yet");return Web::TraversalDecision::Break;}capturing_viewport_fixed=is_viewport_fixed(fragment.layout_node());
   if(fragment.layout_node().computed_values().visibility()!=Web::CSS::Visibility::Visible)
    continue;
   capture_clip=css_clip(state,fragment.layout_node());
   if(capture_clip.has_value() && capture_clip->is_empty())
    continue;
   auto off=fragment.offset();auto baseline=y+off.y().to_float()+fragment.baseline().to_float();
   auto fragment_bounds=clipped_hit_rect(x+off.x().to_float(),y+off.y().to_float(),fragment.width().to_float(),fragment.height().to_float());
   auto const& font=run->font();auto c=color(fragment.layout_node().computed_values().color());
   auto* dom=fragment.layout_node().dom_node();
   for(auto element=dom ? (as_if<Web::DOM::Element>(dom) ? const_cast<Web::DOM::Element*>(as_if<Web::DOM::Element>(dom)) : const_cast<Web::DOM::Element*>(dom->parent_element().ptr())) : nullptr;element;element=element->parent_element()){
    if(!inline_child_reported&&element->id().has_value()&&*element->id()=="child"sv){printf("INLINE|CHILD|color=%08x\n",c);inline_child_reported=true;}
    if(pointer_hits.size()<1024&&!fragment_bounds.is_empty())pointer_hits.append({fragment_bounds.x(),fragment_bounds.y(),fragment_bounds.width(),fragment_bounds.height(),element,true,capturing_viewport_fixed});
    if(auto* anchor=as_if<Web::HTML::HTMLAnchorElement>(*element)){
     // Keep bounded geometry for the packaged probes and test diagnostics.
     // HTTPS link activation uses the committed paint tree on demand.
     if(hits.size()<128&&!fragment_bounds.is_empty())hits.append({fragment_bounds.x(),fragment_bounds.y(),fragment_bounds.width(),fragment_bounds.height(),anchor->href(),capturing_viewport_fixed});
     break;
    }
   }
   // Keep a reference to the shaped run in paint order. The run owns its
   // font and glyphs, so scrolling never dereferences a layout fragment.
   if(run->glyphs().is_empty())continue;
   if(commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}
   auto top=baseline+font.pixel_metrics().ascent;
   auto size=font.pixel_size();
   auto first=run->glyphs().first().position.y(),last=first;
   for(auto const& glyph:run->glyphs()){
    auto dy=glyph.position.y();
    first=min(first,dy);
    last=max(last,dy);
    if(PageLimits::intersects_vertical_viewport(top+dy,size,scroll_y,visible_text_height,capturing_viewport_fixed)
       && ++glyphs>=32768){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}
   }
   size_t font_data_size=0;
   auto* font_data=NativeDocument::font_data_for_typeface(font.typeface(),font_data_size);
   commands.append({1,x+off.x().to_float(),top,size,last-first+size,c,0,raster_font_style(font),capturing_viewport_fixed,font_data,static_cast<uint32_t>(font_data_size),{},capture_clip,move(run),first});
  }
  return Web::TraversalDecision::Continue;
 });
 // Focus order comes from the DOM, not paint traversal: the latter can omit
 // controls clipped outside the visible viewport. CSSOM client rects provide
 // geometry for those controls so Tab can focus and reveal them too.
 if(active_document)active_document->for_each_in_subtree_of_type<Web::DOM::Element>([&](Web::DOM::Element& element){
  if(!is<Web::HTML::HTMLInputElement>(element)&&!is<Web::HTML::HTMLSelectElement>(element)&&!is<Web::HTML::HTMLTextAreaElement>(element)&&!is<Web::HTML::HTMLButtonElement>(element))return Web::TraversalDecision::Continue;
  // Capture runs before layout is committed. Use only nodes in this pass.
  auto layout_node=element.unsafe_layout_node();
  auto* box=layout_node?as_if<Web::Layout::Box>(*layout_node):nullptr;
  if(!box||!box->is_descendant_of(viewport)||box->computed_values().visibility()!=Web::CSS::Visibility::Visible)return Web::TraversalDecision::Continue;
  if(controls.size()>=PageLimits::controls){NativePage::fail("Too many controls for this browser profile");return Web::TraversalDecision::Break;}
  auto const& used=state.get(*box);
  auto origin=visual_offset(state,*box);
  auto x=origin.x().to_float(),y=origin.y().to_float();
  auto bx=x-used.border_box_left().to_float(),by=y-used.border_box_top().to_float();
  auto bw=used.border_box_width().to_float(),bh=used.border_box_height().to_float();
  controls.append({bx,by,bw,bh,element.id().value_or(FlyString{}).to_string(),GC::make_root(element),is_viewport_fixed(*box),css_clip(state,*box)});
  return Web::TraversalDecision::Continue;
 });
 for(size_t index=0;index<controls.size();++index)control_tab_order.append(index);
#ifdef LADYBIRD_MOBILE_WINDOW
 maximum_scroll=max(0.f,bottom-page_content_height());
#else
 maximum_scroll=max(0.f,bottom-346);
#endif
 if(scroll_restore.active()){
  auto previous_scroll=scroll_y;
  scroll_y=scroll_restore.resolve(scroll_y,maximum_scroll,false);
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
  if(previous_scroll!=scroll_y)printf("HISTORY|RESTORE-APPLIED|scroll=%.0f|max=%.0f\n",scroll_y,maximum_scroll);
#else
  (void)previous_scroll;
#endif
 }
 else scroll_y=NativeHistory::clamp_scroll(scroll_y,maximum_scroll);
 ++capture_count;printf("PAINT|CAPTURE|%u|boxes=%u|glyphs=%u|commands=%zu\n",capture_count,boxes,glyphs,commands.size());
 if(NativeResources::style_ready()||https_document){
  for(auto const& c:controls)printf("FORMS|BOX|id=%s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",c.id.to_byte_string().characters(),c.x,c.y,c.w,c.h);
  // Limit serial diagnostics, independently of the link hit-test budget.
  unsigned logged_links=0;
  for(auto const& hit:hits){
   if(logged_links++==16)break;
   printf("BROWSER|LINK-BOX|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",hit.x,hit.y,hit.w,hit.h);
  }
 }
 capturing_viewport_fixed=false;
 capture_clip.clear();
 bool navigation_transition=false;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 navigation_transition=upstream_navigation_pending;
#endif
 VERIFY(https_document || navigation_transition || navigation_job || navigation_starting || NativeHTTPS::pending() || (active_document && (!active_document->layout_is_up_to_date() || active_document->url().serialize()=="about:blank"sv)) || (active_document && NativeHTML::pending(*active_document)) || (boxes>3 && glyphs>40));
}
static void text(float x,float baseline,float size,StringView utf8,uint32_t c,Optional<float> right_edge={}){
 // FontPlugin accepts points; this host decoration requests CSS pixel sizes.
 auto font=Web::Platform::FontPlugin::the().default_font(size*.75f);auto string=Utf16String::from_utf8(utf8);
 auto run=Gfx::shape_text({},0,string.utf16_view(),*font,Gfx::GlyphRun::TextType::Ltr);
 if(right_edge.has_value())x=min(x,*right_edge-run->width());
 size_t font_data_size=0;auto* font_data=NativeDocument::font_data_for_typeface(font->typeface(),font_data_size);
 for(auto const& g:run->glyphs())paint_glyph(x+g.position.x(),baseline+g.position.y()+font->pixel_metrics().ascent,font->pixel_size(),g.glyph_id,c,raster_font_style(*font),font_data,static_cast<uint32_t>(font_data_size));
}
static ByteString password_mask(Utf16String const& value){
 StringBuilder masked;auto length=value.length_in_code_units();
 for(size_t i=0;i<length&&i<96;++i){auto unit=value.code_unit_at(i);if(unit>=0xd800&&unit<=0xdbff&&i+1<length&&value.code_unit_at(i+1)>=0xdc00&&value.code_unit_at(i+1)<=0xdfff)++i;masked.append("•"sv);}
 return masked.to_byte_string();
}
static bool is_toggle_control(Web::HTML::HTMLInputElement const& input){
 auto type=input.type_state();
 return type==Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox||type==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton;
}
static void paint_toggle_control(Web::HTML::HTMLInputElement const& input,float x,float y,float w,float h){
 float size=min(18.f,min(w,h));if(size<8)return;
 float left=x+(w-size)/2,top=y+(h-size)/2;
 constexpr uint32_t border=0xff637d8e,fill=0xfffbfdff,accent=0xff137b8d;
 paint_rect(left,top,size,size,border);paint_rect(left+1,top+1,size-2,size-2,fill);
 if(!input.checked())return;
 if(input.type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton){
  float cx=left+size/2,cy=top+size/2;
  paint_rect(cx-1,cy-3,2,6,accent);paint_rect(cx-2,cy-2,4,4,accent);paint_rect(cx-3,cy-1,6,2,accent);
 }else{
  paint_rect(left+3,top+size*.55f,3,2,accent);paint_rect(left+5,top+size*.65f,3,2,accent);
  paint_rect(left+7,top+size*.48f,2,4,accent);paint_rect(left+9,top+size*.32f,2,4,accent);
 }
}
static void paint_range_control(Web::HTML::HTMLInputElement const& input,float x,float y,float w,float h){
 auto min_text=input.get_attribute_value(Web::HTML::AttributeNames::min),max_text=input.get_attribute_value(Web::HTML::AttributeNames::max);
 double minimum=Web::HTML::is_valid_floating_point_number(min_text)?Web::HTML::parse_floating_point_number(min_text).value_or(0):0;
 double maximum=Web::HTML::is_valid_floating_point_number(max_text)?Web::HTML::parse_floating_point_number(max_text).value_or(100):100;
 double value=input.value_as_number();
 float fraction=maximum>minimum?static_cast<float>(clamp((value-minimum)/(maximum-minimum),0.0,1.0)):0.f;
 float left=x+8,track_width=max(0.f,w-16),cy=y+h/2;
 paint_rect(left,cy-2,track_width,4,0xff637d8e);
 paint_rect(left,cy-2,track_width*fraction,4,0xff24c9d8);
 float thumb=14,center=left+track_width*fraction;
 paint_rect(center-thumb/2,cy-thumb/2,thumb,thumb,0xff087b8d);
 paint_rect(center-thumb/2+2,cy-thumb/2+2,thumb-4,thumb-4,0xffe8f8fb);
}
static void paint_select_control(Web::HTML::HTMLSelectElement const& select,float x,float y,float w,float h){
 paint_rect(x,y,w,h,0xff637d8e);paint_rect(x+1,y+1,w-2,h-2,0xfffbfdff);
 auto value=select.value().to_utf8_but_should_be_ported_to_utf16();
 text(x+7,y+min(h-4,22.f),14,value.bytes_as_string_view(),0xff23374f);
 float cx=x+w-13,cy=y+h/2;
 paint_rect(cx-4,cy-2,2,2,0xff45627c);paint_rect(cx-2,cy,2,2,0xff45627c);paint_rect(cx,cy+2,2,2,0xff45627c);
}
static void open_select_picker(Web::HTML::HTMLSelectElement& select){
 open_select=&select;select_popup_first=0;
 for(auto const& hit:controls)if(hit.target.ptr()==&select){
  auto options=select.list_of_options();
  select_popup_width=min(max(160.f,hit.w),viewport_width);
#ifdef LADYBIRD_MOBILE_WINDOW
  auto visible_height=content_height();
#else
  constexpr float visible_height=346.f;
#endif
  select_popup_rows=min(min(size_t(8),options.size()),max(size_t(1),static_cast<size_t>(visible_height/25.f)));
  auto rows=select_popup_rows;
  auto popup_height=rows*25.f;
  select_popup_x=min(hit.x,max(0.f,viewport_width-select_popup_width));
  select_popup_y=hit.y-scroll_y+hit.h;
  if(select_popup_y+popup_height>visible_height)select_popup_y=max(0.f,hit.y-scroll_y-popup_height);
  auto selected=select.selected_index();
  select_popup_active=selected>=0?static_cast<size_t>(selected):0;
  if(selected>=static_cast<Web::WebIDL::Long>(rows))select_popup_first=min(options.size()-rows,static_cast<size_t>(selected)-rows/2);
  break;
 }
 printf("FORMS|SELECT-OPEN|first=%zu\n",select_popup_first);
}
static void paint_select_picker(float origin_x,float origin_y){
 if(!open_select||!open_select->is_connected()){open_select=nullptr;return;}
 auto options=open_select->list_of_options();if(options.is_empty())return;
 // Keep the native picker bounded to eight visible options; wheel scrolling
 // and keyboard selection move this window across longer option lists.
 auto max_first=options.size()>select_popup_rows?options.size()-select_popup_rows:0;
 select_popup_first=min(select_popup_first,max_first);
 select_popup_active=min(select_popup_active,options.size()-1);
 auto rows=min(select_popup_rows,options.size()-min(select_popup_first,options.size()));
 paint_rect(origin_x+select_popup_x,origin_y+select_popup_y,select_popup_width,rows*25.f,0xff344c60);
 for(size_t row=0;row<rows;++row){auto index=select_popup_first+row;auto& option=*options[index];float y=origin_y+select_popup_y+row*25.f;
  bool selected=open_select->has_attribute(Web::HTML::AttributeNames::multiple)?option.selected():static_cast<Web::WebIDL::Long>(index)==open_select->selected_index();
  if(selected)paint_rect(origin_x+select_popup_x+1,y+1,select_popup_width-2,23,0xff176f83);
  if(open_select->has_attribute(Web::HTML::AttributeNames::multiple)&&index==select_popup_active)paint_rect(origin_x+select_popup_x+select_popup_width-5,y+8,3,9,0xff73e5d5);
  auto label=option.label();
  text(origin_x+select_popup_x+7,y+18,13,label.bytes_as_string_view(),option.disabled()?0xff8294a2:0xfff5f9fc);
 }
}
static void synchronize_upstream_viewport_scroll(float scroll)
{
 if(!https_document||!active_document)return;
 auto navigable=active_document->navigable();
 if(!navigable)return;
 auto const current=navigable->viewport_scroll_offset().y().to_float();
 if(fabsf(current-scroll)<0.5f)return;
 navigable->perform_scroll_of_viewport_scrolling_box({navigable->viewport_scroll_offset().x(),Web::CSSPixels{scroll}});
}
static void request_redraw(unsigned phase = 100)
{
    pending_redraw_phase = phase;
}

static bool layout_frame_due(MonotonicTime now)
{
    if (scheduled_document.ptr() != active_document.ptr()) {
        scheduled_document = active_document.ptr();
        dirty_layout_since.clear();
        last_layout_frame.clear();
    }
    if (active_document->layout_is_up_to_date() || !resources_loading) {
        dirty_layout_since.clear();
        return true;
    }

    // Keep presenting the committed page while resource completions accumulate.
    // The deadline is measured from the first dirty frame so continuous
    // network activity or input cannot postpone a page update indefinitely.
    if (!dirty_layout_since.has_value())
        dirty_layout_since = now;
    // A brief typing burst gets the toolbar first. Keep a deadline so a
    // continuously edited address cannot starve the page behind it.
    if (address_focused && last_input.has_value()
        && (now - *last_input) < AK::Duration::from_milliseconds(250)
        && (now - *dirty_layout_since) < AK::Duration::from_seconds(2))
        return false;
    if ((now - *dirty_layout_since) >= AK::Duration::from_milliseconds(850))
        return true;
    return (now - *dirty_layout_since) >= AK::Duration::from_milliseconds(200)
        && (!last_layout_frame.has_value() || (now - *last_layout_frame) >= AK::Duration::from_milliseconds(500))
        && (!last_input.has_value() || (now - *last_input) >= AK::Duration::from_milliseconds(160));
}

// A notification drains the shared input queue before starting the next
// turn. Yield only between complete operations, never inside a synchronous
// geometry read or between paint_begin and publication of the shared frame.
// Give the third consecutive frame a progress guarantee under input flood.
static unsigned yielded_frames;
static bool yield_frame_to_input()
{
    if (yielded_frames < 2 && native_browser_input_pending()) {
        ++yielded_frames;
        return true;
    }
    return false;
}

#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
static void refresh_scroll_snapshot(Web::DOM::Document& document, bool viewport_only)
{
    // A viewport translation cannot shrink the full-page command stream.
    // Replay the bounded page capture in this case. Nested scrolling, new
    // layouts, resource repaints and other rejection reasons still retry.
    if (viewport_only && native_display_list_exhausted())
        return;
    NativeLayout::record_page_display_list(document);
}
#endif

// Only the automatic post-task pass can wait. A synchronous DOM geometry
// read still enters Document::run_native_layout directly. Retain a weak retry
// so a final deferred task can deliver ResizeObserver even after load settles.
bool defer_task_layout(Web::DOM::Document& document)
{
    if (&document != active_document.ptr())
        return false;
    if (https_document && resources_loading && !commands.is_empty()
        && ((yielded_frames < 2 && native_browser_input_pending()) || !layout_frame_due(MonotonicTime::now()))) {
        deferred_layout_document = &document;
        return true;
    }
    deferred_layout_document = nullptr;
    return false;
}

#ifdef LADYBIRD_MOBILE_WINDOW
static void paint_mobile_toolbar()
{
 paint_rect(0,0,360,mobile_toolbar_height,0xff102b40);
 text(4,22,10,"Back"sv,can_back()?0xffe6f4fa:0xff9aabb9);
 text(43,22,10,"Fwd"sv,can_forward()?0xffe6f4fa:0xff9aabb9);
 text(82,22,10,"Reload"sv,0xffe6f4fa);
 constexpr int address_left=132,address_top=7,address_width=171,address_height=31,address_padding=6;
 constexpr int address_text_left=address_left+address_padding;
 constexpr int address_text_right=address_left+address_width-address_padding;
 paint_rect(address_left,address_top,address_width,address_height,address_focused?0xff38b8c9:0xff385569);
 paint_clip(address_text_left*PAINT_SCALE,address_top*PAINT_SCALE,
     (address_text_right-address_text_left)*PAINT_SCALE,address_height*PAINT_SCALE);
 // The keyboard edits at the end of the URL. Keep that end in view while typing.
 Optional<float> editing_right_edge;
 if(address_focused&&!select_all)editing_right_edge=address_text_right;
 text(address_text_left,26,9,StringView{address_text,__builtin_strlen(address_text)},0xfff4f9fc,editing_right_edge);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);
 text(316,22,10,"Stop"sv,0xffe6f4fa);
 paint_rect(0,40,360,1,0xff275165);
}

static void render_mobile_toolbar()
{
 auto started=MonotonicTime::now();
 paint_begin();
 paint_mobile_toolbar();
 auto revision=paint_end_mobile_toolbar(static_cast<unsigned>(mobile_toolbar_height)*PAINT_SCALE);
 printf("PAINT|MOBILE-FRAME|phase=102|revision=%u|width=%u|height=%.0f|scroll=%.0f|render_us=%lld\n",
     revision,PAINT_WIDTH,mobile_height,scroll_y,
     static_cast<long long>((MonotonicTime::now()-started).to_microseconds()));
}
#endif

static uint64_t render(unsigned phase,float scroll){
 pending_redraw_phase=0;
 address_redraw_pending=false;
 input_scroll_redraw_pending=false;
 presented_capture=capture_count;
 auto started=MonotonicTime::now();
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(last_upstream_scroll_step>=0)remember_upstream_scroll(last_upstream_scroll_step,scroll);
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
 if(address_focused)printf("BROWSER|FOCUS-RENDER|begin|height=%.0f|commands=%zu\n",mobile_height,commands.size());
 paint_begin();paint_rect(0,0,360,mobile_height,0xff071521);
 paint_mobile_toolbar();
 float oy=mobile_toolbar_height;
 Gfx::FloatRect viewport{0,oy,360,content_height()};
  set_page_clip(viewport,{},0);
 paint_rect(0,oy,360,content_height(),0xfff7f9fd);
 bool upstream_display_list_used=false;
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
 // Ladybird's committed display list already carries the current scroll-frame
 // snapshot, including sticky and viewport-fixed positioning. Applying the
 // shell scroll here would move those commands a second time; the legacy
 // capture fallback below still uses the shell's page-space scroll value.
 if(!navigation_starting && active_document && active_document->layout_is_up_to_date() && active_document->url().scheme()!="about"sv)
  upstream_display_list_used=native_display_list_render(0,oy,https_document?0:scroll,360,content_height());
#endif
 if(!upstream_display_list_used){
  // A rejected upstream frame may have failed after rasterizing some
  // commands. Restore the page surface before replaying the complete legacy
  // frame so no partial pixels leak through the fallback.
  paint_rect(0,oy,360,content_height(),0xfff7f9fd);
  paint_fallback(viewport,scroll);
 }
 // The display-list player restores its own clip stack before returning.
 // Keep native control text and focus decoration inside the page viewport.
 paint_clip(0,(int)(oy*PAINT_SCALE),PAINT_WIDTH,(int)(content_height()*PAINT_SCALE));
 for(auto const& hit:controls){auto element=hit.target;
  // HTTPS pages use Ladybird's scroll-frame snapshot. Packaged local pages
  // still use the browser shell scroll, just like the legacy painter.
  auto page_y=oy+hit.y-(hit.viewport_fixed?0:scroll);
  if(!set_page_clip(viewport,hit.clip,hit.viewport_fixed?0:scroll))continue;
  Optional<Utf16String> text_value;
  if(auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr())){
   if(auto style=input->computed_properties(); style && style->opacity()==0)continue;
   if(is_toggle_control(*input))paint_toggle_control(*input,hit.x,page_y,hit.w,hit.h);
   else if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Range)paint_range_control(*input,hit.x,page_y,hit.w,hit.h);
   else if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Password){auto masked=password_mask(input->value());text_value=Utf16String::from_utf8(StringView{masked.characters(),masked.length()});}
   else text_value=input->value();
  }
  else if(auto* select=as_if<Web::HTML::HTMLSelectElement>(element.ptr()))paint_select_control(*select,hit.x,page_y,hit.w,hit.h);
  else if(auto* textarea=as_if<Web::HTML::HTMLTextAreaElement>(element.ptr()))text_value=textarea->value();
  if(text_value.has_value()){
   auto utf8_value=text_value->to_utf8_but_should_be_ported_to_utf16();auto value=utf8_value.bytes_as_string_view();
   auto lines_allowed=max(1,(int)((hit.h-4)/18));size_t start=0;int line=0;
   while(start<=value.length()&&line<lines_allowed){size_t end=start;while(end<value.length()&&value[end]!='\n')++end;text(hit.x+8,page_y+22+line*18,15,value.substring_view(start,end-start),0xff23374f);if(end==value.length())break;start=end+1;++line;}
  }
  if(element.ptr()==active_document->active_element()){paint_rect(hit.x,page_y,hit.w,2,0xff148991);paint_rect(hit.x,page_y+hit.h-2,hit.w,2,0xff148991);}
 }
 set_page_clip(viewport,{},0);
 paint_select_picker(0,oy);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);
 mobile_painted_height=mobile_height;
 auto revision=paint_end();if(address_focused)printf("BROWSER|FOCUS-RENDER|published|revision=%u\n",revision);VERIFY(paint_present()==0);
 // paint_end already publishes the full RGB frame. Hashing every ARGB pixel
 // here adds another 2.5 million-pixel pass to every mobile keystroke/frame.
 printf("PAINT|MOBILE-FRAME|phase=%u|revision=%u|width=%u|height=%.0f|scroll=%.0f|render_us=%lld\n",phase,revision,PAINT_WIDTH,mobile_height,scroll,
     static_cast<long long>((MonotonicTime::now()-started).to_microseconds()));return revision;
#else
 paint_begin();paint_rect(0,0,800,500,0xff081b2c);
 // Native window decoration is outside the HTML content, like a browser host.
 auto window_width=viewport_width+32;float wx=(800-window_width)/2,wy=22;
 paint_rect(wx+4,wy+7,window_width,456,0xff04121f);paint_rect(wx,wy,window_width,456,0xffb7d8e7);
 paint_rect(wx+1,wy+1,window_width-2,454,0xfff7f9fd);paint_rect(wx+1,wy+1,window_width-2,39,0xff102b40);
 paint_rect(wx+17,wy+17,8,8,0xff69e0d2);text(wx+36,wy+26,14,"Ladybird"sv,0xffe6f4fa);
 text(wx+118,wy+26,11,"Native on NexatrodeOS"sv,0xffa2bfce);
 paint_rect(wx+1,wy+40,window_width-2,29,0xffe8eef6);
 text(wx+12,wy+59,11,"Back"sv,can_back()?0xff305b77:0xff9aabb9);
 text(wx+51,wy+59,11,"Forward"sv,can_forward()?0xff305b77:0xff9aabb9);
 text(wx+101,wy+59,11,"Reload"sv,0xff305b77);
 paint_rect(wx+153,wy+44,window_width-213,21,address_focused?0xff38b8c9:0xffb9cfdd);
 paint_rect(wx+154,wy+45,window_width-215,19,address_focused&&select_all?0xffd7f1f6:0xfff9fcff);
 paint_clip(int((wx+155)*2),int((wy+44)*2),int((window_width-216)*2),44);
 text(wx+161,wy+59,11,StringView{address_text,__builtin_strlen(address_text)},0xff305b77);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);
 text(wx+window_width-40,wy+59,11,"Stop"sv,0xff305b77);
 float ox=wx+16,oy=wy+70;paint_clip(int(ox*2),int(oy*2),int(viewport_width*2),692);
 Gfx::FloatRect viewport{ox,oy,viewport_width,346};
 paint_rect(ox,oy,viewport_width,346,0xfff7f9fd);
 bool upstream_display_list_used=false;
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
 // The upstream snapshot resolves document scrolling and sticky offsets.
 // Keep the shell scroll only for legacy fallback commands below.
 if(!navigation_starting && active_document && active_document->layout_is_up_to_date() && active_document->url().scheme()!="about"sv)
  upstream_display_list_used=native_display_list_render(ox,oy,https_document?0:scroll,viewport_width,346);
#endif
 if(!upstream_display_list_used){
  // Keep fallback transactional if the bounded upstream raster aborts after
  // partially drawing this viewport.
  paint_rect(ox,oy,viewport_width,346,0xfff7f9fd);
  paint_fallback(viewport,scroll);
 }
 // The display-list player restores its own clip stack before returning.
 // Keep native control text and focus decoration inside the page viewport.
 paint_clip((int)(ox*PAINT_SCALE),(int)(oy*PAINT_SCALE),(int)(viewport_width*PAINT_SCALE),(int)(346*PAINT_SCALE));
 for(auto const& hit:controls){auto element=hit.target;
  // HTTPS pages use Ladybird's scroll-frame snapshot. Packaged local pages
  // still use the browser shell scroll, just like the legacy painter.
  auto page_y=oy+hit.y-(hit.viewport_fixed?0:scroll);
  if(!set_page_clip(viewport,hit.clip,hit.viewport_fixed?0:scroll))continue;
  if(auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr())){
   if(auto style=input->computed_properties(); style && style->opacity()==0)continue;
   if(is_toggle_control(*input))paint_toggle_control(*input,ox+hit.x,page_y,hit.w,hit.h);
   else if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Range)paint_range_control(*input,ox+hit.x,page_y,hit.w,hit.h);
   else if(input->type_state()==Web::HTML::HTMLInputElement::TypeAttributeState::Password){auto masked=password_mask(input->value());text(ox+hit.x+8,page_y+22,15,StringView{masked.characters(),masked.length()},0xff23374f);}
   else {auto value=input->value().to_utf8_but_should_be_ported_to_utf16();text(ox+hit.x+8,page_y+22,15,value.bytes_as_string_view(),0xff23374f);}
  }
  else if(auto* select=as_if<Web::HTML::HTMLSelectElement>(element.ptr()))paint_select_control(*select,ox+hit.x,page_y,hit.w,hit.h);
  if(element.ptr()==active_document->active_element()){paint_rect(ox+hit.x,page_y,hit.w,2,0xff148991);paint_rect(ox+hit.x,page_y+hit.h-2,hit.w,2,0xff148991);}
 }
 set_page_clip(viewport,{},0);
 paint_select_picker(ox,oy);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_rect(wx+1,wy+416,window_width-2,39,0xffe8eef6);
 text(wx+16,wy+440,11,StringView{status_text,__builtin_strlen(status_text)},0xff45627c);
 text(33,493,10,"Disposable UTM - native HTTPS; no personal data"sv,0xff86a9bd);
 // Focused, window-local cursor. The browser sees no raw input queue.
 for(int row=0;row<12;++row)paint_rect(pointer_x,pointer_y+row,1+row/2,1,0xff3eeaff);
 auto revision=paint_end();VERIFY(paint_present()==0);
 auto rendered_images=native_display_list_rendered_image_count();if(rendered_images)printf("LADYBIRD|DISPLAY-LIST-IMAGE-PRESENTED|commands=%u|revision=%u\n",rendered_images,revision);
 auto hash=paint_hash();printf("PAINT|FRAME|phase=%u|revision=%u|hash=%llu|width=%.0f|scroll=%.0f|render_us=%lld\n",phase,revision,(unsigned long long)hash,viewport_width,scroll,
     static_cast<long long>((MonotonicTime::now()-started).to_microseconds()));return hash;
#endif
}
static void wait_capture(){uint64_t start,f,n;asm volatile("mrs %0,cntpct_el0":"=r"(start));asm volatile("mrs %0,cntfrq_el0":"=r"(f));do{asm volatile("mrs %0,cntpct_el0":"=r"(n));}while(n-start<f*3);}
static unsigned script_count;
static void script(Web::DOM::Document& doc,StringView source){Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};printf("FORMS|SCRIPT-CHECK|n=%u\n",++script_count);if(!NativeScripts::active(doc))printf("SCRIPT|OLD-DOCUMENT-EVAL\n");auto parsed=JS::Script::parse(source,doc.realm(),"native-visible-page"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};auto value=doc.vm().run(*record);if(value.is_error())printf("SCRIPT|JS-ASSERT-ERROR|%s\n",value.error().value().to_string_without_side_effects().to_byte_string().characters());VERIFY(!value.is_error());VERIFY(value.release_value().to_boolean());}
static const char* page_url(unsigned id){return id?"resource://ladybird-demo/second-page":"resource://ladybird-demo/first-page";}
#include "scripts.inc"
#include "image_checks.inc"
static void install_readiness_test_helpers(Web::DOM::Document& doc){
 auto check=JS::NativeFunction::create(doc.realm(),"__scriptCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=MUST(vm.argument(0).to_string(vm));if(!vm.argument(1).to_boolean()){printf("SCRIPT|FAIL|%s\n",label.to_byte_string().characters());VERIFY_NOT_REACHED();}
  printf("SCRIPT|CHECK|%s\n",label.to_byte_string().characters());return JS::js_undefined();
 });doc.realm().global_object().define_direct_property("__scriptCheck"_utf16_fly_string,check,0);
 auto nav=JS::NativeFunction::create(doc.realm(),"__scriptNavigate"_utf16_fly_string,+[](JS::VM&)->JS::ThrowCompletionOr<JS::Value>{script_navigation=true;load_page(0,false);script_navigation=false;printf("SCRIPT|NAVIGATED|same-stack\n");return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__scriptNavigate"_utf16_fly_string,nav,0);
}
static void load_page(unsigned id,bool remember,NavKind mode,int target){
 auto leaving=scroll_y;cancel_scroll_restore();if(remember)mode=NavKind::Push;
 pending_kind=NavKind::None;pending_target=-1;
 ++navigation_request;navigation_job=0;https_document=false;
 retire_form_focus();NativePage::clear();showing_error=false;resources_loading=false;retry_url[0]=0;VERIFY(id<=1);open_select=nullptr;select_popup_press_consumed=false;NativeScripts::retire();NativeResources::retire();auto previous=active_document;mouse_down_target=nullptr;mouse_down_element=nullptr;mouse_down_href={};pointer_capture_target=nullptr;pending_pointer_capture_target=nullptr;pointer_boundary_target=nullptr;pointer_capture_change_pending=false;pointer_is_active=false;pointer_buttons=0;active_document=NativeWindow::replace(*previous,page_url(id));NativeHTTPS::cancel_all();auto& doc=*active_document;
 page_id=id;scroll_y=0;address_focused=select_all=false;__builtin_strcpy(address_text,page_url(id));
 mouse_down_target=nullptr;doc.set_focused_area(nullptr);doc.remove_all_children();auto url=URL::Parser::basic_parse(StringView{address_text,__builtin_strlen(address_text)});VERIFY(url.has_value());doc.set_url(url.release_value());
 auto html=id?R"HTML(<!doctype html><html><head><title>Second local page</title><link id="theme" rel="stylesheet" href="assets/theme.css"><link id="override" rel="stylesheet" href="assets/override.css"><link rel="stylesheet" href="assets/missing.css">
<script defer src="assets/first.js"></script><script defer src="assets/second.js"></script>
<script defer src="assets/bad.js"></script><script defer src="assets/photo.png"></script></head><body>
<p id="sheet-probe">Multiple stylesheets in DOM order.</p>
 <p id="kicker">LADYBIRD / INTERACTIVE NATIVE BROWSER</p><h1>Second local page.</h1><p id="async">Window scheduling pending.</p>
 <p>The click opened another packaged HTML document. The DOM, styles, line layout and pixels were rebuilt natively.</p>
 <div id="card"><h2>Try the address field</h2><p>Click the address, or press Ctrl+L. Type resource://ladybird-demo/first-page and press Enter.</p><p><a id="next" href="resource://ladybird-demo/first-page">Return to the first local page</a></p></div>
 <p>Back, Alt+Left and the address field use the native host's bounded local history. Reload rebuilds this document.</p>
 <div id="resource-card"><p id="stylesheet-status">Upstream stylesheet links ready.</p><h2>Packaged resources</h2><p id="resource-status">Packaged resources loading.</p><div id="tiled"></div>
<img id="photo" src="assets/photo.png"><img id="alpha" src="assets/alpha.png">
<img id="corrupt" src="assets/corrupt.png"><img id="oversize" src="assets/oversize.png"></div><p>Only the two packaged local pages can open. There is no disk or network access.</p></body></html>)HTML":R"HTML(<!doctype html><html><head><title>Native DOM forms</title><link id="theme" rel="stylesheet" href="assets/theme.css"><link id="override" rel="stylesheet" href="assets/override.css"><link rel="stylesheet" href="assets/missing.css">
<script defer src="assets/first.js"></script><script defer src="assets/second.js"></script>
<script defer src="assets/bad.js"></script><script defer src="assets/photo.png"></script></head><body>
<p id="sheet-probe">Multiple stylesheets in DOM order.</p>
 <p id="kicker">LADYBIRD / NATIVE DOM EVENTS</p><h1>Native forms.</h1><p id="async">Window scheduling pending.</p>
 <form id="entry"><p>Name</p><input id="name" type="text" value="Ada">
 <p>City</p><input id="city" type="text" value="Paris">
 <button id="save" type="submit">Save locally</button><button id="reset" type="reset">Reset form</button>
 <input id="fixed" type="text" readonly value="Read only"><button id="locked" type="button" disabled>Disabled button</button>
 </form><p id="result">Ready for input.</p>
 <h2>HTTPS GET form</h2><form id="mobile-get" action="https://example.com/" method="get"><input id="mobile-get-term" name="term" type="text" value="Ladybird native"><button id="mobile-get-go" type="submit">Search on the web</button></form>
 <p>Click or Tab to focus. Type in the real text fields. Save uses a local JavaScript submit handler.</p>
 <p>Cancel tests: x is canceled by keydown; ! is canceled by beforeinput.</p>
 <div id="card"><h2>Local navigation</h2><p><a id="next" href="resource://ladybird-demo/second-page">Open the second local page</a></p></div>
 <div id="resource-card"><p id="stylesheet-status">Upstream stylesheet links ready.</p><h2>Packaged resources</h2><p id="resource-status">Packaged resources loading.</p>
<img id="photo" src="assets/photo.png"><img id="alpha" src="assets/alpha.png">
<img id="corrupt" src="assets/corrupt.png"><img id="oversize" src="assets/oversize.png"></div><p id="bottom">Local form data stays in this page. HTTPS GET submits only when you choose Search on the web.</p></body></html>)HTML";
 if(script_trial){static String fixture_html;auto value=StringView{html,__builtin_strlen(html)};fixture_html=MUST(String::from_utf8(value));
 fixture_html=MUST(fixture_html.replace("<script defer src=\"assets/first.js\"></script><script defer src=\"assets/second.js\"></script>"sv,""sv,ReplaceMode::All));
 fixture_html=MUST(fixture_html.replace("<script defer src=\"assets/bad.js\"></script><script defer src=\"assets/photo.png\"></script>"sv,""sv,ReplaceMode::All));html=fixture_html.bytes_as_string_view().characters_without_null_termination();}
 if(script_trial==8 || script_trial==9){static String parser_html;auto tags=script_trial==8?"<script defer src=\"assets/defer-slow.js\"></script><script defer src=\"assets/defer-fast.js\"></script><script async defer src=\"assets/parser-async.js\"></script>"sv:"<script async defer src=\"assets/async-slow.js\"></script>"sv;parser_html=MUST(String::from_utf8(StringView{html,__builtin_strlen(html)}));parser_html=MUST(parser_html.replace("</head>"sv,MUST(String::formatted("{}</head>",tags)),ReplaceMode::All));html=parser_html.bytes_as_string_view().characters_without_null_termination();}
 bool readiness_case=script_trial==19&&!script_navigation;
 if(script_trial==13 || script_trial==14 || script_trial==17 || script_trial==18 || readiness_case || script_trial==22 || script_trial==23 || script_trial==24 || script_trial==25 || script_trial==26 || script_trial==27 || script_trial==28 || script_trial==29 || script_trial==30 || script_trial==31){static String extra_html;extra_html=MUST(String::from_utf8(StringView{html,__builtin_strlen(html)}));
 if(script_trial==13)extra_html=MUST(extra_html.replace("</head>"sv,"<script id=\"parser-data\" type=\"application/json\">globalThis.parserData=true;</script><script id=\"parser-module\" type=\"module\">import { importedValue } from 'resource://ladybird-demo/assets/module-dependency.js'; import { nestedValue as duplicateNestedValue } from 'resource://ladybird-demo/assets/module-leaf.js'; globalThis.parserModule=importedValue===42&&duplicateNestedValue===42;</script><script id=\"parser-map\" type=\"importmap\">globalThis.parserMap=true;</script><script id=\"parser-empty\"></script><script>globalThis.parserClassic=1;</script></head>"sv,ReplaceMode::All));
 if(script_trial==14)extra_html=MUST(String::formatted("{}<script id=\"parser-eof\" defer src=\"assets/stale.js\">",extra_html));
 if(script_trial==17 || script_trial==18)extra_html=MUST(extra_html.replace("rel=\"stylesheet\""sv,"rel=\"native-inert\""sv,ReplaceMode::All));
 if(readiness_case)extra_html=MUST(extra_html.replace("</head>"sv,"<script>document.addEventListener('readystatechange',()=>{if(document.readyState==='interactive'){__scriptNavigate();__scriptCheck('readiness-navigation-finished',true)}})</script></head>"sv,ReplaceMode::All));
 if(script_trial==22)extra_html=MUST(extra_html.replace("</head>"sv,"<script>globalThis.stableRuns=0;globalThis.parserBlockingBefore=true;</script><script id=\"parser-blocking-external\" src=\"assets/stable-slow.js\"></script><script>globalThis.parserBlockingAfter=true;</script></head>"sv,ReplaceMode::All));
 if(script_trial==23)extra_html=MUST(extra_html.replace("</head>"sv,"<script>document.addEventListener('DOMContentLoaded',()=>{__scriptCheck('external-module-ran',globalThis.externalModule===true);__scriptCheck('external-module-sri-blocked',globalThis.badIntegrityModuleRan===false)});</script><script id=\"external-module\" type=\"module\" src=\"assets/external-module.js\" integrity=\"sha384-98QWUvV9sCrdhrTEaaCZYwUShqncwohHRAdBaErmJoVEp3JNBpztES9D2/vskV0f\"></script><script id=\"external-module-bad-integrity\" type=\"module\" src=\"assets/external-module-bad-integrity.js\" integrity=\"sha384-AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA\"></script><script>document.getElementById('external-module-bad-integrity').addEventListener('error',()=>globalThis.badIntegrityModuleRan=false)</script></head>"sv,ReplaceMode::All));
 if(script_trial==24)extra_html=MUST(extra_html.replace("</head>"sv,"<script>globalThis.crossModuleFailed=false;document.addEventListener('DOMContentLoaded',()=>__scriptCheck('cross-origin-module-blocked',globalThis.crossModuleFailed));</script><script id=\"cross-origin-module\" type=\"module\" src=\"https://other.invalid/module.js\"></script><script>document.getElementById('cross-origin-module').addEventListener('error',()=>globalThis.crossModuleFailed=true)</script></head>"sv,ReplaceMode::All));
 if(script_trial==25)extra_html=MUST(extra_html.replace("</head>"sv,"<script>import('resource://ladybird-demo/assets/module-dependency.js').then(m=>__scriptCheck('dynamic-module-import-ran',m.importedValue===42),()=>__scriptCheck('dynamic-module-import-ran',false))</script></head>"sv,ReplaceMode::All));
 if(script_trial==26)extra_html=MUST(extra_html.replace("</head>"sv,"<script>import('https://other.invalid/module.js').then(()=>__scriptCheck('cross-origin-dynamic-import-blocked',false),()=>__scriptCheck('cross-origin-dynamic-import-blocked',true))</script></head>"sv,ReplaceMode::All));
 if(script_trial==27)extra_html=MUST(extra_html.replace("</head>"sv,"<script id=\"dynamic-module-script\" type=\"module\" src=\"assets/dynamic-module.js\"></script></head>"sv,ReplaceMode::All));
 if(script_trial==28)extra_html=MUST(extra_html.replace("</head>"sv,"<script id=\"json-module-script\" type=\"module\" src=\"assets/json-module.js\"></script></head>"sv,ReplaceMode::All));
 if(script_trial==29)extra_html=MUST(extra_html.replace("</head>"sv,"<script type=\"importmap\">{\"imports\":{\"nexa-data\":\"resource://ladybird-demo/assets/module-data.json\"}}</script><script id=\"import-map-module\" type=\"module\" src=\"assets/importmap-module.js\"></script></head>"sv,ReplaceMode::All));
 if(script_trial==30)extra_html=MUST(extra_html.replace("</head>"sv,"<script>import('resource://ladybird-demo/assets/module-data.json',{with:{type:'json'}}).then(m=>__scriptCheck('dynamic-json-module-ran',m.default.value===42),()=>__scriptCheck('dynamic-json-module-ran',false))</script></head>"sv,ReplaceMode::All));
 if(script_trial==31)extra_html=MUST(extra_html.replace("</head>"sv,"<script type=\"importmap\">{\"imports\":{\"nexa-package/\":\"resource://ladybird-demo/assets/packages/\"},\"scopes\":{\"resource://ladybird-demo/assets/scoped/\":{\"nexa-data\":\"resource://ladybird-demo/assets/scoped-data.json\"}}}</script><script id=\"scoped-import-map-module\" type=\"module\" src=\"assets/scoped/importmap-scope-module.js\"></script></head>"sv,ReplaceMode::All));
 html=extra_html.bytes_as_string_view().characters_without_null_termination();}
 NativeCSS::install_ua(doc,"html,body,div,p,h1,h2,form,input,button{display:block;}head,title,script,style,link{display:none;}img{display:block;}span,a{display:inline;}table{display:table;}caption{display:table-caption;}colgroup{display:table-column-group;}col{display:table-column;}thead{display:table-header-group;}tbody{display:table-row-group;}tfoot{display:table-footer-group;}tr{display:table-row;}td,th{display:table-cell;}"sv);
 NativeScripts::begin(doc);
 if(readiness_case)install_readiness_test_helpers(doc);
 NativeHTML::parse(doc,StringView{html,__builtin_strlen(html)},false);
 printf("PARSER|LOCAL-AFTER-PARSE|generation=%u\n",generation);
 bool parser_pending=NativeHTML::pending(doc);
 if(script_trial==22){VERIFY(parser_pending);printf("BLOCK|EXPECTED-PAUSE\n");}
 printf("PARSER|LOCAL-AFTER-UA-CSS\n");
#ifdef LADYBIRD_MOBILE_WINDOW
 doc.navigable()->set_viewport_size({360.f,page_content_height()});
#else
 doc.navigable()->set_viewport_size({696,346});
#endif
 doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 printf("PARSER|LOCAL-AFTER-LAYOUT|generation=%u\n",generation);
 auto anchor=doc.get_element_by_id("next"_fly_string);if(!parser_pending){VERIFY(anchor && is<Web::HTML::HTMLAnchorElement>(*anchor));script(doc,id?"document.getElementById('next').href==='resource://ladybird-demo/first-page'"sv:"document.getElementById('next').href==='resource://ladybird-demo/second-page'"sv);}
 if(!readiness_case){if(!id)setup_forms(doc);setup_window(doc);setup_link_checks(doc);if(script_trial!=17&&script_trial!=18)NativeResources::start(doc);setup_script_checks(doc);if(script_trial==13&&!parser_pending){script(doc,"(__scriptCheck('parser-data-types-and-inline-classic',globalThis.parserClassic===1 && globalThis.parserData===undefined && globalThis.parserMap===undefined),true)"sv);}setup_image_checks(doc);}
 if(!NativeScripts::active(doc))return;
 NativeScripts::parser_finished(doc);
 printf("PARSER|LOCAL-AFTER-SCRIPTS-FINISHED|active=%u\n",NativeScripts::active(doc)?1u:0u);
 if(!NativeScripts::active(doc))return;
 if(!parser_pending)script(doc,"document.createElement('script') instanceof HTMLScriptElement"sv);
 doc.heap().collect_garbage();if(!parser_pending)VERIFY(!hits.is_empty());
 status_text=parser_pending?"Parsing local page - waiting for script":"Local page ready - mouse and keyboard connected";++generation;
 printf("BROWSER|PAGE|id=%u|generation=%u|links=%zu\n",page_id,generation,hits.size());render(100,scroll_y);
 for(auto const& c:controls)printf("FORMS|BOX|id=%s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",c.id.to_byte_string().characters(),c.x,c.y,c.w,c.h);
 if(!hits.is_empty()){auto const& hit=hits.first();printf("BROWSER|LINK-BOX|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",hit.x,hit.y,hit.w,hit.h);}
 finish_navigation(page_url(id),mode,target,leaving);
 if(parser_pending){auto expected_generation=generation;NativeHTML::after_parse(doc,[document=GC::Ref{doc},expected_generation](char const* error){auto active=NativeScripts::active(*document);printf("PARSER|LOCAL-PAGE-COMPLETION|active=%u|generation=%u|expected=%u|error=%u\\n",active?1u:0u,NativePaint::generation,expected_generation,error?1u:0u);if(!active||NativePaint::generation!=expected_generation){printf("PARSER|LOCAL-PAGE-COMPLETION|skipped\\n");return;}if(error){show_page_error(document->url(),error);return;}document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);if(NativePage::failure){show_page_error(document->url(),NativePage::failure);return;}if(script_trial==13){script(*document,"(__scriptCheck('parser-data-types-and-inline-classic',globalThis.parserClassic===1 && globalThis.parserData===undefined && globalThis.parserMap===undefined),true)"sv);script(*document,"(document.addEventListener('DOMContentLoaded',()=>__scriptCheck('parser-inline-module-ran',globalThis.parserModule===true)),true)"sv);}if(script_trial==22)script(*document,"(__scriptCheck('parser-blocking-external-resumed',globalThis.parserBlockingBefore===true && globalThis.stableRuns===1 && globalThis.parserBlockingAfter===true),true)"sv);auto anchor=document->get_element_by_id("next"_fly_string);VERIFY(anchor&&is<Web::HTML::HTMLAnchorElement>(*anchor));if(!NativePaint::hits.is_empty()){auto const& hit=NativePaint::hits.first();printf("BROWSER|LINK-BOX|x=%.2f|y=%.2f|w=%.2f|h=%.2f\\n",hit.x,hit.y,hit.w,hit.h);}NativePaint::status_text="Local page ready - mouse and keyboard connected";printf("PARSER|LOCAL-PAGE-UPDATED|generation=%u\\n",expected_generation);NativePaint::render(101,NativePaint::scroll_y);});}
}
static void install_site_check(Web::DOM::Document& doc)
{
 if(doc.url().serialized_host()!="10.0.2.2"sv)return;
 auto check=JS::NativeFunction::create(doc.realm(),"__httpsCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=vm.argument(0).to_string_without_side_effects().to_byte_string();printf("NHTTPS|CHECK|%s|ok=%u\n",label.characters(),vm.argument(1).to_boolean());
  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();printf("NHTTPS|VALUE|%.*s\n",int(min(value.length(),size_t(128))),value.characters());}return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__httpsCheck"_utf16_fly_string,check,0);
}
static void install_https(StringView html,URL::URL const& url
#ifdef NATIVE_INNER_HTML_CANDIDATE
 ,GC::Ptr<Web::ContentSecurityPolicy::PolicyList> response_csp = nullptr
#endif
){
 NativePage::clear();showing_error=false;resources_loading=true;NativeScripts::retire();NativeResources::retire();
 commands.clear();hits.clear();controls.clear();pointer_hits.clear();mouse_down_href={};mouse_down_target=nullptr;mouse_down_element=nullptr;pointer_capture_target=nullptr;pending_pointer_capture_target=nullptr;pointer_boundary_target=nullptr;pointer_capture_change_pending=false;pointer_is_active=false;pointer_buttons=0;auto previous=active_document;auto encoded=url.serialize().to_byte_string();
 retire_form_focus();open_select=nullptr;select_popup_press_consumed=false;active_document=NativeWindow::replace(*previous,encoded.characters());NativeHTTPS::cancel_all();auto& doc=*active_document;
 VERIFY(doc.origin().is_same_origin(url.origin()));
#ifdef NATIVE_INNER_HTML_CANDIDATE
 if(response_csp)doc.policy_container()->csp_list = *response_csp;
#endif
 https_document=true;page_id=0;script_trial=image_trial=0;scroll_y=0;address_focused=select_all=false;
 __builtin_strcpy(address_text,encoded.characters());__builtin_strcpy(committed_url,address_text);
 install_site_check(doc);
 NativeCSS::install_ua(doc,"html,body,div,p,h1,h2,h3,h4,h5,h6,form,input,button,ul,ol,li,section,main,header,footer,nav,dl,dt,dd,pre,blockquote{display:block;}head,title,script,style,link,meta{display:none;}img{display:block;}span,a,b,i,strong,em{display:inline;}table{display:table;}caption{display:table-caption;}colgroup{display:table-column-group;}col{display:table-column;}thead{display:table-header-group;}tbody{display:table-row-group;}tfoot{display:table-footer-group;}tr{display:table-row;}td,th{display:table-cell;}body{margin:12px;color:#23374f;font-size:16px;}"sv);
 NativeScripts::begin(doc);if(auto error=NativeHTML::try_parse(doc,html,false)){show_page_error(url,error);return;}
 bool parser_pending=NativeHTML::pending(doc);
 auto collect_inline_css=[&](Web::DOM::Document& target){
  size_t inline_css_bytes=0;
  target.for_each_in_inclusive_subtree_of_type<Web::DOM::Element>([&](auto& element){
   if(element.local_name()=="style"sv){
    auto text=element.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
    auto length=text.bytes_as_string_view().length();
    if(!NativeCSSLimits::admits_inline_stylesheet_text(inline_css_bytes,length)){NativePage::fail("Inline CSS exceeds the native page limit");return Web::TraversalDecision::Break;}
    inline_css_bytes+=length;
   }
   return Web::TraversalDecision::Continue;
  });
  if(target.url().serialize().to_byte_string().contains("large-rule-sheet"sv)){
   size_t upstream_rules=0;
   for(auto const& entry:target.style_sheets().sheets())upstream_rules+=entry->rules().length();
   printf("SITE|INLINE-CSS-TRACE|bytes=%zu|sheets=%zu|rules=%zu\n",inline_css_bytes,target.style_sheets().length(),upstream_rules);
  }
  if(!NativePage::failure)NativeCSS::install(target,""sv);
 };
 if(!parser_pending)collect_inline_css(doc);
 if(NativePage::failure){auto error=NativePage::failure;show_page_error(url,error);return;}
#ifdef LADYBIRD_MOBILE_WINDOW
 doc.navigable()->set_viewport_size({360.f,page_content_height()});
#else
 doc.navigable()->set_viewport_size({696,346});
#endif
 if(!parser_pending)NativeScripts::parser_finished(doc);
 if(!NativeScripts::active(doc))return;
 status_text=parser_pending?"Parsing page - loading resources":"HTTPS page ready - loading external resources";++generation;
 printf("NHTTPS|PAGE|url=%s|generation=%u\n",address_text,generation);doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);if(NativePage::failure){auto error=NativePage::failure;show_page_error(url,error);return;}render(100,scroll_y);
 if(parser_pending){
  auto expected_generation=generation;
  NativeHTML::after_parse(doc,[document=GC::Ref{doc},url,expected_generation,collect_inline_css](char const* error){
   // History traversal can restore a fully parsed Document without recreating
   // the native script-worker session. Generation alone identifies whether
   // this completion still belongs to the visible navigation; don't skip its
   // CSS quota, layout, or safe page-error handling when scripts are inactive.
   if(NativePaint::generation!=expected_generation)return;
   if(error){show_page_error(url,error);return;}
   collect_inline_css(*document);
   if(NativePage::failure){show_page_error(url,NativePage::failure);return;}
   NativePaint::status_text="HTTPS page ready - loading external resources";
   printf("PARSER|PAGE-UPDATED|generation=%u\\n",expected_generation);
   NativePaint::request_redraw();
  });
 }
}
static void show_page_error(URL::URL const& url,char const* reason){
 // Retire failed Window before balancing resource failures. Error HTML contains
 // no interpolated URL or server text and cannot execute scripts.
 printf("SITE|PAGE-ERROR|reason=%s|url=%s\n",reason,url.serialize().to_byte_string().characters());
 install_https("<!doctype html><html><head><title>Page unavailable</title></head><body><h1>Page unavailable</h1><p>This page could not be displayed by this browser build.</p><p>Use Reload to try again, Back to return, or enter another address.</p></body></html>"sv,url);
 showing_error=true;resources_loading=false;status_text=reason;render(100,0);
}
static void finish_navigation(char const* url,NavKind mode,int target,float leaving){
 float wanted=0;bool ok=false;
 if(mode==NavKind::Traverse){auto entry=history.get(target);VERIFY(entry);wanted=target==history.index()?NativeHistory::safe_scroll(leaving):entry->scroll;ok=history.traverse(target,url,leaving);}
 else if(mode==NavKind::Replace){wanted=leaving;ok=history.replace(url,leaving);}
 else{ok=history.push(url,leaving);}
 VERIFY(ok);pending_kind=NavKind::None;pending_target=-1;retry_kind=NavKind::Replace;retry_target=-1;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 auto upstream_step=NativeWindow::current_history_step();
 if(upstream_step>=0&&!upstream_document_commit_pending){upstream_history_record(upstream_step,history.index(),NativeWindow::current_history_api_index(),mode);last_upstream_scroll_step=upstream_step;}
#endif
 __builtin_strcpy(retry_url,url);__builtin_strcpy(committed_url,url);__builtin_strcpy(address_text,url);
 begin_scroll_restore(wanted);scroll_y=scroll_restore.resolve(0,maximum_scroll,false);
 printf("HISTORY|COMMIT|kind=%s|index=%d|count=%zu|wanted=%.0f|scroll=%.0f|url=%s\n",mode==NavKind::Traverse?"traverse":mode==NavKind::Replace?"replace":"push",history.index(),history.size(),wanted,scroll_y,url);
 render(100,scroll_y);
}
static bool is_supported_document_mime(Web::MimeSniff::MimeType const& type){
 auto essence=type.essence().bytes_as_string_view();
 return essence=="text/html"sv||essence=="application/xhtml+xml"sv||essence=="application/xml"sv||essence=="text/xml"sv||(essence.length()>=4&&essence.substring_view(essence.length()-4)=="+xml"sv);
}
extern "C" void native_worker_browser_navigation_started() __attribute__((weak));
static void open_https(URL::URL url,NavKind mode=NavKind::Push,int target=-1,StringView method="GET"sv,ByteString request_headers={},ReadonlyBytes request_body={}){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 // The native browser's synthetic start page is not a fetchable upstream
 // document. Replace its unpopulated initial session-history entry with the
 // first real web navigation so Back never asks upstream to reload a page the
 // native shell cannot recreate.
 if(mode==NavKind::Push&&history.size()==1&&history.index()==0&&!NativeWindow::current_history_entry_ever_populated()){
  mode=NavKind::Replace;target=-1;
  printf("HISTORY|INITIAL-ENTRY-REPLACED\n");
 }
#endif
 cancel_scroll_restore();pending_kind=mode;pending_target=target;retry_kind=mode;retry_target=target;
 resources_loading=false;auto requested=url.serialize().to_byte_string();__builtin_strcpy(retry_url,requested.characters());
 __builtin_strcpy(address_text,requested.characters());auto request=++navigation_request;navigation_job=0;
 // Retire outstanding transfers for the page the user is leaving. An active
 // slow asset must not keep the only transport lane from loading the new page.
 NativeHTTPS::cancel_all();
 status_text="Loading HTTPS - current page remains usable";printf("NHTTPS|LOADING|id=%u\n",request);navigation_starting=true;render(100,scroll_y);navigation_starting=false;
 if(native_worker_browser_navigation_started)native_worker_browser_navigation_started();
 auto ticket=NativeHTTPS::fetch_navigation(move(url),NativeHTTPS::MAX_DOCUMENT_RESPONSE_BYTES,GC::create_function(active_document->heap(),[request,mode,target](bool ok,URL::URL const& final,HTTP::HeaderList const& headers,ReadonlyBytes bytes,unsigned status){
  if(request!=navigation_request){printf("NHTTPS|STALE-NAVIGATION-SUPPRESSED\n");return;}
  navigation_job=0;auto mime=headers.get("Content-Type"sv);
  auto type=mime.has_value()?Web::MimeSniff::MimeType::parse(*mime):Optional<Web::MimeSniff::MimeType>{};
  auto html=String::from_utf8(bytes);
  if(!ok||!type.has_value()||!is_supported_document_mime(*type)||html.is_error()){
   pending_kind=NavKind::None;pending_target=-1;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
   upstream_navigation_pending=false;
#endif
   status_text="Page failed - Back, Reload and address remain available";printf("NHTTPS|NAVIGATION-FAILED\n");render(100,scroll_y);return;
  }
  auto leaving=scroll_y;
#ifdef LADYBIRD_SITE_UPSTREAM_HISTORY
  auto navigation_source=NativeWindow::current_document();
  if(!navigation_source)navigation_source=active_document.ptr();
  auto response=Web::Fetch::Infrastructure::Response::create(navigation_source->realm().vm());
  response->set_url_list({final});response->set_header_list(HTTP::HeaderList::create(headers.headers()));
#ifdef NATIVE_INNER_HTML_CANDIDATE
  auto response_csp=Web::ContentSecurityPolicy::Policy::parse_a_responses_content_security_policies(navigation_source->heap(),response);
  auto response_url=final.serialize().to_byte_string();
  NativeWindow::expect_response_policy(response_url.characters(),response_csp);
#endif
  response->set_status(status);response->set_body(Web::Fetch::Infrastructure::byte_sequence_as_body(navigation_source->realm(),bytes));
  auto navigable=navigation_source->navigable();VERIFY(navigable && navigable->traversable_navigable());
  upstream_navigation_pending=true;
  upstream_navigation_leaving_scroll=leaving;
  auto history_handling=(mode==NavKind::Replace||mode==NavKind::Traverse)?Web::Bindings::NavigationHistoryBehavior::Replace:Web::Bindings::NavigationHistoryBehavior::Auto;
  auto navigation=navigable->navigate({.url=final,.source_document=*navigation_source,.response=response,.history_handling=history_handling,.user_involvement=Web::HTML::UserNavigationInvolvement::BrowserUI});
  if(navigation.is_error()){upstream_navigation_pending=false;pending_kind=NavKind::None;pending_target=-1;status_text="Page could not be committed by the native navigation pipeline";printf("NHTTPS|UPSTREAM-NAVIGATION-REJECTED\n");render(100,scroll_y);return;}
  printf("NHTTPS|UPSTREAM-NAVIGATION-QUEUED|ongoing=%u|ready=%u|url=%s\n",navigable->ongoing_navigation().has<String>()?1:0,navigable->has_session_history_entry_and_ready_for_navigation()?1:0,final.serialize().to_byte_string().characters());
#else
#ifdef NATIVE_INNER_HTML_CANDIDATE
  auto response=Web::Fetch::Infrastructure::Response::create(active_document->realm().vm());
  response->set_url_list({final});response->set_header_list(HTTP::HeaderList::create(headers.headers()));
  auto response_csp=Web::ContentSecurityPolicy::Policy::parse_a_responses_content_security_policies(active_document->heap(),response);
  install_https(html.release_value(),final,response_csp);
#else
  install_https(html.release_value(),final);
#endif
#endif
#ifndef LADYBIRD_SITE_UPSTREAM_HISTORY
  finish_navigation(final.serialize().to_byte_string().characters(),mode,target,leaving);
#endif
 }),{},method,move(request_headers),request_body);
 if(request==navigation_request)navigation_job=ticket;else NativeHTTPS::cancel(ticket);
}
static void stop_loading(){cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 upstream_navigation_pending=false;
#endif
 resources_loading=false;++navigation_request;navigation_job=0;NativeHTTPS::cancel_all();
 address_focused=select_all=address_redraw_pending=false;
 __builtin_strcpy(address_text,https_document?committed_url:page_url(page_id));
 status_text="Stopped - current page kept";printf("NHTTPS|STOPPED\n");render(100,scroll_y);}
static void reload(){auto entry=history.current();if(!entry)return;char location[2048];__builtin_strcpy(location,retry_url[0]?retry_url:entry->url);auto mode=retry_kind==NavKind::Traverse&&history.get(retry_target)?NavKind::Traverse:!__builtin_strcmp(location,entry->url)?NavKind::Replace:NavKind::Push;open_location(location,mode,retry_target);}
static bool adopt_committed_document(){
 auto committed=NativeWindow::current_document();
 if(!committed || committed.ptr()==active_document.ptr())return false;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 // Failed upstream traversals install an internal about:error document so
 // Ladybird can expose its normal retry UI. The native host keeps the last
 // committed page visible instead; do not retire that page or attach native
 // workers to Ladybird's internal error document on the next UI pump.
 if(committed->url().serialize()=="about:error"sv){
  upstream_error_document_active=true;
  return false;
 }
#endif
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 upstream_error_document_active=false;
 // Preserve the outgoing viewport under its upstream session-history step.
 // A new document may already have installed a deferred restore (for Reload
 // or traversal). Its initial zero offset is not the outgoing page's scroll
 // position; preserve the saved entry until the new layout can apply it.
 if(!scroll_restore.active()){
  remember_upstream_scroll(last_upstream_scroll_step,scroll_y);
  history.remember(scroll_y);
 }
 upstream_skip_scroll_save=true;
#endif
 auto encoded=committed->url().serialize().to_byte_string();
 if(encoded.length()>=sizeof(address_text)){status_text="Committed page address exceeds the native limit";return false;}
 NativePage::clear();
 NativeScripts::retire();
 NativeResources::retire();
 retire_form_focus();active_document=*committed;
 install_site_check(*committed);
 NativeCSS::install_ua(*committed,"html,body,div,p,h1,h2,h3,h4,h5,h6,form,input,button,ul,ol,li,section,main,header,footer,nav,dl,dt,dd,pre,blockquote{display:block;}head,title,script,style,link,meta{display:none;}img{display:block;}span,a,b,i,strong,em{display:inline;}table{display:table;}caption{display:table-caption;}colgroup{display:table-column-group;}col{display:table-column;}thead{display:table-header-group;}tbody{display:table-row-group;}tfoot{display:table-footer-group;}tr{display:table-row;}td,th{display:table-cell;}body{margin:12px;color:#23374f;font-size:16px;}"sv);
 NativeScripts::begin(*committed);
 NativeResources::start(*committed);
 printf("BROWSER|DOCUMENT-HOST-ATTACHED|scripts=1|resources=1\n");
 auto ready_state=committed->ready_state();
 printf("BROWSER|DOCUMENT-STATE|ready=%.*s|scripts=%u|document-element=%u|body=%u\n",static_cast<int>(ready_state.length()),ready_state.characters_without_null_termination(),committed->ready_to_run_scripts(),committed->document_element()!=nullptr,committed->body()!=nullptr);
 commands.clear();hits.clear();controls.clear();pointer_hits.clear();mouse_down_href={};mouse_down_target=nullptr;mouse_down_element=nullptr;pointer_buttons=0;
 __builtin_memcpy(address_text,encoded.characters(),encoded.length());address_text[encoded.length()]=0;
 __builtin_strcpy(committed_url,address_text);retry_url[0]=0;retry_kind=NavKind::None;retry_target=-1;
 https_document=committed->url().scheme()=="https"sv;showing_error=false;resources_loading=https_document;
 navigation_job=0;page_id=0;scroll_y=0;maximum_scroll=0;address_focused=select_all=false;
 committed->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 // The parser may call PageClient::request_frame() before this document is
 // committed to its navigable. Make the committed document's first rendering
 // opportunity explicit so observer steps and other rendering algorithms run.
 committed->page().client().request_frame();
 status_text="Page navigation committed";
 printf("BROWSER|NAVIGATION-COMMITTED|url=%s\n",address_text);
#ifdef LADYBIRD_SITE_UPSTREAM_HISTORY
 if(upstream_navigation_pending){
  upstream_navigation_pending=false;
  upstream_document_commit_pending=true;
  printf("NHTTPS|PAGE|url=%s|generation=%u\n",address_text,++generation);
  finish_navigation(address_text,pending_kind,pending_target,upstream_navigation_leaving_scroll);
 } else
#endif
  render(100,scroll_y);
#ifdef LADYBIRD_SITE_UPSTREAM_HISTORY
 // The upstream parser can still be streaming after the Window commits its
 // Document. Collect its inline styles only at EOF, once <style> text exists,
 // and report bounded-profile failures through the recoverable browser page.
 if(https_document&&NativeHTML::pending(*committed)){
  auto expected_generation=generation;
  auto expected_url=committed->url();
  NativeHTML::after_parse(*committed,[document=GC::Ref{*committed},expected_generation,expected_url](char const* error){
   if(NativePaint::generation!=expected_generation||NativeWindow::current_document().ptr()!=document.ptr())return;
   if(error){show_page_error(expected_url,error);return;}
   size_t inline_css_bytes=0;
   document->for_each_in_inclusive_subtree_of_type<Web::DOM::Element>([&](auto& element){
    if(element.local_name()=="style"sv){
     auto text=element.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
     if(!NativeCSSLimits::admits_inline_stylesheet_text(inline_css_bytes,text.bytes_as_string_view().length())){
      NativePage::fail("Inline CSS exceeds the native page limit");
      return Web::TraversalDecision::Break;
     }
     inline_css_bytes+=text.bytes_as_string_view().length();
    }
    return Web::TraversalDecision::Continue;
   });
   // Inline styles are owned by upstream HTMLStyleElement now. Keep the
   // compatibility sheet empty and query the document's stylesheet list so
   // each rule enters cascade exactly once.
   if(!NativePage::failure)NativeCSS::install(*document,""sv);
   if(NativePage::failure){show_page_error(expected_url,NativePage::failure);return;}
   NativePaint::status_text="HTTPS page ready - loading external resources";
   printf("PARSER|PAGE-UPDATED|generation=%u\\n",expected_generation);
   NativePaint::request_redraw();
  });
 }
#endif
 return true;
}
static void sync_upstream_location(){
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(upstream_error_document_active)return;
 // History API operations and same-document traversal can change Ladybird's
 // active step without replacing the Document. Preserve/restores each viewport
 // by upstream step; keep the table bounded for long-lived tabs.
 auto step=NativeWindow::current_history_step();
 if(step>=0&&last_upstream_scroll_step<0){last_upstream_scroll_step=step;remember_upstream_scroll(step,scroll_y);}
 else if(step>=0&&step!=last_upstream_scroll_step){
  if(!upstream_document_commit_pending&&!upstream_skip_scroll_save)remember_upstream_scroll(last_upstream_scroll_step,scroll_y);
  int target=-1;
  auto actual_url=active_document?active_document->url().serialize().to_byte_string():ByteString{};
  if(upstream_document_commit_pending&&history.current()&&!__builtin_strcmp(history.current()->url,actual_url.characters())){
   upstream_history_record(step,history.index(),NativeWindow::current_history_api_index(),NavKind::Replace);
   last_upstream_scroll_step=step;upstream_document_commit_pending=false;upstream_skip_scroll_save=false;
   printf("HISTORY|UPSTREAM-STEP-ALIASED|step=%d|index=%d|url=%s\n",step,history.index(),actual_url.characters());
  }else if(upstream_history_for_step(step,target)&&history.get(target)){
   auto wanted=history.get(target)->scroll;
   auto leaving=upstream_skip_scroll_save&&history.current()?history.current()->scroll:scroll_y;
   VERIFY(history.traverse(target,actual_url.characters(),leaving));
   upstream_skip_scroll_save=false;
   upstream_traversal_pending=false;
   if(NativeWindow::current_history_auto_scroll_restoration()){
    begin_scroll_restore(wanted);scroll_y=scroll_restore.resolve(0,maximum_scroll,false);
   }else{
    cancel_scroll_restore();scroll_y=0;
   }
   last_upstream_scroll_step=step;
   printf("HISTORY|COMMIT|kind=traverse|index=%d|count=%zu|wanted=%.0f|scroll=%.0f|url=%s\n",history.index(),history.size(),wanted,scroll_y,actual_url.characters());
   printf("HISTORY|RESTORE-MODE|mode=%s|step=%d\n",NativeWindow::current_history_auto_scroll_restoration()?"auto":"manual",step);
  }else{
   auto leaving=scroll_y;
   int previous_api_index=-1;
   auto current=history.current();
   bool same_url=current&&!__builtin_strcmp(current->url,actual_url.characters());
   bool mapped_api_index=upstream_api_index_for_native_index(history.index(),previous_api_index);
   auto current_api_index=NativeWindow::current_history_api_index();
   bool already_committed=same_url&&mapped_api_index&&previous_api_index==current_api_index;
   printf("HISTORY|UPSTREAM-STEP|step=%d|same-url=%u|mapped-api=%u|previous-api=%d|current-api=%d|index=%d\n",step,same_url?1u:0u,mapped_api_index?1u:0u,previous_api_index,current_api_index,history.index());
   if(already_committed){
    upstream_history_record(step,history.index(),current_api_index,NavKind::Replace);
    printf("HISTORY|UPSTREAM-STEP-ALIASED|step=%d|index=%d|url=%s\n",step,history.index(),actual_url.characters());
   }else{
    VERIFY(history.push(actual_url.characters(),leaving));
    upstream_history_record(step,history.index(),current_api_index,NavKind::Push);
    scroll_y=0;scroll_restore.cancel();
    upstream_skip_scroll_save=false;
    printf("HISTORY|COMMIT|kind=push|index=%d|count=%zu|wanted=0|scroll=0|url=%s\n",history.index(),history.size(),actual_url.characters());
   }
   last_upstream_scroll_step=step;
  }
  remember_upstream_scroll(step,scroll_y);
  __builtin_strcpy(address_text,actual_url.characters());__builtin_strcpy(committed_url,address_text);__builtin_strcpy(retry_url,address_text);
  status_text="Session history traversal committed";render(100,scroll_y);
  auto queued_delta=upstream_traversal_queued_delta;upstream_traversal_queued_delta=0;
  if(queued_delta)traverse_history(queued_delta);
 }
 // Do not let the URL mirror race address-bar editing. The upstream document
 // remains on its old URL while a user types a destination; syncing then
 // would overwrite each keystroke with the current page URL.
 if(address_focused||upstream_navigation_pending||pending_kind!=NavKind::None||navigation_job||NativeHTTPS::pending()||!active_document)return;
 auto serialized=active_document->url().serialize().to_byte_string();
 if(serialized.length()>=sizeof(address_text))return;
 auto api_index=NativeWindow::current_history_api_index();
 if(!__builtin_strcmp(address_text,serialized.characters()))return;
 __builtin_memcpy(address_text,serialized.characters(),serialized.length());address_text[serialized.length()]=0;
 __builtin_strcpy(committed_url,address_text);__builtin_strcpy(retry_url,address_text);
 if(history.current())history.replace(address_text,scroll_y);
 upstream_history_record(step,history.index(),api_index,NavKind::Replace);
 status_text="Session history location updated";
 printf("HISTORY|URL-SYNC|url=%s\n",address_text);render(100,scroll_y);
#endif
}
static void open_location(char const* location,NavKind mode,int target){
 auto parsed=URL::Parser::basic_parse(StringView{location,__builtin_strlen(location)});if(parsed.has_value()&&NativeHTTPS::allowed(*parsed)){open_https(parsed.release_value(),mode,target);return;}
 if(!__builtin_strcmp(location,page_url(0)))load_page(0,mode==NavKind::Push,mode,target);
 else if(!__builtin_strcmp(location,page_url(1)))load_page(1,mode==NavKind::Push,mode,target);
 else{status_text="Only public HTTPS on port 443 is available";printf("BROWSER|BLOCKED|unsupported-or-non-HTTPS-address\n");render(100,scroll_y);}
}
static void navigate(){char location[2048];__builtin_strcpy(location,address_text);
#ifdef LADYBIRD_MOBILE_WINDOW
 address_focused=select_all=false;address_redraw_pending=false;
#endif
 open_location(location,NavKind::Push);
}
static bool finish_pointer_click(float x,float client_y,float page_y){
 auto down=move(mouse_down_element);mouse_down_element=nullptr;auto href=move(mouse_down_href);mouse_down_href={};auto hit=click_hit_at(x,page_y);auto* up=hit.element;
 if(down&&down->id().has_value()&&down->id()->bytes_as_string_view().ends_with("-label"sv))printf("LABEL|CLICK-TARGET|down=%.*s|up=%.*s\n",int(down->id()->bytes_as_string_view().length()),down->id()->bytes_as_string_view().characters_without_null_termination(),up&&up->id().has_value()?int(up->id()->bytes_as_string_view().length()):0,up&&up->id().has_value()?up->id()->bytes_as_string_view().characters_without_null_termination():"");
 if(mouse_control_click_dispatched){mouse_control_click_dispatched=false;return true;}
 if(up)dispatch_mouse(*up,"mouseup"_fly_string,x,client_y,x,page_y,0);
 if(!down||up!=down.ptr())return false;
 auto is_label=down->local_name()=="label"_fly_string;
 auto label_for=is_label?down->attribute(Web::HTML::AttributeNames::for_):Optional<String>{};
 GC::Ptr<Web::DOM::Element> labeled_control;
 if(label_for.has_value()&&active_document)labeled_control=active_document->element_by_id().get(FlyString{*label_for},*active_document);
 auto* labeled_input=labeled_control?as_if<Web::HTML::HTMLInputElement>(*labeled_control):nullptr;
 bool label_checked_before=labeled_input&&first_is_one_of(labeled_input->type_state(),Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox,Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton)?labeled_input->checked():false;
 auto uncanceled=dispatch_mouse(*down,"click"_fly_string,x,client_y,x,page_y,0);
 if(uncanceled&&labeled_input&&first_is_one_of(labeled_input->type_state(),Web::HTML::HTMLInputElement::TypeAttributeState::Checkbox,Web::HTML::HTMLInputElement::TypeAttributeState::RadioButton)&&labeled_input->checked()==label_checked_before){printf("LABEL|NATIVE-FORWARD|control=%s\n",labeled_input->id().has_value()?labeled_input->id()->bytes_as_string_view().characters_without_null_termination():"");dispatch_mouse(*labeled_input,"click"_fly_string,x,client_y,x,page_y,0);}
 if(!uncanceled||href.is_empty()||hit.href!=href||!down->is_connected()||&down->document()!=active_document.ptr())return true;
 if(click_hit_at(x,page_y).href!=href)return true;
 auto view=href.bytes_as_string_view();if(view.length()>=sizeof(address_text)){status_text="Link address exceeds the navigation limit";printf("NHTTPS|LINK-REJECTED|too-long\n");render(100,scroll_y);return true;}
 __builtin_memcpy(address_text,view.characters_without_null_termination(),view.length());address_text[view.length()]=0;navigate();return true;
}
void navigate_form(char const* address){
 if(!address){status_text="Form navigation denied: invalid address";printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;}
 size_t length=0;
 while(length<sizeof(address_text)&&address[length])++length;
 if(length==0||length>=sizeof(address_text)){
  status_text="Form navigation denied: address exceeds the native limit";
  printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;
 }
 auto target=URL::Parser::basic_parse(StringView{address,length});
 if(!target.has_value()||!NativeHTTPS::allowed(*target)){
  status_text="Form navigation denied: only public HTTPS on port 443 is available";
  printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;
 }
 auto serialized=target->serialize().to_byte_string();
 __builtin_memcpy(address_text,serialized.characters(),serialized.length());
 address_text[serialized.length()]=0;
 open_https(target.release_value(),NavKind::Push);
}
void navigate_form_post(char const* address,unsigned char const* body,size_t body_length){
 if(body_length>16384||(!body&&body_length)){status_text="Form POST denied: body exceeds 16 KiB";printf("FORM-NAVIGATION-BLOCKED|body-limit\n");render(100,scroll_y);return;}
 if(!address){status_text="Form POST denied: invalid address";printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;}
 size_t length=0;while(length<sizeof(address_text)&&address[length])++length;
 if(length==0||length>=sizeof(address_text)){status_text="Form POST denied: invalid address";printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;}
 auto target=URL::Parser::basic_parse(StringView{address,length});
 if(!target.has_value()||!NativeHTTPS::allowed(*target)){status_text="Form POST denied: only public HTTPS on port 443 is available";printf("FORM-NAVIGATION-BLOCKED|destination\n");render(100,scroll_y);return;}
 auto serialized=target->serialize().to_byte_string();
 __builtin_memcpy(address_text,serialized.characters(),serialized.length());address_text[serialized.length()]=0;
 ByteString headers("Content-Type: application/x-www-form-urlencoded\r\n"sv);
 auto bytes=body_length?ReadonlyBytes{body,body_length}:ReadonlyBytes{};
 open_https(target.release_value(),NavKind::Push,-1,"POST"sv,move(headers),bytes);
}
static void traverse_history(int delta){
 if(delta<0&&pending_kind==NavKind::Push){stop_loading();printf("HISTORY|PENDING-PUSH-CANCELED\n");return;}
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(upstream_traversal_pending){
  upstream_traversal_queued_delta+=delta;
  status_text="Applying queued session history traversal";
  printf("HISTORY|UPSTREAM-DELTA-QUEUED|delta=%d|queued=%d\n",delta,upstream_traversal_queued_delta);render(100,scroll_y);return;
 }
 int upstream_target=history.index()+delta;
 auto upstream_entry=history.get(upstream_target);
 if(!upstream_error_document_active&&active_native_entry_has_upstream_step()&&upstream_entry&&NativeWindow::traverse_to_url(upstream_entry->url,delta)){
  auto target=upstream_target;
  if(auto entry=history.get(target)){retry_kind=NavKind::Traverse;retry_target=target;__builtin_strcpy(retry_url,entry->url);}
  upstream_traversal_pending=true;
  // Keep the concrete retry target from above: if Ladybird reports an
  // internal about:error document, Reload must retry this traversal rather
  // than append the failed destination as a new history entry.
  cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;
  status_text="Traversing upstream session history";
  printf("HISTORY|UPSTREAM-DELTA-REQUEST|direction=%d\n",delta);render(100,scroll_y);return;
 }
#endif
 int target=(pending_kind==NavKind::Traverse?pending_target:history.index())+delta;auto entry=history.get(target);
 if(!entry){status_text=delta<0?"No earlier page in this tab":"No later page in this tab";printf("HISTORY|BOUNDARY|direction=%d\n",delta);render(100,scroll_y);return;}
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(active_native_entry_has_upstream_step()&&NativeWindow::traverse_to_url(entry->url,delta)){
  auto leaving=scroll_y;auto wanted=entry->scroll;
  VERIFY(history.traverse(target,entry->url,leaving));
  pending_kind=NavKind::None;pending_target=-1;retry_kind=NavKind::Traverse;retry_target=target;
  __builtin_strcpy(address_text,entry->url);__builtin_strcpy(retry_url,entry->url);
  begin_scroll_restore(wanted);scroll_y=scroll_restore.resolve(0,maximum_scroll,false);
  status_text="Restoring session history";
  printf("HISTORY|UPSTREAM-REQUEST|target=%d|direction=%d|scroll=%.0f\n",target,delta,wanted);
  render(100,scroll_y);return;
 }
#endif
 char location[2048];__builtin_strcpy(location,entry->url);printf("HISTORY|REQUEST|target=%d|direction=%d\n",target,delta);open_location(location,NavKind::Traverse,target);
}
static void back(){traverse_history(-1);printf("BROWSER|BACK\n");}
static void forward(){traverse_history(1);printf("BROWSER|FORWARD\n");}
static char ascii(unsigned code,bool shifted){
 const char* row=nullptr;unsigned at=0;
 if(code>=16&&code<=25){row="qwertyuiop";at=code-16;}else if(code>=30&&code<=38){row="asdfghjkl";at=code-30;}else if(code>=44&&code<=50){row="zxcvbnm";at=code-44;}
 if(row){char c=row[at];return shifted?c-32:c;}
 if(code>=2&&code<=11)return (shifted?"!@#$%^&*()":"1234567890")[code-2];
 switch(code){case 12:return shifted?'_':'-';case 13:return shifted?'+':'=';case 26:return shifted?'{':'[';case 27:return shifted?'}':']';case 39:return shifted?':':';';case 51:return shifted?'<':',';case 52:return shifted?'>':'.';case 53:return shifted?'?':'/';case 57:return ' ';default:return 0;}
}
#include "styles.inc"
#include "forms.inc"
#include "window.inc"
void input(unsigned kind,int a,int b,int flags){
 if(!active_document)return;
 if(kind==2)printf("BROWSER|INPUT-BUTTON|a=%d|b=%d|flags=%d|pointer=%d,%d|buttons=%u\n",a,b,flags,pointer_x,pointer_y,pointer_buttons);
#ifdef LADYBIRD_MOBILE_WINDOW
 if(kind==1){auto old_x=pointer_x,old_y=pointer_y;pointer_x=a/3;pointer_y=b/3;if(open_select){request_redraw();return;}if(pointer_buttons)position_text_selection_from_pointer(true);if(pointer_y>=mobile_toolbar_height){float cx=pointer_x;float cy=pointer_y-mobile_toolbar_height;dispatch_pointer_at(cx,cy,cy+scroll_y,cx-old_x,cy-(old_y-mobile_toolbar_height),pointer_buttons);if(pointer_buttons&&range_drag_target)update_range_from_pointer();}return;}
 if(kind==5){dispatch_pointer_cancel(pointer_x,pointer_y-mobile_toolbar_height,pointer_y-mobile_toolbar_height+scroll_y);mouse_down_target=nullptr;mouse_down_element=nullptr;mouse_down_href={};mouse_control_click_dispatched=false;select_popup_press_consumed=false;open_select=nullptr;pointer_buttons=0;address_focused=select_all=false;if(!page_id)focus_control(nullptr);request_redraw();return;}
 if(kind==2){float x=pointer_x,y=pointer_y;
  if(select_popup_press_consumed&&!a){select_popup_press_consumed=false;return;}
  if(open_select&&a){float cx=x,cy=y-mobile_toolbar_height;auto options=open_select->list_of_options();auto rows=min(select_popup_rows,options.size()-min(select_popup_first,options.size()));if(cx>=select_popup_x&&cx<select_popup_x+select_popup_width&&cy>=select_popup_y&&cy<select_popup_y+rows*25.f){auto row=static_cast<size_t>((cy-select_popup_y)/25.f);choose_select_popup_option(select_popup_first+row);return;}open_select=nullptr;refresh_forms();}
  if(!a){auto cx=x,cy=y-mobile_toolbar_height,page_y=cy+scroll_y;if(y>=mobile_toolbar_height||pointer_capture_target)dispatch_pointer_up(cx,cy,page_y);Web::DOM::Element* target=nullptr;for(auto const& hit:controls){bool matches=page_hit_contains(x,y-mobile_toolbar_height+scroll_y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed);if(hit.id=="position-fixed-button"sv)printf("BROWSER|FIXED-HIT|phase=up|x=%.1f|client_y=%.1f|page_y=%.1f|scroll=%.1f|fixed=%u|match=%u\n",x,y-mobile_toolbar_height,y-mobile_toolbar_height+scroll_y,scroll_y,hit.viewport_fixed,matches);if(matches)target=hit.target.ptr();}if(mouse_down_target&&mouse_down_target->id().has_value()&&*mouse_down_target->id()=="position-fixed-button"sv)printf("BROWSER|FIXED-RELEASE|same=%u|connected=%u\n",target==mouse_down_target.ptr(),mouse_down_target->is_connected());release_control(target);finish_pointer_click(x,y-mobile_toolbar_height,y-mobile_toolbar_height+scroll_y);return;}
  if(y<mobile_toolbar_height){
   if(x<41){back();return;}
   if(x<81){forward();return;}
   if(x<130){reload();return;}
   if(x>=309){stop_loading();return;}
   mobile_keyboard_dismissed=false;address_redraw_pending=true;address_focused=select_all=true;printf("BROWSER|ADDRESS-FOCUS\n");return;
  }
  address_focused=select_all=false;mouse_down_href={};mouse_down_element=nullptr;mouse_control_click_dispatched=false;if(y>=mobile_toolbar_height){auto cx=x,cy=y-mobile_toolbar_height,page_y=cy+scroll_y;dispatch_pointer_down(cx,cy,page_y);}
  Web::DOM::Element* control_target=nullptr;for(auto const& hit:controls){bool matches=page_hit_contains(x,y-mobile_toolbar_height+scroll_y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed);if(hit.id=="position-fixed-button"sv)printf("BROWSER|FIXED-HIT|phase=down|x=%.1f|client_y=%.1f|page_y=%.1f|scroll=%.1f|fixed=%u|match=%u\n",x,y-mobile_toolbar_height,y-mobile_toolbar_height+scroll_y,scroll_y,hit.viewport_fixed,matches);if(matches)control_target=hit.target.ptr();}if(control_target){if(is<Web::HTML::HTMLInputElement>(*control_target)||is<Web::HTML::HTMLTextAreaElement>(*control_target))mobile_keyboard_dismissed=false;press_control(*control_target);return;}
  {auto client_y=y-mobile_toolbar_height,page_y=client_y+scroll_y;auto hit=click_hit_at(x,page_y);if(hit.element){mouse_down_element=hit.element;mouse_down_href=move(hit.href);dispatch_mouse(*hit.element,"mousedown"_fly_string,x,client_y,x,page_y,pointer_buttons);}}
  request_redraw();return;
 }
 if(kind==4){if(open_select){auto options=open_select->list_of_options();auto rows=min(select_popup_rows,options.size());if(a>0&&select_popup_first) --select_popup_first;else if(a<0&&select_popup_first+rows<options.size())++select_popup_first;request_redraw();return;}auto client_x=b/3.f,client_y=flags/3.f-mobile_toolbar_height;if(client_y<0||client_y>=mobile_height-mobile_toolbar_height)return;pointer_x=b/3.f;pointer_y=flags/3.f;auto delta_y=-a*45.f;if(!dispatch_wheel(client_x,client_y,client_y+scroll_y,delta_y)){printf("BROWSER|WHEEL|canceled=1\n");return;}cancel_scroll_restore();if(!scroll_overflow_ancestor(pointer_target_at(client_x,client_y+scroll_y),delta_y)){scroll_y=max(0.f,min(maximum_scroll,scroll_y+delta_y));synchronize_upstream_viewport_scroll(scroll_y);}update_pointer_boundary(client_x,client_y,client_y+scroll_y);printf("BROWSER|WHEEL|canceled=0|delta_y=%.0f\n",delta_y);printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);input_scroll_redraw_pending=true;request_redraw();return;}
#else
 if(kind==1){auto old_x=pointer_x,old_y=pointer_y;pointer_x=a/2;pointer_y=b/2;printf("BROWSER|POINTER-ACK|x=%d|y=%d\n",pointer_x,pointer_y);if(open_select){request_redraw();return;}if(pointer_buttons)position_text_selection_from_pointer(true);if(pointer_x>=52&&pointer_x<748&&pointer_y>=92&&pointer_y<438){auto cx=pointer_x-52,cy=pointer_y-92;dispatch_pointer_at(cx,cy,cy+scroll_y,cx-(old_x-52),cy-(old_y-92),pointer_buttons);if(pointer_buttons&&range_drag_target)update_range_from_pointer();}request_redraw();return;}
 if(kind==5){dispatch_pointer_cancel(pointer_x-52,pointer_y-92,pointer_y-92+scroll_y);mouse_down_target=nullptr;mouse_down_element=nullptr;mouse_down_href={};mouse_control_click_dispatched=false;select_popup_press_consumed=false;open_select=nullptr;pointer_buttons=0;address_focused=select_all=false;if(!page_id)focus_control(nullptr);return;}
 if(kind==4){auto source_x=b,source_y=flags;if(source_x<52||source_x>=748||source_y<92||source_y>=438)return;auto client_x=source_x/2.f-52,client_y=source_y/2.f-92;pointer_x=source_x/2.f;pointer_y=source_y/2.f;auto delta_y=-a*45.f;if(!dispatch_wheel(client_x,client_y,client_y+scroll_y,delta_y)){printf("BROWSER|WHEEL|canceled=1\n");return;}cancel_scroll_restore();if(!scroll_overflow_ancestor(pointer_target_at(client_x,client_y+scroll_y),delta_y)){scroll_y=max(0.f,min(maximum_scroll,scroll_y+delta_y));synchronize_upstream_viewport_scroll(scroll_y);}update_pointer_boundary(client_x,client_y,client_y+scroll_y);printf("BROWSER|WHEEL|canceled=0|delta_y=%.0f\n",delta_y);printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);input_scroll_redraw_pending=true;request_redraw();return;}
 if(kind==2){float x=pointer_x,y=pointer_y;
  if(select_popup_press_consumed&&!a){select_popup_press_consumed=false;return;}
  if(open_select&&a){float cx=x-52,cy=y-92;auto options=open_select->list_of_options();auto rows=min(select_popup_rows,options.size()-min(select_popup_first,options.size()));if(cx>=select_popup_x&&cx<select_popup_x+select_popup_width&&cy>=select_popup_y&&cy<select_popup_y+rows*25.f){auto row=static_cast<size_t>((cy-select_popup_y)/25.f);choose_select_popup_option(select_popup_first+row);return;}open_select=nullptr;refresh_forms();}
  if(!a){if(x>=52&&x<748&&y>=92&&y<438){auto cx=x-52,cy=y-92,page_y=cy+scroll_y;if(!https_document)printf("BROWSER|LOCAL-POINTER|phase=up|x=%.1f|y=%.1f|page_y=%.1f|scroll=%.1f|target=%u|link=%u\n",cx,cy,page_y,scroll_y,pointer_target_at(cx,page_y)!=nullptr,link_at(cx,page_y)!=nullptr);}auto cx=x-52,cy=y-92,page_y=cy+scroll_y;if((x>=52&&x<748&&y>=92&&y<438)||pointer_capture_target)dispatch_pointer_up(cx,cy,page_y);Web::DOM::Element* target=nullptr;if(!page_id && x>=52&&x<748&&y>=92&&y<438)for(auto const& hit:controls)if(page_hit_contains(x-52,y-92+scroll_y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed))target=hit.target.ptr();release_control(target);finish_pointer_click(x-52,y-92,y-92+scroll_y);return;}
  if(y>=62 && y<91){if(x>=714&&x<764){stop_loading();return;}if(x>=44&&x<87){back();return;}if(x>=87&&x<136){forward();return;}if(x>=136&&x<190){reload();printf("BROWSER|RELOAD\n");return;}if(x>=190&&x<711){address_focused=select_all=true;address_redraw_pending=true;printf("BROWSER|ADDRESS-FOCUS\n");return;}}
  address_focused=select_all=false;mouse_down_href={};mouse_down_element=nullptr;mouse_control_click_dispatched=false;if(x>=52&&x<748&&y>=92&&y<438){auto cx=x-52,cy=y-92,page_y=cy+scroll_y;dispatch_pointer_down(cx,cy,page_y);}
  if(!page_id && x>=52&&x<748&&y>=92&&y<438){Web::DOM::Element* control_target=nullptr;for(auto const& hit:controls)if(page_hit_contains(x-52,y-92+scroll_y,hit.x,hit.y,hit.w,hit.h,hit.viewport_fixed))control_target=hit.target.ptr();if(control_target){press_control(*control_target);return;}}
  if(x>=52&&x<748&&y>=92&&y<438){auto cx=x-52,cy=y-92,page_y=cy+scroll_y;auto hit=click_hit_at(cx,page_y);if(!https_document)printf("BROWSER|LOCAL-POINTER|phase=down|x=%.1f|y=%.1f|page_y=%.1f|scroll=%.1f|target=%u|link=%u\n",cx,cy,page_y,scroll_y,hit.element!=nullptr,!hit.href.is_empty());if(hit.element){mouse_down_element=hit.element;mouse_down_href=move(hit.href);dispatch_mouse(*hit.element,"mousedown"_fly_string,cx,cy,cx,page_y,pointer_buttons);}}
  request_redraw();return;
 }
 if(kind==4){if(open_select){auto options=open_select->list_of_options();auto rows=min(select_popup_rows,options.size());if(a>0&&select_popup_first)--select_popup_first;else if(a<0&&select_popup_first+rows<options.size())++select_popup_first;request_redraw();return;}cancel_scroll_restore();scroll_y=max(0.f,min(maximum_scroll,scroll_y-a*45.f));synchronize_upstream_viewport_scroll(scroll_y);printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);input_scroll_redraw_pending=true;request_redraw();return;}
#endif
 if(kind!=3)return;
 if(address_focused&&b)printf("BROWSER|ADDRESS-KEY|code=%d|shift=%u|control=%u\n",a,flags&1?1:0,flags&2?1:0);
 // Browser shortcuts can navigate or move focus on key-down. Consume the
 // matching key-up too: by then navigation may have destroyed the DOM target
 // that was focused when the key was pressed.
 if(!b&&a==browser_shortcut_keyup){browser_shortcut_keyup=-1;return;}
 // Escape is consumed by the browser while editing the address field. Its
 // matching key-up must not leak to the document after address focus is gone.
 if(!b&&a==1&&address_escape_keyup){address_escape_keyup=false;return;}
 if(address_focused&&b&&a==1)address_escape_keyup=true;
 // Modifier keys are tracked by the input adapter and included in the flags
 // on the following key. Dispatching their standalone press into the current
 // document can outlive the focused node during navigation; browser shortcuts
 // (Ctrl+L, Ctrl+R, Alt+Left/Right) are resolved below before content input.
 // Do not synthesize an isolated DOM key event for a modifier-only transition.
 if(b && (a==29 || a==97 || a==42 || a==54 || a==56 || a==100))return;
 if(b && (((flags&2)&&(a==38||a==19)) || ((flags&4)&&(a==105||a==106))))browser_shortcut_keyup=a;
 if(b && a==62){run_link_regressions(*active_document);return;}
 if(b && a==60){++script_trial;printf("SCRIPT|TRIAL-SELECTED|%u\n",script_trial);return;}
 if(b && a==88){
  __builtin_strcpy(address_text,HTTPS_HOME);
  navigate();return;
 }
 if(b && a==1 && open_select){if(!page_id&&!address_focused&&form_key(a,b,flags))return;open_select=nullptr;refresh_forms();return;}
 if(b && a==1 && !address_focused){
#ifdef LADYBIRD_NATIVE_DIALOGS
  if(NativeDialogs::active_modal(*active_document)){
   browser_shortcut_keyup=a;
   active_document->window()->close_watcher_manager()->process_close_watchers();
   refresh_forms();
   return;
  }
#endif
  stop_loading();return;
 }
 if(b && a==61){++script_trial;load_page(1,false);return;}
 if(b && a==63){script(*active_document,"(()=>{let link=document.getElementById('override');link.addEventListener('load',__fixtureStale);link.addEventListener('error',__fixtureStale);link.href='assets/green.css';return true})()"sv);printf("LINK|NAVIGATION-ARMED\n");load_page(page_id?0:1,true);return;}
 if(b && a==64){run_link_checks(*active_document);return;}
 if(b && a==87){if(flags&1)image_trial=14;else ++image_trial;printf("IMAGE|TRIAL-SELECTED|%u\n",image_trial);return;}
 if(b && a==68){++image_trial;script_trial=0;VERIFY(image_trial<=28);printf("IMAGE|TRIAL-SELECTED|%u\n",image_trial);load_page(0,false);return;}
 if(b && a==67){NativeResources::retirement_probe();load_page(page_id?0:1,true);return;}
 if(b && a==65){script(*active_document,"(setTimeout(__fixtureStale,80),setInterval(__fixtureStale,80),queueMicrotask(__fixtureStale),Promise.resolve().then(__fixtureStale),true)"sv);printf("WINDOW|CLEANUP-ARMED\n");load_page(page_id?0:1,true);return;}
 if(b && a==66){NativeResources::audit(active_document->vm());NativeImages::audit(active_document->vm());NativeScripts::audit();NativeWindow::audit_retired(active_document->vm());return;}
 // Ctrl+Home/Ctrl+End are browser-level document navigation shortcuts. Let
 // them reach the scroll handler even when an input has focus; plain Home and
 // End still go to the focused control for caret movement.
 if(b && (((flags&2)&&(a==102||a==107||a==38||a==19)) || ((flags&4)&&(a==105||a==106)))){}
 else if(!page_id && !address_focused && form_key(a,b,flags))return;
 if(!b)return;bool ctrl=flags&2,shift=flags&1,alt=flags&4;
 if(ctrl && a==38){address_focused=select_all=true;address_redraw_pending=true;address_debug_keys=0;printf("BROWSER|ADDRESS-FOCUS\n");return;}
 if(ctrl && a==19){reload();printf("BROWSER|RELOAD\n");return;}
 if(alt && a==105){back();return;}if(alt && a==106){forward();return;}
 if(address_focused){
  if(a==28)printf("BROWSER|ADDRESS-SUBMIT|page=%d|length=%u\n",!__builtin_strcmp(address_text,page_url(0))?0:!__builtin_strcmp(address_text,page_url(1))?1:-1,(unsigned)__builtin_strlen(address_text));
  bool changed=false;
  if(ctrl && a==30){select_all=true;changed=true;}
  else if(a==1){address_focused=select_all=false;__builtin_strcpy(address_text,https_document?committed_url:page_url(page_id));address_redraw_pending=false;request_redraw();return;}
  else if(a==28){address_redraw_pending=false;navigate();return;}
  else if(a==14){auto n=__builtin_strlen(address_text);if(select_all){address_text[0]=0;select_all=false;}else if(n)address_text[n-1]=0;changed=true;}
  else if(!ctrl&&!alt){char c=ascii(a,shift);if(c){if(select_all){address_text[0]=0;select_all=false;}auto n=__builtin_strlen(address_text);if(n+1<sizeof(address_text)){address_text[n]=c;address_text[n+1]=0;changed=true;}if((++address_debug_keys&8u)==0)printf("BROWSER|ADDRESS-PROGRESS|keys=%u|length=%u\n",address_debug_keys,(unsigned)__builtin_strlen(address_text));}}
  if(changed){address_redraw_pending=true;}
  return;
 }
 if(a==103 || a==104)scroll_y=max(0.f,scroll_y-(a==104?220:35));
 else if(a==108 || a==109)scroll_y=min(maximum_scroll,scroll_y+(a==109?220:35));
 else if(a==102)scroll_y=0;else if(a==107)scroll_y=maximum_scroll;else return;
 cancel_scroll_restore();
 synchronize_upstream_viewport_scroll(scroll_y);update_pointer_boundary_after_scroll();printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);
 input_scroll_redraw_pending=true;request_redraw();
}
#ifdef LADYBIRD_MOBILE_WINDOW
extern "C" void native_browser_set_system_visibility(unsigned);
extern "C" void native_browser_mobile_active(unsigned active){
 native_browser_set_system_visibility(active);
 if(!active){mobile_painted_height=0;NativeHTTPS::cancel_all();return;}
 mobile_keyboard_dismissed=false;
 // Lock scrubs the shared frame and session heap. Repainting here would keep
 // the mobile input dispatcher inside a synchronous layout/paint pass before
 // it can acknowledge the app activation to Slint. Let the regular browser
 // frame perform the restored-surface paint instead.
 if(active_document)mobile_rendering_update_pending=true;
}
static void resize_mobile_page()
{
 if(!active_document || mobile_page_height==mobile_height)
  return;
 mobile_page_height=mobile_height;
 active_document->navigable()->set_viewport_size({360.f,page_content_height()});
 active_document->set_needs_media_query_evaluation();
 active_document->invalidate_style(Web::DOM::StyleInvalidationReason::NavigableSetViewportSize);
 mobile_rendering_update_pending=true;
 request_redraw();
}
extern "C" void native_browser_mobile_resize(unsigned height){
 if(height<240||height>720||height==(unsigned)mobile_height)return;
 mobile_height=height;
 // The address keyboard belongs to browser chrome. Crop the page behind it
 // without invalidating document styles, viewport units or media queries.
 if(address_focused || mobile_page_height==height)
  address_redraw_pending=true;
 else
  resize_mobile_page();
}
extern "C" unsigned native_browser_mobile_keyboard_visible(void){
 bool wants_keyboard=address_focused;
 if(!wants_keyboard&&active_document){auto element=active_document->active_element();wants_keyboard=element&&(is<Web::HTML::HTMLInputElement>(*element)||is<Web::HTML::HTMLTextAreaElement>(*element));}
 if(!wants_keyboard)mobile_keyboard_dismissed=false;
 auto visible=wants_keyboard&&!mobile_keyboard_dismissed;
 static int last_state=-1;
 auto state=(int)address_focused|((int)mobile_keyboard_dismissed<<1)|((int)wants_keyboard<<2)|((int)visible<<3);
 if(last_state!=state){printf("BROWSER|KEYBOARD-STATE|visible=%u|address=%u|wants=%u|dismissed=%u\n",visible,address_focused,wants_keyboard,mobile_keyboard_dismissed);last_state=state;}
 return visible;
}
extern "C" unsigned native_browser_mobile_scroll_position(void){
 return isfinite(scroll_y)&&scroll_y>0?static_cast<unsigned>(scroll_y):0;
}
extern "C" void native_browser_mobile_dismiss_keyboard(void){mobile_keyboard_dismissed=true;}
static bool mobile_text_key(unsigned char c,unsigned& code,bool& shifted){
 shifted=false;
 const char* lower="qwertyuiopasdfghjklzxcvbnm";
 const unsigned qcodes[]={16,17,18,19,20,21,22,23,24,25,30,31,32,33,34,35,36,37,38,44,45,46,47,48,49,50};
 for(unsigned i=0;i<sizeof(qcodes)/sizeof(qcodes[0]);++i)if(c==lower[i]||c==lower[i]-32){code=qcodes[i];shifted=c!=lower[i];return true;}
 if(c>='1'&&c<='9'){code=2+(c-'1');return true;}if(c=='0'){code=11;return true;}
 switch(c){case ' ':code=57;return true;case '-':code=12;return true;case '_':code=12;shifted=true;return true;case '=':code=13;return true;case '+':code=13;shifted=true;return true;case '[':code=26;return true;case '{':code=26;shifted=true;return true;case ']':code=27;return true;case '}':code=27;shifted=true;return true;case ';':code=39;return true;case ':':code=39;shifted=true;return true;case ',':code=51;return true;case '<':code=51;shifted=true;return true;case '.':code=52;return true;case '>':code=52;shifted=true;return true;case '/':code=53;return true;case '?':code=53;shifted=true;return true;case '\\':code=43;return true;case '|':code=43;shifted=true;return true;case '\'':code=40;return true;case '"':code=40;shifted=true;return true;case '!':code=2;shifted=true;return true;case '@':code=3;shifted=true;return true;case '#':code=4;shifted=true;return true;case '$':code=5;shifted=true;return true;case '%':code=6;shifted=true;return true;case '^':code=7;shifted=true;return true;case '&':code=8;shifted=true;return true;case '*':code=9;shifted=true;return true;case '(':code=10;shifted=true;return true;case ')':code=11;shifted=true;return true;default:return false;}
}
extern "C" void native_browser_mobile_text(unsigned value){
 last_input = MonotonicTime::now();
 if(value==8){input(3,14,1,0);input(3,14,0,0);return;}
 if(value==10){input(3,28,1,0);input(3,28,0,0);return;}
 if(value>126){
  if(address_focused){
   char encoded[4];unsigned count=0;
   if(value<=0x7ff){encoded[count++]=char(0xc0|(value>>6));encoded[count++]=char(0x80|(value&0x3f));}
   else if(value<=0xffff){encoded[count++]=char(0xe0|(value>>12));encoded[count++]=char(0x80|((value>>6)&0x3f));encoded[count++]=char(0x80|(value&0x3f));}
   else{encoded[count++]=char(0xf0|(value>>18));encoded[count++]=char(0x80|((value>>12)&0x3f));encoded[count++]=char(0x80|((value>>6)&0x3f));encoded[count++]=char(0x80|(value&0x3f));}
   if(select_all){address_text[0]=0;select_all=false;}
   auto length=__builtin_strlen(address_text);
   if(length+count<sizeof(address_text)){__builtin_memcpy(address_text+length,encoded,count);address_text[length+count]=0;address_redraw_pending=true;}
   return;
  }
  insert_unicode_text(value);return;
 }
 unsigned code=0;bool shifted=false;if(!mobile_text_key((unsigned char)value,code,shifted))return;
 input(3,code,1,shifted?1:0);input(3,code,0,shifted?1:0);
}
extern "C" void native_browser_mobile_clear(void){
 if(address_focused){address_text[0]=0;select_all=false;address_redraw_pending=true;return;}
 if(active_document&&active_document->active_element()){
  input(3,30,1,2);input(3,30,0,2);input(3,14,1,0);input(3,14,0,0);
 }
}
#endif
void demo(Web::DOM::Document& doc,Web::Page&){
#ifndef NATIVE_BROWSER_RUNTIME
#if !defined(LADYBIRD_DESKTOP_WINDOW) && !defined(LADYBIRD_MOBILE_WINDOW)
 VERIFY(paint_reject_invalid());printf("PAINT|CHECK|five-invalid-frame-requests-rejected\n");
#endif
 auto idna=URL::Parser::basic_parse("https://bücher.example/"sv);VERIFY(idna.has_value() && idna->serialize()=="https://xn--bcher-kva.example/"sv);
 VERIFY(!URL::Parser::basic_parse("http://[invalid]/"sv).has_value());printf("BROWSER|CHECK|native-URL-IDNA-and-invalid-host\n");
 auto traversable=doc.navigable()->traversable_navigable();VERIFY(traversable);
 auto used_history_steps=traversable->get_all_used_history_steps();
 VERIFY(used_history_steps.size()==1&&used_history_steps[0]==traversable->current_session_history_step());
 auto history_state=traversable->get_the_history_object_length_and_index(traversable->current_session_history_step());
 VERIFY(history_state.script_history_length==1&&history_state.script_history_index==0);
 VERIFY(traversable->get_the_used_step(traversable->current_session_history_step()+1)==traversable->current_session_history_step());
 printf("BROWSER|CHECK|upstream-session-history|count=%zu|current=%d|length=%llu|index=%llu|next-used=%d\n",
  used_history_steps.size(),traversable->current_session_history_step(),
  static_cast<unsigned long long>(history_state.script_history_length),
  static_cast<unsigned long long>(history_state.script_history_index),
  traversable->get_the_used_step(traversable->current_session_history_step()+1));
#endif
 // Storage-backed profiles may begin with an HTTPS navigation instead of the
 // normal local page, so install the shared event-loop/resource services at
 // browser startup before any navigation work can schedule deferred tasks.
 printf("BROWSER|STARTUP|before-links\n");
 NativeLinks::initialize(doc);
 printf("BROWSER|STARTUP|after-links\n");
 NativeWindow::install_jobs(doc.vm());active_document=&doc;enabled=true;
 printf("BROWSER|STARTUP|before-first-page\n");
 load_page(0,false);
 printf("BROWSER|READY|interactive-local-forms\n");
}

extern "C" void native_browser_document_created(Web::DOM::Document* document){
 if(!document)return;
#ifdef LADYBIRD_NATIVE_HISTORY_API_CANDIDATE
 if(document->url().serialize()=="about:error"sv){
  NativePaint::upstream_error_document_active=true;
  NativePaint::upstream_navigation_pending=false;
  NativePaint::upstream_traversal_pending=false;
  NativePaint::upstream_document_commit_pending=false;
  NativePaint::pending_kind=NativePaint::NavKind::None;NativePaint::pending_target=-1;
  NativePaint::resources_loading=false;NativePaint::status_text="History destination failed - Reload to retry";
  printf("NHTTPS|UPSTREAM-TRAVERSAL-FAILED|retaining=1\n");
  NativePaint::render(101,NativePaint::scroll_y);
  return;
 }
#endif
 if(NativePaint::active_document && NativePaint::active_document.ptr()==document){
  if(NativeScripts::active(*document))return;
  NativePage::clear();NativeScripts::retire();NativeResources::retire();
  NativeScripts::begin(*document);NativeResources::start(*document);
  NativePaint::resources_loading=true;NativePaint::status_text="Resuming active page after session-history traversal";
  printf("BROWSER|ACTIVE-DOCUMENT-SESSION-REARM\n");return;
 }
 // Attach browser workers synchronously at the active-document boundary.
 // Upstream may deliver parser chunks in the same event-loop turn; deferring
 // attachment until the next UI pump makes the new document look retired.
 VERIFY(NativeWindow::current_document().ptr()==document);
 NativePaint::adopt_committed_document();
 printf("BROWSER|NAVIGATION-DOCUMENT-CREATED\n");
}
}
namespace NativeInput {
bool set_pointer_capture(Web::DOM::Element& element,long pointer_id){
 if(pointer_id!=1||!NativePaint::pointer_is_active||!NativePaint::active_document
  ||&element.document()!=NativePaint::active_document.ptr()||!element.is_connected())return false;
 if(NativePaint::pointer_capture_target.ptr()==&element
  ||(NativePaint::pointer_capture_change_pending&&NativePaint::pending_pointer_capture_target.ptr()==&element))return true;
 NativePaint::pending_pointer_capture_target=&element;
 NativePaint::pointer_capture_change_pending=true;
 return true;
}
void release_pointer_capture(Web::DOM::Element& element,long pointer_id){
 if(pointer_id!=1||!NativePaint::pointer_is_active)return;
 if(NativePaint::pointer_capture_target.ptr()!=&element
  &&(!NativePaint::pointer_capture_change_pending||NativePaint::pending_pointer_capture_target.ptr()!=&element))return;
 NativePaint::pending_pointer_capture_target=nullptr;
 NativePaint::pointer_capture_change_pending=true;
}
bool has_pointer_capture(Web::DOM::Element const& element,long pointer_id){
 if(pointer_id!=1)return false;
 if(NativePaint::pointer_capture_change_pending)return NativePaint::pending_pointer_capture_target.ptr()==&element;
 return NativePaint::pointer_capture_target.ptr()==&element;
}
}
extern "C" void native_browser_form_navigate(char const* address){NativePaint::navigate_form(address);}
extern "C" void native_browser_form_post(char const* address,unsigned char const* body,size_t body_length){NativePaint::navigate_form_post(address,body,body_length);}
// A Web task may synchronously style, lay out and capture the whole page.
// Let the input dispatcher run between captures. During an address edit give
// the toolbar a short quiet interval, bounded even if keys keep arriving.
static bool yield_to_address_input()
{
#if defined(LADYBIRD_DESKTOP_WINDOW) || defined(LADYBIRD_MOBILE_WINDOW)
 using namespace NativePaint;
 static Optional<MonotonicTime> deferred_since;
 auto now = MonotonicTime::now();
 if (resources_loading && address_focused && last_input.has_value()
     && (now - *last_input) < AK::Duration::from_milliseconds(500)) {
    if (!deferred_since.has_value())
        deferred_since = now;
    if ((now - *deferred_since) < AK::Duration::from_seconds(2))
        return true;
 }
 deferred_since.clear();
#endif
 return false;
}

static void pump_page();
extern "C" void native_browser_pump(){
 Web::HTML::MessagePort::poll_native_worker_ports();
 if (NativePaint::active_document && !native_browser_input_pending() && !yield_to_address_input())
    pump_page();
}

static void pump_page(){
 auto initial_capture = NativePaint::capture_count;
 static unsigned pump_sequence;
 auto trace_pump=(++pump_sequence%128)==1;
 if(trace_pump)printf("BROWSER|PUMP-BEGIN|sequence=%u|pending=%u|layout=%u|loading=%u|job=%u|https=%u|links=%u|scripts=%u|images=%u|resources=%u|parser=%u|upstream-nav=%u\n",pump_sequence,NativeHTTPS::pending()?1u:0u,NativePaint::active_document->layout_is_up_to_date()?1u:0u,NativePaint::resources_loading?1u:0u,NativePaint::navigation_job,NativePaint::https_document?1u:0u,NativeLinks::pending()?1u:0u,NativeScripts::pending()?1u:0u,NativeImages::pending()?1u:0u,NativeResources::pending()?1u:0u,NativeHTML::pending(*NativePaint::active_document)?1u:0u,NativePaint::upstream_navigation_pending?1u:0u);
 Web::HTML::main_thread_event_loop().perform_a_microtask_checkpoint();
 for(unsigned turn=0;turn<8;++turn)if(!Core::EventLoop::current().pump(Core::EventLoop::WaitMode::PollForEvents))break;
 NativeHTTPS::poll();NativeResources::pump();NativeImages::pump();NativeScripts::pump();
 // HTTPS completion resolves upstream PendingResponse through Core's deferred
 // queue. Drain that callback before processing Web tasks and Promise jobs.
 // One deferred Fetch callback can resolve another PendingResponse and queue
 // its continuation. Drain until the Core queue is empty, with a fixed bound,
 // before running LibWeb tasks and Promise reactions.
 for(unsigned turn=0;turn<16;++turn)if(!Core::EventLoop::current().pump(Core::EventLoop::WaitMode::PollForEvents))break;
 auto& web_loop=Web::HTML::main_thread_event_loop();
 // The native host owns the outer pump instead of Ladybird's normal platform
 // loop. Re-arm the upstream parser end-state each turn so load-delayer and
 // deferred-script progress is observed after native resource completions.
 // schedule_progress_check() coalesces this with any already queued check.
 if(auto end_state=NativePaint::active_document->native_html_parser_end_state())end_state->schedule_progress_check();
 // The native host drives LibWeb rather than running Ladybird's usual platform
 // event-loop integration. Drain a small bounded batch so DOM events, timers,
 // and resource-completion tasks queued by upstream algorithms actually run.
 for(unsigned turn=0;turn<8&&web_loop.task_queue().has_runnable_tasks();++turn) {
    web_loop.process();
    if (native_browser_input_pending() || (NativePaint::resources_loading && NativePaint::capture_count != initial_capture))
        break;
 }
 web_loop.perform_a_microtask_checkpoint();
 // The upstream render step normally clears FontFaceSet's environment-pending
 // flag. This headless native host does not drive that rendering callback, so
 // mirror the same step once document/resource work has quiesced. FontFaceSet
 // itself still waits for any active face loads before resolving `ready`.
 if(NativePaint::active_document->readiness()!=Web::HTML::DocumentReadyState::Loading
     &&!NativeHTTPS::pending()&&!NativeLinks::pending()&&!NativeScripts::pending()
     &&!NativeImages::pending()&&!NativeResources::pending()){
  Web::HTML::TemporaryExecutionContext font_context(NativePaint::active_document->realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes);
  NativePaint::active_document->fonts()->set_is_pending_on_the_environment(false);
 }
 // Script tasks and Promise callbacks can enqueue Fetch requests. Dispatch
 // those requests in this pump turn instead of waiting for unrelated input.
 if (!NativePaint::resources_loading || NativePaint::capture_count == initial_capture)
    NativeHTTPS::poll();
 // Fetch and Promise completions can append session-history traversal steps
 // after the earlier Core drains. Process those deferred commits before
 // checking whether the upstream document became active.
 for(unsigned turn=0;turn<16;++turn)if(!Core::EventLoop::current().pump(Core::EventLoop::WaitMode::PollForEvents))break;
 NativePaint::adopt_committed_document();
 NativePaint::sync_upstream_location();
 if(NativePage::failure){auto reason=NativePage::failure;auto url=NativePaint::active_document->url();NativePaint::show_page_error(url,reason);if(trace_pump)printf("BROWSER|PUMP-END|sequence=%u|page-error=1\n",pump_sequence);return;}
 bool scrolled = false;
 auto document = NativePaint::active_document;
 if (!document->pending_scroll_events().is_empty()) {
  auto navigable = document->navigable();
  auto viewport_scrolled = document->pending_scroll_events().contains_slow(
      Web::DOM::Document::PendingScrollEvent { *document, Web::HTML::EventNames::scroll });
  if (viewport_scrolled && NativePaint::https_document && navigable && navigable->active_document() == document.ptr()) {
   auto position = navigable->viewport_scroll_offset().y().to_float();
   if (fabsf(position - NativePaint::scroll_y) >= 0.5f) {
    NativePaint::cancel_scroll_restore();
    NativePaint::scroll_y = position;
   }
  }
  Web::HTML::TemporaryExecutionContext context(document->realm(), Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes);
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
  bool viewport_only = viewport_scrolled && document->pending_scroll_events().size() == 1;
#endif
  document->run_the_scroll_steps();
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
  if (document.ptr() == NativePaint::active_document.ptr() && document->layout_is_up_to_date())
   NativePaint::refresh_scroll_snapshot(*document, viewport_only);
#endif
  scrolled = true;
 }
 if(scrolled)NativePaint::request_redraw(101);
 if(trace_pump)printf("BROWSER|PUMP-END|sequence=%u|pending=%u|layout=%u\n",pump_sequence,NativeHTTPS::pending()?1u:0u,NativePaint::active_document->layout_is_up_to_date()?1u:0u);
}
#ifdef LADYBIRD_MOBILE_WINDOW
extern "C" void native_browser_flush_mobile_toolbar()
{
 using namespace NativePaint;
 if(address_redraw_pending && mobile_painted_height>=mobile_height){
    address_redraw_pending=false;
    render_mobile_toolbar();
 }
}
#endif

extern "C" void native_browser_frame(){
 using namespace NativePaint;
 if (!active_document)
    return;

#ifdef LADYBIRD_MOBILE_WINDOW
 // A focused webpage control may take ownership of an already-open keyboard.
 if(!address_focused && native_browser_mobile_keyboard_visible())
    resize_mobile_page();
 native_browser_flush_mobile_toolbar();
#endif
 // Present the scroll against the current page before running loading tasks.
 if(input_scroll_redraw_pending && (resources_loading || !active_document->layout_is_up_to_date())){
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
    if(active_document->layout_is_up_to_date() && active_document->url().scheme()!="about"sv)
        refresh_scroll_snapshot(*active_document, active_document->pending_scroll_events().is_empty()
            || (active_document->pending_scroll_events().size() == 1 && active_document->pending_scroll_events().contains_slow(
                Web::DOM::Document::PendingScrollEvent { *active_document, Web::HTML::EventNames::scroll })));
#endif
    render(100,scroll_y);
 }
 if (address_redraw_pending && address_focused && resources_loading)
    render(100,scroll_y);
 Web::HTML::MessagePort::poll_native_worker_ports();
 if (!active_document || yield_to_address_input() || yield_frame_to_input())
    return;
 auto previous_capture = capture_count;
 auto due = layout_frame_due(MonotonicTime::now());
 bool page_requested_frame = due && NativeWindow::consume_frame_request();
 if (due && (deferred_layout_document.ptr()==active_document.ptr()
     || NativeWindow::has_pending_animation_frame_callbacks() || page_requested_frame
#ifdef LADYBIRD_MOBILE_WINDOW
     || mobile_rendering_update_pending || scroll_restore.active()
#endif
 )) {
    Web::HTML::main_thread_event_loop().queue_task_to_update_the_rendering();
#ifdef LADYBIRD_MOBILE_WINDOW
    if (mobile_rendering_update_pending)
        request_redraw();
    mobile_rendering_update_pending = false;
#endif
 }

 pump_page();
 // Leave the dirty document and redraw request intact until input is drained.
 if (!NativePage::failure && yield_frame_to_input())
    return;

 bool resources_pending = navigation_job || NativeHTTPS::pending() || NativeLinks::pending()
    || NativeScripts::pending() || NativeImages::pending() || NativeResources::pending()
    || NativeHTML::pending(*active_document);
 // End-of-load settles queued layout immediately. Otherwise defer the
 // host's automatic pass until the next allowed rendering opportunity.
 if (!navigation_job && (!resources_pending || capture_count == previous_capture) && !active_document->layout_is_up_to_date()
     && (!resources_pending || layout_frame_due(MonotonicTime::now()))) {
    active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 }
 if (NativePage::failure) {
    show_page_error(active_document->url(), NativePage::failure);
    return;
 }
 if (capture_count != previous_capture) {
    last_layout_frame = MonotonicTime::now();
    dirty_layout_since.clear();
 }
 if (yield_frame_to_input())
    return;
 yielded_frames = 0;
 if (css_image_repaint_document.ptr()==active_document.ptr() && active_document->layout_is_up_to_date()) {
    css_image_repaint_document=nullptr;
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
    if (capture_count==previous_capture)
        NativeLayout::record_page_display_list(*active_document);
#endif
    request_redraw(101);
 }
 if (https_document && !showing_error && resources_loading && !resources_pending) {
    resources_loading = false;
    status_text = "HTTPS page ready";
    printf("SITE|IDLE|pending=0\n");
    request_redraw(101);
 }
 if (scroll_restore.active() && !resources_pending) {
    scroll_y = scroll_restore.resolve(scroll_y, maximum_scroll, true);
    synchronize_upstream_viewport_scroll(scroll_y);
    printf("HISTORY|SETTLED|scroll=%.0f|index=%d\n", scroll_y, history.index());
    request_redraw(101);
 }

 if (address_redraw_pending) {
    address_redraw_pending = false;
    request_redraw();
 }
 if (pending_redraw_phase || presented_capture != capture_count)
    render(pending_redraw_phase ? pending_redraw_phase : 101, scroll_y);
}
#ifdef LADYBIRD_DESKTOP_WINDOW
extern "C" void native_browser_desktop_resize(){
 if(NativePaint::active_document)NativePaint::request_redraw();
}
#endif
extern "C" void native_browser_event(unsigned kind,int a,int b,int flags){
 if (kind == 2 || kind == 4 || (kind == 3 && b))
    NativePaint::last_input = MonotonicTime::now();
 NativePaint::input(kind,a,b,flags);
#if !defined(LADYBIRD_DESKTOP_WINDOW) && !defined(LADYBIRD_MOBILE_WINDOW)
 native_browser_pump();
#endif
}
