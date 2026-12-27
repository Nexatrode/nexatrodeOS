/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>
namespace NativeFlex {
template<class Children, class Order>
void stable_order(Children& children, Order order)
{
    for (size_t i = 1; i < children.size(); ++i) {
        auto child = children[i];
        size_t j = i;
        while (j && order(children[j - 1]) > order(child)) {
            children[j] = children[j - 1];
            --j;
        }
        children[j] = child;
    }
}
}
