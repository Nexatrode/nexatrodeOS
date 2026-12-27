/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/ByteBuffer.h>
#include <AK/Types.h>
#include <LibGfx/Font/Typeface.h>
extern "C" {
struct NativeFontMetrics {u32 units,glyphs;i32 ascent,descent,x_height;u32 zero_advance,weight,width,italic;};
bool native_font_metrics(u8 const*,size_t,NativeFontMetrics*);
u32 native_font_glyph(u8 const*,size_t,u32,u32*);
size_t native_font_family(u8 const*,size_t,u8*,size_t);
extern u8 const native_roboto_start[],native_roboto_end[];
extern u8 const native_roboto_bold_start[],native_roboto_bold_end[];
extern u8 const native_roboto_italic_start[],native_roboto_italic_end[];
extern u8 const native_roboto_bold_italic_start[],native_roboto_bold_italic_end[];
extern u8 const native_source_code_pro_start[],native_source_code_pro_end[];
extern u8 const native_source_code_pro_bold_start[],native_source_code_pro_bold_end[];
extern u8 const native_source_code_pro_italic_start[],native_source_code_pro_italic_end[];
extern u8 const native_source_code_pro_bold_italic_start[],native_source_code_pro_bold_italic_end[];
}
namespace NativeDocument {
void install_fonts();
ErrorOr<NonnullRefPtr<Gfx::Typeface>> load_web_typeface(ReadonlyBytes, u32 ttc_index);
NativeFontMetrics const& font_metrics();
NativeFontMetrics const& font_metrics_for_style(u16 weight, u8 slope);
u8 const* font_data_for_style(u16 weight, u8 slope, size_t& size);
NativeFontMetrics const& font_metrics_for_typeface(Gfx::Typeface const&);
u8 const* font_data_for_typeface(Gfx::Typeface const&, size_t& size);
u32 raster_font_id(Gfx::Typeface const&);
}
