// SPDX-License-Identifier: BSD-2-Clause
#include "native_cancel_handle.h"

#include <cassert>
#include <vector>

namespace NativeHTTPS {
static std::vector<unsigned> canceled_tickets;
void cancel(unsigned ticket)
{
    canceled_tickets.push_back(ticket);
}
}

int main()
{
    NativeFetch::CancelHandle original { 17 };
    assert(original.pending());

    auto moved = std::move(original);
    assert(!original.pending());
    assert(moved.pending());

    NativeFetch::CancelHandle copied = moved;
    assert(!copied.pending());
    copied.cancel();
    assert(NativeHTTPS::canceled_tickets.empty());

    moved.cancel();
    moved.cancel();
    assert(!moved.pending());
    assert((NativeHTTPS::canceled_tickets == std::vector<unsigned> { 17 }));
}
