/* SPDX-License-Identifier: BSD-2-Clause */
#include <AK/StackInfo.h>
#include <AK/kmalloc.h>
#include <LibGC/BlockAllocator.h>
#include <LibGC/HeapBlock.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <new>
#include <__verbose_abort>
namespace std { inline namespace _LIBCPP_ABI_NAMESPACE {
void __libcpp_verbose_abort(char const*s,...)noexcept{printf("LADYBIRD|FAIL|libcxx|%s\n",s);abort();}
}}
extern "C" uintptr_t native_gc_pool, native_gc_pool_size;
extern "C" void* __sel4_ipc_buffer;
extern "C" void ak_verification_failed(char const* s){printf("LADYBIRD|FAIL|VERIFY|%s\n",s);abort();}
extern "C" void ak_assertion_failed(char const*s){ak_verification_failed(s);}
extern "C" void ak_trap(){abort();}
extern "C" bool ak_colorize_output(){return false;}
extern "C" void dump_backtrace(unsigned,unsigned){printf("LADYBIRD|DIAGNOSTIC|backtrace-unavailable\n");}
void* operator new(size_t n){auto*p=malloc(n);if(!p)abort();return p;}
void* operator new[](size_t n){return ::operator new(n);}
void operator delete(void*p)noexcept{free(p);}
void operator delete[](void*p)noexcept{free(p);}
void operator delete(void*p,size_t)noexcept{free(p);}
void operator delete[](void*p,size_t)noexcept{free(p);}
namespace std {const nothrow_t nothrow;}
void* operator new(size_t n,std::nothrow_t const&)noexcept{return malloc(n);}
void* ak_kmalloc(size_t n){return malloc(n);}
void* ak_kcalloc(size_t a,size_t b){return calloc(a,b);}
void ak_kfree(void*p){free(p);}
void* ak_krealloc(void*p,size_t n){return realloc(p,n);}
size_t ak_kmalloc_good_size(size_t n){return n;}
extern "C" void __cxa_pure_virtual(){abort();}
struct ExitEntry {void(*fn)(void*);void*arg;void*dso;};
static ExitEntry exit_entries[128];
static unsigned exit_count;
extern "C" int __cxa_atexit(void(*fn)(void*),void*arg,void*dso){if(exit_count==128)return-1;exit_entries[exit_count++]={fn,arg,dso};return 0;}
extern "C" void __cxa_finalize(void*dso){for(unsigned i=exit_count;i;i--){auto&e=exit_entries[i-1];if(e.fn&&(!dso||e.dso==dso)){auto fn=e.fn;e.fn=nullptr;fn(e.arg);}}}
extern "C" char __dso_handle=0;
extern "C" int __cxa_guard_acquire(uint64_t*p){VERIFY(!(*p&2));if(*p&1)return 0;*p|=2;return 1;}
extern "C" void __cxa_guard_release(uint64_t*p){*p=1;}
extern "C" void __cxa_guard_abort(uint64_t*p){*p=0;}
AK::StackInfo::StackInfo(){
    // Microkit puts one guard page immediately below the IPC buffer; the
    // generated system fixes this PD's stack size at exactly 1 MiB.
    m_top=reinterpret_cast<uintptr_t>(__sel4_ipc_buffer)-4096;
    m_size=0x100000;m_base=m_top-m_size;
    auto sp=reinterpret_cast<uintptr_t>(__builtin_frame_address(0));VERIFY(sp>=m_base&&sp<m_top);
}
namespace GC {
static constexpr size_t chunk=2*1024*1024;
static size_t chunk_bytes;
extern "C" size_t native_gc_reserved(){return chunk_bytes;}
void* BlockAllocator::allocate_block(char const*){
    if(m_free.is_empty()){
        VERIFY(chunk_bytes<=native_gc_pool_size && chunk<=native_gc_pool_size-chunk_bytes);
        auto*p=reinterpret_cast<unsigned char*>(native_gc_pool+chunk_bytes);chunk_bytes+=chunk;
        VERIFY(reinterpret_cast<uintptr_t>(p)%HeapBlock::BLOCK_SIZE==0);
        m_chunks.append(p);
        for(size_t n=0;n<chunk;n+=HeapBlock::BLOCK_SIZE)m_free.append(p+n);
    }
    auto*p=m_free.take_last();memset(p,0,HeapBlock::BLOCK_SIZE);return p;
}
void BlockAllocator::deallocate_block(void*p,DeferDecommit){
    VERIFY(reinterpret_cast<uintptr_t>(p)>=native_gc_pool&&reinterpret_cast<uintptr_t>(p)<native_gc_pool+chunk_bytes);
    VERIFY(reinterpret_cast<uintptr_t>(p)%HeapBlock::BLOCK_SIZE==0);
    bool owned=false;for(auto*c:m_chunks){auto a=reinterpret_cast<uintptr_t>(c);if(reinterpret_cast<uintptr_t>(p)>=a&&reinterpret_cast<uintptr_t>(p)<a+chunk)owned=true;}VERIFY(owned);
    for(auto*q:m_free)VERIFY(q!=p);
    memset(p,0,HeapBlock::BLOCK_SIZE);m_free.append(p);
}
}
