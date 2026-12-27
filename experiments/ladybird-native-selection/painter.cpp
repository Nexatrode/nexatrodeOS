/* SPDX-License-Identifier: BSD-2-Clause */
#include "paint.h"
#include "selection_prefix.h"
#include "editing_unicode.h"
#include "selection_metrics.h"
#include "native_focus.h"
#include "control_metrics.h"
#include "raster_work.h"
#include <LibGfx/FontCascadeList.h>
#include "paint_order.h"
#include "broker.h"
#include "page_limits.h"
#include "history.h"
#include <LibWeb/MimeSniff/MimeType.h>
#include "fixture_config.h"
#include <AK/TemporaryChange.h>
#include "window_host.h"
#include "resources.h"
#include "scripts.h"
#include "images.h"
#include "link_transport.h"
#include <LibCore/EventLoop.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include "frame.h"
#include "native_css.h"
#include "parser_bridge.h"
#include <AK/Vector.h>
#include <AK/StringBuilder.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/HTMLLinkElement.h>
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/CSS/StyleSheetList.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibWeb/HTML/Navigable.h>
#include <LibWeb/HTML/HTMLAnchorElement.h>
#include <LibWeb/HTML/HTMLInputElement.h>
#include <LibWeb/HTML/HTMLButtonElement.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#include <LibWeb/UIEvents/KeyboardEvent.h>
#include <LibWeb/UIEvents/MouseEvent.h>
#include <LibWeb/UIEvents/FocusEvent.h>
#include <LibWeb/UIEvents/InputEvent.h>
#include <LibWeb/Bindings/InputEvent.h>
#include <LibWeb/DOM/IDLEventListener.h>
#include <LibWeb/WebIDL/CallbackType.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/Event.h>
#include <LibWeb/HTML/AttributeNames.h>
#include <LibGC/Root.h>
#include <LibURL/Parser.h>
#include <LibWeb/Layout/LayoutState.h>
#include <LibWeb/Layout/Viewport.h>
#include <LibWeb/Layout/Box.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibGfx/TextLayout.h>
#include <stdio.h>
extern "C" {
void paint_clip(int,int,int,int);void paint_rect(float,float,float,float,uint32_t);
void paint_glyph(float,float,float,unsigned,uint32_t);void paint_begin();unsigned paint_end();uint64_t paint_hash();
unsigned paint_present();
int paint_reject_invalid();
}
namespace NativePaint {
struct Command {unsigned kind;float x,y,w,h;uint32_t color,id;};
static Vector<Command> commands;
static bool enabled;
static unsigned capture_count,rendered_capture_count;
static float viewport_width=696;
struct Hit {float x,y,w,h;String href;};
static Vector<Hit> hits;
struct ControlHit {float x,y,w,h;String id;GC::Root<Web::DOM::Element> target;float cx,cy,cw,ch,baseline;RefPtr<Gfx::Font const> font;uint32_t foreground;float line_height,zero_advance;};
static Vector<ControlHit> controls;
static void setup_window(Web::DOM::Document&);
static void run_link_regressions(Web::DOM::Document&);
static void setup_link_checks(Web::DOM::Document&);static void run_link_checks(Web::DOM::Document&);
static void setup_forms(Web::DOM::Document&);static bool form_key(unsigned,int,int);static void click_control(Web::DOM::Element&);static void press_control(Web::DOM::Element&);static void release_control(Web::DOM::Element*);
static GC::Root<Web::DOM::Document> active_document;
static GC::Root<Web::DOM::Element> mouse_down_target;
static NativeHistory::History history;
static NativeHistory::ScrollRestore scroll_restore;
enum class NavKind {None,Push,Replace,Traverse};
static NavKind pending_kind=NavKind::None,retry_kind=NavKind::Replace;
static int pending_target=-1,retry_target=-1;
static unsigned restore_quiet_turns;
static void cancel_scroll_restore(){scroll_restore.cancel();restore_quiet_turns=0;}
static bool can_back(){return pending_kind==NavKind::Push || (pending_kind==NavKind::Traverse?pending_target:history.index())>0;}
static bool can_forward(){return (pending_kind==NavKind::Traverse?pending_target:history.index())+1<int(history.size());}
static void finish_navigation(char const*,NavKind,int,float);
static void forward();
static unsigned page_id,generation;
static float scroll_y;
static float maximum_scroll;
static int pointer_x=10,pointer_y=10;
static bool address_focused,select_all;
static char address_text[2048]="resource://ladybird-demo/first-page";
static const char* status_text="Click a link, scroll, or type a local address";
static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);
static bool https_document;
static bool showing_error,resources_loading;
static void show_page_error(URL::URL const&,char const*);
static unsigned navigation_request,navigation_job;
static char committed_url[2048],retry_url[2048];
static void setup_script_checks(Web::DOM::Document&);
static void setup_image_checks(Web::DOM::Document&);
static uint32_t color(Gfx::Color c){return uint32_t(c.alpha())<<24|uint32_t(c.red())<<16|uint32_t(c.green())<<8|c.blue();}
static void rect(float x,float y,float w,float h,uint32_t c){if((c>>24) && w>0 && h>0){if(commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return;}commands.append({false,x,y,w,h,c,0});}}
template<class Callback> static void boxes_in_paint_order(Web::Layout::Viewport const& viewport,Callback callback){
 Vector<Web::Layout::Node const*> pending;pending.append(&viewport);
 while(!pending.is_empty()){
  auto const* node=pending.take_last();
  if(auto const* box=as_if<Web::Layout::Box>(node);box && callback(*box)==Web::TraversalDecision::Break)return;
  Vector<Web::Layout::Node const*> children;
  for(auto const* child=node->first_child();child;child=child->next_sibling())children.append(child);
  if(auto const* box=as_if<Web::Layout::Box>(node);box && box->display().is_flex_inside())
   NativeFlex::stable_order(children,[](auto const* child){auto const* box=as_if<Web::Layout::Box>(child);return box?box->computed_values().order():0;});
  for(size_t i=children.size();i>0;--i)pending.append(children[i-1]);
 }
}
void capture(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport){
 if(!enabled)return;commands.clear();hits.clear();controls.clear();unsigned boxes=0,glyphs=0;float bottom=346;
 boxes_in_paint_order(viewport,[&](auto const& box){
  if(++boxes>2048){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}auto const& used=state.get(box);auto origin=used.cumulative_offset();
  auto x=origin.x().to_float(),y=origin.y().to_float();auto const& style=box.computed_values();
  float l=(used.border_box_left()-used.padding_left).to_float(),r=(used.border_box_right()-used.padding_right).to_float(),t=(used.border_box_top()-used.padding_top).to_float(),b=(used.border_box_bottom()-used.padding_bottom).to_float();
  float bx=x-used.border_box_left().to_float(),by=y-used.border_box_top().to_float(),bw=used.border_box_width().to_float(),bh=used.border_box_height().to_float();
  bottom=max(bottom,by+bh);
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());element && (is<Web::HTML::HTMLInputElement>(*element)||is<Web::HTML::HTMLButtonElement>(*element))){if(controls.size()>=16){NativePage::fail("Too many controls for this browser profile");return Web::TraversalDecision::Break;}auto const& font=style.font_list().first();if(!NativeControls::font(font.pixel_size())){NativePage::fail("Control font exceeds native raster limit");return Web::TraversalDecision::Break;}auto fm=font.pixel_metrics();float cw=used.content_width().to_float(),ch=used.content_height().to_float();
   controls.append({bx,by,bw,bh,element->id().value_or(FlyString{}).to_string(),GC::make_root(*const_cast<Web::DOM::Element*>(element)),x,y,cw,ch,y+(ch-fm.ascent-fm.descent)/2+fm.ascent,RefPtr<Gfx::Font const>{&font},color(style.color()),style.line_height().to_float(),fm.advance_of_ascii_zero});
   auto control_id=element->id().value_or(FlyString{});auto id=control_id.bytes_as_string_view();
   if(id.starts_with("control-"sv))printf("CONTROL|METRICS|id=%.*s|w=%.2f|h=%.2f|cw=%.2f|ch=%.2f|zero=%.4f|line=%.2f|font=%.2f|cx=%.2f|cy=%.2f|baseline=%.2f|color=%08x\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bw,bh,cw,ch,fm.advance_of_ascii_zero,style.line_height().to_float(),font.pixel_size(),x,y,controls.last().baseline,color(style.color()));}
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());element && element->id().has_value() && *element->id()=="box"sv)printf("INLINE|BOX|w=%.0f|h=%.0f|background=%08x|color=%08x\n",bw,bh,color(style.background_color()),color(style.color()));
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node());element && element->id().has_value()){
   auto id=element->id()->bytes_as_string_view();
   if(id.starts_with("flex"sv)||id.starts_with("item"sv))printf("FLEX|BOX|id=%.*s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",int(min(id.length(),size_t(64))),id.characters_without_null_termination(),bx,by,bw,bh);
  }
  rect(bx,by,bw,bh,color(style.background_color()));
  rect(bx,by,bw,t,color(style.border_top().color));rect(bx,by+bh-b,bw,b,color(style.border_bottom().color));
  rect(bx,by,l,bh,color(style.border_left().color));rect(bx+bw-r,by,r,bh,color(style.border_right().color));
  if(auto* element=as_if<Web::DOM::Element>(box.dom_node())){auto image=NativeResources::image_index(*element);if(image>=0)commands.append({2,bx,by,bw,bh,0,unsigned(image)});}
  for(auto const& line:used.line_boxes)for(auto const& fragment:line.fragments()){
   auto run=fragment.glyph_run();if(!run)continue;if(fragment.writing_mode()!=Web::CSS::WritingMode::HorizontalTb){NativePage::fail("Vertical writing is not supported yet");return Web::TraversalDecision::Break;}
   auto off=fragment.offset();auto baseline=y+off.y().to_float()+fragment.baseline().to_float();
   auto const& font=run->font();auto c=color(fragment.layout_node().computed_values().color());
   auto* dom=fragment.layout_node().dom_node();
   if(dom && dom->parent_element() && dom->parent_element()->id().has_value() && *dom->parent_element()->id()=="child"sv)printf("INLINE|CHILD|color=%08x\n",c);

   for(auto element=dom ? dom->parent_element() : nullptr;element;element=element->parent_element()){
    if(auto* anchor=as_if<Web::HTML::HTMLAnchorElement>(*element)){
     if(hits.size()>=128){NativePage::fail("Too many links for this browser profile");return Web::TraversalDecision::Break;}hits.append({x+off.x().to_float(),y+off.y().to_float(),fragment.width().to_float(),fragment.height().to_float(),anchor->href()});break;
    }
   }
   for(auto const& glyph:run->glyphs()){
    if(++glyphs>=16384 || commands.size()>=32768){NativePage::fail("Page painting exceeds the native limit");return Web::TraversalDecision::Break;}
    commands.append({true,x+off.x().to_float()+glyph.position.x(),baseline+glyph.position.y()+font.pixel_metrics().ascent,font.pixel_size(),0,c,glyph.glyph_id});
   }
  }
  if(auto const* element=as_if<Web::DOM::Element>(box.dom_node()))for(size_t i=0;i<controls.size();++i)if(controls[i].target.ptr()==element){commands.append({3,bx,by,bw,bh,0,unsigned(i)});break;}
  return Web::TraversalDecision::Continue;
 });
 maximum_scroll=max(0.f,bottom-346);
 if(scroll_restore.active()){scroll_y=scroll_restore.resolve(scroll_y,maximum_scroll,false);restore_quiet_turns=0;printf("HISTORY|RESTORE|scroll=%.0f|max=%.0f|active=1\n",scroll_y,maximum_scroll);}
 else scroll_y=NativeHistory::clamp_scroll(scroll_y,maximum_scroll);
 ++capture_count;printf("PAINT|CAPTURE|%u|boxes=%u|glyphs=%u|commands=%zu\n",capture_count,boxes,glyphs,commands.size());
 if(NativeResources::style_ready()||https_document){
  for(auto const& c:controls)printf("FORMS|BOX|id=%s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",c.id.to_byte_string().characters(),c.x,c.y,c.w,c.h);
  for(auto const& hit:hits)printf("BROWSER|LINK-BOX|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",hit.x,hit.y,hit.w,hit.h);
 }
 VERIFY(https_document || (boxes>3 && glyphs>40));
}
static void text(float x,float baseline,float size,StringView utf8,uint32_t c){
 // FontPlugin accepts points; this host decoration requests CSS pixel sizes.
 auto font=Web::Platform::FontPlugin::the().default_font(size*.75f);auto string=Utf16String::from_utf8(utf8);
 auto run=Gfx::shape_text({},0,string.utf16_view(),*font,Gfx::GlyphRun::TextType::Ltr);
 for(auto const& g:run->glyphs())paint_glyph(x+g.position.x(),baseline+g.position.y()+font->pixel_metrics().ascent,font->pixel_size(),g.glyph_id,c);
}
#include "editing_views.inc"
static uint64_t render(unsigned phase,float scroll){
 prune_editing_views();
 paint_work_reset();
 paint_begin();paint_rect(0,0,800,500,0xff081b2c);
 // Native window decoration is outside the HTML content, like a browser host.
 auto window_width=viewport_width+32;float wx=(800-window_width)/2,wy=22;
 paint_rect(wx+4,wy+7,window_width,456,0xff04121f);paint_rect(wx,wy,window_width,456,0xffb7d8e7);
 paint_rect(wx+1,wy+1,window_width-2,454,0xfff7f9fd);paint_rect(wx+1,wy+1,window_width-2,39,0xff102b40);
 paint_rect(wx+17,wy+17,8,8,0xff69e0d2);text(wx+36,wy+26,14,"Ladybird"sv,0xffe6f4fa);
 text(wx+118,wy+26,11,"Native on NexatrodeOS"sv,0xffa2bfce);
 paint_rect(wx+1,wy+40,window_width-2,29,0xffe8eef6);
 text(wx+12,wy+59,11,"Back"sv,can_back()?0xff305b77:0xff9aabb9);
 text(wx+54,wy+59,11,"Forward"sv,can_forward()?0xff305b77:0xff9aabb9);
 text(wx+110,wy+59,11,"Reload"sv,0xff305b77);
 paint_rect(wx+166,wy+44,window_width-226,21,address_focused?0xff38b8c9:0xffb9cfdd);
 paint_rect(wx+167,wy+45,window_width-228,19,address_focused&&select_all?0xffd7f1f6:0xfff9fcff);
 paint_clip(int((wx+168)*2),int((wy+44)*2),int((window_width-229)*2),44);
 text(wx+174,wy+59,11,StringView{address_text,__builtin_strlen(address_text)},0xff305b77);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);
 text(wx+window_width-40,wy+59,11,"Stop"sv,0xff305b77);
 float ox=wx+16,oy=wy+70;paint_clip(int(ox*2),int(oy*2),int(viewport_width*2),692);
 paint_rect(ox,oy,viewport_width,346,0xfff7f9fd);
 auto page_rect=[&](float x,float y,float w,float h,uint32_t color){
  auto clip=NativeControls::intersect({0,0,viewport_width,346},{x,y-scroll,w,h});
  if(clip.visible())paint_rect(ox+clip.x,oy+clip.y,clip.w,clip.h,color);
 };
 auto paint_control=[&](size_t index){VERIFY(index<controls.size());auto const& hit=controls[index];auto element=hit.target;
  if(auto* input=as_if<Web::HTML::HTMLInputElement>(element.ptr())){
   auto clip=NativeControls::intersect({0,0,viewport_width,346},{hit.cx,hit.cy-scroll,hit.cw,hit.ch});
   if(clip.visible()){
    int left=int(__builtin_ceilf((ox+clip.x)*2)),top=int(__builtin_ceilf((oy+clip.y)*2));
    int right=int(__builtin_floorf((ox+clip.x+clip.w)*2)),bottom=int(__builtin_floorf((oy+clip.y+clip.h)*2));
    paint_clip(left,top,max(0,right-left),max(0,bottom-top));
    auto& view=editing_view(*input);auto const& font=*hit.font;
    if(shape_input(hit,*input,view)){
     auto range=input_range(*input);auto start=max(range.start,view.window.start),end=min(range.end,view.window.end);
     bool active=element.ptr()==active_document->active_element();
     if(active&&start<end){auto left=view.positions[start-view.window.start],right=view.positions[end-view.window.start];paint_rect(ox+hit.cx+left-view.offset,oy+hit.cy-scroll,right-left,hit.ch,0xffb5edf2);}
     for(auto const& glyph:view.run->glyphs())paint_glyph(ox+hit.cx+glyph.position.x()-view.offset,oy+hit.baseline-scroll+glyph.position.y()+font.pixel_metrics().ascent,font.pixel_size(),glyph.glyph_id,hit.foreground);
     if(active&&range.start==range.end&&range.start>=view.window.start&&range.start<=view.window.end){auto caret=view.positions[range.start-view.window.start];paint_rect(ox+hit.cx+caret-view.offset,oy+hit.cy-scroll,1,hit.ch,0xff087783);}
    }
    paint_clip(int(ox*2),int(oy*2),int(viewport_width*2),692);
   }
  }
  if(element.ptr()==active_document->active_element()){page_rect(hit.x,hit.y,hit.w,2,0xff148991);page_rect(hit.x,hit.y+hit.h-2,hit.w,2,0xff148991);}
 };
 for(auto const& c:commands)if(c.kind==1)paint_glyph(ox+c.x,oy+c.y-scroll,c.w,c.id,c.color);else if(c.kind==2)NativeResources::paint_image(c.id,ox+c.x,oy+c.y-scroll,c.w,c.h);else if(c.kind==3)paint_control(c.id);else page_rect(c.x,c.y,c.w,c.h,c.color);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_rect(wx+1,wy+416,window_width-2,39,0xffe8eef6);
 text(wx+16,wy+440,11,StringView{status_text,__builtin_strlen(status_text)},0xff45627c);
 text(33,493,10,"Disposable UTM - native HTTPS; no personal data"sv,0xff86a9bd);
 // Focused, window-local cursor. The browser sees no raw input queue.
 for(int row=0;row<12;++row)paint_rect(pointer_x,pointer_y+row,1+row/2,1,0xff3eeaff);
 auto revision=paint_end();VERIFY(paint_present()==0);rendered_capture_count=capture_count;
 auto hash=paint_hash();printf("PAINT|FRAME|phase=%u|revision=%u|hash=%llu|width=%.0f|scroll=%.0f\n",phase,revision,(unsigned long long)hash,viewport_width,scroll);return hash;
}
static void wait_capture(){uint64_t start,f,n;asm volatile("mrs %0,cntpct_el0":"=r"(start));asm volatile("mrs %0,cntfrq_el0":"=r"(f));do{asm volatile("mrs %0,cntpct_el0":"=r"(n));}while(n-start<f*3);}
static unsigned script_count;
static void script(Web::DOM::Document& doc,StringView source){Web::HTML::TemporaryExecutionContext context{doc.realm(),Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes};printf("FORMS|SCRIPT-CHECK|n=%u\n",++script_count);if(!NativeScripts::active(doc))printf("SCRIPT|OLD-DOCUMENT-EVAL\n");auto parsed=JS::Script::parse(source,doc.realm(),"native-visible-page"sv);VERIFY(!parsed.is_error());auto record=parsed.release_value();TemporaryChange script_context{Web::HTML::relevant_settings_object(doc).realm_execution_context().script_or_module,JS::ScriptOrModule{record}};auto value=doc.vm().run(*record);if(value.is_error())printf("SCRIPT|JS-ASSERT-ERROR|%s\n",value.error().value().to_string_without_side_effects().to_byte_string().characters());VERIFY(!value.is_error());VERIFY(value.release_value().to_boolean());}
static const char* page_url(unsigned id){return id?"resource://ladybird-demo/second-page":"resource://ladybird-demo/first-page";}
#include "scripts.inc"
#include "image_checks.inc"
static void load_page(unsigned id,bool remember,NavKind mode,int target){
 auto leaving=scroll_y;cancel_scroll_restore();if(remember)mode=NavKind::Push;
 pending_kind=NavKind::None;pending_target=-1;
 ++navigation_request;navigation_job=0;https_document=false;
 NativePage::clear();showing_error=false;resources_loading=false;retry_url[0]=0;VERIFY(id<=1);NativeScripts::retire();NativeResources::retire();auto previous=active_document;mouse_down_target=nullptr;editing_views.clear();active_document=NativeWindow::replace(*previous,page_url(id));NativeHTTPS::cancel_all();auto& doc=*active_document;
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
 <div id="resource-card"><p id="stylesheet-status">Upstream stylesheet links ready.</p><h2>Packaged resources</h2><p id="resource-status">Packaged resources loading.</p>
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
 <p>Click or Tab to focus. Type in the real text fields. Save uses a local JavaScript submit handler.</p>
 <p>Cancel tests: x is canceled by keydown; ! is canceled by beforeinput.</p>
 <div id="card"><h2>Local navigation</h2><p><a id="next" href="resource://ladybird-demo/second-page">Open the second local page</a></p></div>
 <div id="resource-card"><p id="stylesheet-status">Upstream stylesheet links ready.</p><h2>Packaged resources</h2><p id="resource-status">Packaged resources loading.</p>
<img id="photo" src="assets/photo.png"><img id="alpha" src="assets/alpha.png">
<img id="corrupt" src="assets/corrupt.png"><img id="oversize" src="assets/oversize.png"></div><p id="bottom">Forms stay local. No disk, network or saved data.</p></body></html>)HTML";
 if(script_trial){static String fixture_html;auto value=StringView{html,__builtin_strlen(html)};fixture_html=MUST(String::from_utf8(value));
 fixture_html=MUST(fixture_html.replace("<script defer src=\"assets/first.js\"></script><script defer src=\"assets/second.js\"></script>"sv,""sv,ReplaceMode::All));
 fixture_html=MUST(fixture_html.replace("<script defer src=\"assets/bad.js\"></script><script defer src=\"assets/photo.png\"></script>"sv,""sv,ReplaceMode::All));html=fixture_html.bytes_as_string_view().characters_without_null_termination();}
 if(script_trial==8 || script_trial==9){static String parser_html;auto tags=script_trial==8?"<script defer src=\"assets/defer-slow.js\"></script><script defer src=\"assets/defer-fast.js\"></script><script async defer src=\"assets/parser-async.js\"></script>"sv:"<script async defer src=\"assets/async-slow.js\"></script>"sv;parser_html=MUST(String::from_utf8(StringView{html,__builtin_strlen(html)}));parser_html=MUST(parser_html.replace("</head>"sv,MUST(String::formatted("{}</head>",tags)),ReplaceMode::All));html=parser_html.bytes_as_string_view().characters_without_null_termination();}
 if(script_trial==13 || script_trial==14 || script_trial==17 || script_trial==18){static String extra_html;extra_html=MUST(String::from_utf8(StringView{html,__builtin_strlen(html)}));
 if(script_trial==13)extra_html=MUST(extra_html.replace("</head>"sv,"<script id=\"parser-data\" type=\"application/json\">globalThis.parserData=true;</script><script id=\"parser-module\" type=\"module\">globalThis.parserModule=true;</script><script id=\"parser-map\" type=\"importmap\">globalThis.parserMap=true;</script><script id=\"parser-empty\"></script><script>globalThis.parserClassic=1;</script></head>"sv,ReplaceMode::All));
 if(script_trial==14)extra_html=MUST(String::formatted("{}<script id=\"parser-eof\" defer src=\"assets/stale.js\">",extra_html));
 if(script_trial==17 || script_trial==18)extra_html=MUST(extra_html.replace("rel=\"stylesheet\""sv,"rel=\"native-inert\""sv,ReplaceMode::All));
 html=extra_html.bytes_as_string_view().characters_without_null_termination();}
 NativeCSS::install_ua(doc,"html,body,div,p,h1,h2,form,input,button{display:block;}head,title,script,style,link{display:none;}img{display:block;}span,a{display:inline;}"sv);
 NativeCSS::install(doc,""sv);
 NativeScripts::begin(doc);
 NativeHTML::parse(doc,StringView{html,__builtin_strlen(html)},false);
 doc.navigable()->set_viewport_size({696,346});doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 auto anchor=doc.get_element_by_id("next"_fly_string);VERIFY(anchor && is<Web::HTML::HTMLAnchorElement>(*anchor));
 script(doc,id?"document.getElementById('next').href==='resource://ladybird-demo/first-page'"sv:"document.getElementById('next').href==='resource://ladybird-demo/second-page'"sv);
 if(!id)setup_forms(doc);setup_window(doc);setup_link_checks(doc);if(script_trial!=17&&script_trial!=18)NativeResources::start(doc);setup_script_checks(doc);setup_image_checks(doc);if(!NativeScripts::active(doc))return;NativeScripts::parser_finished(doc);if(!NativeScripts::active(doc))return;
 script(doc,"document.createElement('script') instanceof HTMLScriptElement"sv);
 doc.heap().collect_garbage();VERIFY(!hits.is_empty());
 status_text="Local page ready - mouse and keyboard connected";++generation;
 printf("BROWSER|PAGE|id=%u|generation=%u|links=%zu\n",page_id,generation,hits.size());render(100,scroll_y);
 for(auto const& c:controls)printf("FORMS|BOX|id=%s|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",c.id.to_byte_string().characters(),c.x,c.y,c.w,c.h);
 auto const& hit=hits.first();printf("BROWSER|LINK-BOX|x=%.2f|y=%.2f|w=%.2f|h=%.2f\n",hit.x,hit.y,hit.w,hit.h);
 finish_navigation(page_url(id),mode,target,leaving);
}
static void install_https(StringView html,URL::URL const& url){
 NativePage::clear();showing_error=false;resources_loading=true;NativeScripts::retire();NativeResources::retire();
 commands.clear();hits.clear();controls.clear();editing_views.clear();mouse_down_target=nullptr;auto previous=active_document;auto encoded=url.serialize().to_byte_string();
 active_document=NativeWindow::replace(*previous,encoded.characters());NativeHTTPS::cancel_all();auto& doc=*active_document;
 VERIFY(doc.origin().is_same_origin(url.origin()));
 https_document=true;page_id=0;script_trial=image_trial=0;scroll_y=0;address_focused=select_all=false;
 __builtin_strcpy(address_text,encoded.characters());__builtin_strcpy(committed_url,address_text);
 auto check=JS::NativeFunction::create(doc.realm(),"__httpsCheck"_utf16_fly_string,+[](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
  auto label=vm.argument(0).to_string_without_side_effects().to_byte_string();printf("NHTTPS|CHECK|%s|ok=%u\n",label.characters(),vm.argument(1).to_boolean());
  if(!vm.argument(2).is_undefined()){auto value=vm.argument(2).to_string_without_side_effects().to_byte_string();printf("NHTTPS|VALUE|%.*s\n",int(min(value.length(),size_t(128))),value.characters());}return JS::js_undefined();});
 doc.realm().global_object().define_direct_property("__httpsCheck"_utf16_fly_string,check,0);
 NativeCSS::install_ua(doc,"html,body,div,p,h1,h2,h3,h4,h5,h6,form,input,button,ul,ol,li,section,main,header,footer,nav,dl,dt,dd,pre,blockquote{display:block;}head,title,script,style,link,meta{display:none;}img{display:block;}span,a,b,i,strong,em{display:inline;}body{margin:12px;color:#23374f;font-size:16px;}"sv);
 NativeCSS::install(doc,""sv);doc.navigable()->set_viewport_size({696,346});
 NativeScripts::begin(doc);if(auto error=NativeHTML::try_parse(doc,html,false)){show_page_error(url,error);return;}
 StringBuilder inline_css;doc.for_each_in_inclusive_subtree_of_type<Web::DOM::Element>([&](auto& element){if(element.local_name()=="style"sv){auto text=element.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();if(text.bytes_as_string_view().length()>16384-inline_css.length()){NativePage::fail("Inline CSS exceeds the native page limit");return Web::TraversalDecision::Break;}inline_css.append(text);}return Web::TraversalDecision::Continue;});NativeCSS::install(doc,inline_css.string_view());
 if(NativePage::failure){auto error=NativePage::failure;show_page_error(url,error);return;}
 doc.navigable()->set_viewport_size({696,346});NativeScripts::parser_finished(doc);
 if(!NativeScripts::active(doc))return;
 status_text="HTTPS page ready - loading external resources";++generation;
 printf("NHTTPS|PAGE|url=%s|generation=%u\n",address_text,generation);doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);if(NativePage::failure){auto error=NativePage::failure;show_page_error(url,error);return;}render(100,scroll_y);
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
 __builtin_strcpy(retry_url,url);__builtin_strcpy(committed_url,url);__builtin_strcpy(address_text,url);
 scroll_restore.begin(wanted);restore_quiet_turns=0;scroll_y=scroll_restore.resolve(0,maximum_scroll,false);
 printf("HISTORY|COMMIT|kind=%s|index=%d|count=%zu|wanted=%.0f|scroll=%.0f|url=%s\n",mode==NavKind::Traverse?"traverse":mode==NavKind::Replace?"replace":"push",history.index(),history.size(),wanted,scroll_y,url);
 render(100,scroll_y);
}
static void open_https(URL::URL url,NavKind mode=NavKind::Push,int target=-1){
 cancel_scroll_restore();pending_kind=mode;pending_target=target;retry_kind=mode;retry_target=target;
 resources_loading=false;auto requested=url.serialize().to_byte_string();__builtin_strcpy(retry_url,requested.characters());__builtin_strcpy(address_text,requested.characters());
 auto request=++navigation_request;auto previous=navigation_job;navigation_job=0;NativeHTTPS::cancel(previous);status_text="Loading HTTPS - current page remains usable";printf("NHTTPS|LOADING|id=%u\n",request);render(100,scroll_y);
 auto ticket=NativeHTTPS::fetch(move(url),65536,GC::create_function(active_document->heap(),[request,mode,target](bool ok,URL::URL const& final,HTTP::HeaderList const& headers,ReadonlyBytes bytes,unsigned){
  if(request!=navigation_request){printf("NHTTPS|STALE-NAVIGATION-SUPPRESSED\n");return;}
  navigation_job=0;pending_kind=NavKind::None;pending_target=-1;auto mime=headers.get("Content-Type"sv);
  auto type=mime.has_value()?Web::MimeSniff::MimeType::parse(*mime):Optional<Web::MimeSniff::MimeType>{};
  auto html=String::from_utf8(bytes);
  if(!ok||!type.has_value()||type->essence()!="text/html"sv||html.is_error()){status_text="Page failed - Back, Reload and address remain available";printf("NHTTPS|NAVIGATION-FAILED\n");render(100,scroll_y);return;}
  auto leaving=scroll_y;install_https(html.release_value(),final);
  auto encoded=final.serialize().to_byte_string();finish_navigation(encoded.characters(),mode,target,leaving);
 }));
 if(request==navigation_request)navigation_job=ticket;else NativeHTTPS::cancel(ticket);
}
static void stop_loading(){cancel_scroll_restore();pending_kind=NavKind::None;pending_target=-1;resources_loading=false;++navigation_request;navigation_job=0;NativeHTTPS::cancel_all();status_text="Stopped - current page kept";printf("NHTTPS|STOPPED\n");render(100,scroll_y);}
static void open_location(char const* location,NavKind mode,int target=-1){
 auto url=URL::Parser::basic_parse(StringView{location,__builtin_strlen(location)});
 if(url.has_value()&&NativeHTTPS::allowed(*url)){open_https(url.release_value(),mode,target);return;}
 if(!__builtin_strcmp(location,page_url(0)))load_page(0,false,mode,target);
 else if(!__builtin_strcmp(location,page_url(1)))load_page(1,false,mode,target);
 else{status_text="Address is outside the native HTTPS allowlist";printf("BROWSER|BLOCKED|unprovided-local-address\n");render(100,scroll_y);}
}
static void reload(){
 auto entry=history.current();if(!entry)return;
 char location[2048];__builtin_strcpy(location,retry_url[0]?retry_url:entry->url);
 auto mode=retry_kind==NavKind::Traverse&&history.get(retry_target)?NavKind::Traverse:!__builtin_strcmp(location,entry->url)?NavKind::Replace:NavKind::Push;
 open_location(location,mode,retry_target);
}
static void navigate(){char location[2048];__builtin_strcpy(location,address_text);open_location(location,NavKind::Push);}
static void traverse(int direction){
 if(direction<0&&pending_kind==NavKind::Push){stop_loading();printf("HISTORY|PENDING-PUSH-CANCELED\n");return;}
 int target=(pending_kind==NavKind::Traverse?pending_target:history.index())+direction;
 auto entry=history.get(target);if(!entry){printf("HISTORY|BOUNDARY|direction=%d\n",direction);return;}
 char location[2048];__builtin_strcpy(location,entry->url);
 printf("HISTORY|REQUEST|target=%d|direction=%d\n",target,direction);open_location(location,NavKind::Traverse,target);
}
static void back(){traverse(-1);printf("BROWSER|BACK\n");}
static void forward(){traverse(1);printf("BROWSER|FORWARD\n");}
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
static Web::DOM::Element* frontmost_control(float x,float y){
 if(page_id || x<52 || x>=748 || y<92 || y>=438)return nullptr;
 auto index=NativeFlex::frontmost_index(controls,[&](auto const& hit){return x-52>=hit.x && x-52<hit.x+hit.w && y-92+scroll_y>=hit.y && y-92+scroll_y<hit.y+hit.h;});
 return index<controls.size()?controls[index].target.ptr():nullptr;
}
#include "editing_probe.inc"
#include "editing_callback_probe.inc"
void input(unsigned kind,int a,int b,int flags){
 if(!active_document)return;
 if(kind==1){printf("BROWSER|POINTER-ACK\n");pointer_x=a/2;pointer_y=b/2;render(100,scroll_y);return;}
 if(kind==5){mouse_down_target=nullptr;address_focused=select_all=false;if(!page_id)focus_control(nullptr);return;}
 if(kind==2){float x=pointer_x,y=pointer_y;
  if(!a){release_control(frontmost_control(x,y));return;}
  if(y>=62 && y<91){if(x>=714&&x<764){stop_loading();return;}if(x>=44&&x<85){back();return;}if(x>=87&&x<140){forward();return;}if(x>=142&&x<196){reload();printf("BROWSER|RELOAD\n");return;}if(x>=202&&x<711){address_focused=select_all=true;printf("BROWSER|ADDRESS-FOCUS\n");render(100,scroll_y);return;}}
  address_focused=select_all=false;
  if(auto* element=frontmost_control(x,y)){press_control(*element);return;}
  if(x>=52&&x<748&&y>=92&&y<438)for(auto const& hit:hits)if(x-52>=hit.x && x-52<hit.x+hit.w && y-92+scroll_y>=hit.y && y-92+scroll_y<hit.y+hit.h){
    if(hit.href.bytes_as_string_view().length()>=sizeof(address_text)){status_text="Link address exceeds the navigation limit";printf("NHTTPS|LINK-REJECTED|too-long\n");render(100,scroll_y);return;}__builtin_memcpy(address_text,hit.href.bytes_as_string_view().characters_without_null_termination(),hit.href.bytes_as_string_view().length());address_text[hit.href.bytes_as_string_view().length()]=0;printf("BROWSER|LINK-CLICK\n");navigate();return;}
  render(100,scroll_y);return;
 }
 if(kind==4){cancel_scroll_restore();scroll_y=max(0.f,min(maximum_scroll,scroll_y-a*45.f));printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);render(100,scroll_y);return;}
 if(kind!=3)return;
 if(b && a==60 && (flags&4)){arm_editing_callback_probe();return;}
 if(b && a==59 && (flags&4)){run_editing_unicode_probe();return;}
 if(b && a==59){auto work=paint_work_read();printf("CONTROL|RASTER-WORK|calls=%llu|culled=%llu|bitmaps=%llu|bitmap_pixels=%llu|pixels=%llu\n",(unsigned long long)work.glyph_calls,(unsigned long long)work.glyph_culled,(unsigned long long)work.bitmap_requests,(unsigned long long)work.bitmap_pixels,(unsigned long long)work.pixel_visits);return;}
 if(b && a==62){run_link_regressions(*active_document);return;}
 if(b && a==60){++script_trial;printf("SCRIPT|TRIAL-SELECTED|%u\n",script_trial);return;}
 if(b && a==88){__builtin_strcpy(address_text,HTTPS_HOME);navigate();return;}
 if(b && a==1 && !address_focused){stop_loading();return;}
 if(b && a==61){++script_trial;load_page(1,false);return;}
 if(b && a==63){script(*active_document,"(()=>{let link=document.getElementById('override');link.addEventListener('load',__fixtureStale);link.addEventListener('error',__fixtureStale);link.href='assets/green.css';return true})()"sv);printf("LINK|NAVIGATION-ARMED\n");load_page(page_id?0:1,true);return;}
 if(b && a==64){run_link_checks(*active_document);return;}
 if(b && a==87){if(flags&1)image_trial=14;else ++image_trial;printf("IMAGE|TRIAL-SELECTED|%u\n",image_trial);return;}
 if(b && a==68){++image_trial;script_trial=0;VERIFY(image_trial<=20);load_page(0,false);return;}
 if(b && a==67){NativeResources::retirement_probe();load_page(page_id?0:1,true);return;}
 if(b && a==65){script(*active_document,"(setTimeout(__fixtureStale,80),setInterval(__fixtureStale,80),queueMicrotask(__fixtureStale),Promise.resolve().then(__fixtureStale),true)"sv);printf("WINDOW|CLEANUP-ARMED\n");load_page(page_id?0:1,true);return;}
 if(b && a==66){NativeResources::audit();NativeImages::audit(active_document->vm());NativeScripts::audit();NativeWindow::audit_retired(active_document->vm());return;}
 if(b && (((flags&2)&&(a==38||a==19)) || ((flags&4)&&(a==105||a==106)))){}
 else if(!page_id && !address_focused && form_key(a,b,flags))return;
 if(!b)return;bool ctrl=flags&2,shift=flags&1,alt=flags&4;
 if(ctrl && a==38){address_focused=select_all=true;printf("BROWSER|ADDRESS-FOCUS\n");render(100,scroll_y);return;}
 if(ctrl && a==19){reload();printf("BROWSER|RELOAD\n");return;}
 if(alt && a==105){back();return;}if(alt && a==106){forward();return;}
 if(address_focused){
  if(ctrl && a==30)select_all=true;
  else if(a==1){address_focused=select_all=false;__builtin_strcpy(address_text,https_document?committed_url:page_url(page_id));}
  else if(a==28){navigate();return;}
  else if(a==14){auto n=__builtin_strlen(address_text);if(select_all){address_text[0]=0;select_all=false;}else if(n)address_text[n-1]=0;}
  else if(!ctrl&&!alt){char c=ascii(a,shift);if(c){if(select_all){address_text[0]=0;select_all=false;}auto n=__builtin_strlen(address_text);if(n+1<sizeof(address_text)){address_text[n]=c;address_text[n+1]=0;}}}
  render(100,scroll_y);return;
 }
 if(a==103||a==104||a==108||a==109||a==102||a==107)cancel_scroll_restore();
 if(a==103 || a==104)scroll_y=max(0.f,scroll_y-(a==104?220:35));
 else if(a==108 || a==109)scroll_y=min(maximum_scroll,scroll_y+(a==109?220:35));
 else if(a==102)scroll_y=0;else if(a==107)scroll_y=maximum_scroll;else return;
 printf("BROWSER|SCROLL|y=%.0f\n",scroll_y);render(100,scroll_y);
}
void demo(Web::DOM::Document& doc,Web::Page&){
 VERIFY(paint_reject_invalid());printf("PAINT|CHECK|five-invalid-frame-requests-rejected\n");
 auto idna=URL::Parser::basic_parse("https://bücher.example/"sv);VERIFY(idna.has_value() && idna->serialize()=="https://xn--bcher-kva.example/"sv);
 VERIFY(!URL::Parser::basic_parse("http://[invalid]/"sv).has_value());printf("BROWSER|CHECK|native-URL-IDNA-and-invalid-host\n");
 NativeWindow::install_jobs(doc.vm());active_document=&doc;enabled=true;load_page(0,false);printf("BROWSER|READY|interactive-local-forms\n");
}
}
extern "C" void native_browser_document_created(Web::DOM::Document* document){
 if(!document || !NativePaint::active_document || NativePaint::active_document.ptr()==document)return;
 NativePage::clear();
 NativeScripts::retire();
 NativeResources::retire();
 NativeScripts::begin(*document);
 NativeResources::start(*document);
 NativePaint::resources_loading=true;
 NativePaint::status_text="Loading page through Ladybird navigation";
 printf("BROWSER|NAVIGATION-DOCUMENT-CREATED\n");
}
extern "C" void native_browser_pump(){
 if(!NativePaint::active_document)return;
 // Layout remains dirty until its captured scene has actually been presented.
 Web::HTML::main_thread_event_loop().perform_a_microtask_checkpoint();
 for(unsigned turn=0;turn<8;++turn)if(!Core::EventLoop::current().pump(Core::EventLoop::WaitMode::PollForEvents))break;
 NativeHTTPS::poll();NativeResources::pump();NativeScripts::pump();
 Web::HTML::main_thread_event_loop().perform_a_microtask_checkpoint();
 NativePaint::active_document->update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 if(NativePage::failure){auto reason=NativePage::failure;auto url=NativePaint::active_document->url();NativePaint::show_page_error(url,reason);return;}
 if(NativePaint::https_document && !NativePaint::showing_error && NativePaint::resources_loading && !NativePaint::navigation_job && !NativeHTTPS::pending() && !NativeLinks::pending() && !NativeScripts::pending() && !NativeImages::pending() && !NativeResources::pending()){
  NativePaint::resources_loading=false;NativePaint::status_text="HTTPS page ready";printf("SITE|IDLE|pending=0\n");NativePaint::render(101,NativePaint::scroll_y);
 }
 if(NativePaint::scroll_restore.active() && !NativePaint::navigation_job && !NativeHTTPS::pending() && !NativeLinks::pending() && !NativeScripts::pending() && !NativeImages::pending() && !NativeResources::pending()){
  if(++NativePaint::restore_quiet_turns>=2){NativePaint::scroll_y=NativePaint::scroll_restore.resolve(NativePaint::scroll_y,NativePaint::maximum_scroll,true);printf("HISTORY|SETTLED|scroll=%.0f|index=%d\n",NativePaint::scroll_y,NativePaint::history.index());NativePaint::render(101,NativePaint::scroll_y);}
 }
 if(NativePaint::rendered_capture_count!=NativePaint::capture_count)NativePaint::render(101,NativePaint::scroll_y);
}
extern "C" void native_browser_event(unsigned kind,int a,int b,int flags){NativePaint::input(kind,a,b,flags);NativePaint::check_editing_callback_probe();native_browser_pump();}

namespace NativeSelection {
void value_changed(Web::HTML::HTMLElement& element){NativePaint::input_value_changed(element);}
}
namespace NativeFocus {
void request(Web::DOM::Element& element,bool blur){
 auto document=NativePaint::active_document;
 if(!document||&element.document()!=document.ptr()||NativePage::failure)return;
 if(blur){if(document->active_element()==&element)NativePaint::focus_control(nullptr);}
 else NativePaint::focus_control(&element);
}
}
