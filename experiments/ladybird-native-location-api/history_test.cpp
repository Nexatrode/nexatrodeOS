// SPDX-License-Identifier: BSD-2-Clause
#include "history.h"
#include <assert.h>
#include <stdio.h>
int main(){
 NativeHistory::StateStack<int> state;
 state.initialize(1,0);assert(state.size()==1&&state.index()==0&&!state.current()->has_value());
 assert(state.push(17));assert(state.push(29));assert(state.traverse(1));assert(state.current()->value()==17);
 state.push_empty();assert(state.size()==3&&state.index()==2&&!state.current()->has_value());
 state.replace(41);assert(state.current()->value()==41);assert(state.traverse(1)&&state.current()->value()==17);
 NativeHistory::StateStack<int,3> bounded;bounded.initialize(1,0);bounded.push(10);bounded.push(20);bounded.push(30);
 assert(bounded.size()==3&&bounded.index()==2&&bounded.get(0)->value()==10);
 bounded.push(40);assert(bounded.size()==3&&bounded.index()==2&&bounded.get(0)->value()==20&&bounded.current()->value()==40);
 assert(bounded.traverse(0)&&bounded.current()->value()==20);bounded.push(50);
 assert(bounded.size()==2&&bounded.index()==1&&bounded.get(1)->value()==50);
 NativeHistory::History h;assert(h.push("https://x/a",0));h.stamp(7);
 assert(h.current()->document_id==7);
 assert(h.push("https://x/a#one",123));h.stamp(7);
 assert(h.get(0)->scroll==123&&h.current()->document_id==7);
 assert(h.push("https://x/a#two",456));h.stamp(7);
 h.remember(456);assert(h.current()->scroll==456);
 assert(h.traverse(1,"https://x/a#one",789));assert(h.current()->scroll==456&&h.current()->document_id==7);
 assert(h.get(2)->scroll==789);
 assert(h.replace("https://x/a#one",456));h.stamp(8);assert(h.current()->document_id==8&&h.get(0)->document_id==7);
 for(unsigned i=9;i<50;++i){assert(h.push("https://x/a#more",i));h.stamp(i);}
 assert(h.size()==32&&h.index()==31&&h.current()->document_id==49);
 assert(h.traverse(30,"https://x/a#back",700));assert(h.push("https://x/a#new",50));h.stamp(51);assert(!h.get(32)&&h.size()==32);
 char huge[2049];for(auto& c:huge)c='x';huge[2048]=0;auto size=h.size();auto tag=h.current()->document_id;
 assert(!h.push(huge,0)&&h.size()==size&&h.current()->document_id==tag);
 puts("PASS tagged history identity, scroll, capacity, truncation and atomic URL limits");
}
