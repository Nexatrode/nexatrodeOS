/* SPDX-License-Identifier: MIT: stb_image dependency; see bundled notice. */
#include <stddef.h>
#include <stdint.h>
#include <string.h>
#include "image_decoder_api.h"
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
#define STBI_NO_THREAD_LOCALS
#define STBI_ONLY_PNG
#define STBI_ONLY_JPEG
#define STBI_MAX_DIMENSIONS 512
/* Decoder-internal invariant failures trap only this protection domain;
 * avoid a host libc assert dependency in the freestanding target. */
#define STBI_ASSERT(condition) do { if (!(condition)) __builtin_trap(); } while (0)
#include "stb_image.h"
unsigned char* package_decode_png(unsigned char const* p,size_t n,int* w,int* h){
 codec_clear();codec_peak=0;int c=0;
 if(!p||n>65536||!stbi_info_from_memory(p,(int)n,w,h,&c)||*w<=0||*h<=0||*w>512||*h>512||(size_t)*w*(size_t)*h>65536){codec_clear();return NULL;}
 unsigned char* result=stbi_load_from_memory(p,(int)n,w,h,&c,4);if(!result)codec_clear();return result;
}
void package_free_png(void* p){(void)p;codec_clear();}
size_t package_decode_work_peak(void){return codec_peak;}

/* Isolated-service API. MIME IDs are 1=PNG and 2=JPEG. The output pointer is
 * supplied by the caller from its bounded shared response page; no decoder
 * scratch pointer escapes the service protection domain. */
int package_decode_rgba(unsigned char const* input,size_t input_len,uint32_t mime,
                        uint16_t ideal_width,uint16_t ideal_height,
                        uint64_t still_frame_byte_limit,unsigned char* output,
                        size_t output_capacity,int* width,int* height){
 if(!input||!output||!width||!height||input_len>65536)return 2;
 (void)ideal_width;(void)ideal_height; /* hint; natural-size decode is capped below */
 static unsigned char const png_magic[8]={137,80,78,71,13,10,26,10};
 int is_png=input_len>=sizeof(png_magic)&&memcmp(input,png_magic,sizeof(png_magic))==0;
 int is_jpeg=input_len>=2&&input[0]==0xff&&input[1]==0xd8;
 if((mime==PACKAGE_IMAGE_PNG&&!is_png)||(mime==PACKAGE_IMAGE_JPEG&&!is_jpeg)||
    (mime!=PACKAGE_IMAGE_PNG&&mime!=PACKAGE_IMAGE_JPEG))return PACKAGE_IMAGE_UNSUPPORTED_INPUT;
 int w=0,h=0;unsigned char* rgba=package_decode_png(input,input_len,&w,&h);
 if(!rgba)return PACKAGE_IMAGE_INVALID_IMAGE;
 size_t bytes=(size_t)w*(size_t)h*4;
 if(w<=0||h<=0||w>512||h>512||bytes>output_capacity||
    (still_frame_byte_limit!=0&&bytes>still_frame_byte_limit)){
  package_free_png(rgba);return PACKAGE_IMAGE_TOO_LARGE;
 }
 memcpy(output,rgba,bytes);package_free_png(rgba);*width=w;*height=h;return PACKAGE_IMAGE_DECODE_OK;
}
