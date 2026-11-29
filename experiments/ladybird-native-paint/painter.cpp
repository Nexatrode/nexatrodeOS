/* SPDX-License-Identifier: BSD-2-Clause */
#include "paint.h"
#include "frame.h"
#include "native_css.h"
#include "parser_bridge.h"
#include <AK/Vector.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/Navigable.h>
#include <LibWeb/Layout/LayoutState.h>
#include <LibWeb/Layout/Viewport.h>
#include <LibWeb/Layout/Box.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <LibGfx/TextLayout.h>
#include <stdio.h>
extern "C" {
void paint_clip(int,int,int,int);void paint_rect(float,float,float,float,uint32_t);
void paint_glyph(float,float,float,unsigned,uint32_t);void paint_begin();unsigned paint_end();uint64_t paint_hash();
unsigned paint_present();
int paint_reject_invalid();
}
namespace NativePaint {
struct Command {bool glyph;float x,y,w,h;uint32_t color,id;};
static Vector<Command> commands;
static bool enabled;
static unsigned capture_count;
static float viewport_width=696;
static uint32_t color(Gfx::Color c){return uint32_t(c.alpha())<<24|uint32_t(c.red())<<16|uint32_t(c.green())<<8|c.blue();}
static void rect(float x,float y,float w,float h,uint32_t c){if((c>>24) && w>0 && h>0){VERIFY(commands.size()<32768);commands.append({false,x,y,w,h,c,0});}}
void capture(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport){
 if(!enabled)return;commands.clear();unsigned boxes=0,glyphs=0;
 viewport.for_each_in_inclusive_subtree_of_type<Web::Layout::Box>([&](auto const& box){
  VERIFY(++boxes<=2048);auto const& used=state.get(box);auto origin=used.cumulative_offset();
  auto x=origin.x().to_float(),y=origin.y().to_float();auto const& style=box.computed_values();
  float l=(used.border_box_left()-used.padding_left).to_float(),r=(used.border_box_right()-used.padding_right).to_float(),t=(used.border_box_top()-used.padding_top).to_float(),b=(used.border_box_bottom()-used.padding_bottom).to_float();
  float bx=x-used.border_box_left().to_float(),by=y-used.border_box_top().to_float(),bw=used.border_box_width().to_float(),bh=used.border_box_height().to_float();
  rect(bx,by,bw,bh,color(style.background_color()));
  rect(bx,by,bw,t,color(style.border_top().color));rect(bx,by+bh-b,bw,b,color(style.border_bottom().color));
  rect(bx,by,l,bh,color(style.border_left().color));rect(bx+bw-r,by,r,bh,color(style.border_right().color));
  for(auto const& line:used.line_boxes)for(auto const& fragment:line.fragments()){
   auto run=fragment.glyph_run();if(!run)continue;VERIFY(fragment.writing_mode()==Web::CSS::WritingMode::HorizontalTb);
   auto off=fragment.offset();auto baseline=y+off.y().to_float()+fragment.baseline().to_float();
   auto const& font=run->font();auto c=color(fragment.layout_node().computed_values().color());
   for(auto const& glyph:run->glyphs()){
    VERIFY(++glyphs<16384 && commands.size()<32768);
    commands.append({true,x+off.x().to_float()+glyph.position.x(),baseline+glyph.position.y()+font.pixel_metrics().ascent,font.pixel_size(),0,c,glyph.glyph_id});
   }
  }
  return Web::TraversalDecision::Continue;
 });
 ++capture_count;printf("PAINT|CAPTURE|%u|boxes=%u|glyphs=%u|commands=%zu\n",capture_count,boxes,glyphs,commands.size());
 VERIFY(boxes>3 && glyphs>40);
}
static void text(float x,float baseline,float size,StringView utf8,uint32_t c){
 // FontPlugin accepts points; this host decoration requests CSS pixel sizes.
 auto font=Web::Platform::FontPlugin::the().default_font(size*.75f);auto string=Utf16String::from_utf8(utf8);
 auto run=Gfx::shape_text({},0,string.utf16_view(),*font,Gfx::GlyphRun::TextType::Ltr);
 for(auto const& g:run->glyphs())paint_glyph(x+g.position.x(),baseline+g.position.y()+font->pixel_metrics().ascent,font->pixel_size(),g.glyph_id,c);
}
static uint64_t render(unsigned phase,float scroll){
 paint_begin();paint_rect(0,0,800,500,0xff081b2c);
 // Native window decoration is outside the HTML content, like a browser host.
 auto window_width=viewport_width+32;float wx=(800-window_width)/2,wy=22;
 paint_rect(wx+4,wy+7,window_width,456,0xff04121f);paint_rect(wx,wy,window_width,456,0xffb7d8e7);
 paint_rect(wx+1,wy+1,window_width-2,454,0xfff7f9fd);paint_rect(wx+1,wy+1,window_width-2,39,0xff102b40);
 paint_rect(wx+17,wy+17,8,8,0xff69e0d2);text(wx+36,wy+26,14,"Ladybird"sv,0xffe6f4fa);
 text(wx+118,wy+26,11,"Native on NexatrodeOS"sv,0xffa2bfce);
 paint_rect(wx+1,wy+40,window_width-2,29,0xffe8eef6);
 text(wx+16,wy+59,11,"nexatrode://local/first-page"sv,0xff45627c);
 float ox=wx+16,oy=wy+70;paint_clip(int(ox*2),int(oy*2),int(viewport_width*2),692);
 paint_rect(ox,oy,viewport_width,346,0xfff7f9fd);
 for(auto const& c:commands)if(c.glyph)paint_glyph(ox+c.x,oy+c.y-scroll,c.w,c.id,c.color);else paint_rect(ox+c.x,oy+c.y-scroll,c.w,c.h,c.color);
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_rect(wx+1,wy+416,window_width-2,39,0xffe8eef6);
 text(wx+16,wy+440,11,"Local HTML + CSS + upstream layout + native pixels"sv,0xff45627c);
 text(33,493,10,"Disposable UTM - no wallet, chats, disk or network"sv,0xff86a9bd);
 auto revision=paint_end();VERIFY(paint_present()==0);
 auto hash=paint_hash();printf("PAINT|FRAME|phase=%u|revision=%u|hash=%llu|width=%.0f|scroll=%.0f\n",phase,revision,(unsigned long long)hash,viewport_width,scroll);return hash;
}
static void wait_capture(){uint64_t start,f,n;asm volatile("mrs %0,cntpct_el0":"=r"(start));asm volatile("mrs %0,cntfrq_el0":"=r"(f));do{asm volatile("mrs %0,cntpct_el0":"=r"(n));}while(n-start<f*3);}
static void script(Web::DOM::Document& doc,StringView source){auto parsed=JS::Script::parse(source,doc.realm(),"native-visible-page"sv);VERIFY(!parsed.is_error());auto value=doc.vm().run(*parsed.release_value());VERIFY(!value.is_error());}
void demo(Web::DOM::Document& doc,Web::Page&){
 VERIFY(paint_reject_invalid());printf("PAINT|CHECK|five-invalid-frame-requests-rejected\n");
 auto nav=doc.navigable();VERIFY(nav);doc.remove_all_children();
 NativeHTML::parse(doc,R"HTML(<!doctype html><html><head><title>Native Ladybird</title></head><body>
 <p id="kicker">LADYBIRD / NATIVE ENGINE EXPERIMENT</p>
 <h1 id="title">A first page, drawn natively.</h1>
 <p id="intro">This page starts as HTML and CSS. Ladybird builds the real DOM, computes styles, shapes the text and calculates every line before NexatrodeOS draws the pixels.</p>
 <div id="card"><h2>From source to screen</h2><p>Real block layout. Real glyph runs. A small native painter, connected to the VirtIO display.</p><p id="status">JavaScript will update this paragraph after the first frame.</p></div>
 <p id="sample">Office ligatures: ffi. Unicode text: café, naïve, résumé. Text wraps when the viewport changes.</p>
 <p id="below">Scrolling keeps the content clipped inside the page, while the window decoration stays in place.</p>
 <p id="last">The next steps are more painting features, interactive input, links and images.</p>
 </body></html>)HTML"sv,false);
 NativeCSS::install(doc,R"CSS(body{font-family:sans-serif;font-size:17px;color:#23374f;background-color:#f7f9fd;margin-left:22px;margin-right:22px;margin-top:18px;}
 p{margin-top:0px;margin-bottom:16px;}h1{font-size:32px;margin-top:0px;margin-bottom:15px;}h2{font-size:21px;margin-top:0px;margin-bottom:12px;}
 #kicker{font-size:11px;color:#177d87;margin-bottom:13px;}#intro{margin-bottom:22px;}
 #card{background-color:#e6f0f8;padding-left:18px;padding-right:18px;padding-top:16px;padding-bottom:5px;border-left-width:3px;border-left-style:solid;border-left-color:#2fb6ad;margin-bottom:20px;}
 #status{color:#177d87;font-size:14px;}#sample,#below,#last{font-size:14px;color:#55708b;}
 .updated{color:#176d57;background-color:#dcf4e8;}
 )CSS"sv);
 enabled=true;nav->set_viewport_size({696,346});doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);
 auto initial=render(0,0);wait_capture();
 viewport_width=420;nav->set_viewport_size({420,346});doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);VERIFY(render(1,0)!=initial);wait_capture();
 viewport_width=696;nav->set_viewport_size({696,346});doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);VERIFY(render(2,0)==initial);wait_capture();
 script(doc,"document.getElementById('status').textContent='JavaScript updated the real DOM. The page was laid out and drawn again.';document.getElementById('status').className='updated';"sv);
 doc.update_layout(Web::DOM::UpdateLayoutReason::Debugging);auto changed=render(3,0);VERIFY(changed!=initial);wait_capture();
 VERIFY(render(4,110)!=changed);wait_capture();
 doc.heap().collect_garbage();VERIFY(render(5,0)==changed);
 printf("PAINT|PASS|visible-native-page-resize-JS-scroll-GC\n");
}
}
