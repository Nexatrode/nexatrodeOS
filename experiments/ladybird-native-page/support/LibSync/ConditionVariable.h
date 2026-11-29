/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Function.h>
#include <AK/Forward.h>
#include <LibSync/Mutex.h>
#include <stdio.h>
namespace Sync {
template<typename T> requires Detail::IsIntraprocess<T> && Detail::IsNonRecursive<T>
class ConditionVariableBase {
    AK_MAKE_NONCOPYABLE(ConditionVariableBase);
    AK_MAKE_NONMOVABLE(ConditionVariableBase);
public:
    explicit ConditionVariableBase(T&) { }
    [[noreturn]] void wait(){printf("LIBWEB|DENY|native-thread-wait\n");VERIFY_NOT_REACHED();}
    bool wait_for(AK::Duration const&){wait();}
    void wait_while(Function<bool()> condition){while(condition())wait();}
    void signal(){ /* No thread can wait in this profile. */ }
    void broadcast(){ /* No thread can wait in this profile. */ }
};
using ConditionVariable=ConditionVariableBase<Mutex>;
}
