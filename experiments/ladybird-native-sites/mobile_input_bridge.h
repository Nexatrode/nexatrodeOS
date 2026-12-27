/* SPDX-License-Identifier: BSD-2-Clause */
#ifndef NEXATRODE_LADYBIRD_MOBILE_INPUT_BRIDGE_H
#define NEXATRODE_LADYBIRD_MOBILE_INPUT_BRIDGE_H

#include <stdbool.h>
#include <stdint.h>

enum ladybird_mobile_input_kind {
    LADYBIRD_MOBILE_ACTIVE,
    LADYBIRD_MOBILE_RESIZE,
    LADYBIRD_MOBILE_HIDE_KEYBOARD,
    LADYBIRD_MOBILE_CLEAR,
    LADYBIRD_MOBILE_TEXT,
    LADYBIRD_MOBILE_KEY,
    LADYBIRD_MOBILE_POINTER,
    LADYBIRD_MOBILE_BUTTON,
    LADYBIRD_MOBILE_SCROLL,
};

struct ladybird_mobile_input_record {
    uint32_t device_and_kind, code, value, packed_xy;
};

struct ladybird_mobile_input_event {
    enum ladybird_mobile_input_kind kind;
    uint32_t code, value;
    int32_t x, y;
};

static inline bool ladybird_decode_mobile_input(
    const struct ladybird_mobile_input_record *record,
    struct ladybird_mobile_input_event *event)
{
    if (!record || !event)
        return false;
    unsigned device = record->device_and_kind & 0xffffu;
    unsigned kind = record->device_and_kind >> 16;

    if (device == 3 && kind == 0 && record->code == 0 && record->value <= 1) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_ACTIVE,.value=record->value};
        return true;
    }
    if (device == 3 && kind == 1 && record->code == 0 && record->value >= 240 && record->value <= 720) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_RESIZE,.value=record->value};
        return true;
    }
    if (device == 3 && (kind == 2 || kind == 3) && record->code == 0 && record->value == 0) {
        *event = (struct ladybird_mobile_input_event){.kind=kind == 2 ? LADYBIRD_MOBILE_HIDE_KEYBOARD : LADYBIRD_MOBILE_CLEAR};
        return true;
    }
    bool unicode_scalar = record->code >= 0x80 && record->code <= 0x10ffff &&
        !(record->code >= 0xd800 && record->code <= 0xdfff);
    if (device == 4 && kind == 0 && record->value == 0 &&
        (record->code == 8 || record->code == 10 ||
         (record->code >= 32 && record->code <= 126) || unicode_scalar)) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_TEXT,.value=record->code};
        return true;
    }
    if (device == 0 && kind == 1 && record->code <= 767 && record->value <= 2) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_KEY,.code=record->code,.value=record->value};
        return true;
    }
    if (device != 1)
        return false;

    int32_t x = (int16_t)(record->packed_xy & 0xffffu);
    int32_t y = (int16_t)(record->packed_xy >> 16);
    if (kind == 3 && record->code == 0 && record->value == 0) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_POINTER,.x=x,.y=y};
        return true;
    }
    if (kind == 1 && record->code == 272 && record->value <= 1) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_BUTTON,.value=record->value,.x=x,.y=y};
        return true;
    }
    int32_t scroll = (int32_t)record->value;
    if (kind == 2 && record->code == 8 && scroll >= -120 && scroll <= 120) {
        *event = (struct ladybird_mobile_input_event){.kind=LADYBIRD_MOBILE_SCROLL,.value=(uint32_t)scroll,.x=x,.y=y};
        return true;
    }
    return false;
}

#endif
