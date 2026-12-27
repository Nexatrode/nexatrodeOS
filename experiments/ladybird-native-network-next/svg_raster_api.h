/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Types.h>
struct SvgRasterCommand { u32 kind; float x,y,c1x,c1y,c2x,c2y; };
extern "C" bool native_svg_raster(SvgRasterCommand const*,size_t,u8*,size_t,u32,u32,u32,u32);
static constexpr u32 NativePathMagic=0x3150474e; // fixture format, not Skia serialization
