/* SPDX-License-Identifier: BSD-2-Clause */
#include <microkit.h>
#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdint.h>
#include <time.h>
#include <unistd.h>
#include <sys/stat.h>
#include <sys/mman.h>
#include <pthread.h>
#include <string.h>
uintptr_t native_heap, native_gc_pool;
// Unified browser builds set this from the same region that supplies the
// heap address. Older standalone profiles retain their original defaults.
#if defined(LADYBIRD_DESKTOP_WINDOW) || defined(LADYBIRD_MOBILE_WINDOW)
uintptr_t native_heap_size = 0x4000000u;
#else
uintptr_t native_heap_size = 0x2000000u;
#endif
// Older isolated profiles map 32 MiB. The browser composer supplies the
// actual mapped size alongside the base address.
uintptr_t native_gc_pool_size = 0x2000000u;
static size_t used;
uint64_t native_us(void) {
    uint64_t ticks,hz;__asm__ volatile("mrs %0,cntpct_el0":"=r"(ticks));
    __asm__ volatile("mrs %0,cntfrq_el0":"=r"(hz));return ticks/hz*1000000+(ticks%hz)*1000000/hz;
}
void *sbrk(ptrdiff_t n) {
    if(n<0||used>native_heap_size||(size_t)n>native_heap_size-used){errno=ENOMEM;return(void*)-1;}
    void*p=(void*)(native_heap+used);used+=(size_t)n;return p;
}
static int put(char c, FILE*f){(void)f;microkit_dbg_putc(c);return 0;}
static int get(FILE*f){(void)f;return _FDEV_EOF;}
static FILE console=FDEV_SETUP_STREAM(put,get,NULL,_FDEV_SETUP_RW);
FILE *const stdin=&console,*const stdout=&console,*const stderr=&console;
__attribute__((noreturn)) void abort(void){microkit_dbg_puts("LADYBIRD|FAIL|abort\n");__builtin_trap();for(;;){}}
void _exit(int n){printf("LADYBIRD|FAIL|exit=%d\n",n);abort();}
char *getenv(const char*n){(void)n;return NULL;}
int clock_gettime(clockid_t id,struct timespec*t){
    if(id!=CLOCK_MONOTONIC&&id!=CLOCK_MONOTONIC_COARSE){errno=ENOTSUP;return-1;}
    uint64_t n=native_us();t->tv_sec=n/1000000;t->tv_nsec=n%1000000*1000;return 0;
}
int getpid(void){return 1;}
ssize_t write(int fd,const void*p,size_t n){if(fd!=1&&fd!=2){errno=EBADF;return-1;}for(size_t i=0;i<n;i++)microkit_dbg_putc(((char*)p)[i]);return n;}
int close(int fd){(void)fd;errno=EBADF;return-1;}
ssize_t read(int fd,void*p,size_t n){(void)fd;(void)p;(void)n;errno=EBADF;return-1;}
int fstat(int fd,struct stat*s){if(fd!=1&&fd!=2){errno=EBADF;return-1;}*s=(struct stat){.st_mode=S_IFCHR};return 0;}
off_t lseek(int fd,off_t n,int w){(void)fd;(void)n;(void)w;errno=ESPIPE;return-1;}
int isatty(int fd){return fd==1||fd==2;}
int sched_yield(void){microkit_dbg_puts("LADYBIRD|FAIL|unsupported-thread-wait\n");abort();}
pthread_t pthread_self(void){return 1;}
int pthread_getname_np(pthread_t t,char*b,size_t n){if(t!=1||n<6)return ERANGE;memcpy(b,"probe",6);return 0;}
void* mmap(void*addr,size_t n,int prot,int flags,int fd,off_t off){
    if(addr||n!=16384||prot!=(PROT_READ|PROT_WRITE)||flags!=(MAP_ANONYMOUS|MAP_PRIVATE)||fd!=-1||off){errno=ENOTSUP;return MAP_FAILED;}
    // LibGC keeps its weak blocks for the lifetime of the heap and reuses
    // their slots after sweeping. Charge the blocks to the same bounded
    // private heap as other allocations, with the alignment LibGC requires.
    void* block=aligned_alloc(n,n);
    if(!block){errno=ENOMEM;return MAP_FAILED;}
    memset(block,0,n);
    return block;
}
