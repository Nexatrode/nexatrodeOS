/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

enum package_image_mime {
    PACKAGE_IMAGE_PNG = 1,
    PACKAGE_IMAGE_JPEG = 2,
};

enum package_image_decode_status {
    PACKAGE_IMAGE_DECODE_OK = 0,
    PACKAGE_IMAGE_UNSUPPORTED_INPUT = 1,
    PACKAGE_IMAGE_INVALID_IMAGE = 2,
    PACKAGE_IMAGE_TOO_LARGE = 3,
};

/* Decode one bounded PNG/JPEG into caller-owned RGBA memory. `ideal_width` and
 * `ideal_height` are hints and this profile returns natural dimensions; frames
 * remain capped at 512x512. The caller must provide sufficient output space.
 * The function never returns or retains an address in decoder-private scratch. */
int package_decode_rgba(unsigned char const* input, size_t input_len,
                        uint32_t mime, uint16_t ideal_width,
                        uint16_t ideal_height, uint64_t still_frame_byte_limit,
                        unsigned char* output, size_t output_capacity,
                        int* width, int* height);

#ifdef __cplusplus
}
#endif
