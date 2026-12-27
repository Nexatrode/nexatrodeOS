/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Returns 0 when accepted, 1 when the single shared slot is busy or the
 * decoder PD has not initialized, and -1 for malformed input. */
int image_decode_client_submit(uint8_t const* encoded, size_t encoded_len,
                               uint32_t mime, uint16_t ideal_width,
                               uint16_t ideal_height, uint64_t byte_limit,
                               uint32_t* request_id);

/* Returns 0 while pending, 1 on success, and -1 for an unsuccessful or stale
 * decode. On success, output is tightly packed RGBA. */
int image_decode_client_poll(uint32_t request_id, uint8_t* output,
                             size_t output_capacity, uint16_t* width,
                             uint16_t* height, size_t* pixel_bytes);
void image_decode_client_cancel(uint32_t request_id);

#ifdef __cplusplus
}
#endif
