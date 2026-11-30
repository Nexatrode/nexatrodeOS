// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
#include <math.h>

// Shared by the native frontend and sanitizer tests. Ranges are UTF-16 offsets
// in the real input value, never a second editable string or selection model.
namespace NativeEditing {
struct Range {size_t start,end;bool backward;};
enum class Move {Left,Right,Home,End};
struct Window {bool valid;size_t start,end;};
inline Range dom_range(size_t length,size_t start,size_t end,bool backward){
 start=start<length?start:length;end=end<length?end:length;
 if(start>end)start=end;
 return {start,end,backward&&start!=end};
}
template<class Bounds> size_t lower(Bounds const& bounds,size_t offset){
 size_t first=0,last=bounds.size();while(first<last){auto middle=first+(last-first)/2;if(bounds[middle]<offset)first=middle+1;else last=middle;}return first;
}
template<class Bounds> size_t floor_boundary(Bounds const& bounds,size_t offset){
 auto index=lower(bounds,offset);if(index<bounds.size()&&bounds[index]==offset)return offset;return index?bounds[index-1]:0;
}
template<class Bounds> size_t ceil_boundary(Bounds const& bounds,size_t offset){
 auto index=lower(bounds,offset);return index<bounds.size()?bounds[index]:bounds[bounds.size()-1];
}
template<class Bounds> Range move_range(Range range,Bounds const& bounds,Move motion,bool shift){
 if(!bounds.size())return {0,0,false};
 auto length=size_t(bounds[bounds.size()-1]);range=dom_range(length,range.start,range.end,range.backward);
 auto anchor=range.backward?range.end:range.start,focus=range.backward?range.start:range.end;
 size_t next=focus;
 if(motion==Move::Home)next=0;
 else if(motion==Move::End)next=length;
 else if(!shift&&range.start!=range.end)next=motion==Move::Left?floor_boundary(bounds,range.start):ceil_boundary(bounds,range.end);
 else if(motion==Move::Left){auto i=lower(bounds,focus);next=i?bounds[i-1]:0;}
 else {auto i=lower(bounds,focus);if(i<bounds.size()&&bounds[i]==focus)++i;next=i<bounds.size()?bounds[i]:length;}
 if(!shift)return {next,next,false};
 return {next<anchor?next:anchor,next<anchor?anchor:next,next<anchor};
}
template<class Bounds> Range erase_range(Range range,Bounds const& bounds,bool backward){
 if(!bounds.size())return {0,0,false};
 range=dom_range(bounds[bounds.size()-1],range.start,range.end,range.backward);
 if(range.start!=range.end)return range; // Explicit script ranges retain code-unit semantics.
 auto at=lower(bounds,range.start);
 if(at<bounds.size()&&bounds[at]!=range.start)return {at?size_t(bounds[at-1]):0,size_t(bounds[at]),false};
 if(backward)return {at?size_t(bounds[at-1]):0,range.end,false};
 return {range.start,at+1<bounds.size()?size_t(bounds[at+1]):range.end,false};
}
inline bool allow_insert(size_t length,Range range,size_t inserted){
 if(range.start>range.end||range.end>length)return false;
 if(!inserted)return true;
 auto remaining=length-(range.end-range.start);
 return remaining<=96&&inserted<=96-remaining;
}
template<class Bounds> Window shape_window(Bounds const& bounds,size_t total,size_t focus,size_t budget=4096){
 if(!bounds.size()||bounds[0]!=0||bounds[bounds.size()-1]!=total||focus>total||!budget)return {false,0,0};
 // The producer validates monotonic boundaries. Binary searches avoid walking
 // a 65,536-unit field on each frame; only this bounded window gets shaped.
 auto cluster_start=floor_boundary(bounds,focus),cluster_end=ceil_boundary(bounds,focus);
 if(cluster_end-cluster_start>budget)return {false,0,0};
 auto half=budget/2+budget%2;auto wanted=focus>half?focus-half:0;
 auto start=ceil_boundary(bounds,wanted);
 if(start>cluster_start)start=cluster_start;
 auto available=total-start;
 auto end=floor_boundary(bounds,start+(available<budget?available:budget));
 if(end<cluster_end){start=ceil_boundary(bounds,cluster_end>budget?cluster_end-budget:0);end=floor_boundary(bounds,start+((total-start)<budget?(total-start):budget));}
 if((total&&start==end)||start>cluster_start||end<cluster_end||end-start>budget)return {false,0,0};
 return {true,start,end};
}
template<class Glyphs> bool cluster_positions(Glyphs const& glyphs,size_t units,float* positions,size_t capacity){
 if(units>4096||!positions||capacity<=units)return false;
 // Validate before touching output. HarfBuzz's native bridge places cluster
 // length on the final glyph; preceding marks/ligature components have zero.
 size_t consumed=0;float pen=0,group=0;
 for(auto const& glyph:glyphs){
  if(!__builtin_isfinite(glyph.glyph_width)||glyph.glyph_width<0)return false;
  group+=glyph.glyph_width;pen+=glyph.glyph_width;
  if(!__builtin_isfinite(group)||!__builtin_isfinite(pen))return false;
  auto length=size_t(glyph.length_in_code_units);if(length>units-consumed)return false;
  if(length){consumed+=length;group=0;}
 }
 if(consumed!=units||group!=0)return false;
 consumed=0;pen=0;float cluster_pen=0;positions[0]=0;
 for(auto const& glyph:glyphs){
  pen+=glyph.glyph_width;auto length=size_t(glyph.length_in_code_units);
  if(!length)continue;
  for(size_t i=1;i<=length;++i)positions[consumed+i]=cluster_pen+(pen-cluster_pen)*(float(i)/float(length));
  consumed+=length;cluster_pen=pen;
 }
 return true;
}
template<class Bounds,class Positions> size_t hit_boundary(Bounds const& bounds,Positions const& positions,Window window,float wanted){
 if(!window.valid||!bounds.size()||!__builtin_isfinite(wanted))return 0;
 auto index=lower(bounds,window.start);size_t chosen=window.start;float distance=__builtin_inff();
 for(;index<bounds.size()&&bounds[index]<=window.end;++index){
  auto offset=size_t(bounds[index]);float delta=__builtin_fabsf(positions[offset-window.start]-wanted);
  if(delta<=distance){chosen=offset;distance=delta;}
 }
 return chosen;
}
inline float follow_caret(float offset,float caret,float advance,float width){
 if(!__builtin_isfinite(offset)||!__builtin_isfinite(caret)||!__builtin_isfinite(advance)||!__builtin_isfinite(width)||width<=0||advance<0)return 0;
 float maximum=advance+1-width;if(maximum<=0)return 0;
 if(offset<0)offset=0;if(offset>maximum)offset=maximum;
 float margin=width>4?2:0;
 if(caret-offset<margin)offset=caret-margin;
 else if(caret+1-offset>width-margin)offset=caret+1-width+margin;
 if(offset<0)offset=0;if(offset>maximum)offset=maximum;return offset;
}
}
