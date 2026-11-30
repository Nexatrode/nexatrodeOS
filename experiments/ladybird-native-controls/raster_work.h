// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <stdint.h>
struct PaintRasterWork {uint64_t glyph_calls,glyph_culled,bitmap_requests,bitmap_pixels,pixel_visits;};
#ifdef __cplusplus
extern "C" {
#endif
void paint_work_reset(void);
struct PaintRasterWork paint_work_read(void);
#ifdef __cplusplus
}
#endif
