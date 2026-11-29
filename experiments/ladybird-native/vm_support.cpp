/* SPDX-License-Identifier: BSD-2-Clause */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <malloc.h>
#include <LibCore/Timer.h>
extern "C" void native_vm_log(uint8_t const*p,size_t n){fwrite(p,1,n,stdout);}
extern "C" void* ladybird_rust_alloc(size_t n,size_t a){return memalign(a<16?16:a,n?n:1);}
extern "C" void* ladybird_rust_alloc_zeroed(size_t n,size_t a){void*p=ladybird_rust_alloc(n,a);if(p)memset(p,0,n);return p;}
extern "C" void ladybird_rust_dealloc(void*p,size_t){free(p);}
extern "C" void* ladybird_rust_realloc(void*p,size_t old,size_t n,size_t a){
    void*q=ladybird_rust_alloc(n,a);if(q){if(p)memcpy(q,p,old<n?old:n);free(p);}return q;
}
extern "C" [[noreturn]] void __abort_message(char const*s,...){printf("LADYBIRD_VM|FAIL|ABI|%s\n",s);abort();}
void* operator new[](size_t n,std::nothrow_t const&)noexcept{return malloc(n);}
extern "C" [[noreturn]] void native_vm_unsupported(char const* symbol)
{
    printf("LADYBIRD_VM|DENY|unsupported|%s\n", symbol);
    abort();
}
