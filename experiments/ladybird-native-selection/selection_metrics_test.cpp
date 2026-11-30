// SPDX-License-Identifier: BSD-2-Clause
#include "selection_metrics.h"
#include <array>
#include <cassert>
#include <cmath>
#include <limits>
#include <vector>
using namespace NativeEditing;
struct Glyph {size_t length_in_code_units;float glyph_width;};
static bool near(float a,float b){return std::fabs(a-b)<0.0001f;}
static void ranges(){
 auto r=dom_range(5,9,2,true);assert(r.start==2&&r.end==2);
 std::vector<size_t> b{0,2,4,5};
 auto left=move_range({1,4,false},b,Move::Left,false);assert(left.start==0&&left.end==0);
 auto right=move_range({1,3,true},b,Move::Right,false);assert(right.start==4&&right.end==4);
 auto extend=move_range({2,4,true},b,Move::Left,true);assert(extend.start==0&&extend.end==4&&extend.backward);
 auto cross=move_range({0,2,true},b,Move::Right,true);assert(cross.start==2&&cross.end==2);
 auto home=move_range({4,4,false},b,Move::Home,true);assert(home.start==0&&home.end==4&&home.backward);
 auto end=move_range({0,2,true},b,Move::End,false);assert(end.start==5&&end.end==5);
 auto whole=erase_range({3,3,false},b,true);assert(whole.start==2&&whole.end==4);
 auto next=erase_range({2,2,false},b,false);assert(next.start==2&&next.end==4);
 auto previous=erase_range({2,2,false},b,true);assert(previous.start==0&&previous.end==2);
 auto chosen=erase_range({1,3,false},b,true);assert(chosen.start==1&&chosen.end==3);
 auto empty=erase_range({0,0,false},b,true);assert(empty.start==0&&empty.end==0);
 assert(allow_insert(96,{5,6,false},1));assert(!allow_insert(96,{5,5,false},1));
 assert(allow_insert(4097,{0,4097,false},5));assert(allow_insert(4097,{0,1,false},0));
 assert(!allow_insert(4097,{0,1,false},1));assert(!allow_insert(5,{4,9,false},1));
 assert(!allow_insert(std::numeric_limits<size_t>::max(),{0,0,false},2));
}
static void windows(){
 std::vector<size_t> b;for(size_t i=0;i<=10000;++i)b.push_back(i);
 auto a=shape_window(b,10000,5000);assert(a.valid&&a.start==2952&&a.end==7048);
 auto z=shape_window(b,10000,10000);assert(z.valid&&z.start==7952&&z.end==10000);
 auto first=shape_window(b,10000,0);assert(first.valid&&first.start==0&&first.end==4096);
 std::vector<size_t> mixed{0,2,4,9,10,11};auto m=shape_window(mixed,11,8,8);assert(m.valid&&m.start==4&&m.end==11);
 assert(!shape_window(mixed,11,8,4).valid);assert(!shape_window(mixed,12,8).valid);
 assert(!shape_window(mixed,11,12).valid);assert(!shape_window(mixed,11,0,0).valid);
 std::vector<size_t> oversized{0,4097};assert(!shape_window(oversized,4097,0).valid);assert(!shape_window(oversized,4097,4097).valid);
 auto unit=shape_window(b,10000,10000,1);assert(unit.valid&&unit.start==9999&&unit.end==10000);
 std::vector<size_t> empty{0};auto e=shape_window(empty,0,0);assert(e.valid&&e.start==0&&e.end==0);
 auto maximum=std::numeric_limits<size_t>::max();std::vector<size_t> extreme{0,maximum-1,maximum};
 auto last=shape_window(extreme,maximum,maximum);assert(last.valid&&last.start==maximum-1&&last.end==maximum);
}
static void geometry(){
 std::vector<Glyph> glyphs{{0,3},{2,7},{3,12}};std::array<float,6> x{};
 assert(cluster_positions(glyphs,5,x.data(),x.size()));float expected[]={0,5,10,14,18,22};for(size_t i=0;i<6;++i)assert(near(x[i],expected[i]));
 std::array<float,2> guard{99,99};assert(!cluster_positions(glyphs,5,guard.data(),guard.size()));assert(guard[0]==99&&guard[1]==99);
 assert(!cluster_positions(glyphs,4,x.data(),x.size()));
 std::vector<Glyph> invalid{{1,std::numeric_limits<float>::infinity()}};assert(!cluster_positions(invalid,1,x.data(),x.size()));
 std::vector<Glyph> reverse{{1,-3}};assert(!cluster_positions(reverse,1,x.data(),x.size()));
 std::vector<Glyph> none;assert(cluster_positions(none,0,x.data(),x.size())&&x[0]==0);
 std::vector<size_t> bounds{0,1,2,3,4,5};assert(hit_boundary(bounds,x,{true,0,5},0)==0); // refill after empty case
 assert(cluster_positions(glyphs,5,x.data(),x.size()));
 assert(hit_boundary(bounds,x,{true,0,5},7.5f)==2);assert(hit_boundary(bounds,x,{true,0,5},100)==5);
 std::vector<size_t> graphemes{0,2,5};assert(hit_boundary(graphemes,x,{true,0,5},6)==2);
 assert(near(follow_caret(0,90,100,30),63));assert(near(follow_caret(63,5,100,30),3));
 assert(near(follow_caret(0,100,100,30),71));assert(near(follow_caret(30,1,5,30),0));
 assert(follow_caret(0,1,5,0)==0);assert(follow_caret(0,std::numeric_limits<float>::quiet_NaN(),5,30)==0);
}
int main(){ranges();windows();geometry();}
