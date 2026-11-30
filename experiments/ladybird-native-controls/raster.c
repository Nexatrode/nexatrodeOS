/* SPDX-License-Identifier: MIT
 * Rasterize real shaped glyph IDs using stb_truetype, not codepoint advances.
 * Only the pinned, embedded Roboto font is accepted by this local fixture.
 */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <microkit.h>
#define STB_TRUETYPE_IMPLEMENTATION
#include "stb_truetype.h"
#include "frame.h"
#include "raster_work.h"
static struct PaintRasterWork raster_work;
void paint_work_reset(void){memset(&raster_work,0,sizeof(raster_work));}
struct PaintRasterWork paint_work_read(void){return raster_work;}
extern const unsigned char native_roboto_start[];
uintptr_t paint_frame;
static stbtt_fontinfo font;
static int font_ready;
static int left,top,right,bottom;
struct cache {unsigned id;int size,phase,w,h,x,y;unsigned char* data;};
static struct cache cache[256];static unsigned next;
static uint32_t* pixels(void){return ((struct paint_frame*)paint_frame)->pixels;}
void paint_clip(int x,int y,int w,int h){left=x<0?0:x;top=y<0?0:y;right=x+w>(int)PAINT_WIDTH?(int)PAINT_WIDTH:x+w;bottom=y+h>(int)PAINT_HEIGHT?(int)PAINT_HEIGHT:y+h;}
static void blend(int x,int y,uint32_t argb,unsigned coverage){
 if(x<left || x>=right || y<top || y>=bottom || x<0 || y<0 || x>=(int)PAINT_WIDTH || y>=(int)PAINT_HEIGHT)return;
 unsigned a=(argb>>24)*coverage/255;if(!a)return;uint32_t* p=pixels()+y*PAINT_WIDTH+x;uint32_t old=*p,out=0xff000000;
 for(unsigned shift=0;shift<24;shift+=8)out|=((((old>>shift)&255)*(255-a)+((argb>>shift)&255)*a+127)/255)<<shift;
 *p=out;
}
void paint_rect(float x,float y,float w,float h,uint32_t c){
 if(!isfinite(x)||!isfinite(y)||!isfinite(w)||!isfinite(h)||w<0||h<0||fabsf(x)>100000||fabsf(y)>100000||w>100000||h>100000)return;
 int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));
 int x1=fminf(right,ceilf((x+w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+h)*PAINT_SCALE));
 for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px)blend(px,py,c,255);
}
void paint_glyph(float x,float baseline,float size,unsigned id,uint32_t c){
 if(!isfinite(x)||!isfinite(baseline)||!isfinite(size)||size<4||size>96||fabsf(x)>100000||fabsf(baseline)>100000)return;
 ++raster_work.glyph_calls;
 if(!font_ready){if(!stbtt_InitFont(&font,native_roboto_start,0))abort();font_ready=1;}
 if(id>=(unsigned)font.numGlyphs)abort();
 int px=(int)floorf(x*PAINT_SCALE),py=(int)floorf(baseline*PAINT_SCALE),sz=(int)roundf(size*PAINT_SCALE);
 int phase=(int)floorf((x*PAINT_SCALE-px)*4);struct cache* g=0;
 float scale=stbtt_ScaleForMappingEmToPixels(&font,sz);
 int bx0,by0,bx1,by1;
 stbtt_GetGlyphBitmapBoxSubpixel(&font,id,scale,scale,phase/4.f,0,&bx0,&by0,&bx1,&by1);
 if(bx1-bx0<0||by1-by0<0||bx1-bx0>512||by1-by0>512)abort();
 if(px+bx1<=left||px+bx0>=right||py+by1<=top||py+by0>=bottom||bx1==bx0||by1==by0){++raster_work.glyph_culled;return;}
 for(unsigned i=0;i<256;++i)if(cache[i].data && cache[i].id==id && cache[i].size==sz && cache[i].phase==phase){g=&cache[i];break;}
 if(!g){g=&cache[next++%256];free(g->data);memset(g,0,sizeof(*g));g->id=id;g->size=sz;g->phase=phase;
  ++raster_work.bitmap_requests;
  g->data=stbtt_GetGlyphBitmapSubpixel(&font,scale,scale,phase/4.f,0,id,&g->w,&g->h,&g->x,&g->y);
  if(g->w<0||g->h<0||g->w>512||g->h>512)abort();
  raster_work.bitmap_pixels+=(uint64_t)g->w*g->h;
 }
 int x0=left-px-g->x;if(x0<0)x0=0;
 int y0=top-py-g->y;if(y0<0)y0=0;
 int x1=right-px-g->x;if(x1>g->w)x1=g->w;
 int y1=bottom-py-g->y;if(y1>g->h)y1=g->h;
 if(g->data)for(int y=y0;y<y1;++y)for(int xx=x0;xx<x1;++xx){++raster_work.pixel_visits;blend(px+g->x+xx,py+g->y+y,c,g->data[y*g->w+xx]);}
}
void paint_rgba(float x,float y,float w,float h,uint32_t const* image,unsigned iw,unsigned ih){
 if(!image||!iw||!ih||iw>512||ih>512||(size_t)iw*ih>65536||!isfinite(x)||!isfinite(y)||!isfinite(w)||!isfinite(h)||w<=0||h<=0||fabsf(x)>100000||fabsf(y)>100000||w>100000||h>100000)return;
 int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));
 int x1=fminf(right,ceilf((x+w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+h)*PAINT_SCALE));
 for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){
  float u=((px+.5f)/PAINT_SCALE-x)/w,v=((py+.5f)/PAINT_SCALE-y)/h;
  int ix=u<=0?0:u>=1?(int)iw-1:(int)(u*iw),iy=v<=0?0:v>=1?(int)ih-1:(int)(v*ih);
  blend(px,py,image[(size_t)iy*iw+ix],255);
 }
}
void paint_begin(void){struct paint_frame* f=(void*)paint_frame;uint32_t rev=__atomic_load_n(&f->revision,__ATOMIC_RELAXED);__atomic_store_n(&f->revision,rev+1,__ATOMIC_RELEASE);f->width=PAINT_WIDTH;f->height=PAINT_HEIGHT;f->stride=PAINT_WIDTH*4;paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);}
unsigned paint_end(void){struct paint_frame* f=(void*)paint_frame;uint32_t rev=__atomic_load_n(&f->revision,__ATOMIC_RELAXED);__atomic_store_n(&f->revision,rev+1,__ATOMIC_RELEASE);return rev+1;}
uint64_t paint_hash(void){uint64_t hash=1469598103934665603ULL;for(unsigned i=0;i<PAINT_WIDTH*PAINT_HEIGHT;++i){hash^=pixels()[i];hash*=1099511628211ULL;}return hash;}
unsigned paint_present(void){return microkit_msginfo_get_label(microkit_ppcall(0,microkit_msginfo_new(0,0)));}
int paint_reject_invalid(void){
 struct paint_frame* f=(void*)paint_frame;
 if(paint_present()!=1)return 0;
 f->width=PAINT_WIDTH;f->height=PAINT_HEIGHT;f->stride=PAINT_WIDTH*4;
 __atomic_store_n(&f->revision,1,__ATOMIC_RELEASE);if(paint_present()!=1)return 0;
 f->width=0xffffffffu;__atomic_store_n(&f->revision,2,__ATOMIC_RELEASE);if(paint_present()!=1)return 0;
 f->width=PAINT_WIDTH;
 if(microkit_msginfo_get_label(microkit_ppcall(0,microkit_msginfo_new(99,0)))!=1)return 0;
 if(microkit_msginfo_get_label(microkit_ppcall(0,microkit_msginfo_new(0,1)))!=1)return 0;
 __atomic_store_n(&f->revision,0,__ATOMIC_RELEASE);f->width=f->height=f->stride=0;return 1;
}
extern void native_browser_event(unsigned,int,int,int);
microkit_msginfo protected(microkit_channel channel,microkit_msginfo info){
 if(channel!=1 || microkit_msginfo_get_label(info)!=0x494e || microkit_msginfo_get_count(info)!=4)return microkit_msginfo_new(1,0);
 unsigned kind=microkit_mr_get(0);int a=(int32_t)microkit_mr_get(1),b=(int32_t)microkit_mr_get(2),flags=(int32_t)microkit_mr_get(3);
 if(kind<1||kind>5||flags<0||flags>7)return microkit_msginfo_new(1,0);
 if((kind==1&&(a<0||a>=1600||b<0||b>=1000))||(kind==2&&(a<0||a>1))||(kind==3&&(a<0||a>255||b<0||b>2))||(kind==4&&(a<-120||a>120)))return microkit_msginfo_new(1,0);
 native_browser_event(kind,a,b,flags);return microkit_msginfo_new(0,0);
}

extern void native_browser_pump(void);
void notified(microkit_channel channel){if(channel==2||channel==3)native_browser_pump();}

void https_notify(void){microkit_notify(3);}
