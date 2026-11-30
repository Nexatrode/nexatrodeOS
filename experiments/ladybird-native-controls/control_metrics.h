// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
namespace NativeControls {
constexpr size_t shaped_units(size_t units){return units>4096?4096:units;}
constexpr bool font(float size){return size>=4&&size<=96;}
struct Rect {float x,y,w,h;constexpr bool visible()const{return w>0&&h>0;}};
constexpr Rect intersect(Rect a,Rect b){
 auto x=a.x>b.x?a.x:b.x;auto y=a.y>b.y?a.y:b.y;
 auto right=a.x+a.w<b.x+b.w?a.x+a.w:b.x+b.w;
 auto bottom=a.y+a.h<b.y+b.h?a.y+a.h:b.y+b.h;
 return {x,y,right>x?right-x:0,bottom>y?bottom-y:0};
}
}
