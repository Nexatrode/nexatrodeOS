/* SPDX-License-Identifier: BSD-2-Clause */
// Only for this single-mutator protection domain. Contention/reentrancy aborts;
// this backend never pretends to support another thread or a blocking wait.
#include "umutex.h"
#include <stdlib.h>
#include <new>
U_NAMESPACE_BEGIN
static UMutex global_mutex;
UMutex* UMutex::gListHead = nullptr;
NexaICUMutex* UMutex::getMutex() {
    auto* p=fMutex.load(std::memory_order_acquire);
    if (!p) {
        p=new(fStorage) NexaICUMutex;
        fMutex.store(p,std::memory_order_release);
        fListLink=gListHead;gListHead=this;
    }
    return p;
}
void UMutex::cleanup() {
    for(auto* m=gListHead;m;) {
        auto* next=m->fListLink;m->fMutex.load()->~NexaICUMutex();
        m->fMutex.store(nullptr);m->fListLink=nullptr;m=next;
    }
    gListHead=nullptr;
}
U_CAPI void U_EXPORT2 umtx_lock(UMutex* m){(m?m:&global_mutex)->lock();}
U_CAPI void U_EXPORT2 umtx_unlock(UMutex* m){(m?m:&global_mutex)->unlock();}
UBool umtx_initImplPreInit(UInitOnce& once) {
    auto state=once.fState.load(std::memory_order_acquire);
    if(state==2)return false;
    if(state!=0)abort();
    once.fState.store(1,std::memory_order_release);return true;
}
void umtx_initImplPostInit(UInitOnce& once) {
    if(once.fState.load()!=1)abort();
    once.fState.store(2,std::memory_order_release);
}
U_NAMESPACE_END
