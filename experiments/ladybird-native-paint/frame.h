/* SPDX-License-Identifier: MIT */
#pragma once
#include <stdint.h>
#define PAINT_WIDTH 1600u
#define PAINT_HEIGHT 1000u
#define PAINT_SCALE 2u
#define PAINT_BYTES (PAINT_WIDTH*PAINT_HEIGHT*4u)
#define PAINT_REGION 0x800000u
struct paint_frame { uint32_t revision,width,height,stride; uint32_t pixels[PAINT_WIDTH*PAINT_HEIGHT]; };
