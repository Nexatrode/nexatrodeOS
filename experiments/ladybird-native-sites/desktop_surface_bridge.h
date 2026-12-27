/* SPDX-License-Identifier: BSD-2-Clause */
#ifndef NEXATRODE_LADYBIRD_DESKTOP_SURFACE_BRIDGE_H
#define NEXATRODE_LADYBIRD_DESKTOP_SURFACE_BRIDGE_H

#include <stdatomic.h>
#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include <string.h>

#define LADYBIRD_DESKTOP_RGB8 1u
#define LADYBIRD_SURFACE_MAX_DIMENSION 8192u

/* Input ABI used by the existing native Ladybird rasterizer. */
struct ladybird_argb_frame {
    _Atomic uint32_t revision;
    uint32_t width, height, stride_bytes;
    uint32_t pixels[];
};

/* Byte-for-byte compatible with tests/input/slint_frame.h's RGB8 surface. */
struct ladybird_rgb_frame {
    _Atomic uint32_t revision;
    uint32_t width, height, stride_bytes, format;
    _Atomic uint32_t damage_y, damage_height;
    uint8_t pixels[];
};

struct ladybird_display_mode {
    _Atomic uint32_t revision;
    uint32_t serial, width, height, scale, app_height;
};

/* Fixed-size desktop profiles have no display-mode shared page. Dynamic
 * profiles pass static_profile=false and must wait for a complete mode. */
static inline bool ladybird_display_mode_ready(
    const struct ladybird_display_mode *mode, bool static_profile)
{
    if (!mode) return static_profile;
    uint32_t revision = atomic_load_explicit(&mode->revision, memory_order_acquire);
    if (!revision || (revision & 1u)) return false;
    uint32_t serial=mode->serial, width=mode->width, height=mode->height;
    uint32_t scale=mode->scale, app_height=mode->app_height;
    atomic_thread_fence(memory_order_acquire);
    return revision == atomic_load_explicit(&mode->revision, memory_order_acquire) &&
        serial && scale == 2 && width >= 1600 && width <= 3840 && !(width & 1u) &&
        height >= 1200 && height <= 2160 && !(height & 1u) &&
        app_height >= 360 && app_height <= 520;
}

/* Return the live logical app height using the same stable seqlock snapshot
 * as the GPU compositor. Fixed profiles retain the original 520px surface. */
static inline uint32_t ladybird_display_app_height(
    const struct ladybird_display_mode *mode, bool static_profile)
{
    if (!mode)
        return static_profile ? 520u : 0u;
    uint32_t revision = atomic_load_explicit(&mode->revision, memory_order_acquire);
    if (!revision || (revision & 1u))
        return 0;
    uint32_t width = mode->width, height = mode->height;
    uint32_t scale = mode->scale, app_height = mode->app_height;
    atomic_thread_fence(memory_order_acquire);
    if (revision != atomic_load_explicit(&mode->revision, memory_order_acquire) ||
        scale != 2 || width < 1600 || width > 3840 || (width & 1u) ||
        height < 1200 || height > 2160 || (height & 1u) ||
        app_height < 360 || app_height > 520)
        return 0;
    return app_height;
}

_Static_assert(sizeof(struct ladybird_rgb_frame) == 28,
               "desktop RGB surface header ABI changed");

static inline uint8_t ladybird_blend_channel(uint8_t source, uint8_t background,
                                              unsigned alpha)
{
    return (uint8_t)((source * alpha + background * (255u - alpha) + 127u) / 255u);
}

/*
 * Publish one opaque RGB8 desktop frame from Ladybird's ARGB scratch frame.
 * The source is aspect-fit and centered, with unused pixels filled using the
 * desktop background. Both dimensions and buffer sizes are checked before any
 * destination write. A seqlock protects readers such as snapshot_app().
 */
