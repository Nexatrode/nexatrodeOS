/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Assertions.h>
#include <AK/Noncopyable.h>
#include <LibSync/Policy.h>
namespace Sync {
// Checked locks for the sole native mutator. No threads or interprocess locks.
template<typename R, typename I> class MutexBase {
    AK_MAKE_NONCOPYABLE(MutexBase);
    AK_MAKE_NONMOVABLE(MutexBase);
public:
    using InterprocessPolicyType=I;
    using RecursivePolicyType=R;
    MutexBase() { static_assert(IsSame<I,PolicyIntraprocess>); }
    ~MutexBase() { VERIFY(m_depth==0); }
    bool try_lock() { if(m_depth && !IsSame<R,PolicyRecursive>)return false; ++m_depth;return true; }
    void lock() { VERIFY(try_lock()); }
    void unlock() { VERIFY(m_depth);--m_depth; }
private:
    unsigned m_depth=0;
};
using Mutex=MutexBase<PolicyNonRecursive,PolicyIntraprocess>;
using RecursiveMutex=MutexBase<PolicyRecursive,PolicyIntraprocess>;
using IPCMutex=MutexBase<PolicyNonRecursive,PolicyInterprocess>;
using IPCRecursiveMutex=MutexBase<PolicyRecursive,PolicyInterprocess>;
template<typename T> class MutexLocker {
    AK_MAKE_NONCOPYABLE(MutexLocker);
    AK_MAKE_NONMOVABLE(MutexLocker);
public:
    explicit MutexLocker(T& mutex):m_mutex(mutex){m_mutex.lock();}
    ~MutexLocker(){m_mutex.unlock();}
    void lock(){m_mutex.lock();}
    void unlock(){m_mutex.unlock();}
private:T& m_mutex;
};
template<typename T> MutexLocker(T&) -> MutexLocker<T>;
}
