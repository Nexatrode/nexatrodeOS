/* SPDX-License-Identifier: BSD-2-Clause */
#include "native_rwlock.h"
#include <cstdlib>

extern "C" __attribute__((noreturn, noinline)) void ak_verification_failed(char const*)
{
    std::abort();
}

int main()
{
    Sync::RWLock lock;
    if (!lock.try_lock_read() || lock.try_lock_write())
        return 1;
    lock.unlock_read();
    if (!lock.try_lock_write() || lock.try_lock_read())
        return 2;
    lock.unlock_write();
    if (!lock.try_lock_read())
        return 3;
    lock.unlock_read();
    return 0;
}
