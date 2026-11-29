/* SPDX-License-Identifier: MIT
 * Diskless native VirtIO-GPU 2D presentation broker. Queue setup follows the
 * existing desktop-gpu probe; no guest browser receives MMIO or DMA authority.
 */
#include <microkit.h>
#include <stdint.h>
#include <stddef.h>
#include "frame.h"
uintptr_t mmio,dma,dma_paddr,paint_frame;
static uintptr_t gpu;
static uint16_t submitted;
static int ready;
struct descriptor {uint64_t address;uint32_t length;uint16_t flags,next;};
struct header {uint32_t type,flags;uint64_t fence;uint32_t context;uint8_t ring,padding[3];};
_Static_assert(sizeof(struct header)==24,"GPU header ABI");
static void clear(void* p,size_t n){volatile uint8_t* b=p;while(n--)*b++=0;}
static uint64_t ticks(void){uint64_t n;asm volatile("mrs %0,cntpct_el0":"=r"(n));return n;}
static uint64_t frequency(void){uint64_t n;asm volatile("mrs %0,cntfrq_el0":"=r"(n));return n;}
static uint32_t reg(unsigned o){return *(volatile uint32_t*)(gpu+o);}
static void write_reg(unsigned o,uint32_t n){*(volatile uint32_t*)(gpu+o)=n;asm volatile("dmb sy":::"memory");}
static void address(unsigned o,uint64_t a){write_reg(o,a);write_reg(o+4,a>>32);}
static uint32_t* request(void){clear((void*)(dma+0x1000),4096);return (void*)(dma+0x1018);}
static int command(uint32_t type,unsigned bytes){
 struct header* q=(void*)(dma+0x1000);q->type=type;q->flags=1;q->fence=(uint16_t)(submitted+1);
 clear((void*)(dma+0x2000),4096);
 struct descriptor d[2]={{dma_paddr+0x1000,bytes,1,1},{dma_paddr+0x2000,4096,2,0}};
 for(unsigned i=0;i<sizeof(d);++i)((volatile uint8_t*)dma)[i]=((uint8_t*)d)[i];
 volatile uint16_t* avail=(void*)(dma+0x100);volatile uint16_t* used=(void*)(dma+0x200);
 avail[2+submitted%8]=0;asm volatile("dmb sy":::"memory");avail[1]=++submitted;write_reg(0x50,0);
 uint64_t end=ticks()+frequency()*3;
 while(used[1]!=submitted)if(ticks()>end){microkit_dbg_puts("PAINT_GPU|FAIL|timeout\n");return 0;}
 asm volatile("dmb sy":::"memory");
 volatile uint32_t* entry=(void*)(dma+0x204+8*((submitted-1)%8));struct header* r=(void*)(dma+0x2000);
 if(entry[0] || entry[1]<24 || entry[1]>4096 || !(r->flags&1) || r->fence!=submitted || r->type!=0x1100){microkit_dbg_puts("PAINT_GPU|FAIL|completion\n");return 0;}
 return 1;
}
void init(void){
 for(unsigned o=0;o<0x4000;o+=0x200)if(*(volatile uint32_t*)(mmio+o)==0x74726976 && *(volatile uint32_t*)(mmio+o+8)==16){if(gpu)return;gpu=mmio+o;}
 if(!gpu || reg(4)!=2)return;
 write_reg(0x70,0);write_reg(0x70,1);write_reg(0x70,3);
 write_reg(0x14,1);if(!(reg(0x10)&1))return;
 write_reg(0x24,0);write_reg(0x20,0);write_reg(0x24,1);write_reg(0x20,1);write_reg(0x70,11);
 if(!(reg(0x70)&8))return;
 clear((void*)dma,0x12000);write_reg(0x30,0);if(reg(0x34)<8)return;
 write_reg(0x38,8);address(0x80,dma_paddr);address(0x90,dma_paddr+0x100);address(0xa0,dma_paddr+0x200);write_reg(0x44,1);write_reg(0x70,15);
 uint32_t* v=request();v[0]=1;v[1]=1;v[2]=PAINT_WIDTH;v[3]=PAINT_HEIGHT;if(!command(0x101,40))return;
 v=request();v[0]=1;v[1]=1;*(uint64_t*)(dma+0x1020)=dma_paddr+0x20000;v[4]=PAINT_BYTES;if(!command(0x106,48))return;
 v=request();v[2]=PAINT_WIDTH;v[3]=PAINT_HEIGHT;v[4]=0;v[5]=1;if(!command(0x103,48))return;
 ready=1;microkit_dbg_puts("PAINT_GPU|READY|VirtIO-2D|1600x1000\n");
}
microkit_msginfo protected(microkit_channel ch,microkit_msginfo info){
 struct paint_frame* f=(void*)paint_frame;uint32_t rev=__atomic_load_n(&f->revision,__ATOMIC_ACQUIRE);
 if(ch || !ready || microkit_msginfo_get_label(info)!=0 || microkit_msginfo_get_count(info)!=0 || !rev || (rev&1) || f->width!=PAINT_WIDTH || f->height!=PAINT_HEIGHT || f->stride!=PAINT_WIDTH*4)return microkit_msginfo_new(1,0);
 volatile uint32_t* dst=(void*)(dma+0x20000);for(unsigned i=0;i<PAINT_WIDTH*PAINT_HEIGHT;++i)dst[i]=f->pixels[i];
 if(__atomic_load_n(&f->revision,__ATOMIC_ACQUIRE)!=rev)return microkit_msginfo_new(2,0);
 uint32_t* v=request();v[2]=PAINT_WIDTH;v[3]=PAINT_HEIGHT;v[6]=1;if(!command(0x105,56))return microkit_msginfo_new(3,0);
 v=request();v[2]=PAINT_WIDTH;v[3]=PAINT_HEIGHT;v[4]=1;if(!command(0x104,48))return microkit_msginfo_new(4,0);
 microkit_dbg_puts("PAINT_GPU|PRESENTED\n");return microkit_msginfo_new(0,0);
}
void notified(microkit_channel ch){(void)ch;}
