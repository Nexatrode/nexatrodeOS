// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stddef.h>
namespace PageLimits {
constexpr size_t nodes=4096,bytes=512*1024;
// Layout includes anonymous boxes and pseudo-elements as well as DOM nodes.
constexpr size_t layout_nodes=4096;
constexpr size_t controls=128;
constexpr size_t display_list_bytes=4*1024*1024;
// The native shaper currently admits at most 4,096 UTF-16 code units per run.
// Reject a larger parser text node before layout and display a bounded page
// error instead of letting shaping hit an assertion or silently mismeasure it.
constexpr size_t text_node_code_units=4096;
// Text is bounded by the same document budget as other parser-produced data.
// The painter separately limits per-frame glyph work to the visible viewport,
// so a long document can be read by scrolling without retaining an unbounded
// amount of page content or failing merely because it has many offscreen glyphs.
constexpr size_t text_bytes=bytes;
inline bool admit_text(size_t current,size_t incoming){
 return incoming<=text_node_code_units && current<=text_bytes && incoming<=text_bytes-current;
}
constexpr size_t attribute_value_bytes = 32 * 1024;
inline constexpr bool admits_attribute_value(size_t current, size_t incoming)
{
 return incoming <= attribute_value_bytes && current <= bytes && incoming <= bytes - current;
}
// HTML script elements can hold executable source or data such as JSON.
// Allow larger source strings while retaining the shared document byte limit.
constexpr size_t inline_script_bytes = 64 * 1024;
constexpr size_t document_inline_script_bytes = 128 * 1024;
inline constexpr bool admits_inline_script_text(size_t element_bytes, size_t document_script_bytes, size_t incoming)
{
 return element_bytes <= inline_script_bytes
     && incoming <= inline_script_bytes - element_bytes
     && document_script_bytes <= document_inline_script_bytes
     && incoming <= document_inline_script_bytes - document_script_bytes;
}
inline bool intersects_vertical_viewport(float glyph_top,float glyph_height,float scroll_top,float viewport_height,bool viewport_fixed){
 auto top=viewport_fixed?0.f:scroll_top;
 return glyph_height>0.f&&viewport_height>0.f&&glyph_top+glyph_height>top&&glyph_top<top+viewport_height;
}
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
