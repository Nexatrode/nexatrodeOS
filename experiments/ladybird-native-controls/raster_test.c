// SPDX-License-Identifier: BSD-2-Clause
#include <assert.h>
#include <stdio.h>
#include "font_bytes.h"
#include "raster.c"
void native_browser_event(unsigned k,int a,int b,int f){(void)k;(void)a;(void)b;(void)f;}
void native_browser_pump(void){}
static unsigned glyph(unsigned cp){if(!font_ready){assert(stbtt_InitFont(&font,native_roboto_start,0));font_ready=1;}return stbtt_FindGlyphIndex(&font,cp);}
static void clear_cache(void){for(unsigned i=0;i<256;++i){free(cache[i].data);memset(&cache[i],0,sizeof(cache[i]));}next=0;}
int main(void){
 struct paint_frame* frame=calloc(1,sizeof(*frame));assert(frame);paint_frame=(uintptr_t)frame;paint_begin();
 paint_clip(100,100,2,3);paint_work_reset();
 for(unsigned i=0;i<4096;++i)paint_glyph(1000+(i%20)*7,100,96,glyph(33+i%90),0xffffffff);
 struct PaintRasterWork work=paint_work_read();
 printf("offscreen calls=%llu culled=%llu bitmaps=%llu pixels=%llu\n",(unsigned long long)work.glyph_calls,(unsigned long long)work.glyph_culled,(unsigned long long)work.bitmap_requests,(unsigned long long)work.pixel_visits);fflush(stdout);
 assert(work.glyph_calls==4096 && work.glyph_culled==4096 && work.bitmap_requests==0 && work.pixel_visits==0);
 // A narrow partial clip preserves real pixels, without visiting the full bitmap.
 clear_cache();paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_work_reset();paint_glyph(80,100,96,glyph('W'),0xffffffff);
 unsigned x=0,y=0;for(unsigned yy=0;yy<PAINT_HEIGHT&&!x;++yy)for(unsigned xx=1;xx+2<PAINT_WIDTH;++xx)if(frame->pixels[yy*PAINT_WIDTH+xx]&0xffffff){x=xx;y=yy;break;}
 assert(x && y+3<PAINT_HEIGHT);uint32_t expected[6];for(unsigned yy=0;yy<3;++yy)for(unsigned xx=0;xx<2;++xx)expected[yy*2+xx]=frame->pixels[(y+yy)*PAINT_WIDTH+x+xx];
 memset(frame->pixels,0,sizeof(frame->pixels));paint_clip(x,y,2,3);paint_work_reset();paint_glyph(80,100,96,glyph('W'),0xffffffff);work=paint_work_read();
 assert(work.bitmap_requests==0 && work.pixel_visits<=6 && work.pixel_visits>0);
 for(unsigned yy=0;yy<PAINT_HEIGHT;++yy)for(unsigned xx=0;xx<PAINT_WIDTH;++xx){uint32_t want=xx>=x&&xx<x+2&&yy>=y&&yy<y+3?expected[(yy-y)*2+xx-x]:0;assert(frame->pixels[yy*PAINT_WIDTH+xx]==want);}
 // A glyph's negative bearing can remain visible to the left of its pen.
 memset(frame->pixels,0,sizeof(frame->pixels));paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);paint_glyph(80,100,96,glyph('j'),0xffffffff);x=0;y=0;
 for(unsigned yy=0;yy<PAINT_HEIGHT&&!x;++yy)for(unsigned xx=1;xx<160;++xx)if(frame->pixels[yy*PAINT_WIDTH+xx]&0xffffff){x=xx;y=yy;break;}
 assert(x && x<160);uint32_t ink=frame->pixels[y*PAINT_WIDTH+x];memset(frame->pixels,0,sizeof(frame->pixels));paint_clip(x,y,1,1);paint_work_reset();paint_glyph(80,100,96,glyph('j'),0xffffffff);work=paint_work_read();assert(work.glyph_culled==0&&work.pixel_visits==1&&frame->pixels[y*PAINT_WIDTH+x]==ink);
 clear_cache();free(frame);puts("PASS clipped raster work and pixel preservation");
}
