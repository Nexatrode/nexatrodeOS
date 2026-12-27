/* SPDX-License-Identifier: MIT */
#pragma once
#include <stdint.h>
#ifdef LADYBIRD_MOBILE_WINDOW
#define PAINT_WIDTH 1080u
#define PAINT_HEIGHT 2160u
#define PAINT_SCALE 3u
#else
#define PAINT_WIDTH 1600u
#define PAINT_HEIGHT 1000u
#define PAINT_SCALE 2u
#endif
#define PAINT_BYTES (PAINT_WIDTH*PAINT_HEIGHT*4u)
#ifdef LADYBIRD_MOBILE_WINDOW
#define PAINT_REGION 0xa00000u
#else
#define PAINT_REGION 0x800000u
#endif
struct paint_frame { uint32_t revision,width,height,stride; uint32_t pixels[PAINT_WIDTH*PAINT_HEIGHT]; };
