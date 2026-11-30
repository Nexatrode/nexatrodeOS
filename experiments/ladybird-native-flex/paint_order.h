// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
namespace NativeFlex {
// Stable insertion order preserves DOM order for equal CSS order values.
template<class Children,class Order> void stable_order(Children& children,Order order){
 for(size_t i=1;i<children.size();++i){auto child=children[i];size_t j=i;
  while(j && order(children[j-1])>order(child)){children[j]=children[j-1];--j;}
  children[j]=child;
 }
}
// The hit vector is in back-to-front paint order. Both press and release use this.
template<class Hits,class Contains> size_t frontmost_index(Hits const& hits,Contains contains){
 for(size_t i=hits.size();i>0;--i)if(contains(hits[i-1]))return i-1;
 return hits.size();
}
}
