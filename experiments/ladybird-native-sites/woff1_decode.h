/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stddef.h>
#include <stdint.h>

#define NATIVE_WOFF1_MAX_SIZE (1024u * 1024u)

/* Decode only bounded WOFF 1.0 TrueType/OpenType wrappers. */
#ifdef __cplusplus
extern "C" {
#endif
int native_woff1_uncompressed_size(uint8_t const* input, size_t input_size, size_t* output_size);
int native_woff1_decode(uint8_t const* input, size_t input_size, uint8_t* output, size_t output_capacity, size_t* output_size);
#ifdef __cplusplus
}
#endif
