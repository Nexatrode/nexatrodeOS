/* SPDX-License-Identifier: BSD-2-Clause */
#include "image_decode_client.h"
#include "image_decode_shared.h"

#include <microkit.h>
/* Microkit patches this symbol to the browser's mapping of the shared region. */
/* Keep a nonzero initialized sentinel so the linker cannot fold this into
 * BSS and erase Microkit's mapped shared-region address during startup. */
uintptr_t image_decode_slot __attribute__((section(".data"))) = 1;

static struct image_decode_slot* slot(void)
{
    struct image_decode_slot* shared = image_decode_slot <= 1
        ? NULL : (struct image_decode_slot*)image_decode_slot;
    return shared && shared->magic == IMAGE_DECODE_MAGIC ? shared : NULL;
}

static void lock_slot(struct image_decode_slot* shared)
{
    bool expected = false;
    while (!atomic_compare_exchange_weak_explicit(&shared->gate, &expected, true,
                                                   memory_order_acquire,
                                                   memory_order_relaxed)) {
        expected = false;
        __asm__ volatile("yield");
    }
}

static void unlock_slot(struct image_decode_slot* shared)
{
    atomic_store_explicit(&shared->gate, false, memory_order_release);
}

static void wipe(uint8_t* bytes, size_t length)
{
    volatile uint8_t* output = bytes;
    while (length--)
        *output++ = 0;
}

static void copy_bytes(uint8_t* destination, uint8_t const* source, size_t length)
{
    while (length--)
        *destination++ = *source++;
}

int image_decode_client_submit(uint8_t const* encoded, size_t encoded_len,
                               uint32_t mime, uint16_t ideal_width,
                               uint16_t ideal_height, uint64_t byte_limit,
                               uint32_t* request_id)
{
    if (!encoded || !request_id || encoded_len == 0 ||
        encoded_len > IMAGE_DECODE_ENCODED_CAPACITY || mime < 1 || mime > 2 ||
        ideal_width > 512 || ideal_height > 512 || byte_limit == 0 ||
        byte_limit > IMAGE_DECODE_RGBA_CAPACITY)
        return -1;

    struct image_decode_slot* shared = slot();
    if (!shared)
        return 1;

    lock_slot(shared);
    if (atomic_load_explicit(&shared->state, memory_order_acquire) != IMAGE_DECODE_IDLE) {
        unlock_slot(shared);
        return 1;
    }

    uint32_t id = atomic_fetch_add_explicit(&shared->next_id, 1, memory_order_relaxed) + 1;
    if (id == 0)
        id = atomic_fetch_add_explicit(&shared->next_id, 1, memory_order_relaxed) + 1;
    atomic_store_explicit(&shared->state, IMAGE_DECODE_WRITING, memory_order_release);
    atomic_store_explicit(&shared->cancelled, false, memory_order_relaxed);
    atomic_store_explicit(&shared->current_id, id, memory_order_relaxed);
    shared->request.id = id;
    shared->request.encoded_len = (uint32_t)encoded_len;
    shared->request.mime = mime;
    shared->request.ideal_width = ideal_width;
    shared->request.ideal_height = ideal_height;
    shared->request.still_frame_byte_limit = byte_limit;
    copy_bytes(shared->request.encoded, encoded, encoded_len);
    atomic_store_explicit(&shared->state, IMAGE_DECODE_REQUEST_READY, memory_order_release);
    unlock_slot(shared);

    *request_id = id;
    microkit_notify(7);
    return 0;
}

int image_decode_client_poll(uint32_t request_id, uint8_t* output,
                             size_t output_capacity, uint16_t* width,
                             uint16_t* height, size_t* pixel_bytes)
{
    if (!request_id || !output || !width || !height || !pixel_bytes)
        return -1;
    struct image_decode_slot* shared = slot();
    if (!shared)
        return 0;

    lock_slot(shared);
    if (atomic_load_explicit(&shared->state, memory_order_acquire) != IMAGE_DECODE_RESPONSE_READY) {
        unlock_slot(shared);
        return 0;
    }
    int result = -1;
    size_t length = shared->response.pixel_bytes;
    if (shared->response.id == request_id &&
        !atomic_load_explicit(&shared->cancelled, memory_order_acquire) &&
        shared->response.status == 0 && shared->response.has_pixels == 1 &&
        shared->response.width > 0 && shared->response.width <= 512 &&
        shared->response.height > 0 && shared->response.height <= 512 &&
        shared->response.pitch == (uint32_t)shared->response.width * 4u &&
        length == (size_t)shared->response.pitch * shared->response.height &&
        length <= output_capacity && length <= sizeof(shared->response.rgba)) {
        copy_bytes(output, shared->response.rgba, length);
        *width = shared->response.width;
        *height = shared->response.height;
        *pixel_bytes = length;
        result = 1;
    }
    wipe(shared->response.rgba, sizeof(shared->response.rgba));
    shared->response.id = 0;
    shared->response.status = 5;
    shared->response.width = 0;
    shared->response.height = 0;
    shared->response.pitch = 0;
    shared->response.pixel_bytes = 0;
    shared->response.has_pixels = 0;
    atomic_store_explicit(&shared->cancelled, false, memory_order_relaxed);
    atomic_store_explicit(&shared->state, IMAGE_DECODE_IDLE, memory_order_release);
    unlock_slot(shared);
    return result;
}

void image_decode_client_cancel(uint32_t request_id)
{
    struct image_decode_slot* shared = slot();
    if (!shared || request_id == 0)
        return;
    lock_slot(shared);
    if (atomic_load_explicit(&shared->current_id, memory_order_relaxed) == request_id) {
        uint32_t state = atomic_load_explicit(&shared->state, memory_order_acquire);
        if (state == IMAGE_DECODE_REQUEST_READY || state == IMAGE_DECODE_DECODING ||
            state == IMAGE_DECODE_RESPONSE_READY)
            atomic_store_explicit(&shared->cancelled, true, memory_order_release);
    }
    unlock_slot(shared);
}
