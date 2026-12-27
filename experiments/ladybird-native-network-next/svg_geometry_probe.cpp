/* SPDX-License-Identifier: BSD-2-Clause */
// Test-only Gfx::PathImpl recorder. It is not a renderer or production backend.
#include <AK/Assertions.h>
#include <AK/NonnullOwnPtr.h>
#include <AK/Vector.h>
#include <LibGfx/Path.h>
#include <LibGfx/AffineTransform.h>
#include <LibWeb/SVG/AttributeParser.h>
#include <LibWeb/SVG/Path.h>
#include <stdio.h>
#ifdef LADYBIRD_SVG_RASTER_CANDIDATE
#include "svg_raster_api.h"
static u32 display_pixels[64*64];
static bool display_ready=false;
extern "C" u32 const* native_svg_raster_pixels(){return display_ready?display_pixels:nullptr;}
#endif
namespace {
struct Op { char type; Gfx::FloatPoint p; Gfx::FloatPoint c1{},c2{}; Gfx::FloatSize radii{}; bool large_arc=false,sweep=false; };
#ifdef LADYBIRD_SVG_ARC_CANDIDATE
struct ArcCubic { float x1,y1,x2,y2,x,y; };
extern "C" int native_svg_arc(float,float,float,float,float,float,float,u32,u32,ArcCubic*);
#endif
Vector<Op> operations;
class Recorder final : public Gfx::PathImpl {
public:
 void clear() override { own_operations.clear();operations.clear();point={};start={};invalid=false; }
 void move_to(Gfx::FloatPoint const& p) override { point=start=p;record({'M',p}); }
 void line_to(Gfx::FloatPoint const& p) override { point=p;record({'L',p}); }
 void close() override { point=start;record({'Z',point}); }
 void elliptical_arc_to(Gfx::FloatPoint p,Gfx::FloatSize r,float rotation,bool large,bool sweep) override {
#ifdef LADYBIRD_SVG_ARC_CANDIDATE
  ArcCubic segments[4]{};auto count=native_svg_arc(point.x(),point.y(),p.x(),p.y(),r.width(),r.height(),rotation,large,sweep,segments);
  if(count<0||count>4){invalid=true;operations.append({'A',p,{},{},r,large,sweep});point=p;return;}
  for(int i=0;i<count;++i){auto const& c=segments[i];own_operations.append({'C',{c.x,c.y},{c.x1,c.y1},{c.x2,c.y2}});}
  operations.append({'A',p,{},{},r,large,sweep});point=p;
#else
  (void)rotation;point=p;record({'A',p,{},{},r,large,sweep});
#endif
 }
 void arc_to(Gfx::FloatPoint,float,bool,bool) override { VERIFY_NOT_REACHED(); }
 void quadratic_bezier_curve_to(Gfx::FloatPoint c,Gfx::FloatPoint p) override { point=p;record({'Q',p,c}); }
 void cubic_bezier_curve_to(Gfx::FloatPoint c1,Gfx::FloatPoint c2,Gfx::FloatPoint p) override { point=p;record({'C',p,c1,c2}); }
 void text(Utf8View const&,Gfx::Font const&) override { VERIFY_NOT_REACHED(); }
 void text(Utf16View const&,Gfx::Font const&) override { VERIFY_NOT_REACHED(); }
 void glyph_run(Gfx::GlyphRun const&) override { VERIFY_NOT_REACHED(); }
 void offset(Gfx::FloatPoint const&) override { VERIFY_NOT_REACHED(); }
 void append_path(Gfx::Path const&) override { VERIFY_NOT_REACHED(); }
 void intersect(Gfx::Path const&) override { VERIFY_NOT_REACHED(); }
 Vector<u8> serialize_to_bytes() const override {
#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
  Vector<u8> result;if(invalid||own_operations.is_empty()||own_operations.size()>256)return result;
  u32 header[2]={NativePathMagic,(u32)own_operations.size()};result.append((u8 const*)header,sizeof(header));
  for(auto const& op:own_operations){SvgRasterCommand command{};command.kind=op.type=='M'?1:op.type=='L'?2:op.type=='Q'?3:op.type=='C'?4:op.type=='Z'?5:0;if(!command.kind)return {};command.x=op.p.x();command.y=op.p.y();command.c1x=op.c1.x();command.c1y=op.c1.y();command.c2x=op.c2.x();command.c2y=op.c2.y();result.append((u8 const*)&command,sizeof(command));}
  return result;
#else
  VERIFY_NOT_REACHED();
#endif
 }
 void deserialize_from_bytes(ReadonlyBytes) override { VERIFY_NOT_REACHED(); }
 bool is_empty() const override { return own_operations.is_empty(); }
 Gfx::FloatPoint last_point() const override { return point; }
 Gfx::FloatRect bounding_box() const override {
#ifdef LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE
  if(own_operations.is_empty())return {};
  float left=own_operations[0].p.x(),right=left,top=own_operations[0].p.y(),bottom=top;
  auto add=[&](Gfx::FloatPoint p){left=min(left,p.x());right=max(right,p.x());top=min(top,p.y());bottom=max(bottom,p.y());};
  for(auto const& op:own_operations){if(op.type=='A')return {};add(op.p);if(op.type=='Q'||op.type=='C')add(op.c1);if(op.type=='C')add(op.c2);}
  return {left,top,right-left,bottom-top};
#else
  VERIFY_NOT_REACHED();
#endif
 }
 void set_fill_type(Gfx::WindingRule) override { VERIFY_NOT_REACHED(); }
 bool contains(Gfx::FloatPoint,Gfx::WindingRule) const override { VERIFY_NOT_REACHED(); }
 NonnullOwnPtr<Gfx::PathImpl> clone() const override { return adopt_own(*new Recorder(*this)); }
 NonnullOwnPtr<Gfx::PathImpl> copy_transformed(Gfx::AffineTransform const& transform) const override {
  auto copy=adopt_own(*new Recorder(*this));
  auto map=[&](Gfx::FloatPoint p){return Gfx::FloatPoint{transform.a()*p.x()+transform.c()*p.y()+transform.e(),transform.b()*p.x()+transform.d()*p.y()+transform.f()};};
  for(auto& op:copy->own_operations){VERIFY(op.type!='A');op.p=map(op.p);if(op.type=='Q'||op.type=='C')op.c1=map(op.c1);if(op.type=='C')op.c2=map(op.c2);}
  if(!copy->own_operations.is_empty()){copy->point=map(point);copy->start=map(start);}
  return copy;
 }
 NonnullOwnPtr<Gfx::PathImpl> place_text_along(Utf8View const&,Gfx::Font const&) const override { VERIFY_NOT_REACHED(); }
 NonnullOwnPtr<Gfx::PathImpl> place_text_along(Utf16View const&,Gfx::Font const&) const override { VERIFY_NOT_REACHED(); }
 String to_svg_string() const override { VERIFY_NOT_REACHED(); }
private:
 void record(Op const& op){own_operations.append(op);operations.append(op);}
 Vector<Op> own_operations;Gfx::FloatPoint point{},start{};bool invalid=false;
};
bool at(size_t i,char type,float x,float y){return i<operations.size()&&operations[i].type==type&&operations[i].p.x()==x&&operations[i].p.y()==y;}
}
namespace Gfx {
PathImpl::~PathImpl()=default;
NonnullOwnPtr<PathImpl> PathImpl::create(){operations.clear();return adopt_own(*new Recorder);}
}
extern "C" bool native_svg_geometry_probe(){
 using Web::SVG::AttributeParser;
 operations.clear();
 auto instructions=AttributeParser::parse_path_data("M10 20 L30 40 h5 v-2 Z"sv);
 auto path=instructions.to_gfx_path();
 bool lines=operations.size()==5&&at(0,'M',10,20)&&at(1,'L',30,40)&&at(2,'L',35,40)&&at(3,'L',35,38)&&at(4,'Z',10,20)&&path.last_point().x()==10;
 operations.clear();
 auto curves=AttributeParser::parse_path_data("M0 0 c1 2 3 4 5 6 Q7 8 9 10 A5 6 0 0 1 20 30"sv);
 auto path2=curves.to_gfx_path();
 bool curve=operations.size()==4&&at(0,'M',0,0)&&at(1,'C',5,6)&&at(2,'Q',9,10)&&at(3,'A',20,30)&&path2.last_point().y()==30
  &&operations[1].c1.x()==1&&operations[1].c1.y()==2&&operations[1].c2.x()==3&&operations[1].c2.y()==4
  &&operations[2].c1.x()==7&&operations[2].c1.y()==8&&operations[3].radii.width()==5&&operations[3].radii.height()==6
  &&!operations[3].large_arc&&operations[3].sweep;
 bool ok=lines&&curve;printf("SVG-GEOMETRY|CHECK|upstream-conversion|ok=%u|lines=%u|curves=%u\n",ok,lines,curve);
#ifdef LADYBIRD_SVG_RASTER_CANDIDATE
 operations.clear();
 auto rect=AttributeParser::parse_path_data("M8 8 L56 8 L56 56 L8 56 Z"sv);auto gfx_rect=rect.to_gfx_path();
 SvgRasterCommand cmds[5]{};bool mapped=operations.size()==5;
 for(size_t i=0;i<operations.size()&&i<5;++i){auto op=operations[i];cmds[i].kind=op.type=='M'?1:op.type=='L'?2:op.type=='Z'?5:0;cmds[i].x=op.p.x();cmds[i].y=op.p.y();mapped=mapped&&cmds[i].kind;}
 u8 pixels[64*64*4]{};bool drawn=mapped&&native_svg_raster(cmds,5,pixels,sizeof(pixels),64,64,0xffff0000,0);
 auto center=(32*64+32)*4;bool inside=drawn&&pixels[center]==255&&pixels[center+1]==0&&pixels[center+2]==0&&pixels[center+3]==255;
 bool outside=pixels[0]==0&&pixels[1]==0&&pixels[2]==0&&pixels[3]==0;
 SvgRasterCommand bad[1]{};bad[0].kind=99;u8 guard[4]={17,18,19,20};
 bool denied=!native_svg_raster(bad,1,guard,sizeof(guard),1,1,0xffff0000,0)&&guard[0]==17&&guard[1]==18&&guard[2]==19&&guard[3]==20;
 bool raster=inside&&outside&&denied;
 display_ready=raster;
 if(raster)for(size_t i=0;i<64*64;++i){unsigned a=pixels[i*4+3];unsigned r=a?min(255u,unsigned(pixels[i*4])*255/a):0;unsigned g=a?min(255u,unsigned(pixels[i*4+1])*255/a):0;unsigned b=a?min(255u,unsigned(pixels[i*4+2])*255/a):0;display_pixels[i]=(a<<24)|(r<<16)|(g<<8)|b;}
 printf("SVG-RASTER|CHECK|filled-path|ok=%u|inside=%u|outside=%u|denied=%u\n",raster,inside,outside,denied);ok=ok&&raster;
#endif
 return ok;
}

