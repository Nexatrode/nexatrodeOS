/* SPDX-License-Identifier: BSD-2-Clause */
#ifndef NEXATRODE_LADYBIRD_DESKTOP_INPUT_BRIDGE_H
#define NEXATRODE_LADYBIRD_DESKTOP_INPUT_BRIDGE_H

#include <stdbool.h>
#include <stdint.h>

#define LADYBIRD_INPUT_KEYBOARD 0u
#define LADYBIRD_INPUT_TABLET 1u
#define LADYBIRD_INPUT_RESET 2u

#define LADYBIRD_EVENT_POINTER 1u
#define LADYBIRD_EVENT_BUTTON 2u
#define LADYBIRD_EVENT_KEY 3u
#define LADYBIRD_EVENT_SCROLL 4u
#define LADYBIRD_EVENT_RESET 5u

/* The manager's four-word ring stores the mobile input wire tuple, not the
 * desktop event struct. This matches desktop-apps/surfaces.h::app_record. */
struct ladybird_desktop_input_record {
    uint32_t device_and_kind;
    uint32_t code;
    uint32_t value;
    uint32_t packed_xy;
};

struct ladybird_desktop_input_event {
    unsigned kind;
    int a, b, flags;
};

struct ladybird_desktop_input_state {
    bool shift, control, alt;
};

static inline bool ladybird_desktop_pointer(int x, int y, int target_height,
                                             int *source_x, int *source_y)
{
    /* The 1600x1000 native browser canvas is aspect-fit to the live desktop
     * surface. Recompute letterboxing when the OS changes the app height. */
    if (!source_x || !source_y || x < 0 || x >= 1120 || target_height <= 0)
        return false;
    int rendered_width = 1120;
    int rendered_height = (int)((int64_t)1000 * rendered_width / 1600);
    if (rendered_height > target_height) {
        rendered_height = target_height;
        rendered_width = (int)((int64_t)1600 * rendered_height / 1000);
    }
    int left = (1120 - rendered_width) / 2;
    int top = (target_height - rendered_height) / 2;
    if (x < left || x >= left + rendered_width || y < top || y >= top + rendered_height)
        return false;
    *source_x = (int)((int64_t)(x - left) * 1600 / rendered_width);
    *source_y = (int)((int64_t)(y - top) * 1000 / rendered_height);
    return true;
}

static inline bool ladybird_decode_desktop_input(
    const struct ladybird_desktop_input_record *record,
    struct ladybird_desktop_input_state *state,
    struct ladybird_desktop_input_event *event, int pointer_surface_height)
{
    if (!record || !state || !event)
        return false;
    unsigned device = record->device_and_kind & 0xffffu;
    unsigned kind = record->device_and_kind >> 16;
    if (device == LADYBIRD_INPUT_RESET && kind == 0 && record->code == 1) {
        *state = (struct ladybird_desktop_input_state){0};
        *event = (struct ladybird_desktop_input_event){.kind = LADYBIRD_EVENT_RESET};
        return true;
    }
    if (device == LADYBIRD_INPUT_RESET && kind == 0 && record->code == 0 && record->value == 0) {
        *state = (struct ladybird_desktop_input_state){0};
        *event = (struct ladybird_desktop_input_event){.kind = LADYBIRD_EVENT_RESET};
        return true;
    }
    if (device == LADYBIRD_INPUT_KEYBOARD && kind == 1 && record->code <= 767 && record->value <= 2) {
        bool down = record->value != 0;
        switch (record->code) {
        case 42: case 54: state->shift = down; break;
        case 29: case 97: state->control = down; break;
        case 56: case 100: state->alt = down; break;
        default: break;
        }
        *event = (struct ladybird_desktop_input_event){
            .kind = LADYBIRD_EVENT_KEY,
            .a = (int)record->code,
            .b = down ? 1 : 0,
            .flags = (state->shift ? 1 : 0) | (state->control ? 2 : 0) | (state->alt ? 4 : 0),
        };
        return true;
    }
    if (device != LADYBIRD_INPUT_TABLET)
        return false;
    int x = (int16_t)(record->packed_xy & 0xffffu);
    int y = (int16_t)(record->packed_xy >> 16);
    if (kind == 3 && record->code == 0 && record->value == 0) {
        int source_x, source_y;
        if (!ladybird_desktop_pointer(x, y, pointer_surface_height, &source_x, &source_y))
            return false;
        *event = (struct ladybird_desktop_input_event){
            .kind = LADYBIRD_EVENT_POINTER, .a = source_x, .b = source_y,
        };
        return true;
    }
    if (kind == 1 && record->code == 272 && record->value <= 1) {
        *event = (struct ladybird_desktop_input_event){
            .kind = LADYBIRD_EVENT_BUTTON, .a = (int)record->value,
        };
        return true;
    }
    int scroll = (int32_t)record->value;
    if (kind == 2 && record->code == 8 && scroll >= -120 && scroll <= 120) {
        int source_x, source_y;
        if (!ladybird_desktop_pointer(x, y, pointer_surface_height, &source_x, &source_y))
            return false;
        *event = (struct ladybird_desktop_input_event){
            .kind = LADYBIRD_EVENT_SCROLL, .a = scroll, .b = source_x, .flags = source_y,
        };
        return true;
    }
    return false;
}

#endif
