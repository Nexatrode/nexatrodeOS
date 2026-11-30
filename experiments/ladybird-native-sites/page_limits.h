// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
namespace PageLimits {
constexpr size_t nodes=512,bytes=65536;
// A single token can reconstruct the active-formatting list and execute the
// adoption-agency algorithm (eight outer iterations). Reserve before entering
// tree construction, including implicit html/head/body and pending text.
inline bool admit(size_t n,size_t b,size_t depth,size_t formatting,unsigned unsupported,size_t attrs){
 if(unsupported||attrs>64||depth>48||formatting>48||b>bytes)return false;
 auto reserve=8*(depth+formatting+8);
 return n<=nodes && reserve<=nodes-n;
}
}
namespace NativePage {
inline char const* failure=nullptr;
inline void fail(char const* reason){if(!failure)failure=reason;}
inline void clear(){failure=nullptr;}
}
