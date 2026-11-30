// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
namespace NativeInline {
constexpr bool text(size_t bytes){return bytes<=4096;}
constexpr bool name(size_t bytes){return bytes<=256;}
constexpr bool stored(size_t declarations,size_t bytes){return declarations<=64 && text(bytes);}
// Component recursion is bounded in the actual token consumer, not by scanning CSS characters.
constexpr unsigned max_component_depth=32;
class DepthGuard {
 unsigned& depth;bool admitted;
public:
 explicit DepthGuard(unsigned& value):depth(value),admitted(++depth<=max_component_depth){}
 ~DepthGuard(){--depth;}
 DepthGuard(DepthGuard const&)=delete;DepthGuard& operator=(DepthGuard const&)=delete;
 explicit operator bool()const{return admitted;}
};
}
