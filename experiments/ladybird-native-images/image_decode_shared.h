/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define IMAGE_DECODE_MAGIC UINT32_C(0x3144494e)
#define IMAGE_DECODE_IDLE UINT32_C(0)
#define IMAGE_DECODE_WRITING UINT32_C(1)
#define IMAGE_DECODE_REQUEST_READY UINT32_C(2)
#define IMAGE_DECODE_DECODING UINT32_C(3)
#define IMAGE_DECODE_RESPONSE_READY UINT32_C(4)
#define IMAGE_DECODE_ENCODED_CAPACITY (64u * 1024u)
#define IMAGE_DECODE_RGBA_CAPACITY (512u * 512u * 4u)

struct image_decode_request {
    uint32_t id;
    uint32_t encoded_len;
    uint32_t mime;
    uint16_t ideal_width;
    uint16_t ideal_height;
    uint64_t still_frame_byte_limit;
    uint8_t encoded[IMAGE_DECODE_ENCODED_CAPACITY];
};

struct image_decode_response {
    uint32_t id;
    uint32_t status;
    uint16_t width;
    uint16_t height;
    uint32_t pitch;
    uint32_t pixel_bytes;
    uint32_t has_pixels;
    uint8_t rgba[IMAGE_DECODE_RGBA_CAPACITY];
};

struct image_decode_slot {
    uint32_t magic;
    _Atomic uint32_t state;
    _Atomic bool gate;
    _Atomic bool cancelled;
    _Atomic uint32_t next_id;
    _Atomic uint32_t current_id;
    struct image_decode_request request;
    struct image_decode_response response;
} __attribute__((aligned(4096)));

_Static_assert(offsetof(struct image_decode_slot, request) == 24,
               "Rust/C image request ABI changed");
_Static_assert(offsetof(struct image_decode_slot, response) == 65584,
               "Rust/C image response ABI changed");
_Static_assert(sizeof(struct image_decode_slot) == 0x111000,
               "image slot must fit the declared 2 MiB Microkit region");
