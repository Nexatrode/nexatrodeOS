/* SPDX-License-Identifier: MIT: stb_image dependency; see bundled notice. */
#include <stddef.h>
#define STB_IMAGE_IMPLEMENTATION
#define STBI_NO_STDIO
#define STBI_NO_HDR
#define STBI_NO_LINEAR
#define STBI_ONLY_PNG
#define STBI_MAX_DIMENSIONS 512
#include "stb_image.h"
unsigned char* package_decode_png(unsigned char const* p,size_t n,int* w,int* h){
 int c=0;if(!p||n>65536||!stbi_info_from_memory(p,(int)n,w,h,&c)||*w<=0||*h<=0||*w>512||*h>512||(size_t)*w*(size_t)*h>65536)return NULL;
 return stbi_load_from_memory(p,(int)n,w,h,&c,4);
}
void package_free_png(void* p){stbi_image_free(p);}
