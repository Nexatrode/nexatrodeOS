// SPDX-License-Identifier: BSD-2-Clause
#pragma once

#include <utility>

namespace NativeHTTPS {
void cancel(unsigned ticket);
}

namespace NativeFetch {

// Owns the platform cancellation ticket for one Fetch request. LoadRequest is
// copied by upstream Fetch code, so copies deliberately do not duplicate a
// live ticket. Keeping the integer ticket directly avoids moving std::function
// through the freestanding libc++ ABI used by this platform.
class CancelHandle {
public:
    CancelHandle() = default;
    explicit CancelHandle(unsigned ticket)
        : m_ticket(ticket)
    {
    }
    CancelHandle(CancelHandle const&) { }
    CancelHandle& operator=(CancelHandle const&)
    {
        cancel();
        return *this;
    }
    CancelHandle(CancelHandle&& other)
        : m_ticket(std::exchange(other.m_ticket, 0))
    {
    }
    CancelHandle& operator=(CancelHandle&& other)
    {
        if (this != &other) {
            cancel();
            m_ticket = std::exchange(other.m_ticket, 0);
        }
        return *this;
    }

    void set(unsigned ticket)
    {
        cancel();
        m_ticket = ticket;
    }

    void cancel()
    {
        auto ticket = std::exchange(m_ticket, 0);
        if (ticket)
            NativeHTTPS::cancel(ticket);
    }

    void clear() { m_ticket = 0; }
    bool pending() const { return m_ticket != 0; }

private:
    unsigned m_ticket { 0 };
};

}
