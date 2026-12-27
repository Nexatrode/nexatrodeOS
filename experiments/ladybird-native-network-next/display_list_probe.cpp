/* SPDX-License-Identifier: BSD-2-Clause */
// Test-only: exercise upstream Ladybird display list recording in the guest.
#include <AK/RefPtr.h>
#include <LibGfx/Color.h>
#include <LibWeb/Painting/AccumulatedVisualContext.h>
#include <LibWeb/Painting/DisplayList.h>
#include <LibWeb/Painting/DisplayListCommand.h>
#include <LibWeb/Painting/DisplayListRecorder.h>
#include <LibWeb/Painting/DisplayListResourceStorage.h>
#include <stdio.h>
#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
#include "svg_raster_api.h"
#include <LibWeb/SVG/AttributeParser.h>
#include <LibGfx/AffineTransform.h>
#endif
static RefPtr<Web::Painting::DisplayList> replay_list;
#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
static RefPtr<Web::Painting::DisplayList> path_replay_list;
extern "C" void paint_rgba(float,float,float,float,u32 const*,unsigned,unsigned);
#endif
extern "C" void paint_rect(float,float,float,float,u32);
extern "C" bool native_display_list_replay(float,float);
extern "C" bool native_display_list_probe(){
 using namespace Web::Painting;
 auto tree=AccumulatedVisualContextTree::create();
 auto list=DisplayList::create(tree);
 DisplayListResourceStorage resources;
 DisplayListRecorder recorder(*list,tree,resources);
 recorder.fill_rect({3,4,20,30},Gfx::Color(255,0,0,255));
 recorder.fill_rect({5,5,2,2},Gfx::Color(0,0,0,0));
 recorder.fill_rect({1,1,0,4},Gfx::Color(255,0,0,255));
 unsigned count=0;bool correct=true;
 list->for_each_command_header([&](auto header,ReadonlyBytes payload){
  ++count;if(header.type!=DisplayListCommandType::FillRect){correct=false;return;}
  auto rect=read_display_list_object<FillRect>(payload);
  correct=correct&&header.has_bounding_rect&&rect.rect.x()==3&&rect.rect.y()==4&&rect.rect.width()==20&&rect.rect.height()==30&&rect.color.red()==255&&rect.color.green()==0&&rect.color.alpha()==255;
 });
 bool ok=correct&&count==1&&list->command_byte_size()>0;
 replay_list=ok?RefPtr<Web::Painting::DisplayList>{list}:nullptr;
#ifdef LADYBIRD_DISPLAY_LIST_REPLAY_CANDIDATE
 auto unsupported=DisplayList::create(tree);DisplayListRecorder unsupported_recorder(*unsupported,tree,resources);
 unsupported_recorder.fill_ellipse({1,1,10,10},Gfx::Color(255,0,0,255));
 replay_list=unsupported;bool denied=!native_display_list_replay(0,0);
 printf("DISPLAY-LIST|REPLAY|unsupported-denied=%u\n",denied);ok=ok&&denied;
 replay_list=ok?RefPtr<Web::Painting::DisplayList>{list}:nullptr;
#endif
 printf("DISPLAY-LIST|CHECK|rect-commands|ok=%u|count=%u\n",ok,count);
#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
 auto path_list=DisplayList::create(tree);DisplayListRecorder path_recorder(*path_list,tree,resources);
 auto path=Web::SVG::AttributeParser::parse_path_data("M8 8 L56 8 L56 56 L8 56 Z"sv).to_gfx_path();
#ifdef LADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE
 // Both independent paths remain alive before either is recorded.
 auto ring=Web::SVG::AttributeParser::parse_path_data("M16 16 L48 16 L48 48 L16 48 Z M24 24 L40 24 L40 40 L24 40 Z"sv).to_gfx_path();
#endif
#ifdef LADYBIRD_PATH_CLONE_CANDIDATE
 auto before=path.serialize_to_bytes();auto copy=path;copy.line_to({42,42});auto after=path.serialize_to_bytes();auto changed=copy.serialize_to_bytes();
 bool clone_ok=before==after&&changed.size()>after.size()&&path.last_point().x()==8&&path.last_point().y()==8&&copy.last_point().x()==42&&copy.last_point().y()==42;
 auto display_copy=path;printf("DISPLAY-LIST|CHECK|path-clone|ok=%u\n",clone_ok);ok=ok&&clone_ok;
#ifdef LADYBIRD_PATH_TRANSFORM_CANDIDATE
 auto moved=path.copy_transformed(Gfx::AffineTransform{1,0,0,1,5,7});auto bounds=moved.bounding_box();
 bool transform_ok=bounds.x()==13&&bounds.y()==15&&bounds.width()==48&&bounds.height()==48&&path.last_point().x()==8&&moved.last_point().x()==13;
 auto restored=moved.copy_transformed(Gfx::AffineTransform{1,0,0,1,-5,-7});transform_ok=transform_ok&&restored.serialize_to_bytes()==before;
 auto curves=Web::SVG::AttributeParser::parse_path_data("M1 2 Q3 4 5 6 C7 8 9 10 11 12"sv).to_gfx_path();auto scaled=curves.copy_transformed(Gfx::AffineTransform{2,0,0,3,4,5});
 auto expected=Web::SVG::AttributeParser::parse_path_data("M6 11 Q10 17 14 23 C18 29 22 35 26 41"sv).to_gfx_path();transform_ok=transform_ok&&scaled.serialize_to_bytes()==expected.serialize_to_bytes()&&curves.last_point().x()==11;
 display_copy=move(restored);printf("DISPLAY-LIST|CHECK|path-transform|ok=%u\n",transform_ok);ok=ok&&transform_ok;
#endif
#ifdef LADYBIRD_SVG_ARC_CANDIDATE
 auto circle=Web::SVG::AttributeParser::parse_path_data("M32 8 A24 24 0 1 1 32 56 A24 24 0 1 1 32 8 Z"sv).to_gfx_path();
 auto shifted=circle.copy_transformed(Gfx::AffineTransform{1,0,0,1,3,4});auto encoded=shifted.serialize_to_bytes();u32 head[2]{};bool arc_ok=encoded.size()>=8;
 if(arc_ok)__builtin_memcpy(head,encoded.data(),8);arc_ok=arc_ok&&head[0]==NativePathMagic&&head[1]>2&&head[1]<=32&&encoded.size()==8+head[1]*sizeof(SvgRasterCommand);
 SvgRasterCommand arc_commands[32]{};if(arc_ok)__builtin_memcpy(arc_commands,encoded.data()+8,head[1]*sizeof(SvgRasterCommand));
 u8 arc_pixels[64*64*4]{};arc_ok=arc_ok&&native_svg_raster(arc_commands,head[1],arc_pixels,sizeof(arc_pixels),64,64,0xffff0000,0);
 arc_ok=arc_ok&&arc_pixels[(36*64+35)*4+3]==255&&arc_pixels[3]==0&&circle.last_point().x()==32&&shifted.last_point().x()==35;
 printf("DISPLAY-LIST|CHECK|arc-transform|ok=%u\n",arc_ok);ok=ok&&arc_ok;
#endif
 DisplayListRecorder::FillPathParams params{.path=move(display_copy),.opacity=1.0f,.paint_style_or_color=Gfx::Color(255,0,0,255),.winding_rule=Gfx::WindingRule::Nonzero};
#else
 DisplayListRecorder::FillPathParams params{.path=move(path),.opacity=1.0f,.paint_style_or_color=Gfx::Color(255,0,0,255),.winding_rule=Gfx::WindingRule::Nonzero};
#endif
 path_recorder.fill_path(move(params));
#ifdef LADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE
 DisplayListRecorder::FillPathParams ring_params{.path=move(ring),.opacity=0.5f,.paint_style_or_color=Gfx::Color(0,0,255,255),.winding_rule=Gfx::WindingRule::EvenOdd};path_recorder.fill_path(move(ring_params));
#endif
 unsigned path_count=0;bool path_valid=true;
 path_list->for_each_command_header([&](auto header,ReadonlyBytes payload){++path_count;if(header.type!=DisplayListCommandType::FillPath||payload.size()<sizeof(FillPath)){path_valid=false;return;}auto command=read_display_list_object<FillPath>(payload);path_valid=path_valid&&command.path_data.size>0&&((path_count==1&&command.path_bounding_rect.width()==48&&command.path_bounding_rect.height()==48)||(path_count==2&&command.path_bounding_rect.width()==32&&command.path_bounding_rect.height()==32));});
#ifdef LADYBIRD_DISPLAY_LIST_STYLE_CANDIDATE
 bool path_ok=path_valid&&path_count==2;printf("DISPLAY-LIST|CHECK|path-style|ok=%u\n",path_ok);
#else
 bool path_ok=path_valid&&path_count==1;
#endif
 path_replay_list=path_ok?RefPtr<DisplayList>{path_list}:nullptr;printf("DISPLAY-LIST|CHECK|path-command|ok=%u|count=%u\n",path_ok,path_count);ok=ok&&path_ok;
#endif
 return ok;
}

