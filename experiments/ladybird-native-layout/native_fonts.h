/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Types.h>
extern "C" {
struct NativeFontMetrics {u32 units,glyphs;i32 ascent,descent,x_height;u32 zero_advance,weight,width,italic;};
bool native_font_metrics(u8 const*,size_t,NativeFontMetrics*);
u32 native_font_glyph(u8 const*,size_t,u32,u32*);
size_t native_font_family(u8 const*,size_t,u8*,size_t);
extern u8 const native_roboto_start[],native_roboto_end[];
}
namespace NativeDocument {
void install_fonts();
NativeFontMetrics const& font_metrics();
}