#if defined(LADYBIRD_SVG_RASTER_CANDIDATE) && defined(LADYBIRD_SVG_DOM_PATH_CANDIDATE)
// Test fixture only. No caller may invoke this concurrently with another probe.
static u32 dom_pixels[64*64];
static bool dom_ready=false;
extern "C" u32 const* native_svg_dom_pixels(){return dom_ready?dom_pixels:nullptr;}
extern "C" bool native_svg_dom_path(char const* data,size_t length){
 using namespace Web::SVG;
 dom_ready=false;
 if(!data||!length||length>4096)return false;
 auto path=AttributeParser::parse_path_data(StringView{data,length});
 auto instructions=path.instructions();
 if(instructions.is_empty()||instructions.size()>256)return false;
 for(auto const& instruction:instructions){
  size_t count=0;
  switch(instruction.type){
   case PathInstructionType::Move:case PathInstructionType::Line:case PathInstructionType::SmoothQuadraticBezierCurve:count=2;break;
   case PathInstructionType::HorizontalLine:case PathInstructionType::VerticalLine:count=1;break;
   case PathInstructionType::Curve:count=6;break;
   case PathInstructionType::SmoothCurve:case PathInstructionType::QuadraticBezierCurve:count=4;break;
#if defined(LADYBIRD_SVG_ARC_CANDIDATE) && defined(LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE)
   case PathInstructionType::EllipticalArc:count=7;break;
#endif
   case PathInstructionType::ClosePath:count=0;break;
   default:return false;
  }
  if(instruction.data.size()!=count)return false;
  for(auto value:instruction.data)if(!__builtin_isfinite(value)||__builtin_fabsf(value)>4096)return false;
 }
 operations.clear();auto gfx=path.to_gfx_path();
#if defined(LADYBIRD_SVG_ARC_CANDIDATE) && defined(LADYBIRD_DISPLAY_LIST_PATH_CANDIDATE)
 auto bytes=gfx.serialize_to_bytes();if(bytes.size()<8)return false;u32 header[2]{};__builtin_memcpy(header,bytes.data(),8);
 if(header[0]!=NativePathMagic||!header[1]||header[1]>256||bytes.size()!=8+header[1]*sizeof(SvgRasterCommand))return false;
 SvgRasterCommand cmds[256]{};__builtin_memcpy(cmds,bytes.data()+8,header[1]*sizeof(SvgRasterCommand));auto command_count=header[1];
#else
 if(operations.is_empty()||operations.size()>256)return false;
 SvgRasterCommand cmds[256]{};
 for(size_t i=0;i<operations.size();++i){auto op=operations[i];
  cmds[i].kind=op.type=='M'?1:op.type=='L'?2:op.type=='Q'?3:op.type=='C'?4:op.type=='Z'?5:0;
  if(!cmds[i].kind)return false;
  cmds[i].x=op.p.x();cmds[i].y=op.p.y();cmds[i].c1x=op.c1.x();cmds[i].c1y=op.c1.y();cmds[i].c2x=op.c2.x();cmds[i].c2y=op.c2.y();
 }
 auto command_count=operations.size();
#endif
 u8 rgba[64*64*4]{};
 if(!native_svg_raster(cmds,command_count,rgba,sizeof(rgba),64,64,0xffff0000,0))return false;
 for(size_t i=0;i<64*64;++i){unsigned a=rgba[i*4+3];unsigned r=a?min(255u,unsigned(rgba[i*4])*255/a):0;unsigned g=a?min(255u,unsigned(rgba[i*4+1])*255/a):0;unsigned b=a?min(255u,unsigned(rgba[i*4+2])*255/a):0;dom_pixels[i]=(a<<24)|(r<<16)|(g<<8)|b;}
 dom_ready=true;return true;
}
#endif
