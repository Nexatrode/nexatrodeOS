/* SPDX-License-Identifier: BSD-2-Clause */
#include "linked_resource_limits.h"
#include <cassert>

int main()
{
    using NativeResourceLimits::can_append_linked_bytes;
    using NativeResourceLimits::linked_bytes;
    assert(linked_bytes == 65536);
    assert(can_append_linked_bytes(0, 16384));
    assert(can_append_linked_bytes(0, linked_bytes));
    assert(can_append_linked_bytes(32768, 32768));
    assert(!can_append_linked_bytes(0, linked_bytes + 1));
    assert(!can_append_linked_bytes(linked_bytes, 1));
    assert(!can_append_linked_bytes(linked_bytes + 1, 0));
    assert(!can_append_linked_bytes(1, static_cast<size_t>(-1)));
    auto https_limit = NativeResourceLimits::stylesheet_bytes(true);
    auto document_limit = NativeResourceLimits::document_stylesheet_bytes;
    assert(NativeResourceLimits::stylesheet_bytes(false) == linked_bytes);
    assert(https_limit == 512 * 1024);
    assert(can_append_linked_bytes(0, 487702, https_limit));
    assert(can_append_linked_bytes(0, https_limit, https_limit));
    assert(!can_append_linked_bytes(0, https_limit + 1, https_limit));
    assert(can_append_linked_bytes(https_limit, https_limit, document_limit));
    assert(!can_append_linked_bytes(document_limit, 1, document_limit));
    assert(can_append_linked_bytes(0, 75755, NativeResourceLimits::script_bytes));
    assert(!can_append_linked_bytes(0, NativeResourceLimits::script_bytes + 1, NativeResourceLimits::script_bytes));
    assert(!can_append_linked_bytes(NativeResourceLimits::document_script_bytes, 1, NativeResourceLimits::document_script_bytes));
}
