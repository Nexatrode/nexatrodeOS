// SPDX-License-Identifier: BSD-2-Clause
#include "inline_limits.h"
#include <assert.h>
#include <string.h>
static bool visit(unsigned nesting,unsigned& depth){NativeInline::DepthGuard guard(depth);if(!guard)return false;if(!nesting)return true;return visit(nesting-1,depth);}
int main(){
 using namespace NativeInline;
 unsigned depth=0;assert(visit(31,depth));assert(depth==0);assert(!visit(32,depth));assert(depth==0);assert(!visit(2000,depth));assert(depth==0);assert(visit(2,depth));assert(depth==0);
 assert(text(0)&&text(4096)&&!text(4097));
 assert(name(0)&&name(256)&&!name(257));
 assert(stored(64,4096)&&!stored(65,4096)&&!stored(64,4097));
 struct Property{char const* id;char const* css;};
 static constexpr Property properties[]={
#define NATIVE_INLINE_PROPERTY(id,css) {#id,css},
#include "inline_properties.inc"
#undef NATIVE_INLINE_PROPERTY
 };
 assert(sizeof(properties)/sizeof(*properties)==27);
 for(auto const& p:properties){assert(p.id[0]&&p.css[0]);assert(strstr(p.css,"image")==nullptr);}
}
