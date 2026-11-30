/* SPDX-License-Identifier: BSD-2-Clause */
#define mmap native_weak_mmap
#define clock_gettime native_monotonic_clock_gettime
#include "../ladybird-native/runtime.c"
#undef mmap
#undef clock_gettime
uintptr_t native_rtc;
int clock_gettime(clockid_t id,struct timespec*t){
    if(id==CLOCK_MONOTONIC||id==CLOCK_MONOTONIC_COARSE)return native_monotonic_clock_gettime(id,t);
    if(id==CLOCK_REALTIME||id==CLOCK_REALTIME_COARSE){
        if(!native_rtc)abort();
        // PL031 RTC_DR is a hardware/VM Unix-seconds readout. Only read access
        // is mapped: the page cannot set the clock or acknowledge interrupts.
        t->tv_sec=*(volatile uint32_t*)native_rtc;t->tv_nsec=0;return 0;
    }
    errno=ENOTSUP;return -1;
}
uintptr_t native_vm_stack;
static int stack_mapping_active;
void* mmap(void*addr,size_t n,int prot,int flags,int fd,off_t off){
    if(n==16384)return native_weak_mmap(addr,n,prot,flags,fd,off);
    if(addr||n!=8*1024*1024||prot!=(PROT_READ|PROT_WRITE)||flags!=(MAP_ANONYMOUS|MAP_PRIVATE)||fd!=-1||off||stack_mapping_active){errno=ENOTSUP;return MAP_FAILED;}
    stack_mapping_active=1;memset((void*)native_vm_stack,0,n);return (void*)native_vm_stack;
}
int munmap(void*p,size_t n){
    if(p!=(void*)native_vm_stack||n!=8*1024*1024||!stack_mapping_active){errno=EINVAL;return-1;}
    memset(p,0,n);stack_mapping_active=0;return 0;
}
int mprotect(void*p,size_t n,int prot){(void)p;(void)n;(void)prot;errno=ENOTSUP;return-1;}
extern char __nexa_tls_start[],__nexa_tls_file_end[],__nexa_tls_end[];
static _Alignas(16) unsigned char tls_instance[65536];
void native_vm_tls_setup(void){
    size_t file_bytes=__nexa_tls_file_end-__nexa_tls_start,total=__nexa_tls_end-__nexa_tls_start;
    if(total>sizeof(tls_instance)-16||file_bytes>total)abort();
    memset(tls_instance,0,sizeof(tls_instance));memcpy(tls_instance+16,__nexa_tls_start,file_bytes);
    __asm__ volatile("msr tpidr_el0,%0; isb"::"r"(tls_instance):"memory");
}
