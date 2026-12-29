/* SPDX-License-Identifier: BSD-2-Clause */
#ifndef NEXATRODE_LADYBIRD_MOBILE_SURFACE_BRIDGE_H
#define NEXATRODE_LADYBIRD_MOBILE_SURFACE_BRIDGE_H

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

#define LADYBIRD_MOBILE_WIDTH 1080u
#define LADYBIRD_MOBILE_MAX_HEIGHT 2160u
#define LADYBIRD_MOBILE_MIN_HEIGHT 720u
#define LADYBIRD_MOBILE_RGB8 1u

/* Internal Ladybird paint buffer and the UI's fixed RGB8 frame contract. */
struct ladybird_mobile_argb_frame {
    uint32_t revision, width, height, stride_bytes;
    uint32_t pixels[];
};

struct ladybird_mobile_rgb_frame {
    uint32_t revision, width, height, stride_bytes, format, reserved[2];
    uint8_t pixels[];
};

static inline bool ladybird_publish_mobile_rgb888_rows(
    const struct ladybird_mobile_argb_frame *source, size_t source_bytes,
    struct ladybird_mobile_rgb_frame *target, size_t target_bytes,
    uint32_t height, uint32_t rows)
{
    if (!source || !target || height < LADYBIRD_MOBILE_MIN_HEIGHT ||
        height > LADYBIRD_MOBILE_MAX_HEIGHT || !rows || rows > height ||
        source_bytes < sizeof(*source) ||
        target_bytes < sizeof(*target) +
            (size_t)LADYBIRD_MOBILE_WIDTH * height * 3u)
        return false;

    uint32_t source_revision = __atomic_load_n(&source->revision, __ATOMIC_ACQUIRE);
    if (!source_revision || (source_revision & 1u) ||
        source->width != LADYBIRD_MOBILE_WIDTH ||
        source->height != LADYBIRD_MOBILE_MAX_HEIGHT ||
        source->stride_bytes != LADYBIRD_MOBILE_WIDTH * 4u ||
        source_bytes < sizeof(*source) + (size_t)source->stride_bytes * source->height)
        return false;

    uint32_t previous = __atomic_load_n(&target->revision, __ATOMIC_RELAXED);
    if (previous & 1u)
        return false;
    // A new or resized surface needs a complete initial copy.
    if (!previous || target->width != LADYBIRD_MOBILE_WIDTH || target->height != height ||
        target->stride_bytes != LADYBIRD_MOBILE_WIDTH * 3u || target->format != LADYBIRD_MOBILE_RGB8)
        rows = height;
    uint32_t odd = previous >= UINT32_MAX - 2u ? 1u : previous + 1u;
    uint32_t even = previous >= UINT32_MAX - 2u ? 2u : previous + 2u;
    __atomic_store_n(&target->revision, odd, __ATOMIC_RELEASE);
    __atomic_thread_fence(__ATOMIC_SEQ_CST);

    target->width = LADYBIRD_MOBILE_WIDTH;
    target->height = height;
    target->stride_bytes = LADYBIRD_MOBILE_WIDTH * 3u;
    target->format = LADYBIRD_MOBILE_RGB8;
    target->reserved[0] = target->reserved[1] = 0;
    size_t count = (size_t)LADYBIRD_MOBILE_WIDTH * rows;
    for (size_t i = 0; i < count; ++i) {
        uint32_t argb = source->pixels[i];
        target->pixels[i * 3u] = (uint8_t)(argb >> 16);
        target->pixels[i * 3u + 1u] = (uint8_t)(argb >> 8);
        target->pixels[i * 3u + 2u] = (uint8_t)argb;
    }

    __atomic_thread_fence(__ATOMIC_ACQUIRE);
    if (__atomic_load_n(&source->revision, __ATOMIC_ACQUIRE) != source_revision) {
        target->width = 0;
        __atomic_store_n(&target->revision, even, __ATOMIC_RELEASE);
        return false;
    }
    __atomic_store_n(&target->revision, even, __ATOMIC_RELEASE);
    return true;
}

static inline bool ladybird_publish_mobile_rgb888(
    const struct ladybird_mobile_argb_frame *source, size_t source_bytes,
    struct ladybird_mobile_rgb_frame *target, size_t target_bytes,
    uint32_t height)
{
    return ladybird_publish_mobile_rgb888_rows(source, source_bytes, target, target_bytes, height, height);
}

#endif
