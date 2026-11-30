// SPDX-License-Identifier: BSD-2-Clause
#include "control_metrics.h"
#include <cassert>
int main(){
 using NativeControls::Rect;using NativeControls::intersect;
 auto a=intersect(Rect{0,0,100,40},Rect{-20,10,80,40});assert(a.x==0&&a.y==10&&a.w==60&&a.h==30);
 a=intersect(Rect{0,0,100,40},Rect{90,-10,80,30});assert(a.x==90&&a.y==0&&a.w==10&&a.h==20);
 a=intersect(Rect{0,0,100,40},Rect{200,10,20,20});assert(!a.visible());
 a=intersect(Rect{0,0,100,40},Rect{10,10,0,20});assert(!a.visible());
 a=intersect(Rect{0,0,100,40},Rect{-1e20f,-1e20f,1e10f,1e10f});assert(!a.visible());
 a=intersect(Rect{0,0,100,40},Rect{-1e10f,-1e10f,2e10f,2e10f});assert(a.x==0&&a.y==0&&a.w==100&&a.h==40);
 assert(NativeControls::shaped_units(0)==0&&NativeControls::shaped_units(4096)==4096&&NativeControls::shaped_units(4097)==4096);
 assert(!NativeControls::font(3.99f)&&NativeControls::font(4)&&NativeControls::font(96)&&!NativeControls::font(96.01f));
}