// This adapter accepts only internally recorded FillRect commands at the root
// context. It is fixture-only; it does not deserialize page-controlled data.
extern "C" bool native_display_list_replay(float ox,float oy){
 using namespace Web::Painting;
 if(!replay_list || replay_list->command_byte_size()>4096)return false;
 bool valid=true;unsigned count=0;
 replay_list->for_each_command_header([&](auto header,ReadonlyBytes payload){
  if(++count>64 || header.type!=DisplayListCommandType::FillRect || header.context_index.value()!=0 || payload.size()<sizeof(FillRect)){valid=false;return;}
  auto command=read_display_list_object<FillRect>(payload);auto rect=command.rect;
  if(rect.x()<-4096||rect.x()>4096||rect.y()<-4096||rect.y()>4096||rect.width()<0||rect.width()>4096||rect.height()<0||rect.height()>4096)valid=false;
 });
 if(!valid||!count)return false;
 replay_list->for_each_command_header([&](auto,ReadonlyBytes payload){
  auto command=read_display_list_object<FillRect>(payload);auto color=command.color;auto rect=command.rect;
  u32 argb=(u32(color.alpha())<<24)|(u32(color.red())<<16)|(u32(color.green())<<8)|u32(color.blue());
  paint_rect(ox+rect.x(),oy+rect.y(),rect.width(),rect.height(),argb);
 });
 return true;
}