static inline bool ladybird_publish_rgb888(const struct ladybird_argb_frame *source,
                                            size_t source_bytes,
                                            struct ladybird_rgb_frame *target,
                                            size_t target_bytes,
                                            uint32_t target_width,
                                            uint32_t target_height)
{
    if (!source || !target || !target_width || !target_height ||
        target_width > LADYBIRD_SURFACE_MAX_DIMENSION ||
        target_height > LADYBIRD_SURFACE_MAX_DIMENSION ||
        source_bytes < sizeof(*source) || target_bytes < sizeof(*target))
        return false;

    uint32_t source_revision = atomic_load_explicit(&source->revision, memory_order_acquire);
    uint32_t source_width = source->width, source_height = source->height;
    uint32_t source_stride = source->stride_bytes;
    if (!source_revision || (source_revision & 1u) || !source_width || !source_height ||
        source_width > LADYBIRD_SURFACE_MAX_DIMENSION ||
        source_height > LADYBIRD_SURFACE_MAX_DIMENSION ||
        source_width > UINT32_MAX / 4u || source_stride < source_width * 4u ||
        (size_t)source_stride > (source_bytes - sizeof(*source)) / source_height ||
        target_width > UINT32_MAX / 3u)
        return false;

    uint32_t target_stride = target_width * 3u;
    if ((size_t)target_stride > (target_bytes - sizeof(*target)) / target_height)
        return false;

    uint32_t previous = atomic_load_explicit(&target->revision, memory_order_relaxed);
    if (previous & 1u)
        return false;
    uint32_t odd = previous >= UINT32_MAX - 2u ? 1u : previous + 1u;
    uint32_t even = previous >= UINT32_MAX - 2u ? 2u : previous + 2u;
    atomic_store_explicit(&target->revision, odd, memory_order_release);
    atomic_thread_fence(memory_order_seq_cst);

    target->width = target_width;
    target->height = target_height;
    target->stride_bytes = target_stride;
    target->format = LADYBIRD_DESKTOP_RGB8;
    atomic_store_explicit(&target->damage_y, 0, memory_order_relaxed);
    atomic_store_explicit(&target->damage_height, target_height, memory_order_relaxed);

    uint8_t *pixels = target->pixels;
    size_t target_pixels = (size_t)target_width * target_height;
    for (size_t i = 0; i < target_pixels; ++i) {
        pixels[i * 3u] = 0x08;
        pixels[i * 3u + 1u] = 0x1b;
        pixels[i * 3u + 2u] = 0x2c;
    }

    uint32_t rendered_width, rendered_height;
    if ((uint64_t)target_width * source_height <=
        (uint64_t)target_height * source_width) {
        rendered_width = target_width;
        rendered_height = (uint32_t)(((uint64_t)source_height * target_width) / source_width);
    } else {
        rendered_height = target_height;
        rendered_width = (uint32_t)(((uint64_t)source_width * target_height) / source_height);
    }
    if (!rendered_width) rendered_width = 1;
    if (!rendered_height) rendered_height = 1;
    uint32_t left = (target_width - rendered_width) / 2u;
    uint32_t top = (target_height - rendered_height) / 2u;
    for (uint32_t y = 0; y < rendered_height; ++y) {
        uint32_t source_y = (uint32_t)((uint64_t)y * source_height / rendered_height);
        const uint32_t *row = (const uint32_t *)((const uint8_t *)source->pixels +
                                                 (size_t)source_y * source_stride);
        for (uint32_t x = 0; x < rendered_width; ++x) {
            uint32_t source_x = (uint32_t)((uint64_t)x * source_width / rendered_width);
            uint32_t argb = row[source_x];
            unsigned alpha = argb >> 24;
            size_t out = ((size_t)(top + y) * target_width + left + x) * 3u;
            pixels[out] = ladybird_blend_channel((argb >> 16) & 255u, 0x08, alpha);
            pixels[out + 1u] = ladybird_blend_channel((argb >> 8) & 255u, 0x1b, alpha);
            pixels[out + 2u] = ladybird_blend_channel(argb & 255u, 0x2c, alpha);
        }
    }

    atomic_thread_fence(memory_order_acquire);
    if (atomic_load_explicit(&source->revision, memory_order_acquire) != source_revision) {
        /* Invalidate rather than publish a torn frame. The next paint retries. */
        memset(pixels, 0, target_pixels * 3u);
        target->width = 0;
        atomic_store_explicit(&target->revision, even, memory_order_release);
        return false;
    }
    atomic_store_explicit(&target->revision, even, memory_order_release);
    return true;
}

#endif
