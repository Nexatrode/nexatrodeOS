/* SPDX-License-Identifier: BSD-2-Clause */
#include <microkit.h>
#include <stdatomic.h>
#include <stdint.h>

#include "image_decode_shared.h"
#include "image_decoder_api.h"

/* Keep the Microkit setvar address outside BSS startup clearing. A nonzero
 * sentinel is required because linkers may fold zero-filled .data into BSS. */
uintptr_t image_decode_slot __attribute__((section(".data"))) = 1;
static struct image_decode_slot* shared;

static void lock_slot(void)
{
    bool expected = false;
    while (!atomic_compare_exchange_weak_explicit(&shared->gate, &expected, true,
                                                   memory_order_acquire,
                                                   memory_order_relaxed)) {
        expected = false;
        __asm__ volatile("yield");
    }
}

static void unlock_slot(void)
{
    atomic_store_explicit(&shared->gate, false, memory_order_release);
}

static void clear_bytes(uint8_t* bytes, size_t length)
{
    volatile uint8_t* output = bytes;
    for (size_t i = 0; i < length; ++i)
        output[i] = 0;
}

void init(void)
{
    shared = image_decode_slot <= 1 ? NULL : (struct image_decode_slot*)image_decode_slot;
    if (!shared)
        return;
    atomic_init(&shared->state, IMAGE_DECODE_IDLE);
    atomic_init(&shared->gate, false);
    atomic_init(&shared->cancelled, false);
    atomic_init(&shared->next_id, 0);
    atomic_init(&shared->current_id, 0);
    shared->request.id = 0;
    shared->request.encoded_len = 0;
    shared->request.mime = 0;
    shared->request.ideal_width = 0;
    shared->request.ideal_height = 0;
    shared->request.still_frame_byte_limit = 0;
    clear_bytes(shared->request.encoded, sizeof(shared->request.encoded));
    shared->response.id = 0;
    shared->response.status = 5;
    shared->response.width = 0;
    shared->response.height = 0;
    shared->response.pitch = 0;
    shared->response.pixel_bytes = 0;
    shared->response.has_pixels = 0;
    clear_bytes(shared->response.rgba, sizeof(shared->response.rgba));
    shared->magic = IMAGE_DECODE_MAGIC;
    microkit_notify(0);
    if (shared->magic != IMAGE_DECODE_MAGIC)
        microkit_dbg_puts("IMAGE_DECODER|ERROR|shared-region\n");
}

void notified(microkit_channel channel)
{
    if (channel != 0 || !shared || shared->magic != IMAGE_DECODE_MAGIC)
        return;

    lock_slot();
    if (atomic_load_explicit(&shared->state, memory_order_acquire) !=
        IMAGE_DECODE_REQUEST_READY) {
        unlock_slot();
        return;
    }
    atomic_store_explicit(&shared->state, IMAGE_DECODE_DECODING,
                          memory_order_release);
    uint32_t id = atomic_load_explicit(&shared->current_id, memory_order_relaxed);
    unlock_slot();

    struct image_decode_request* request = &shared->request;
    struct image_decode_response* response = &shared->response;
    int width = 0;
    int height = 0;
    uint32_t status = PACKAGE_IMAGE_INVALID_IMAGE;
    if (id != 0 && request->id == id &&
        request->encoded_len <= IMAGE_DECODE_ENCODED_CAPACITY) {
        if (atomic_load_explicit(&shared->cancelled, memory_order_acquire)) {
            status = 4; /* DecodeStatus::Cancelled */
        } else {
            int result = package_decode_rgba(
                request->encoded, request->encoded_len, request->mime,
                request->ideal_width, request->ideal_height,
                request->still_frame_byte_limit, response->rgba,
                sizeof(response->rgba), &width, &height);
            status = (uint32_t)result;
        }
    }

    lock_slot();
    if (atomic_load_explicit(&shared->cancelled, memory_order_acquire))
        status = 4; /* Cancellation wins until the response is published. */
    if (status != PACKAGE_IMAGE_DECODE_OK) {
        clear_bytes(response->rgba, sizeof(response->rgba));
        width = 0;
        height = 0;
    }
    clear_bytes(request->encoded, sizeof(request->encoded));
    request->encoded_len = 0;
    response->id = id;
    response->status = status;
    response->width = (uint16_t)width;
    response->height = (uint16_t)height;
    response->pitch = status == PACKAGE_IMAGE_DECODE_OK ? (uint32_t)width * 4u : 0;
    response->pixel_bytes = status == PACKAGE_IMAGE_DECODE_OK
                                ? (uint32_t)width * (uint32_t)height * 4u
                                : 0;
    response->has_pixels = status == PACKAGE_IMAGE_DECODE_OK ? 1u : 0u;
    atomic_store_explicit(&shared->state, IMAGE_DECODE_RESPONSE_READY,
                          memory_order_release);
    unlock_slot();

    microkit_notify(0);
}
