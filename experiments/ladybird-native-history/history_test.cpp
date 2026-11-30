// SPDX-License-Identifier: BSD-2-Clause
#include "history.h"
#include <assert.h>
#include <string.h>
#include <math.h>
using namespace NativeHistory;
int main(){
 History h;assert(h.size()==0 && h.index()==-1 && !h.can_back() && !h.can_forward());
 assert(h.replace("resource://first",0));assert(h.push("https://host/a",123));assert(h.push("https://host/b",456));
 assert(h.size()==3 && h.index()==2 && h.can_back() && !h.can_forward());
 assert(h.traverse(1,"https://host/a",789));assert(h.current()->scroll==456 && h.get(2)->scroll==789);
 assert(h.replace("https://host/a-final",456));assert(h.size()==3 && h.can_forward());
 assert(h.traverse(2,"https://host/b",450));assert(h.current()->scroll==789 && h.get(1)->scroll==450);
 assert(h.traverse(1,"https://host/a-final",700));assert(h.push("https://host/c",400));
 assert(h.size()==3 && !h.can_forward() && !strcmp(h.current()->url,"https://host/c"));
 auto old=h.index();assert(!h.traverse(-1,"bad",0) && !h.traverse(10,"bad",0) && h.index()==old);
 char long_url[2050];memset(long_url,'x',sizeof(long_url));long_url[2049]=0;
 assert(!h.push(long_url,900) && !h.push("",900) && h.current()->scroll==0);
 assert(h.replace("https://host/c",NAN));assert(h.current()->scroll==0);
 for(int i=0;i<40;++i)assert(h.push("https://host/duplicate",float(i)));
 assert(h.size()==32 && h.index()==31 && !h.can_forward() && h.get(0)->scroll==9);
 History alias;for(int i=0;i<32;++i){char url[]="https://host/A";url[13]=char('A'+i);assert(alias.push(url,0));}
 char oldest[2048];strcpy(oldest,alias.get(0)->url);assert(alias.push(alias.get(0)->url,0));assert(!strcmp(alias.current()->url,oldest));
 ScrollRestore r;r.begin(700);assert(r.resolve(0,100,false)==100 && r.active());
 assert(r.resolve(100,1000,false)==700 && r.active());assert(r.resolve(700,1000,true)==700 && !r.active());
 r.begin(800);r.cancel();assert(r.resolve(220,1000,false)==220);
 r.begin(INFINITY);assert(r.resolve(0,1000,true)==0);
 assert(reveal(0,1200,346,800,32)==494);assert(reveal(900,1200,346,10,32)==2);
 assert(reveal(100,1200,346,120,32)==100);assert(reveal(0,2000,346,500,500)==492);
 assert(reveal(0,1200,346,NAN,32)==0);
}
