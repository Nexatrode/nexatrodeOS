/* SPDX-License-Identifier: BSD-2-Clause */
#ifndef NEXATRODE_LADYBIRD_SCROLL_ROUTE_H
#define NEXATRODE_LADYBIRD_SCROLL_ROUTE_H

#include <stdbool.h>
#include <stdint.h>

static inline bool ladybird_native_window_scroll_route(
    unsigned type, unsigned code, int32_t value, unsigned pointer_x,
    unsigned pointer_y, unsigned *kind, int *amount, int *x, int *y)
{
    if (type != 2 || code != 8 || value < -120 || value > 120 ||
        !kind || !amount || !x || !y)
        return false;
    *kind = 4;
    *amount = value;
    *x = (int)pointer_x;
    *y = (int)pointer_y;
    return true;
}

#endif
