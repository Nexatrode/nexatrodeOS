/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <AK/Assertions.h>
#include <AK/Noncopyable.h>
#include <AK/Types.h>

namespace Sync {

// Nexatrode's current LibWeb profile has one mutator thread per protection
// domain. This lock detects invalid overlap and recursive acquisition; it does
// not pretend to provide inter-thread or interprocess synchronization.
class RWLock {
    AK_MAKE_NONCOPYABLE(RWLock);
    AK_MAKE_NONMOVABLE(RWLock);

public:
    RWLock() = default;
    ~RWLock() { VERIFY(m_state == State::Unlocked); }

    bool try_lock_read()
    {
        if (m_state != State::Unlocked)
            return false;
        m_state = State::Read;
        return true;
    }

    bool try_lock_write()
    {
        if (m_state != State::Unlocked)
            return false;
        m_state = State::Write;
        return true;
    }

    void lock_read() { VERIFY(try_lock_read()); }
    void lock_write() { VERIFY(try_lock_write()); }

    void unlock_read()
    {
        VERIFY(m_state == State::Read);
        m_state = State::Unlocked;
    }

    void unlock_write()
    {
        VERIFY(m_state == State::Write);
        m_state = State::Unlocked;
    }

private:
    enum class State : u8 {
        Unlocked,
        Read,
        Write,
    };
    State m_state { State::Unlocked };
};

}
