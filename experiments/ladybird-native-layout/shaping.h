/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Types.h>
struct NativeShapedGlyph { u32 id,cluster; i32 x_advance,y_advance,x_offset,y_offset; };
extern "C" i32 native_shape_utf16(u8 const*,size_t,u16 const*,size_t,bool,NativeShapedGlyph*,size_t);
extern "C" i32 native_segment_utf16(u16 const*,size_t,u8,u32*,size_t);