#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
// Fixed test path only. NativePathMagic denotes the test recorder format, not
// Skia's serialized path format. No page-controlled serialized data is accepted.
extern "C" bool native_display_list_replay_path(float ox,float oy){
 using namespace Web::Painting;if(!path_replay_list||path_replay_list->command_byte_size()>16384)return false;
 struct Prepared { SvgRasterCommand commands[256]{};size_t count=0;u32 color=0;u32 winding=0; };
 Prepared prepared[2]{};bool valid=true;unsigned entries=0;
 path_replay_list->for_each_command_header([&](auto header,ReadonlyBytes payload){
  if(++entries>2||header.type!=DisplayListCommandType::FillPath||header.context_index.value()!=0||payload.size()<sizeof(FillPath)){valid=false;return;}
  auto cmd=read_display_list_object<FillPath>(payload);auto span=cmd.path_data;auto& out=prepared[entries-1];
  if(cmd.paint_kind!=PathPaintKind::Color||!__builtin_isfinite(cmd.opacity)||cmd.opacity<0||cmd.opacity>1||(cmd.winding_rule!=Gfx::WindingRule::Nonzero&&cmd.winding_rule!=Gfx::WindingRule::EvenOdd)||span.offset>payload.size()||span.size>payload.size()-span.offset||span.size<8){valid=false;return;}
  auto data=payload.slice(span.offset,span.size);u32 head[2]{};__builtin_memcpy(head,data.data(),8);
  if(head[0]!=NativePathMagic||head[1]==0||head[1]>256||span.size!=8+head[1]*sizeof(SvgRasterCommand)){valid=false;return;}
  out.count=head[1];__builtin_memcpy(out.commands,data.data()+8,out.count*sizeof(SvgRasterCommand));
  for(size_t i=0;i<out.count;++i){auto const& c=out.commands[i];if(c.kind<1||c.kind>5||!__builtin_isfinite(c.x)||!__builtin_isfinite(c.y)||!__builtin_isfinite(c.c1x)||!__builtin_isfinite(c.c1y)||!__builtin_isfinite(c.c2x)||!__builtin_isfinite(c.c2y)||__builtin_fabsf(c.x)>4096||__builtin_fabsf(c.y)>4096||__builtin_fabsf(c.c1x)>4096||__builtin_fabsf(c.c1y)>4096||__builtin_fabsf(c.c2x)>4096||__builtin_fabsf(c.c2y)>4096)valid=false;}
  unsigned alpha=(unsigned)(cmd.color.alpha()*cmd.opacity+0.5f);out.color=(alpha<<24)|(u32(cmd.color.red())<<16)|(u32(cmd.color.green())<<8)|cmd.color.blue();out.winding=cmd.winding_rule==Gfx::WindingRule::EvenOdd?1:0;
 });
 if(!valid||!entries)return false;
 for(unsigned index=0;index<entries;++index){auto& item=prepared[index];u8 rgba[64*64*4]{};if(!native_svg_raster(item.commands,item.count,rgba,sizeof(rgba),64,64,item.color,item.winding))return false;
  u32 pixels[64*64]{};for(size_t i=0;i<64*64;++i){unsigned a=rgba[i*4+3];unsigned r=a?min(255u,unsigned(rgba[i*4])*255/a):0;unsigned g=a?min(255u,unsigned(rgba[i*4+1])*255/a):0;unsigned b=a?min(255u,unsigned(rgba[i*4+2])*255/a):0;pixels[i]=(a<<24)|(r<<16)|(g<<8)|b;}
  paint_rgba(ox,oy,64,64,pixels,64,64);
 }
 return true;
}
#endif
