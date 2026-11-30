/* SPDX-License-Identifier: MIT: stb_image dependency; see bundled notice. */
#include <stddef.h>
#include <string.h>
/* One non-reentrant UI-thread decode at a time. Both output and stb scratch
 * allocations use this fixed workspace. The caller copies pixels before free.
 * No declared PNG chunk length or expansion can allocate outside this arena. */
#define CODEC_WORK_BYTES (2u*1024u*1024u)
static _Alignas(16) unsigned char codec_work[CODEC_WORK_BYTES];
static size_t codec_used,codec_peak;
static void* codec_alloc(size_t size){
 if(size>CODEC_WORK_BYTES || codec_used>CODEC_WORK_BYTES-size)return NULL;
 size_t start=codec_used;size_t end=start+size;
 if(end>CODEC_WORK_BYTES-15)return NULL;
 codec_used=(end+15)&~(size_t)15;if(codec_used>codec_peak)codec_peak=codec_used;
 return codec_work+start;
}
static void* codec_resize(void* previous,size_t old_size,size_t size){
 void* next=codec_alloc(size);if(next&&previous)memcpy(next,previous,old_size<size?old_size:size);return next;
}
static void codec_release(void* p){(void)p;} /* Arena lifetime, not individual blocks. */
static void codec_clear(void){volatile unsigned char* p=codec_work;for(size_t i=0;i<codec_used;i++)p[i]=0;codec_used=0;}
#define STBI_MALLOC(n) codec_alloc(n)
#define STBI_REALLOC_SIZED(p,old,n) codec_resize(p,old,n)
#define STBI_FREE(p) codec_release(p)
#define STB_IMAGE_IMPLEMENTATION
#define STBI_NO_STDIO
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STBI_MAX_DIMENSIONS 512
#include "stb_image.h"
unsigned char* package_decode_png(unsigned char const* p,size_t n,int* w,int* h){
 codec_clear();codec_peak=0;int c=0;
 if(!p||n>65536||!stbi_info_from_memory(p,(int)n,w,h,&c)||*w<=0||*h<=0||*w>512||*h>512||(size_t)*w*(size_t)*h>65536){codec_clear();return NULL;}
 unsigned char* result=stbi_load_from_memory(p,(int)n,w,h,&c,4);if(!result)codec_clear();return result;
}
void package_free_png(void* p){(void)p;codec_clear();}
size_t package_decode_work_peak(void){return codec_peak;}
