/* SPDX-License-Identifier: MIT
 * Rasterize real shaped glyph IDs using stb_truetype, not codepoint advances.
 * The profile embeds Roboto and admits at most eight copied TTF web faces.
 */
#include <stdint.h>
#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <microkit.h>
#include "browser_entropy.h"
#define STB_TRUETYPE_IMPLEMENTATION
#include "stb_truetype.h"
#include "frame.h"
#include "raster_work.h"
#include "display_list_surface.h"
#ifdef LADYBIRD_DESKTOP_WINDOW
#include "desktop_surface_bridge.h"
#include "desktop_input_bridge.h"
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
#include "mobile_surface_bridge.h"
#include "mobile_input_bridge.h"
#endif
extern const unsigned char native_roboto_start[];
extern const unsigned char native_roboto_bold_start[];
extern const unsigned char native_roboto_italic_start[];
extern const unsigned char native_roboto_bold_italic_start[];
extern const unsigned char native_source_code_pro_start[];
extern const unsigned char native_source_code_pro_bold_start[];
extern const unsigned char native_source_code_pro_italic_start[];
extern const unsigned char native_source_code_pro_bold_italic_start[];
extern void native_browser_event(unsigned,int,int,int);
extern void native_browser_frame(void);
int native_browser_entropy16(uint8_t out[16]) {
 if(!out)return 0;
 microkit_msginfo reply=microkit_ppcall(5,microkit_msginfo_new(0x402,0));
 if(microkit_msginfo_get_label(reply)!=0x400||microkit_msginfo_get_count(reply)!=2){memset(out,0,16);return 0;}
 for(unsigned word_index=0;word_index<2;++word_index){seL4_Word word=microkit_mr_get(word_index);for(unsigned byte_index=0;byte_index<8;++byte_index)out[word_index*8+byte_index]=(uint8_t)(word>>(8*byte_index));}
 return 1;
}
// Microkit patches setvar_vaddr symbols into the ELF image at build time.
// Keep these slots in .data, not .bss: the C++/Rust startup path clears BSS
// before entering the component and would erase the patched address.
uintptr_t paint_frame = 1;
static uint32_t *native_display_list_active_pixels;
#ifdef LADYBIRD_DESKTOP_WINDOW
// These mappings are optional in the fixed-size browser profile. Use a
// non-dereferenceable sentinel so Microkit's setvar patch lives in initialized
// data instead of BSS, which startup clears. A real mapping is page-aligned
// and therefore greater than this sentinel.
uintptr_t browser_window_frame = 1, browser_input_queue = 1, desktop_display_mode = 1;
static uint32_t desktop_input_tail;
static uint32_t desktop_mode_revision;
static struct ladybird_desktop_input_state desktop_input_state;
static int display_mode_ready(void){
 return ladybird_display_app_height(
     desktop_display_mode > 1 ? (const struct ladybird_display_mode*)desktop_display_mode : 0,
     true) != 0;
}
static unsigned desktop_surface_height(void){
 return ladybird_display_app_height(
     desktop_display_mode > 1 ? (const struct ladybird_display_mode*)desktop_display_mode : 0,
     true) * 2u;
}
static bool desktop_mode_changed(void){
 if(desktop_display_mode <= 1)return false;
 const struct ladybird_display_mode *mode=(const struct ladybird_display_mode*)desktop_display_mode;
 uint32_t revision=atomic_load_explicit(&mode->revision,memory_order_acquire);
 if(!revision||(revision&1u)||!ladybird_display_app_height(mode,false)||revision==desktop_mode_revision)return false;
 __atomic_thread_fence(__ATOMIC_ACQUIRE);
 if(revision!=atomic_load_explicit(&mode->revision,memory_order_acquire))return false;
 desktop_mode_revision=revision;
 return true;
}
extern void native_browser_desktop_resize(void);
static bool desktop_input_pending(void){
 if(browser_input_queue <= 1)return false;
 uint32_t *q=(void*)browser_input_queue;
 return __atomic_load_n(q+2,__ATOMIC_ACQUIRE)!=desktop_input_tail;
}
static void desktop_input_poll(void){
 if(browser_input_queue<=1)return;
 uint32_t *q=(void*)browser_input_queue;unsigned drained=0;
 // Recheck the producer head after each snapshot. A frame or pump may take
 // long enough for another keyboard batch to arrive while this callback runs.
 while(drained<448){
  uint32_t head=__atomic_load_n(q+2,__ATOMIC_ACQUIRE);
  if(head-desktop_input_tail>224){desktop_input_tail=head;desktop_input_state=(struct ladybird_desktop_input_state){0};native_browser_event(LADYBIRD_EVENT_RESET,0,0,0);}
  while(desktop_input_tail!=head&&drained<448){
   struct ladybird_desktop_input_record record;memcpy(&record,q+4+(desktop_input_tail++%224)*4,sizeof(record));
   struct ladybird_desktop_input_event event;
   if(ladybird_decode_desktop_input(&record,&desktop_input_state,&event,desktop_surface_height()))
    native_browser_event(event.kind,event.a,event.b,event.flags);
   ++drained;
  }
  if(desktop_input_tail==__atomic_load_n(q+2,__ATOMIC_ACQUIRE))break;
 }
 __atomic_store_n(q+3,desktop_input_tail,__ATOMIC_RELEASE);
}
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
uintptr_t mobile_browser_frame = 1, mobile_browser_input = 1, mobile_browser_state = 1;
static uint32_t mobile_input_tail;
static bool mobile_active;
static bool mobile_shift, mobile_control, mobile_alt;
static uint32_t mobile_height = 600;
static void mobile_debug_hex(uint32_t value){
 static const char digits[]="0123456789abcdef";char text[9];
 for(unsigned i=0;i<8;++i)text[i]=digits[(value>>(28-4*i))&15];text[8]=0;microkit_dbg_puts(text);
}
extern void native_browser_mobile_active(unsigned);
extern void native_browser_mobile_resize(unsigned);
extern void native_browser_flush_mobile_toolbar(void);
extern void native_browser_mobile_text(unsigned);
extern void native_browser_mobile_clear(void);
extern void native_browser_mobile_dismiss_keyboard(void);
extern unsigned native_browser_mobile_keyboard_visible(void);
extern unsigned native_browser_mobile_scroll_position(void);
static void mobile_publish_state(void) {
 uint32_t *state=(void*)mobile_browser_state;
 uint32_t revision=__atomic_load_n(state,__ATOMIC_RELAXED);
 if(revision&1u)++revision;
 __atomic_store_n(state,revision+1,__ATOMIC_RELEASE);
 __atomic_thread_fence(__ATOMIC_SEQ_CST);
 state[1]=native_browser_mobile_keyboard_visible();state[2]=native_browser_mobile_scroll_position();state[3]=mobile_active;state[4]=mobile_height*3;
 __atomic_store_n(state,revision+2,__ATOMIC_RELEASE);
}
static void mobile_dispatch(const struct ladybird_mobile_input_event *event) {
 switch(event->kind) {
 case LADYBIRD_MOBILE_ACTIVE:
  // App deactivation is a pointer cancellation boundary. Deliver it while
  // the document and its input target are still active so capture can emit
  // pointercancel followed by lostpointercapture before the shell switches.
  if(!event->value&&mobile_active)native_browser_event(5,0,0,0);
  mobile_active=event->value!=0;mobile_shift=mobile_control=mobile_alt=false;
  // Publish the foreground transition before asking Ladybird to update its
  // document. Activation may need a full layout/paint pass after lock erased
  // the shared surface; that work belongs on the next browser frame and must
  // not hold up the shell's app switch or leave the UI waiting for state.
  mobile_publish_state();native_browser_mobile_active(mobile_active);break;
 case LADYBIRD_MOBILE_RESIZE:
  microkit_dbg_puts("BROWSER|RESIZE-RECEIVED|height=");mobile_debug_hex(event->value);microkit_dbg_puts("\n");
  mobile_height=event->value;native_browser_mobile_resize(event->value);mobile_publish_state();break;
 case LADYBIRD_MOBILE_HIDE_KEYBOARD: native_browser_mobile_dismiss_keyboard();mobile_publish_state();break;
 case LADYBIRD_MOBILE_CLEAR: if(mobile_active)native_browser_mobile_clear();break;
 case LADYBIRD_MOBILE_TEXT: if(mobile_active)native_browser_mobile_text(event->value);break;
 case LADYBIRD_MOBILE_KEY:
  if(mobile_active) {
   bool down=event->value!=0;
   microkit_dbg_puts("BROWSER|KEY-DISPATCH|active=1|code=");mobile_debug_hex(event->code);microkit_dbg_puts("|down=");mobile_debug_hex(down);microkit_dbg_puts("\n");
   switch(event->code){case 42:case 54:mobile_shift=down;break;case 29:case 97:mobile_control=down;break;case 56:case 100:mobile_alt=down;break;default:break;}
   native_browser_event(3,event->code,down?1:0,(mobile_shift?1:0)|(mobile_control?2:0)|(mobile_alt?4:0));
  }else microkit_dbg_puts("BROWSER|KEY-DISPATCH|active=0\n");break;
 case LADYBIRD_MOBILE_POINTER:
  if(mobile_active)native_browser_event(1,event->x,event->y,0);break;
 case LADYBIRD_MOBILE_BUTTON:
  microkit_dbg_puts("BROWSER|BUTTON|active=");mobile_debug_hex(mobile_active);microkit_dbg_puts("|value=");mobile_debug_hex(event->value);microkit_dbg_puts("|xy=");mobile_debug_hex((uint32_t)event->x);microkit_dbg_puts(",");mobile_debug_hex((uint32_t)event->y);microkit_dbg_puts("\n");
  if(mobile_active){microkit_dbg_puts("BROWSER|BUTTON-BEFORE-POINTER\n");native_browser_event(1,event->x,event->y,0);microkit_dbg_puts("BROWSER|BUTTON-AFTER-POINTER\n");native_browser_event(2,event->value,0,0);microkit_dbg_puts("BROWSER|BUTTON-AFTER-DOWN\n");}break;
 case LADYBIRD_MOBILE_SCROLL:
  if(mobile_active)native_browser_event(4,(int32_t)event->value,event->x,event->y);break;
 }
}
static void mobile_input_poll(void) {
 uint32_t *queue=(void*)mobile_browser_input;
 uint32_t head=__atomic_load_n(queue+2,__ATOMIC_ACQUIRE);
 if(head!=mobile_input_tail){microkit_dbg_puts("BROWSER|QUEUE-DRAIN|head=");mobile_debug_hex(head);microkit_dbg_puts("|tail=");mobile_debug_hex(mobile_input_tail);microkit_dbg_puts("\n");}
 if(head-mobile_input_tail>224){mobile_input_tail=head;mobile_shift=mobile_control=mobile_alt=false;native_browser_event(5,0,0,0);}
 while(mobile_input_tail!=head){
  struct ladybird_mobile_input_record record;
  memcpy(&record,queue+4+(mobile_input_tail++%224)*4,sizeof(record));
  struct ladybird_mobile_input_event event;
  bool decoded=ladybird_decode_mobile_input(&record,&event);
  if((record.device_and_kind&0xffffu)==1)microkit_dbg_puts(decoded?"BROWSER|INPUT-DECODED\n":"BROWSER|INPUT-REJECTED\n");
  if((record.device_and_kind&0xffffu)==0&&(record.device_and_kind>>16)==1){microkit_dbg_puts("BROWSER|KEY-QUEUE|code=");mobile_debug_hex(record.code);microkit_dbg_puts("|value=");mobile_debug_hex(record.value);microkit_dbg_puts(decoded?"|decoded\n":"|rejected\n");}
  if(decoded)mobile_dispatch(&event);
 }
 __atomic_store_n(queue+3,mobile_input_tail,__ATOMIC_RELEASE);
 mobile_publish_state();
 if(mobile_active)native_browser_flush_mobile_toolbar();
}
static bool mobile_input_pending(void) {
 uint32_t *queue=(void*)mobile_browser_input;
 return __atomic_load_n(queue+2,__ATOMIC_ACQUIRE)!=mobile_input_tail;
}
#endif
// Inspect only. Dispatching from inside LibWeb can re-enter layout or
// navigate away from the document while its frame is being built.
bool native_browser_input_pending(void) {
#if defined(LADYBIRD_MOBILE_WINDOW)
 return mobile_active && mobile_browser_input > 1 && mobile_input_pending();
#elif defined(LADYBIRD_DESKTOP_WINDOW)
 return desktop_input_pending();
#else
 return false;
#endif
}
static stbtt_fontinfo fonts[8];
static int font_ready[8];
static int left,top,right,bottom;
static struct PaintRasterWork raster_work;
void paint_work_reset(void){memset(&raster_work,0,sizeof(raster_work));}
struct PaintRasterWork paint_work_read(void){return raster_work;}
struct cache {unsigned id,weight;int size,phase,w,h,x,y;unsigned char* data;};
static struct cache cache[256];static unsigned next;
#define NATIVE_WEB_FONT_COUNT 8u
#define NATIVE_WEB_FONT_BASE 8u
static uint8_t* native_web_font_data[NATIVE_WEB_FONT_COUNT];
static uint32_t native_web_font_size[NATIVE_WEB_FONT_COUNT];
static stbtt_fontinfo native_web_fonts[NATIVE_WEB_FONT_COUNT];
static uint8_t native_web_font_ready[NATIVE_WEB_FONT_COUNT];
static int native_register_web_font(uint32_t font_id,const uint8_t* data,uint32_t size){
 if(font_id<NATIVE_WEB_FONT_BASE||font_id>=NATIVE_WEB_FONT_BASE+NATIVE_WEB_FONT_COUNT)return 0;
 unsigned slot=font_id-NATIVE_WEB_FONT_BASE;
 if(!data||!size||size>1024*1024)return 0;
 if(!native_web_font_data[slot]){
  native_web_font_data[slot]=malloc(size);if(!native_web_font_data[slot])return 0;
  memcpy(native_web_font_data[slot],data,size);native_web_font_size[slot]=size;
 }else if(native_web_font_size[slot]!=size||memcmp(native_web_font_data[slot],data,size)!=0)return 0;
 return 1;
}
static uint32_t* pixels(void){return native_display_list_active_pixels?native_display_list_active_pixels:((struct paint_frame*)paint_frame)->pixels;}
void paint_clip(int,int,int,int);
void paint_rect(float,float,float,float,uint32_t);
static void blend(int,int,uint32_t,unsigned);
void paint_glyph(float,float,float,unsigned,uint32_t,unsigned,const uint8_t*,uint32_t);
void paint_rgba(float,float,float,float,uint32_t const*,unsigned,unsigned);
void paint_rgba_repeated(float,float,float,float,uint32_t const*,unsigned,unsigned,unsigned,unsigned);
enum native_display_list_kind { NATIVE_DISPLAY_LIST_RECT, NATIVE_DISPLAY_LIST_OUTLINE_RECT, NATIVE_DISPLAY_LIST_ROUNDED_RECT, NATIVE_DISPLAY_LIST_ELLIPSE, NATIVE_DISPLAY_LIST_STROKED_ELLIPSE, NATIVE_DISPLAY_LIST_LINE, NATIVE_DISPLAY_LIST_GLYPH, NATIVE_DISPLAY_LIST_IMAGE, NATIVE_DISPLAY_LIST_REPEATED_IMAGE, NATIVE_DISPLAY_LIST_LINEAR_GRADIENT, NATIVE_DISPLAY_LIST_RADIAL_GRADIENT, NATIVE_DISPLAY_LIST_SAVE, NATIVE_DISPLAY_LIST_SAVE_LAYER, NATIVE_DISPLAY_LIST_RESTORE, NATIVE_DISPLAY_LIST_CLIP_RECT, NATIVE_DISPLAY_LIST_TRANSLATE, NATIVE_DISPLAY_LIST_ROUNDED_CLIP, NATIVE_DISPLAY_LIST_BLURRED_ROUNDED_RECT, NATIVE_DISPLAY_LIST_CONIC_GRADIENT, NATIVE_DISPLAY_LIST_INNER_BOX_SHADOW, NATIVE_DISPLAY_LIST_SAVE_TRANSFORM, NATIVE_DISPLAY_LIST_SAVE_BLUR_LAYER, NATIVE_DISPLAY_LIST_SAVE_COLOR_FILTER_LAYER, NATIVE_DISPLAY_LIST_SAVE_FILTER_CHAIN_LAYER, NATIVE_DISPLAY_LIST_BACKDROP_BLUR };
struct native_display_list_op { uint8_t kind; float x,y,w,h,clip_x,clip_y,clip_w,clip_h,angle,first_stop,repeat_length,radius8; uint32_t id,color,weight; };
struct native_display_list_transform { float a,b,c,d,tx,ty,origin_x,origin_y; };
struct native_display_list_blur { float x,y,w,h,radius; };
struct native_display_list_color_matrix { float values[20]; };
struct native_display_list_filter_step { uint8_t kind; float radius_x,radius_y,offset_x,offset_y; uint32_t color; float matrix[20]; };
struct native_display_list_filter_chain { uint32_t count; struct native_display_list_filter_step steps[16]; };
#define NATIVE_DISPLAY_LIST_CAPACITY 32768u
#define NATIVE_DISPLAY_LIST_IMAGE_CAPACITY 64u
#define NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET 1048576u
#define NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY 1024u
struct native_display_list_image { uint32_t *pixels; uint32_t width,height; };
struct native_display_list_gradient_stop { uint32_t color; float position; };
struct native_display_list_inner_shadow { struct native_display_list_rounded_rect content,outer,inner; float blur; uint32_t color; };
static struct native_display_list_op native_display_list_ops[NATIVE_DISPLAY_LIST_CAPACITY];
#define NATIVE_DISPLAY_LIST_TRANSFORM_CAPACITY 64u
static struct native_display_list_transform native_display_list_transforms[NATIVE_DISPLAY_LIST_TRANSFORM_CAPACITY];
static uint32_t native_display_list_transform_count;
#define NATIVE_DISPLAY_LIST_BLUR_CAPACITY 64u
static struct native_display_list_blur native_display_list_blurs[NATIVE_DISPLAY_LIST_BLUR_CAPACITY];
static uint32_t native_display_list_blur_count;
#define NATIVE_DISPLAY_LIST_COLOR_MATRIX_CAPACITY 64u
static struct native_display_list_color_matrix native_display_list_color_matrices[NATIVE_DISPLAY_LIST_COLOR_MATRIX_CAPACITY];
static uint32_t native_display_list_color_matrix_count;
#define NATIVE_DISPLAY_LIST_FILTER_CHAIN_CAPACITY 64u
static struct native_display_list_filter_chain native_display_list_filter_chains[NATIVE_DISPLAY_LIST_FILTER_CHAIN_CAPACITY];
static uint32_t native_display_list_filter_chain_count;
static struct native_display_list_image native_display_list_images[NATIVE_DISPLAY_LIST_IMAGE_CAPACITY];
static struct native_display_list_gradient_stop native_display_list_gradient_stops[NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY];
#define NATIVE_DISPLAY_LIST_INNER_SHADOW_CAPACITY 64u
static struct native_display_list_inner_shadow native_display_list_inner_shadows[NATIVE_DISPLAY_LIST_INNER_SHADOW_CAPACITY];
static uint32_t native_display_list_inner_shadow_count;
static uint32_t native_display_list_size;
static uint32_t native_display_list_rejected;
static uint32_t native_display_list_image_count;
static uint32_t native_display_list_image_pixels;
static uint32_t native_display_list_rendered_images;
static uint32_t native_display_list_gradient_stop_count;
static uint32_t native_display_list_scope_depth;
#define NATIVE_DISPLAY_LIST_SCOPE_CAPACITY 64u
#define NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET 5000000u
static size_t native_display_list_layer_pixels_reserved;
static size_t native_display_list_scope_layer_pixels[NATIVE_DISPLAY_LIST_SCOPE_CAPACITY];
struct native_display_list_clip { int left, top, right, bottom; float translate_x, translate_y; uint32_t rounded_clip_count; };
#define NATIVE_DISPLAY_LIST_ROUNDED_CLIP_CAPACITY 64u
static struct native_display_list_op native_display_list_rounded_clips[NATIVE_DISPLAY_LIST_ROUNDED_CLIP_CAPACITY];
static uint32_t native_display_list_rounded_clip_count;
static struct native_display_list_clip native_display_list_clip_stack[NATIVE_DISPLAY_LIST_SCOPE_CAPACITY];
static void native_display_list_restore_clip(struct native_display_list_clip clip){left=clip.left;top=clip.top;right=clip.right;bottom=clip.bottom;}
static uint32_t native_display_list_source_over(uint32_t old,uint32_t argb,unsigned coverage);
static uint32_t native_display_list_blend_effect(uint32_t destination,uint32_t source,unsigned opacity,uint32_t compositing_operator);
void native_display_list_reset(void){
 for(uint32_t i=0;i<native_display_list_image_count;++i){free(native_display_list_images[i].pixels);native_display_list_images[i]=(struct native_display_list_image){0};}
 native_display_list_image_count=0;native_display_list_image_pixels=0;native_display_list_rendered_images=0;native_display_list_gradient_stop_count=0;native_display_list_inner_shadow_count=0;native_display_list_transform_count=0;native_display_list_blur_count=0;native_display_list_color_matrix_count=0;native_display_list_filter_chain_count=0;native_display_list_rounded_clip_count=0;native_display_list_scope_depth=0;native_display_list_layer_pixels_reserved=0;memset(native_display_list_scope_layer_pixels,0,sizeof(native_display_list_scope_layer_pixels));native_display_list_size=0;native_display_list_rejected=0;
}
void native_display_list_reject(void){native_display_list_rejected=1;}
int native_display_list_save(void){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY){native_display_list_rejected=1;return 0;}native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=0;return 1;}
int native_display_list_save_effect_layer(float opacity,uint32_t compositing_operator){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY||!isfinite(opacity)||opacity<0||opacity>1||compositing_operator<1||compositing_operator>12){native_display_list_rejected=1;return 0;}size_t pixels=(opacity<1.0f||compositing_operator!=1)?(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT:0;if(pixels>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||native_display_list_layer_pixels_reserved>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET-pixels){native_display_list_rejected=1;return 0;}native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE_LAYER,.radius8=opacity,.weight=compositing_operator};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=pixels;native_display_list_layer_pixels_reserved+=pixels;return 1;}
int native_display_list_save_color_filter_layer(float opacity,uint32_t compositing_operator,float const matrix[20]){if(!matrix||native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY||native_display_list_color_matrix_count>=NATIVE_DISPLAY_LIST_COLOR_MATRIX_CAPACITY||!isfinite(opacity)||opacity<0||opacity>1||compositing_operator<1||compositing_operator>12){native_display_list_rejected=1;return 0;}for(unsigned i=0;i<20;++i)if(!isfinite(matrix[i])||fabsf(matrix[i])>64){native_display_list_rejected=1;return 0;}size_t pixels=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;if(pixels>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||native_display_list_layer_pixels_reserved>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET-pixels){native_display_list_rejected=1;return 0;}uint32_t id=native_display_list_color_matrix_count++;memcpy(native_display_list_color_matrices[id].values,matrix,20*sizeof(float));native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE_COLOR_FILTER_LAYER,.id=id,.radius8=opacity,.weight=compositing_operator};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=pixels;native_display_list_layer_pixels_reserved+=pixels;return 1;}
int native_display_list_save_filter_chain_layer(float opacity,uint32_t compositing_operator){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY||native_display_list_filter_chain_count>=NATIVE_DISPLAY_LIST_FILTER_CHAIN_CAPACITY||!isfinite(opacity)||opacity<0||opacity>1||compositing_operator<1||compositing_operator>12){native_display_list_rejected=1;return 0;}size_t pixels=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;size_t reservation=pixels*2u;if(pixels>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||reservation>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||native_display_list_layer_pixels_reserved>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET-reservation){native_display_list_rejected=1;return 0;}uint32_t id=native_display_list_filter_chain_count++;native_display_list_filter_chains[id]=(struct native_display_list_filter_chain){0};native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE_FILTER_CHAIN_LAYER,.id=id,.radius8=opacity,.weight=compositing_operator};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=reservation;native_display_list_layer_pixels_reserved+=reservation;return 1;}
int native_display_list_add_filter_color_matrix(float const matrix[20]){if(!matrix||!native_display_list_filter_chain_count){native_display_list_rejected=1;return 0;}struct native_display_list_filter_chain* chain=&native_display_list_filter_chains[native_display_list_filter_chain_count-1];if(chain->count>=16){native_display_list_rejected=1;return 0;}for(unsigned i=0;i<20;++i)if(!isfinite(matrix[i])||fabsf(matrix[i])>64){native_display_list_rejected=1;return 0;}struct native_display_list_filter_step* step=&chain->steps[chain->count++];step->kind=1;memcpy(step->matrix,matrix,20*sizeof(float));return 1;}
int native_display_list_add_filter_blur(float radius_x,float radius_y){if(!native_display_list_filter_chain_count||!isfinite(radius_x)||!isfinite(radius_y)||radius_x<0||radius_y<0||radius_x>32||radius_y>32){native_display_list_rejected=1;return 0;}struct native_display_list_filter_chain* chain=&native_display_list_filter_chains[native_display_list_filter_chain_count-1];if(chain->count>=16){native_display_list_rejected=1;return 0;}struct native_display_list_filter_step* step=&chain->steps[chain->count++];step->kind=2;step->radius_x=radius_x;step->radius_y=radius_y;return 1;}
int native_display_list_add_filter_drop_shadow(float radius_x,float radius_y,float offset_x,float offset_y,uint32_t argb){if(!native_display_list_filter_chain_count||!isfinite(radius_x)||!isfinite(radius_y)||!isfinite(offset_x)||!isfinite(offset_y)||radius_x<0||radius_y<0||radius_x>32||radius_y>32||fabsf(offset_x)>10000||fabsf(offset_y)>10000){native_display_list_rejected=1;return 0;}struct native_display_list_filter_chain* chain=&native_display_list_filter_chains[native_display_list_filter_chain_count-1];if(chain->count>=16){native_display_list_rejected=1;return 0;}struct native_display_list_filter_step* step=&chain->steps[chain->count++];step->kind=3;step->radius_x=radius_x;step->radius_y=radius_y;step->offset_x=offset_x;step->offset_y=offset_y;step->color=argb;return 1;}
int native_display_list_save_layer(float opacity){return native_display_list_save_effect_layer(opacity,1);}
// An isolated content layer and its alpha mask share the existing layer budget.
// These internal tags are separate from the supported CSS blend modes.
enum { MASK_CONTENT_LAYER = 13, MASK_ALPHA_LAYER = 14 };
int native_display_list_save_mask_layer(int alpha_mask)
{
 size_t count = (size_t)PAINT_WIDTH * PAINT_HEIGHT;
 if (native_display_list_size >= NATIVE_DISPLAY_LIST_CAPACITY
     || native_display_list_scope_depth >= NATIVE_DISPLAY_LIST_SCOPE_CAPACITY
     || count > NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET
     || native_display_list_layer_pixels_reserved > NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET - count) {
  native_display_list_rejected = 1;
  return 0;
 }
 native_display_list_ops[native_display_list_size++] = (struct native_display_list_op) {
  .kind = NATIVE_DISPLAY_LIST_SAVE_LAYER,
  .radius8 = 1,
  .weight = alpha_mask ? MASK_ALPHA_LAYER : MASK_CONTENT_LAYER,
 };
 native_display_list_scope_layer_pixels[native_display_list_scope_depth++] = count;
 native_display_list_layer_pixels_reserved += count;
 return 1;
}
int native_display_list_save_transform(float a,float b,float c,float d,float tx,float ty,float origin_x,float origin_y){float determinant=a*d-b*c;if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY||native_display_list_transform_count>=NATIVE_DISPLAY_LIST_TRANSFORM_CAPACITY||!isfinite(a)||!isfinite(b)||!isfinite(c)||!isfinite(d)||!isfinite(tx)||!isfinite(ty)||!isfinite(origin_x)||!isfinite(origin_y)||fabsf(a)>1024||fabsf(b)>1024||fabsf(c)>1024||fabsf(d)>1024||fabsf(tx)>100000||fabsf(ty)>100000||fabsf(origin_x)>100000||fabsf(origin_y)>100000||!isfinite(determinant)||fabsf(determinant)<0.000001f){native_display_list_rejected=1;return 0;}size_t pixels=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;if(pixels>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||native_display_list_layer_pixels_reserved>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET-pixels){native_display_list_rejected=1;return 0;}uint32_t id=native_display_list_transform_count++;native_display_list_transforms[id]=(struct native_display_list_transform){a,b,c,d,tx,ty,origin_x,origin_y};native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE_TRANSFORM,.id=id};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=pixels;native_display_list_layer_pixels_reserved+=pixels;return 1;}
int native_display_list_save_blur_layer(float x,float y,float width,float height,float radius){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_scope_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY||native_display_list_blur_count>=NATIVE_DISPLAY_LIST_BLUR_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(radius)||width<=0||height<=0||radius<0||radius>64||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}size_t pixels=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;if(pixels>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET||native_display_list_layer_pixels_reserved>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET-pixels){native_display_list_rejected=1;return 0;}uint32_t id=native_display_list_blur_count++;native_display_list_blurs[id]=(struct native_display_list_blur){x,y,width,height,radius};native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_SAVE_BLUR_LAYER,.id=id};native_display_list_scope_layer_pixels[native_display_list_scope_depth++]=pixels;native_display_list_layer_pixels_reserved+=pixels;return 1;}
int native_display_list_restore(void){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!native_display_list_scope_depth){native_display_list_rejected=1;return 0;}native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_RESTORE};native_display_list_layer_pixels_reserved-=native_display_list_scope_layer_pixels[--native_display_list_scope_depth];native_display_list_scope_layer_pixels[native_display_list_scope_depth]=0;return 1;}
int native_display_list_translate(float delta_x,float delta_y){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(delta_x)||!isfinite(delta_y)||fabsf(delta_x)>100000||fabsf(delta_y)>100000){native_display_list_rejected=1;return 0;}native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_TRANSLATE,.x=delta_x,.y=delta_y};return 1;}
int native_display_list_add_clip_rect(float x,float y,float width,float height){if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!native_display_list_scope_depth||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||width<0||height<0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_CLIP_RECT,.x=x,.y=y,.w=width,.h=height};return 1;}
int native_display_list_add_rounded_clip(float x,float y,float width,float height,float tlx,float tly,float trx,float try_,float brx,float bry,float blx,float bly,uint32_t exclude_inside){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!native_display_list_scope_depth||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(tlx)||!isfinite(tly)||!isfinite(trx)||!isfinite(try_)||!isfinite(brx)||!isfinite(bry)||!isfinite(blx)||!isfinite(bly)||width<=0||height<=0||tlx<0||tly<0||trx<0||try_<0||brx<0||bry<0||blx<0||bly<0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000||tlx>100000||tly>100000||trx>100000||try_>100000||brx>100000||bry>100000||blx>100000||bly>100000){native_display_list_rejected=1;return 0;}
 if(exclude_inside>1){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_ROUNDED_CLIP,.x=x,.y=y,.w=width,.h=height,.clip_x=tlx,.clip_y=tly,.clip_w=trx,.clip_h=try_,.angle=brx,.first_stop=bry,.repeat_length=blx,.radius8=bly,.weight=exclude_inside};return 1;
}
int native_display_list_add_blurred_rounded_rect(float x,float y,float width,float height,float tlx,float tly,float trx,float try_,float brx,float bry,float blx,float bly,float blur_radius,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(tlx)||!isfinite(tly)||!isfinite(trx)||!isfinite(try_)||!isfinite(brx)||!isfinite(bry)||!isfinite(blx)||!isfinite(bly)||!isfinite(blur_radius)||width<=0||height<=0||blur_radius<0||blur_radius>64||tlx<0||tly<0||trx<0||try_<0||brx<0||bry<0||blx<0||bly<0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000||tlx>100000||tly>100000||trx>100000||try_>100000||brx>100000||bry>100000||blx>100000||bly>100000){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_BLURRED_ROUNDED_RECT,.x=x,.y=y,.w=width,.h=height,.clip_x=tlx,.clip_y=tly,.clip_w=trx,.clip_h=try_,.angle=blur_radius,.first_stop=bry,.repeat_length=blx,.radius8=bly,.color=argb};return 1;
}
int native_display_list_begin_backdrop_filter(float x,float y,float width,float height){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_filter_chain_count>=NATIVE_DISPLAY_LIST_FILTER_CHAIN_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||width<=0||height<=0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}
 uint32_t id=native_display_list_filter_chain_count++;native_display_list_filter_chains[id]=(struct native_display_list_filter_chain){0};
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_BACKDROP_BLUR,.id=id,.x=x,.y=y,.w=width,.h=height};return 1;
}
int native_display_list_add_backdrop_blur(float x,float y,float width,float height,float blur_radius){
 if(!isfinite(blur_radius)||blur_radius<0||blur_radius>32||!native_display_list_begin_backdrop_filter(x,y,width,height))return 0;
 return native_display_list_add_filter_blur(blur_radius,blur_radius);
}
int native_display_list_add_inner_box_shadow(struct native_display_list_rounded_rect const* content,struct native_display_list_rounded_rect const* outer,struct native_display_list_rounded_rect const* inner,float blur_radius,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_inner_shadow_count>=NATIVE_DISPLAY_LIST_INNER_SHADOW_CAPACITY||!content||!outer||!inner||!isfinite(blur_radius)||blur_radius<0||blur_radius>64){native_display_list_rejected=1;return 0;}
 struct native_display_list_rounded_rect const* shapes[3]={content,outer,inner};
 for(unsigned shape_index=0;shape_index<3;++shape_index){
  for(unsigned i=0;i<4;++i)if(!isfinite(shapes[shape_index]->rect[i])||fabsf(shapes[shape_index]->rect[i])>100000){native_display_list_rejected=1;return 0;}
  if(shapes[shape_index]->rect[2]<=0||shapes[shape_index]->rect[3]<=0||shapes[shape_index]->rect[2]>100000||shapes[shape_index]->rect[3]>100000){native_display_list_rejected=1;return 0;}
  for(unsigned i=0;i<8;++i)if(!isfinite(shapes[shape_index]->radii[i])||shapes[shape_index]->radii[i]<0||shapes[shape_index]->radii[i]>100000){native_display_list_rejected=1;return 0;}
 }
 uint32_t id=native_display_list_inner_shadow_count++;
 native_display_list_inner_shadows[id]=(struct native_display_list_inner_shadow){*content,*outer,*inner,blur_radius,argb};
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_INNER_BOX_SHADOW,.id=id};return 1;
}
int native_display_list_add_rect(float x,float y,float width,float height,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY){native_display_list_rejected=1;return 0;}
 if(!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||width<0||height<0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_RECT,.x=x,.y=y,.w=width,.h=height,.color=argb};return 1;
}
int native_display_list_add_rounded_rect(float x,float y,float width,float height,float tlx,float tly,float trx,float try_,float brx,float bry,float blx,float bly,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(tlx)||!isfinite(tly)||!isfinite(trx)||!isfinite(try_)||!isfinite(brx)||!isfinite(bry)||!isfinite(blx)||!isfinite(bly)||width<0||height<0||tlx<0||tly<0||trx<0||try_<0||brx<0||bry<0||blx<0||bly<0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000||tlx>100000||tly>100000||trx>100000||try_>100000||brx>100000||bry>100000||blx>100000||bly>100000){native_display_list_rejected=1;return 0;}
 // Upstream normally normalizes corner radii before recording. Keep this
 // boundary robust against malformed or oversized payloads as well.
 float factor=1.0f;
#define FIT_RADII(limit,sum) do { float _sum=(sum); if(_sum>0&&_sum>(limit)){float _factor=(limit)/_sum;if(_factor<factor)factor=_factor;} } while(0)
 FIT_RADII(width,tlx+trx);FIT_RADII(width,blx+brx);FIT_RADII(height,tly+bly);FIT_RADII(height,try_+bry);
#undef FIT_RADII
 tlx*=factor;tly*=factor;trx*=factor;try_*=factor;brx*=factor;bry*=factor;blx*=factor;bly*=factor;
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_ROUNDED_RECT,.x=x,.y=y,.w=width,.h=height,.clip_x=tlx,.clip_y=tly,.clip_w=trx,.clip_h=try_,.angle=brx,.first_stop=bry,.repeat_length=blx,.radius8=bly,.color=argb};
 return 1;
}
int native_display_list_add_ellipse(float x,float y,float width,float height,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||width<=0||height<=0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_ELLIPSE,.x=x,.y=y,.w=width,.h=height,.color=argb};return 1;
}
int native_display_list_add_stroked_ellipse(float x,float y,float width,float height,float thickness,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(thickness)||width<=0||height<=0||thickness<=0||thickness>128||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_STROKED_ELLIPSE,.x=x,.y=y,.w=width,.h=height,.angle=thickness,.color=argb};return 1;
}
int native_display_list_add_line(float from_x,float from_y,float to_x,float to_y,float thickness,uint32_t argb,uint32_t style){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(from_x)||!isfinite(from_y)||!isfinite(to_x)||!isfinite(to_y)||!isfinite(thickness)||thickness<=0||thickness>128||style>2||fabsf(from_x)>100000||fabsf(from_y)>100000||fabsf(to_x)>100000||fabsf(to_y)>100000){native_display_list_rejected=1;return 0;}
 float dx=to_x-from_x,dy=to_y-from_y,length=sqrtf(dx*dx+dy*dy);if(style==1&&(!isfinite(length)||floorf(length/(thickness*2))<1)){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_LINE,.x=from_x,.y=from_y,.w=to_x-from_x,.h=to_y-from_y,.angle=thickness,.color=argb,.weight=style};return 1;
}
int native_display_list_add_outline_rect(float x,float y,float width,float height,float thickness,uint32_t argb){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(thickness)||width<0||height<0||thickness<=0||thickness>128||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_OUTLINE_RECT,.x=x,.y=y,.w=width,.h=height,.angle=thickness,.color=argb};return 1;
}
int native_display_list_add_glyph(float x,float baseline,float size,uint32_t glyph_id,uint32_t argb,uint32_t font_id,const uint8_t* font_data,uint32_t font_data_size){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY){native_display_list_rejected=1;return 0;}
 if(!isfinite(x)||!isfinite(baseline)||!isfinite(size)||size<1||size>96||font_id>=NATIVE_WEB_FONT_BASE+NATIVE_WEB_FONT_COUNT||fabsf(x)>100000||fabsf(baseline)>100000){native_display_list_rejected=1;return 0;}
 if(font_id>=NATIVE_WEB_FONT_BASE&&!native_register_web_font(font_id,font_data,font_data_size)){native_display_list_rejected=1;return 0;}
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_GLYPH,.x=x,.y=baseline,.w=size,.id=glyph_id,.color=argb,.weight=font_id};
 return 1;
}
int native_display_list_add_image(float x,float y,float width,float height,float clip_x,float clip_y,float clip_width,float clip_height,const uint32_t* argb_pixels,uint32_t image_width,uint32_t image_height){
 size_t count=(size_t)image_width*image_height;
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_image_count>=NATIVE_DISPLAY_LIST_IMAGE_CAPACITY||!argb_pixels||!image_width||!image_height||image_width>512||image_height>512||count>65536||native_display_list_image_pixels>NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(clip_x)||!isfinite(clip_y)||!isfinite(clip_width)||!isfinite(clip_height)||width<0||height<0||clip_width<0||clip_height<0||fabsf(x)>100000||fabsf(y)>100000||fabsf(clip_x)>100000||fabsf(clip_y)>100000||width>100000||height>100000||clip_width>100000||clip_height>100000){native_display_list_rejected=1;return 0;}
 uint32_t* copy=malloc(count*sizeof(uint32_t));if(!copy){native_display_list_rejected=1;return 0;}memcpy(copy,argb_pixels,count*sizeof(uint32_t));
 uint32_t image_index=native_display_list_image_count++;native_display_list_images[image_index]=(struct native_display_list_image){copy,image_width,image_height};native_display_list_image_pixels+=(uint32_t)count;
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_IMAGE,.x=x,.y=y,.w=width,.h=height,.clip_x=clip_x,.clip_y=clip_y,.clip_w=clip_width,.clip_h=clip_height,.id=image_index};return 1;
}
int native_display_list_add_mask(float x,float y,float width,float height,float clip_x,float clip_y,float clip_width,float clip_height,const uint8_t* coverage,uint32_t mask_width,uint32_t mask_height,uint32_t argb){
 size_t count=(size_t)mask_width*mask_height;
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_image_count>=NATIVE_DISPLAY_LIST_IMAGE_CAPACITY||!coverage||!mask_width||!mask_height||mask_width>1024||mask_height>1024||count>65536||native_display_list_image_pixels>NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(clip_x)||!isfinite(clip_y)||!isfinite(clip_width)||!isfinite(clip_height)||width<0||height<0||clip_width<0||clip_height<0||fabsf(x)>100000||fabsf(y)>100000||fabsf(clip_x)>100000||fabsf(clip_y)>100000||width>100000||height>100000||clip_width>100000||clip_height>100000){native_display_list_rejected=1;return 0;}
 uint32_t* pixels=malloc(count*sizeof(uint32_t));if(!pixels){native_display_list_rejected=1;return 0;}
 uint32_t base_alpha=argb>>24;
 for(size_t i=0;i<count;++i){uint32_t alpha=base_alpha*coverage[i]/255u;pixels[i]=(alpha<<24)|(argb&0x00ffffffu);}
 uint32_t image_index=native_display_list_image_count++;native_display_list_images[image_index]=(struct native_display_list_image){pixels,mask_width,mask_height};native_display_list_image_pixels+=(uint32_t)count;
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_IMAGE,.x=x,.y=y,.w=width,.h=height,.clip_x=clip_x,.clip_y=clip_y,.clip_w=clip_width,.clip_h=clip_height,.id=image_index};return 1;
}
int native_display_list_add_repeated_image(float x,float y,float width,float height,float clip_x,float clip_y,float clip_width,float clip_height,const uint32_t* argb_pixels,uint32_t image_width,uint32_t image_height,uint32_t repeat_flags){
 size_t count=(size_t)image_width*image_height;
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||native_display_list_image_count>=NATIVE_DISPLAY_LIST_IMAGE_CAPACITY||!argb_pixels||!image_width||!image_height||image_width>512||image_height>512||count>65536||repeat_flags>3||native_display_list_image_pixels>NATIVE_DISPLAY_LIST_IMAGE_PIXEL_BUDGET-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(clip_x)||!isfinite(clip_y)||!isfinite(clip_width)||!isfinite(clip_height)||width<=0||height<=0||clip_width<0||clip_height<0||fabsf(x)>100000||fabsf(y)>100000||fabsf(clip_x)>100000||fabsf(clip_y)>100000||width>100000||height>100000||clip_width>100000||clip_height>100000){native_display_list_rejected=1;return 0;}
 uint32_t* copy=malloc(count*sizeof(uint32_t));if(!copy){native_display_list_rejected=1;return 0;}memcpy(copy,argb_pixels,count*sizeof(uint32_t));
 uint32_t image_index=native_display_list_image_count++;native_display_list_images[image_index]=(struct native_display_list_image){copy,image_width,image_height};native_display_list_image_pixels+=(uint32_t)count;
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_REPEATED_IMAGE,.x=x,.y=y,.w=width,.h=height,.clip_x=clip_x,.clip_y=clip_y,.clip_w=clip_width,.clip_h=clip_height,.id=image_index,.weight=repeat_flags};return 1;
}
int native_display_list_add_linear_gradient(float x,float y,float width,float height,float angle,float first_stop,float repeat_length,const uint32_t* colors,const float* positions,uint32_t count,int repeating){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!colors||!positions||count<2||count>32||native_display_list_gradient_stop_count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(angle)||!isfinite(first_stop)||!isfinite(repeat_length)||width<=0||height<=0||repeat_length<=0||fabsf(x)>100000||fabsf(y)>100000||width>100000||height>100000||fabsf(angle)>36000||fabsf(first_stop)>10000||repeat_length>10000){native_display_list_rejected=1;return 0;}
 for(uint32_t i=0;i<count;++i){if(!isfinite(positions[i])||positions[i]<0||positions[i]>1||(i&&positions[i]<positions[i-1])){native_display_list_rejected=1;return 0;}}
 uint32_t start=native_display_list_gradient_stop_count;
 for(uint32_t i=0;i<count;++i)native_display_list_gradient_stops[native_display_list_gradient_stop_count++]=(struct native_display_list_gradient_stop){colors[i],positions[i]};
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_LINEAR_GRADIENT,.x=x,.y=y,.w=width,.h=height,.angle=angle,.first_stop=first_stop,.repeat_length=repeat_length,.id=start,.weight=count|(repeating?0x80000000u:0)};return 1;
}
int native_display_list_add_radial_gradient(float x,float y,float width,float height,float center_x,float center_y,float radius_x,float radius_y,const uint32_t* colors,const float* positions,uint32_t count,int repeating){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!colors||!positions||count<2||count>32||native_display_list_gradient_stop_count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(center_x)||!isfinite(center_y)||!isfinite(radius_x)||!isfinite(radius_y)||width<=0||height<=0||radius_x<=0||radius_y<=0||fabsf(x)>100000||fabsf(y)>100000||fabsf(center_x)>100000||fabsf(center_y)>100000||width>100000||height>100000||radius_x>100000||radius_y>100000){native_display_list_rejected=1;return 0;}
 for(uint32_t i=0;i<count;++i){if(!isfinite(positions[i])||positions[i]<0||positions[i]>1||(i&&positions[i]<positions[i-1])){native_display_list_rejected=1;return 0;}}
 uint32_t start=native_display_list_gradient_stop_count;
 for(uint32_t i=0;i<count;++i)native_display_list_gradient_stops[native_display_list_gradient_stop_count++]=(struct native_display_list_gradient_stop){colors[i],positions[i]};
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_RADIAL_GRADIENT,.x=x,.y=y,.w=width,.h=height,.clip_x=center_x,.clip_y=center_y,.angle=radius_x,.repeat_length=radius_y,.id=start,.weight=count|(repeating?0x80000000u:0)};return 1;
}
int native_display_list_add_conic_gradient(float x,float y,float width,float height,float center_x,float center_y,float start_angle,const uint32_t* colors,const float* positions,uint32_t count){
 if(native_display_list_size>=NATIVE_DISPLAY_LIST_CAPACITY||!colors||!positions||count<2||count>32||native_display_list_gradient_stop_count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||!isfinite(center_x)||!isfinite(center_y)||!isfinite(start_angle)||width<=0||height<=0||fabsf(x)>100000||fabsf(y)>100000||fabsf(center_x)>100000||fabsf(center_y)>100000||width>100000||height>100000||fabsf(start_angle)>36000){native_display_list_rejected=1;return 0;}
 for(uint32_t i=0;i<count;++i){if(!isfinite(positions[i])||positions[i]<0||positions[i]>1||(i&&positions[i]<positions[i-1])){native_display_list_rejected=1;return 0;}}
 uint32_t start=native_display_list_gradient_stop_count;
 for(uint32_t i=0;i<count;++i)native_display_list_gradient_stops[native_display_list_gradient_stop_count++]=(struct native_display_list_gradient_stop){colors[i],positions[i]};
 native_display_list_ops[native_display_list_size++]=(struct native_display_list_op){.kind=NATIVE_DISPLAY_LIST_CONIC_GRADIENT,.x=x,.y=y,.w=width,.h=height,.clip_x=center_x,.clip_y=center_y,.angle=start_angle,.id=start,.weight=count};return 1;
}
bool native_display_list_exhausted(void) {
 return native_display_list_rejected && native_display_list_size == NATIVE_DISPLAY_LIST_CAPACITY;
}
uint32_t native_display_list_count(void){return native_display_list_size;}
uint32_t native_display_list_rendered_image_count(void){return native_display_list_rendered_images;}
uint32_t native_display_list_overflowed(void){return native_display_list_rejected;}
static uint32_t native_display_list_sample_bilinear(uint32_t const* source,float x,float y){
 float sample_x=x-.5f,sample_y=y-.5f;int x0=(int)floorf(sample_x),y0=(int)floorf(sample_y);float fx=sample_x-x0,fy=sample_y-y0;
 uint32_t samples[4]={0,0,0,0};int xs[4]={x0,x0+1,x0,x0+1},ys[4]={y0,y0,y0+1,y0+1};
 for(unsigned i=0;i<4;++i)if(xs[i]>=0&&ys[i]>=0&&xs[i]<(int)PAINT_WIDTH&&ys[i]<(int)PAINT_HEIGHT)samples[i]=source[(size_t)ys[i]*PAINT_WIDTH+xs[i]];
 float weights[4]={(1-fx)*(1-fy),fx*(1-fy),(1-fx)*fy,fx*fy};float alpha=0,channels[3]={0,0,0};
 for(unsigned i=0;i<4;++i){float a=(samples[i]>>24)/255.0f;alpha+=a*weights[i];for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;channels[channel]+=((samples[i]>>shift)&255)*a*weights[i];}}
 if(alpha<=0)return 0;uint32_t result=(uint32_t)lrintf(alpha*255.0f)<<24;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;uint32_t value=(uint32_t)lrintf(fminf(255,fmaxf(0,channels[channel]/alpha)));result|=value<<shift;}return result;
}
static void native_display_list_composite_transform(uint32_t const* source,struct native_display_list_transform const* transform,float pivot_x,float pivot_y){
 float determinant=transform->a*transform->d-transform->b*transform->c;if(!isfinite(determinant)||fabsf(determinant)<0.000001f)return;float inverse=1.0f/determinant;
 float tx=transform->tx*PAINT_SCALE,ty=transform->ty*PAINT_SCALE;
 float source_x[4]={0,(float)PAINT_WIDTH,(float)PAINT_WIDTH,0},source_y[4]={0,0,(float)PAINT_HEIGHT,(float)PAINT_HEIGHT};float min_x=INFINITY,min_y=INFINITY,max_x=-INFINITY,max_y=-INFINITY;
 for(unsigned i=0;i<4;++i){float dx=source_x[i]-pivot_x,dy=source_y[i]-pivot_y;float x=pivot_x+transform->a*dx+transform->c*dy+tx,y=pivot_y+transform->b*dx+transform->d*dy+ty;min_x=fminf(min_x,x);max_x=fmaxf(max_x,x);min_y=fminf(min_y,y);max_y=fmaxf(max_y,y);}
 int x0=fmaxf(left,floorf(min_x)),y0=fmaxf(top,floorf(min_y)),x1=fminf(right,ceilf(max_x)),y1=fminf(bottom,ceilf(max_y));
 for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){float dx=(float)px+.5f-pivot_x-tx,dy=(float)py+.5f-pivot_y-ty;float sx=pivot_x+(transform->d*dx-transform->c*dy)*inverse,sy=pivot_y+(-transform->b*dx+transform->a*dy)*inverse;if(sx<0||sy<0||sx>=PAINT_WIDTH||sy>=PAINT_HEIGHT)continue;uint32_t color=native_display_list_sample_bilinear(source,sx,sy);if(color>>24)blend(px,py,color,255);}
}
static uint32_t native_gradient_color_at(struct native_display_list_op const* op,float px,float py){
 uint32_t count=op->weight&0x7fffffffu;if(count<2||count>32||count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)return 0;
 float radians=(90.0f-op->angle)*0.01745329251994329577f;float sn=sinf(radians),cs=cosf(radians);
 float length=fabsf(op->h*sn)+fabsf(op->w*cs);if(!isfinite(length)||length<=0)return native_display_list_gradient_stops[op->id+count-1].color;
 float dx=cosf(radians),dy=-sn,cx=op->x+op->w*.5f,cy=op->y+op->h*.5f;
 float start_x=cx-dx*(.5f-op->first_stop)*length,start_y=cy-dy*(.5f-op->first_stop)*length;
 float t=((px-start_x)*dx+(py-start_y)*dy)/(op->repeat_length*length);
 if(op->weight&0x80000000u){t-=floorf(t);}else if(t<=0)return native_display_list_gradient_stops[op->id].color;else if(t>=1)return native_display_list_gradient_stops[op->id+count-1].color;
 struct native_display_list_gradient_stop const* stops=&native_display_list_gradient_stops[op->id];
 if(t<=stops[0].position)return stops[0].color;
 for(uint32_t i=1;i<count;++i){if(t<=stops[i].position){float span=stops[i].position-stops[i-1].position;float u=span>0?(t-stops[i-1].position)/span:1;uint32_t a=stops[i-1].color,b=stops[i].color;float aa=(a>>24)/255.0f,ba=(b>>24)/255.0f,oa=aa+(ba-aa)*u;uint32_t out=(uint32_t)lrintf(oa*255.0f)<<24;for(unsigned shift=0;shift<24;shift+=8){float ac=((a>>shift)&255)*aa,bc=((b>>shift)&255)*ba;float c=oa>0?(ac+(bc-ac)*u)/oa:0;out|=(uint32_t)fminf(255,fmaxf(0,lrintf(c)))<<shift;}return out;}}
 return stops[count-1].color;
}
static uint32_t native_radial_gradient_color_at(struct native_display_list_op const* op,float px,float py){
 uint32_t count=op->weight&0x7fffffffu;if(count<2||count>32||count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)return 0;
 float dx=(px-op->clip_x)/op->angle,dy=(py-op->clip_y)/op->repeat_length;float t=sqrtf(dx*dx+dy*dy);if(!isfinite(t))return native_display_list_gradient_stops[op->id+count-1].color;
 if(op->weight&0x80000000u)t-=floorf(t);else if(t>=1)return native_display_list_gradient_stops[op->id+count-1].color;
 struct native_display_list_gradient_stop const* stops=&native_display_list_gradient_stops[op->id];if(t<=stops[0].position)return stops[0].color;
 for(uint32_t i=1;i<count;++i){if(t<=stops[i].position){float span=stops[i].position-stops[i-1].position;float u=span>0?(t-stops[i-1].position)/span:1;uint32_t a=stops[i-1].color,b=stops[i].color;float aa=(a>>24)/255.0f,ba=(b>>24)/255.0f,oa=aa+(ba-aa)*u;uint32_t out=(uint32_t)lrintf(oa*255.0f)<<24;for(unsigned shift=0;shift<24;shift+=8){float ac=((a>>shift)&255)*aa,bc=((b>>shift)&255)*ba;float c=oa>0?(ac+(bc-ac)*u)/oa:0;out|=(uint32_t)fminf(255,fmaxf(0,lrintf(c)))<<shift;}return out;}}
 return stops[count-1].color;
}
static uint32_t native_gradient_interpolate(uint32_t a,uint32_t b,float u){
 u=fminf(1.0f,fmaxf(0.0f,u));float aa=(a>>24)/255.0f,ba=(b>>24)/255.0f,oa=aa+(ba-aa)*u;uint32_t out=(uint32_t)lrintf(oa*255.0f)<<24;
 for(unsigned shift=0;shift<24;shift+=8){float ac=((a>>shift)&255)*aa,bc=((b>>shift)&255)*ba;float c=oa>0?(ac+(bc-ac)*u)/oa:0;out|=(uint32_t)fminf(255,fmaxf(0,lrintf(c)))<<shift;}return out;
}
static uint32_t native_conic_gradient_color_at(struct native_display_list_op const* op,float px,float py){
 uint32_t count=op->weight;if(count<2||count>32||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)return 0;
 float degrees=atan2f(px-op->clip_x,op->clip_y-py)*57.29577951308232f-op->angle;float t=degrees/360.0f;t-=floorf(t);
 struct native_display_list_gradient_stop const* stops=&native_display_list_gradient_stops[op->id];
 if(t<stops[0].position){float span=stops[0].position+1.0f-stops[count-1].position;float u=span>0?(t+1.0f-stops[count-1].position)/span:1.0f;return native_gradient_interpolate(stops[count-1].color,stops[0].color,u);}
 for(uint32_t i=1;i<count;++i){if(t<=stops[i].position){float span=stops[i].position-stops[i-1].position;float u=span>0?(t-stops[i-1].position)/span:1.0f;return native_gradient_interpolate(stops[i-1].color,stops[i].color,u);}}
 float span=stops[0].position+1.0f-stops[count-1].position;float u=span>0?(t-stops[count-1].position)/span:1.0f;return native_gradient_interpolate(stops[count-1].color,stops[0].color,u);
}
static struct native_display_list_op native_round_rect_op(struct native_display_list_rounded_rect const* shape){
 return (struct native_display_list_op){.x=shape->rect[0],.y=shape->rect[1],.w=shape->rect[2],.h=shape->rect[3],.clip_x=shape->radii[0],.clip_y=shape->radii[1],.clip_w=shape->radii[2],.clip_h=shape->radii[3],.angle=shape->radii[4],.first_stop=shape->radii[5],.repeat_length=shape->radii[6],.radius8=shape->radii[7]};
}
static int native_rounded_rect_contains_sample(struct native_display_list_op const* op,float px,float py){
 if(px<0||py<0||px>=op->w||py>=op->h)return 0;
 float rx=0,ry=0,cx=0,cy=0;
 if(px<op->clip_x&&py<op->clip_y){rx=op->clip_x;ry=op->clip_y;cx=rx;cy=ry;}
 else if(px>=op->w-op->clip_w&&py<op->clip_h){rx=op->clip_w;ry=op->clip_h;cx=op->w-rx;cy=ry;}
 else if(px>=op->w-op->angle&&py>=op->h-op->first_stop){rx=op->angle;ry=op->first_stop;cx=op->w-rx;cy=op->h-ry;}
 else if(px<op->repeat_length&&py>=op->h-op->radius8){rx=op->repeat_length;ry=op->radius8;cx=rx;cy=op->h-ry;}
 else return 1;
 if(rx<=0||ry<=0)return 1;
 float dx=(px-cx)/rx,dy=(py-cy)/ry;
 return dx*dx+dy*dy<=1.0f;
}
static unsigned native_rounded_clip_coverage(int px,int py){
 if(!native_display_list_rounded_clip_count)return 255;
 unsigned covered=0;
 for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){
  float x=((float)px+(sx?.75f:.25f))/PAINT_SCALE;
  float y=((float)py+(sy?.75f:.25f))/PAINT_SCALE;
  unsigned index=0;
  for(;index<native_display_list_rounded_clip_count;++index){
   struct native_display_list_op const* clip=&native_display_list_rounded_clips[index];
   int contains=native_rounded_rect_contains_sample(clip,x-clip->x,y-clip->y);
   if(clip->weight?contains:!contains)break;
  }
  covered+=index==native_display_list_rounded_clip_count;
 }
 return covered*255u/4u;
}
static uint32_t native_display_list_blur_sample(uint32_t const* source,int x,int y,bool horizontal,int offset_step){
 static const unsigned kernel[5]={1,4,6,4,1};unsigned alpha=0;unsigned premultiplied[3]={0,0,0};
 for(int i=0;i<5;++i){int sx=x+(horizontal?(i-2)*offset_step:0),sy=y+(horizontal?0:(i-2)*offset_step);if(sx<0||sy<0||sx>=PAINT_WIDTH||sy>=PAINT_HEIGHT)continue;uint32_t pixel=source[(size_t)sy*PAINT_WIDTH+(size_t)sx];unsigned a=pixel>>24,w=kernel[i];alpha+=a*w;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;premultiplied[channel]+=((pixel>>shift)&255u)*a*w;}}
 if(!alpha)return 0;unsigned out_alpha=(alpha+8u)/16u;if(!out_alpha)return 0;uint32_t color=out_alpha<<24;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;unsigned value=(premultiplied[channel]+alpha/2u)/alpha;if(value>255u)value=255u;color|=value<<shift;}return color;
}
static void native_display_list_apply_blur(uint32_t* pixels,uint32_t* scratch,float radius_x,float radius_y){
 if(radius_x<=0&&radius_y<=0)return;int min_x=PAINT_WIDTH,min_y=PAINT_HEIGHT,max_x=-1,max_y=-1;
 for(int y=0;y<PAINT_HEIGHT;++y)for(int x=0;x<PAINT_WIDTH;++x)if(pixels[(size_t)y*PAINT_WIDTH+(size_t)x]>>24){if(x<min_x)min_x=x;if(x>max_x)max_x=x;if(y<min_y)min_y=y;if(y>max_y)max_y=y;}
 if(max_x<min_x||max_y<min_y)return;
 int step_x=radius_x>0?(int)lrintf(radius_x*.5f):0,step_y=radius_y>0?(int)lrintf(radius_y*.5f):0;
 if(radius_x>0&&step_x<1)step_x=1;if(radius_y>0&&step_y<1)step_y=1;int support_x=step_x*2,support_y=step_y*2;
 int x0=min_x-support_x,x1=max_x+support_x,y0=min_y-support_y,y1=max_y+support_y;if(x0<0)x0=0;if(y0<0)y0=0;if(x1>=PAINT_WIDTH)x1=PAINT_WIDTH-1;if(y1>=PAINT_HEIGHT)y1=PAINT_HEIGHT-1;
 for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x)scratch[(size_t)y*PAINT_WIDTH+(size_t)x]=native_display_list_blur_sample(pixels,x,y,true,step_x);
 for(int y=y0;y<=y1;++y)for(int x=x0;x<=x1;++x)pixels[(size_t)y*PAINT_WIDTH+(size_t)x]=native_display_list_blur_sample(scratch,x,y,false,step_y);
}
static unsigned native_backdrop_blur_sample(uint32_t const* source,int width,int height,int x,int y,bool horizontal,int step){
 static const unsigned kernel[5]={1,4,6,4,1};unsigned alpha=0;unsigned premultiplied[3]={0,0,0};
 for(int i=0;i<5;++i){int sx=x+(horizontal?(i-2)*step:0),sy=y+(horizontal?0:(i-2)*step);if(sx<0)sx=0;if(sy<0)sy=0;if(sx>=width)sx=width-1;if(sy>=height)sy=height-1;uint32_t pixel=source[(size_t)sy*width+(size_t)sx];unsigned a=pixel>>24,w=kernel[i];alpha+=a*w;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;premultiplied[channel]+=((pixel>>shift)&255u)*a*w;}}
 if(!alpha)return 0;unsigned out_alpha=(alpha+8u)/16u;if(!out_alpha)return 0;uint32_t color=out_alpha<<24;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;unsigned value=(premultiplied[channel]+alpha/2u)/alpha;if(value>255u)value=255u;color|=value<<shift;}return color;
}
static void native_display_list_apply_color_matrix(uint32_t* pixels,size_t pixel_count,float const matrix[20]);
static int native_display_list_apply_backdrop_filter(float x,float y,float width,float height,uint32_t filter_id){
 if(native_display_list_active_pixels||filter_id>=native_display_list_filter_chain_count||!isfinite(x)||!isfinite(y)||!isfinite(width)||!isfinite(height)||width<=0||height<=0)return 0;
 struct native_display_list_filter_chain const* chain=&native_display_list_filter_chains[filter_id];if(!chain->count||chain->count>16)return 0;
 float total_radius_x=0,total_radius_y=0,total_offset_x=0,total_offset_y=0;int blur_support_x=0,blur_support_y=0,offset_support_x=0,offset_support_y=0;bool has_drop_shadow=false;for(uint32_t i=0;i<chain->count;++i){struct native_display_list_filter_step const* step=&chain->steps[i];if(step->kind==2||step->kind==3){if(!isfinite(step->radius_x)||!isfinite(step->radius_y)||step->radius_x<0||step->radius_y<0||step->radius_x>32||step->radius_y>32)return 0;total_radius_x+=step->radius_x;total_radius_y+=step->radius_y;float pixel_radius_x=step->radius_x*PAINT_SCALE,pixel_radius_y=step->radius_y*PAINT_SCALE;int blur_step_x=pixel_radius_x>0?(int)lrintf(pixel_radius_x*.5f):0,blur_step_y=pixel_radius_y>0?(int)lrintf(pixel_radius_y*.5f):0;if(pixel_radius_x>0&&blur_step_x<1)blur_step_x=1;if(pixel_radius_y>0&&blur_step_y<1)blur_step_y=1;blur_support_x+=blur_step_x*2;blur_support_y+=blur_step_y*2;if(step->kind==3){if(!isfinite(step->offset_x)||!isfinite(step->offset_y)||fabsf(step->offset_x)>32||fabsf(step->offset_y)>32)return 0;has_drop_shadow=true;total_offset_x+=fabsf(step->offset_x);total_offset_y+=fabsf(step->offset_y);offset_support_x+=(int)ceilf(fabsf(step->offset_x*PAINT_SCALE));offset_support_y+=(int)ceilf(fabsf(step->offset_y*PAINT_SCALE));}}else if(step->kind==1){for(unsigned j=0;j<20;++j)if(!isfinite(step->matrix[j]))return 0;}else return 0;}if(total_radius_x>32||total_radius_y>32||total_offset_x>32||total_offset_y>32)return 0;
 int x0=(int)floorf(x*PAINT_SCALE),y0=(int)floorf(y*PAINT_SCALE),x1=(int)ceilf((x+width)*PAINT_SCALE),y1=(int)ceilf((y+height)*PAINT_SCALE);
 if(x0<left)x0=left;if(y0<top)y0=top;if(x1>right)x1=right;if(y1>bottom)y1=bottom;if(x0<0)x0=0;if(y0<0)y0=0;if(x1>PAINT_WIDTH)x1=PAINT_WIDTH;if(y1>PAINT_HEIGHT)y1=PAINT_HEIGHT;if(x1<=x0||y1<=y0)return 1;
 int padding_x=blur_support_x+offset_support_x,padding_y=blur_support_y+offset_support_y;int source_x0=x0-padding_x,source_y0=y0-padding_y,source_x1=x1+padding_x,source_y1=y1+padding_y;if(source_x0<0)source_x0=0;if(source_y0<0)source_y0=0;if(source_x1>PAINT_WIDTH)source_x1=PAINT_WIDTH;if(source_y1>PAINT_HEIGHT)source_y1=PAINT_HEIGHT;
 int source_width=source_x1-source_x0,source_height=source_y1-source_y0;size_t count=(size_t)source_width*(size_t)source_height;if(!count||count>2000000u||count>SIZE_MAX/sizeof(uint32_t))return 0;
 uint32_t* source=malloc(count*sizeof(uint32_t));uint32_t* scratch=malloc(count*sizeof(uint32_t));uint32_t* shadow_scratch=has_drop_shadow?malloc(count*sizeof(uint32_t)):0;if(!source||!scratch||(has_drop_shadow&&!shadow_scratch)){free(source);free(scratch);free(shadow_scratch);return 0;}
 uint32_t* target=pixels();for(int sy=0;sy<source_height;++sy)memcpy(source+(size_t)sy*source_width,target+(size_t)(source_y0+sy)*PAINT_WIDTH+source_x0,(size_t)source_width*sizeof(uint32_t));
 for(uint32_t step_index=0;step_index<chain->count;++step_index){
  struct native_display_list_filter_step const* filter_step=&chain->steps[step_index];
  if(filter_step->kind==1){native_display_list_apply_color_matrix(source,count,filter_step->matrix);continue;}
  float radius_x=filter_step->radius_x*PAINT_SCALE,radius_y=filter_step->radius_y*PAINT_SCALE;
  int blur_x=radius_x>0?(int)lrintf(radius_x*.5f):0,blur_y=radius_y>0?(int)lrintf(radius_y*.5f):0;
  if(radius_x>0&&blur_x<1)blur_x=1;if(radius_y>0&&blur_y<1)blur_y=1;
  if(filter_step->kind==2){
   if(blur_x){for(int sy=0;sy<source_height;++sy)for(int sx=0;sx<source_width;++sx)scratch[(size_t)sy*source_width+sx]=native_backdrop_blur_sample(source,source_width,source_height,sx,sy,true,blur_x);memcpy(source,scratch,count*sizeof(uint32_t));}
   if(blur_y){for(int sy=0;sy<source_height;++sy)for(int sx=0;sx<source_width;++sx)scratch[(size_t)sy*source_width+sx]=native_backdrop_blur_sample(source,source_width,source_height,sx,sy,false,blur_y);memcpy(source,scratch,count*sizeof(uint32_t));}
   continue;
  }
  for(size_t pixel_index=0;pixel_index<count;++pixel_index)scratch[pixel_index]=source[pixel_index]&0xff000000u;
  uint32_t* mask_source=scratch;uint32_t* mask_destination=shadow_scratch;
  if(blur_x){for(int sy=0;sy<source_height;++sy)for(int sx=0;sx<source_width;++sx)mask_destination[(size_t)sy*source_width+sx]=native_backdrop_blur_sample(mask_source,source_width,source_height,sx,sy,true,blur_x);uint32_t* swap=mask_source;mask_source=mask_destination;mask_destination=swap;}
  if(blur_y){for(int sy=0;sy<source_height;++sy)for(int sx=0;sx<source_width;++sx)mask_destination[(size_t)sy*source_width+sx]=native_backdrop_blur_sample(mask_source,source_width,source_height,sx,sy,false,blur_y);uint32_t* swap=mask_source;mask_source=mask_destination;mask_destination=swap;}
  unsigned color_alpha=filter_step->color>>24;int offset_x=(int)lrintf(filter_step->offset_x*PAINT_SCALE),offset_y=(int)lrintf(filter_step->offset_y*PAINT_SCALE);
  for(int sy=0;sy<source_height;++sy)for(int sx=0;sx<source_width;++sx){int mask_x=sx-offset_x,mask_y=sy-offset_y;unsigned mask=mask_x>=0&&mask_y>=0&&mask_x<source_width&&mask_y<source_height?(mask_source[(size_t)mask_y*source_width+mask_x]>>24):0;unsigned alpha=(mask*color_alpha+127u)/255u;uint32_t shadow=(filter_step->color&0x00ffffffu)|(alpha<<24);size_t pixel_index=(size_t)sy*source_width+sx;source[pixel_index]=native_display_list_source_over(shadow,source[pixel_index],255);}
 }
 for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned coverage=native_rounded_clip_coverage(px,py);if(!coverage)continue;uint32_t blurred=source[(size_t)(py-source_y0)*source_width+(px-source_x0)];size_t index=(size_t)py*PAINT_WIDTH+px;target[index]=native_display_list_source_over(target[index],blurred,coverage);}
 free(shadow_scratch);free(scratch);free(source);return 1;
}
static void native_display_list_apply_drop_shadow(uint32_t* pixels,uint32_t* scratch,float radius_x,float radius_y,float offset_x,float offset_y,uint32_t color){
 int min_x=PAINT_WIDTH,min_y=PAINT_HEIGHT,max_x=-1,max_y=-1;
 for(int y=0;y<PAINT_HEIGHT;++y)for(int x=0;x<PAINT_WIDTH;++x)if(pixels[(size_t)y*PAINT_WIDTH+(size_t)x]>>24){if(x<min_x)min_x=x;if(x>max_x)max_x=x;if(y<min_y)min_y=y;if(y>max_y)max_y=y;}
 if(max_x<min_x||max_y<min_y)return;
 int step_x=radius_x>0?(int)lrintf(radius_x*.5f):0,step_y=radius_y>0?(int)lrintf(radius_y*.5f):0;
 if(radius_x>0&&step_x<1)step_x=1;if(radius_y>0&&step_y<1)step_y=1;
 int support_x=step_x*2,support_y=step_y*2,dx=(int)lrintf(offset_x),dy=(int)lrintf(offset_y);
 int scratch_x0=min_x-support_x,scratch_x1=max_x+support_x,scratch_y0=min_y-support_y,scratch_y1=max_y+support_y;
 if(scratch_x0<0)scratch_x0=0;if(scratch_y0<0)scratch_y0=0;if(scratch_x1>=PAINT_WIDTH)scratch_x1=PAINT_WIDTH-1;if(scratch_y1>=PAINT_HEIGHT)scratch_y1=PAINT_HEIGHT-1;
 for(int y=scratch_y0;y<=scratch_y1;++y)for(int x=scratch_x0;x<=scratch_x1;++x)scratch[(size_t)y*PAINT_WIDTH+(size_t)x]=native_display_list_blur_sample(pixels,x,y,true,step_x);
 int out_x0=min_x-support_x+dx,out_x1=max_x+support_x+dx,out_y0=min_y-support_y+dy,out_y1=max_y+support_y+dy;
 if(out_x0<0)out_x0=0;if(out_y0<0)out_y0=0;if(out_x1>=PAINT_WIDTH)out_x1=PAINT_WIDTH-1;if(out_y1>=PAINT_HEIGHT)out_y1=PAINT_HEIGHT-1;
 unsigned color_alpha=color>>24;static const unsigned kernel[5]={1,4,6,4,1};
 for(int y=out_y0;y<=out_y1;++y)for(int x=out_x0;x<=out_x1;++x){int source_x=x-dx,source_y=y-dy;unsigned alpha=0;if(source_x<0||source_x>=PAINT_WIDTH)continue;
  for(int i=0;i<5;++i){int sy=source_y+(i-2)*step_y;if(sy<0||sy>=PAINT_HEIGHT)continue;alpha+=((scratch[(size_t)sy*PAINT_WIDTH+(size_t)source_x]>>24)&255u)*kernel[i];}
  unsigned mask=(alpha+8u)/16u;unsigned shadow_alpha=(mask*color_alpha+127u)/255u;if(!shadow_alpha)continue;
  uint32_t shadow=(color&0x00ffffffu)|(shadow_alpha<<24);size_t index=(size_t)y*PAINT_WIDTH+(size_t)x;
  pixels[index]=native_display_list_source_over(shadow,pixels[index],255);
 }
}
static void native_display_list_apply_color_matrix(uint32_t* pixels,size_t pixel_count,float const matrix[20]){
 for(size_t index=0;index<pixel_count;++index){uint32_t source=pixels[index];if(!(source>>24))continue;float input[4]={(float)((source>>16)&255u)/255.0f,(float)((source>>8)&255u)/255.0f,(float)(source&255u)/255.0f,(float)(source>>24)/255.0f};unsigned output[4];for(unsigned row=0;row<4;++row){float value=matrix[row*5+4];for(unsigned column=0;column<4;++column)value+=matrix[row*5+column]*input[column];output[row]=(unsigned)lrintf(fminf(1.0f,fmaxf(0.0f,value))*255.0f);}pixels[index]=(output[0]<<16)|(output[1]<<8)|output[2]|(output[3]<<24);}
}
int native_display_list_render(float origin_x,float origin_y,float scroll_y,float viewport_width,float viewport_height){
 if(!native_display_list_size||native_display_list_rejected)return 0;
 native_display_list_rendered_images=0;
 native_display_list_active_pixels=0;
 paint_clip((int)floorf(origin_x*PAINT_SCALE),(int)floorf(origin_y*PAINT_SCALE),(int)ceilf(viewport_width*PAINT_SCALE),(int)ceilf(viewport_height*PAINT_SCALE));
 native_display_list_rounded_clip_count=0;
 struct native_display_list_clip base_clip={left,top,right,bottom,0,0,0};
 struct native_display_list_render_scope { struct native_display_list_clip clip;uint32_t *parent_pixels,*layer_pixels;float opacity;uint32_t transform_id,blur_id,filter_id,filter_chain_id,compositing_operator;uint8_t is_transform,is_blur,is_filter,is_filter_chain; } clip_stack[NATIVE_DISPLAY_LIST_SCOPE_CAPACITY];uint32_t clip_depth=0;float translate_x=0,translate_y=0;
#define NATIVE_DISPLAY_LIST_ABORT() do { native_display_list_rejected=1;for(uint32_t cleanup_index=0;cleanup_index<clip_depth;++cleanup_index)free(clip_stack[cleanup_index].layer_pixels);native_display_list_active_pixels=0;native_display_list_restore_clip(base_clip);native_display_list_rounded_clip_count=0;paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);return 0; } while(0)
 for(uint32_t i=0;i<native_display_list_size;++i){const struct native_display_list_op* op=&native_display_list_ops[i];float x=origin_x+op->x,y=origin_y+op->y-scroll_y;
  if(op->kind==NATIVE_DISPLAY_LIST_SAVE||op->kind==NATIVE_DISPLAY_LIST_SAVE_LAYER||op->kind==NATIVE_DISPLAY_LIST_SAVE_TRANSFORM||op->kind==NATIVE_DISPLAY_LIST_SAVE_BLUR_LAYER||op->kind==NATIVE_DISPLAY_LIST_SAVE_COLOR_FILTER_LAYER||op->kind==NATIVE_DISPLAY_LIST_SAVE_FILTER_CHAIN_LAYER){
   if(clip_depth>=NATIVE_DISPLAY_LIST_SCOPE_CAPACITY)NATIVE_DISPLAY_LIST_ABORT();
   if(op->kind==NATIVE_DISPLAY_LIST_SAVE_LAYER && op->weight==MASK_ALPHA_LAYER){
    // DestinationIn is also used for other upstream effects. Only apply it
    // when this player owns the matching isolated mask content layer.
    if(!clip_depth || clip_stack[clip_depth-1].compositing_operator!=MASK_CONTENT_LAYER)
     NATIVE_DISPLAY_LIST_ABORT();
   }
   struct native_display_list_render_scope* scope=&clip_stack[clip_depth++];
   bool is_effect=op->kind==NATIVE_DISPLAY_LIST_SAVE_LAYER||op->kind==NATIVE_DISPLAY_LIST_SAVE_COLOR_FILTER_LAYER||op->kind==NATIVE_DISPLAY_LIST_SAVE_FILTER_CHAIN_LAYER;
   *scope=(struct native_display_list_render_scope){.clip={left,top,right,bottom,translate_x,translate_y,native_display_list_rounded_clip_count},.parent_pixels=native_display_list_active_pixels,.opacity=is_effect?op->radius8:1.0f,.transform_id=op->id,.blur_id=op->id,.filter_id=op->id,.filter_chain_id=op->id,.compositing_operator=is_effect?op->weight:1,.is_transform=op->kind==NATIVE_DISPLAY_LIST_SAVE_TRANSFORM,.is_blur=op->kind==NATIVE_DISPLAY_LIST_SAVE_BLUR_LAYER,.is_filter=op->kind==NATIVE_DISPLAY_LIST_SAVE_COLOR_FILTER_LAYER,.is_filter_chain=op->kind==NATIVE_DISPLAY_LIST_SAVE_FILTER_CHAIN_LAYER};
   bool needs_layer=(op->kind==NATIVE_DISPLAY_LIST_SAVE_LAYER&&(scope->opacity<1.0f||scope->compositing_operator!=1))||scope->is_transform||scope->is_blur||scope->is_filter||scope->is_filter_chain;
   if(needs_layer){size_t pixel_count=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;if(pixel_count>NATIVE_DISPLAY_LIST_LAYER_PIXEL_BUDGET){NATIVE_DISPLAY_LIST_ABORT();}scope->layer_pixels=calloc(pixel_count,sizeof(uint32_t));if(!scope->layer_pixels)NATIVE_DISPLAY_LIST_ABORT();native_display_list_active_pixels=scope->layer_pixels;if(scope->is_transform||scope->is_blur){left=0;top=0;right=PAINT_WIDTH;bottom=PAINT_HEIGHT;native_display_list_rounded_clip_count=0;}}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_RESTORE){
   // Keep the layer owned by the stack until all fallible filter work
   // completes so abort also frees the layer being restored.
   if(!clip_depth)NATIVE_DISPLAY_LIST_ABORT();struct native_display_list_render_scope saved=clip_stack[clip_depth-1];native_display_list_restore_clip(saved.clip);translate_x=saved.clip.translate_x;translate_y=saved.clip.translate_y;native_display_list_rounded_clip_count=saved.clip.rounded_clip_count;
   if(saved.layer_pixels){
    native_display_list_active_pixels=saved.parent_pixels;size_t pixel_count=(size_t)PAINT_WIDTH*(size_t)PAINT_HEIGHT;
    if(saved.compositing_operator==MASK_CONTENT_LAYER || saved.compositing_operator==MASK_ALPHA_LAYER){
     uint32_t* parent=pixels();
     int x0=left>0?left:0, y0=top>0?top:0;
     int x1=right<(int)PAINT_WIDTH?right:(int)PAINT_WIDTH;
     int y1=bottom<(int)PAINT_HEIGHT?bottom:(int)PAINT_HEIGHT;
     for(int y=y0;y<y1;++y)for(int x=x0;x<x1;++x){
      size_t index=(size_t)y*PAINT_WIDTH+x;
      uint32_t source=saved.layer_pixels[index];
      if(saved.compositing_operator==MASK_ALPHA_LAYER){
       unsigned alpha=((parent[index]>>24)*(source>>24)+127u)/255u;
       parent[index]=alpha?(parent[index]&0xffffffu)|(alpha<<24):0;
      }else if(source>>24){
       parent[index]=native_display_list_source_over(parent[index],source,255);
      }
     }
    }else if(saved.is_transform){
     if(saved.transform_id>=native_display_list_transform_count)NATIVE_DISPLAY_LIST_ABORT();struct native_display_list_transform const* transform=&native_display_list_transforms[saved.transform_id];
     float pivot_x=(origin_x+saved.clip.translate_x+transform->origin_x)*PAINT_SCALE;float pivot_y=(origin_y+saved.clip.translate_y+transform->origin_y-scroll_y)*PAINT_SCALE;
     native_display_list_composite_transform(saved.layer_pixels,transform,pivot_x,pivot_y);
    }else if(saved.is_blur){
     if(saved.blur_id>=native_display_list_blur_count)NATIVE_DISPLAY_LIST_ABORT();struct native_display_list_blur const* blur=&native_display_list_blurs[saved.blur_id];
     float x=origin_x+saved.clip.translate_x+blur->x,y=origin_y+saved.clip.translate_y+blur->y-scroll_y;
     float radius=blur->radius*PAINT_SCALE,support=radius*1.5f;static const unsigned kernel[5]={1,4,6,4,1};
     int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+blur->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+blur->h)*PAINT_SCALE));
     for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned alpha=0;float premultiplied[3]={0,0,0};
      for(unsigned ky=0;ky<5;++ky)for(unsigned kx=0;kx<5;++kx){int sx=(int)lrintf((float)px+((float)kx-2.0f)*(support*.5f));int sy=(int)lrintf((float)py+((float)ky-2.0f)*(support*.5f));if(sx<0||sy<0||sx>=PAINT_WIDTH||sy>=PAINT_HEIGHT)continue;uint32_t sample=saved.layer_pixels[(size_t)sy*PAINT_WIDTH+sx];unsigned weight=kernel[kx]*kernel[ky];unsigned a=sample>>24;alpha+=a*weight;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;premultiplied[channel]+=((sample>>shift)&255)*((float)a/255.0f)*weight;}}
      if(!alpha)continue;uint32_t color=(uint32_t)((alpha+128)/256)<<24;for(unsigned channel=0;channel<3;++channel){unsigned shift=16-channel*8;uint32_t value=(uint32_t)lrintf(fminf(255,fmaxf(0,premultiplied[channel]*255.0f/alpha)));color|=value<<shift;}blend(px,py,color,255);
     }
    }else if(saved.is_filter_chain){
     if(saved.filter_chain_id>=native_display_list_filter_chain_count)NATIVE_DISPLAY_LIST_ABORT();struct native_display_list_filter_chain const* chain=&native_display_list_filter_chains[saved.filter_chain_id];if(!chain->count||chain->count>16)NATIVE_DISPLAY_LIST_ABORT();bool needs_scratch=false;for(uint32_t step_index=0;step_index<chain->count;++step_index){if(chain->steps[step_index].kind==2||chain->steps[step_index].kind==3)needs_scratch=true;else if(chain->steps[step_index].kind!=1)NATIVE_DISPLAY_LIST_ABORT();}uint32_t* scratch=needs_scratch?calloc(pixel_count,sizeof(uint32_t)):0;if(needs_scratch&&!scratch)NATIVE_DISPLAY_LIST_ABORT();
     for(uint32_t step_index=0;step_index<chain->count;++step_index){struct native_display_list_filter_step const* step=&chain->steps[step_index];if(step->kind==1)native_display_list_apply_color_matrix(saved.layer_pixels,pixel_count,step->matrix);else if(step->kind==2)native_display_list_apply_blur(saved.layer_pixels,scratch,step->radius_x*PAINT_SCALE,step->radius_y*PAINT_SCALE);else native_display_list_apply_drop_shadow(saved.layer_pixels,scratch,step->radius_x*PAINT_SCALE,step->radius_y*PAINT_SCALE,step->offset_x*PAINT_SCALE,step->offset_y*PAINT_SCALE,step->color);}
     free(scratch);uint32_t* parent=saved.parent_pixels?saved.parent_pixels:((struct paint_frame*)paint_frame)->pixels;
     for(size_t pixel_index=0;pixel_index<pixel_count;++pixel_index){uint32_t color=saved.layer_pixels[pixel_index];if(color>>24)parent[pixel_index]=saved.compositing_operator==1?native_display_list_source_over(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f)):native_display_list_blend_effect(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f),saved.compositing_operator);}
    }else if(saved.is_filter){
     if(saved.filter_id>=native_display_list_color_matrix_count)NATIVE_DISPLAY_LIST_ABORT();struct native_display_list_color_matrix const* filter=&native_display_list_color_matrices[saved.filter_id];uint32_t* parent=saved.parent_pixels?saved.parent_pixels:((struct paint_frame*)paint_frame)->pixels;
     for(size_t pixel_index=0;pixel_index<pixel_count;++pixel_index){uint32_t source=saved.layer_pixels[pixel_index];if(!(source>>24))continue;float input[4]={(float)((source>>16)&255u)/255.0f,(float)((source>>8)&255u)/255.0f,(float)(source&255u)/255.0f,(float)(source>>24)/255.0f};unsigned output[4];for(unsigned row=0;row<4;++row){float value=filter->values[row*5+4];for(unsigned column=0;column<4;++column)value+=filter->values[row*5+column]*input[column];output[row]=(unsigned)lrintf(fminf(1.0f,fmaxf(0.0f,value))*255.0f);}uint32_t color=(output[0]<<16)|(output[1]<<8)|output[2]|(output[3]<<24);if(color>>24)parent[pixel_index]=saved.compositing_operator==1?native_display_list_source_over(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f)):native_display_list_blend_effect(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f),saved.compositing_operator);}
    }else{
     uint32_t* parent=saved.parent_pixels?saved.parent_pixels:((struct paint_frame*)paint_frame)->pixels;
     for(size_t pixel_index=0;pixel_index<pixel_count;++pixel_index){uint32_t color=saved.layer_pixels[pixel_index];if(color>>24)parent[pixel_index]=saved.compositing_operator==1?native_display_list_source_over(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f)):native_display_list_blend_effect(parent[pixel_index],color,(unsigned)roundf(saved.opacity*255.0f),saved.compositing_operator);}
    }
    free(saved.layer_pixels);
   }
   --clip_depth;
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_TRANSLATE){translate_x+=op->x;translate_y+=op->y;if(!isfinite(translate_x)||!isfinite(translate_y)||fabsf(translate_x)>100000||fabsf(translate_y)>100000)NATIVE_DISPLAY_LIST_ABORT();}
  else if(op->kind==NATIVE_DISPLAY_LIST_CLIP_RECT){int l=(int)floorf((origin_x+translate_x+op->x)*PAINT_SCALE),t=(int)floorf((origin_y+translate_y+op->y-scroll_y)*PAINT_SCALE),r=(int)ceilf((origin_x+translate_x+op->x+op->w)*PAINT_SCALE),b=(int)ceilf((origin_y+translate_y+op->y+op->h-scroll_y)*PAINT_SCALE);if(l>left)left=l;if(t>top)top=t;if(r<right)right=r;if(b<bottom)bottom=b;}
  else if(op->kind==NATIVE_DISPLAY_LIST_ROUNDED_CLIP){
   if(native_display_list_rounded_clip_count>=NATIVE_DISPLAY_LIST_ROUNDED_CLIP_CAPACITY)NATIVE_DISPLAY_LIST_ABORT();
   struct native_display_list_op clip=*op;clip.x=origin_x+translate_x+op->x;clip.y=origin_y+translate_y+op->y-scroll_y;
   native_display_list_rounded_clips[native_display_list_rounded_clip_count++]=clip;
   if(!clip.weight){int l=(int)floorf(clip.x*PAINT_SCALE),t=(int)floorf(clip.y*PAINT_SCALE),r=(int)ceilf((clip.x+clip.w)*PAINT_SCALE),b=(int)ceilf((clip.y+clip.h)*PAINT_SCALE);if(l>left)left=l;if(t>top)top=t;if(r<right)right=r;if(b<bottom)bottom=b;}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_BACKDROP_BLUR){
   x+=translate_x;y+=translate_y;
   if(!native_display_list_apply_backdrop_filter(x,y,op->w,op->h,op->id))NATIVE_DISPLAY_LIST_ABORT();
  }
  else {
  x+=translate_x;y+=translate_y;
  if(op->kind==NATIVE_DISPLAY_LIST_RECT)paint_rect(x,y,op->w,op->h,op->color);
  else if(op->kind==NATIVE_DISPLAY_LIST_OUTLINE_RECT){
   float half=op->angle*.5f;int x0=fmaxf(left,floorf((x-half)*PAINT_SCALE)),y0=fmaxf(top,floorf((y-half)*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w+half)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h+half)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned covered=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float sample_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE,sample_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE;int outer=sample_x>=x-half&&sample_x<=x+op->w+half&&sample_y>=y-half&&sample_y<=y+op->h+half;int inner=sample_x>x+half&&sample_x<x+op->w-half&&sample_y>y+half&&sample_y<y+op->h-half;covered+=outer&&!inner;}if(covered)blend(px,py,op->color,covered*255u/4u);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_ROUNDED_RECT){
   int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned covered=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float local_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE-x;float local_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE-y;covered+=native_rounded_rect_contains_sample(op,local_x,local_y);}if(covered)blend(px,py,op->color,covered*255u/4u);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_BLURRED_ROUNDED_RECT){
   static const unsigned kernel[5]={1,4,6,4,1};
   float support=op->angle*1.5f;
   int x0=fmaxf(left,floorf((x-support)*PAINT_SCALE)),y0=fmaxf(top,floorf((y-support)*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w+support)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h+support)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned coverage=0;float center_x=((float)px+.5f)/PAINT_SCALE-x,center_y=((float)py+.5f)/PAINT_SCALE-y;for(unsigned ky=0;ky<5;++ky)for(unsigned kx=0;kx<5;++kx){float sx=center_x+((float)kx-2.0f)*(support*.5f),sy=center_y+((float)ky-2.0f)*(support*.5f);if(native_rounded_rect_contains_sample(op,sx,sy))coverage+=kernel[kx]*kernel[ky];}if(coverage)blend(px,py,op->color,coverage*255u/256u);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_ELLIPSE){
   int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h)*PAINT_SCALE));
   float rx=op->w*.5f,ry=op->h*.5f,cx=x+rx,cy=y+ry;
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned covered=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float sample_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE,sample_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE;float dx=(sample_x-cx)/rx,dy=(sample_y-cy)/ry;covered+=(dx*dx+dy*dy)<=1.0f;}if(covered)blend(px,py,op->color,covered*255u/4u);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_STROKED_ELLIPSE){
   float half=op->angle*.5f,rx=op->w*.5f,ry=op->h*.5f,cx=x+rx,cy=y+ry;
   float outer_x=rx+half,outer_y=ry+half,inner_x=fmaxf(0,rx-half),inner_y=fmaxf(0,ry-half);
   int x0=fmaxf(left,floorf((cx-outer_x)*PAINT_SCALE)),y0=fmaxf(top,floorf((cy-outer_y)*PAINT_SCALE));int x1=fminf(right,ceilf((cx+outer_x)*PAINT_SCALE)),y1=fminf(bottom,ceilf((cy+outer_y)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned covered=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float sample_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE,sample_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE;float dx=sample_x-cx,dy=sample_y-cy;float outer=(dx*dx)/(outer_x*outer_x)+(dy*dy)/(outer_y*outer_y);float inner=inner_x>0&&inner_y>0?(dx*dx)/(inner_x*inner_x)+(dy*dy)/(inner_y*inner_y):2.0f;covered+=outer<=1.0f&&inner>=1.0f;}if(covered)blend(px,py,op->color,covered*255u/4u);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_LINE){
   float from_x=x,from_y=y,to_x=x+op->w,to_y=y+op->h,dx=to_x-from_x,dy=to_y-from_y,base_length=sqrtf(dx*dx+dy*dy),half=op->angle*.5f;
   if(base_length>0&&isfinite(base_length)){
    float unit_x=dx/base_length,unit_y=dy/base_length,length=base_length;
    if(op->weight==2){from_x-=unit_x*half;from_y-=unit_y*half;to_x+=unit_x*half;to_y+=unit_y*half;length+=op->angle;dx=to_x-from_x;dy=to_y-from_y;}
    float len2=dx*dx+dy*dy,interval=0;
    if(op->weight==1){float dot_count=floorf(base_length/(op->angle*2));if(dot_count<1)continue;interval=base_length/dot_count;to_x+=unit_x*(interval*.5f);to_y+=unit_y*(interval*.5f);dx=to_x-from_x;dy=to_y-from_y;len2=dx*dx+dy*dy;length=sqrtf(len2);}
    if(op->weight==2){float dash_count=floorf(length/(op->angle*4))*2+1;if(!isfinite(dash_count)||dash_count<1)continue;interval=length/dash_count;}
    if(!isfinite(len2)||len2<=0||!isfinite(interval)&&op->weight)NATIVE_DISPLAY_LIST_ABORT();
    int x0=fmaxf(left,floorf((fminf(from_x,to_x)-half)*PAINT_SCALE)),y0=fmaxf(top,floorf((fminf(from_y,to_y)-half)*PAINT_SCALE));int x1=fminf(right,ceilf((fmaxf(from_x,to_x)+half)*PAINT_SCALE)),y1=fminf(bottom,ceilf((fmaxf(from_y,to_y)+half)*PAINT_SCALE));
    for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned covered=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float sample_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE,sample_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE;float t=((sample_x-from_x)*dx+(sample_y-from_y)*dy)/len2;if(t<0||t>1)continue;float along=t*length;int on=1;if(op->weight==1){float phase=fmodf(along,interval);float to_dot=fminf(phase,interval-phase);float ex=(sample_x-(from_x+unit_x*(along-phase))),ey=(sample_y-(from_y+unit_y*(along-phase)));on=to_dot<=half&&ex*ex+ey*ey<=half*half;}else if(op->weight==2){float phase=fmodf(along,interval*2);on=phase<interval;}if(!on)continue;if(op->weight!=1){float ex=sample_x-(from_x+t*dx),ey=sample_y-(from_y+t*dy);on=ex*ex+ey*ey<=half*half;}covered+=on;}if(covered)blend(px,py,op->color,covered*255u/4u);}
   }
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_GLYPH)paint_glyph(x,y,op->w,op->id,op->color,op->weight,NULL,0);
  else if(op->kind==NATIVE_DISPLAY_LIST_IMAGE){
   if(op->id>=native_display_list_image_count)NATIVE_DISPLAY_LIST_ABORT();
   int old_left=left,old_top=top,old_right=right,old_bottom=bottom;
   int clip_left=(int)floorf((origin_x+translate_x+op->clip_x)*PAINT_SCALE),clip_top=(int)floorf((origin_y+translate_y+op->clip_y-scroll_y)*PAINT_SCALE);
   int clip_right=(int)ceilf((origin_x+translate_x+op->clip_x+op->clip_w)*PAINT_SCALE),clip_bottom=(int)ceilf((origin_y+translate_y+op->clip_y+op->clip_h-scroll_y)*PAINT_SCALE);
   left=old_left>clip_left?old_left:clip_left;top=old_top>clip_top?old_top:clip_top;right=old_right<clip_right?old_right:clip_right;bottom=old_bottom<clip_bottom?old_bottom:clip_bottom;
   struct native_display_list_image const* image=&native_display_list_images[op->id];paint_rgba(x,y,op->w,op->h,image->pixels,image->width,image->height);++native_display_list_rendered_images;
   left=old_left;top=old_top;right=old_right;bottom=old_bottom;
  } else if(op->kind==NATIVE_DISPLAY_LIST_REPEATED_IMAGE){
   if(op->id>=native_display_list_image_count)NATIVE_DISPLAY_LIST_ABORT();
   int old_left=left,old_top=top,old_right=right,old_bottom=bottom;
   int clip_left=(int)floorf((origin_x+translate_x+op->clip_x)*PAINT_SCALE),clip_top=(int)floorf((origin_y+translate_y+op->clip_y-scroll_y)*PAINT_SCALE);
   int clip_right=(int)ceilf((origin_x+translate_x+op->clip_x+op->clip_w)*PAINT_SCALE),clip_bottom=(int)ceilf((origin_y+translate_y+op->clip_y+op->clip_h-scroll_y)*PAINT_SCALE);
   left=old_left>clip_left?old_left:clip_left;top=old_top>clip_top?old_top:clip_top;right=old_right<clip_right?old_right:clip_right;bottom=old_bottom<clip_bottom?old_bottom:clip_bottom;
   struct native_display_list_image const* image=&native_display_list_images[op->id];paint_rgba_repeated(x,y,op->w,op->h,image->pixels,image->width,image->height,op->weight&1u,op->weight&2u);
   left=old_left;top=old_top;right=old_right;bottom=old_bottom;
  } else if(op->kind==NATIVE_DISPLAY_LIST_LINEAR_GRADIENT){
   uint32_t count=op->weight&0x7fffffffu;if(count<2||count>32||count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)NATIVE_DISPLAY_LIST_ABORT();
   int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){float css_x=(px+.5f)/PAINT_SCALE-origin_x-translate_x,css_y=(py+.5f)/PAINT_SCALE-origin_y+scroll_y-translate_y;blend(px,py,native_gradient_color_at(op,css_x,css_y),255);}
   if(op->w>100&&op->h>20){int probe_y=(int)floorf((y+op->h*.5f)*PAINT_SCALE);int probe_x0=(int)floorf((x+op->w*.15f)*PAINT_SCALE);int probe_x1=(int)floorf((x+op->w*.85f)*PAINT_SCALE);uint32_t sample0=probe_x0>=0&&probe_x0<(int)PAINT_WIDTH&&probe_y>=0&&probe_y<(int)PAINT_HEIGHT?pixels()[(size_t)probe_y*PAINT_WIDTH+probe_x0]:0;uint32_t sample1=probe_x1>=0&&probe_x1<(int)PAINT_WIDTH&&probe_y>=0&&probe_y<(int)PAINT_HEIGHT?pixels()[(size_t)probe_y*PAINT_WIDTH+probe_x1]:0;printf("PAINT|LINEAR-RENDER|rect=%.1f,%.1f,%.1f,%.1f|angle=%.1f|stops=%u|clip=%d,%d,%d,%d|probe=%08x,%08x\n",x,y,op->w,op->h,op->angle,count,left,top,right,bottom,sample0,sample1);}
  } else if(op->kind==NATIVE_DISPLAY_LIST_RADIAL_GRADIENT){
   uint32_t count=op->weight&0x7fffffffu;if(count<2||count>32||count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)NATIVE_DISPLAY_LIST_ABORT();
   int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){float css_x=(px+.5f)/PAINT_SCALE-origin_x-translate_x,css_y=(py+.5f)/PAINT_SCALE-origin_y+scroll_y-translate_y;blend(px,py,native_radial_gradient_color_at(op,css_x,css_y),255);}
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_INNER_BOX_SHADOW){
   if(op->id>=native_display_list_inner_shadow_count)NATIVE_DISPLAY_LIST_ABORT();
   struct native_display_list_inner_shadow const* shadow=&native_display_list_inner_shadows[op->id];
   struct native_display_list_op content=native_round_rect_op(&shadow->content),outer=native_round_rect_op(&shadow->outer),inner=native_round_rect_op(&shadow->inner);
   float cx=origin_x+translate_x+content.x,cy=origin_y+translate_y+content.y-scroll_y;
   int x0=fmaxf(left,floorf(cx*PAINT_SCALE)),y0=fmaxf(top,floorf(cy*PAINT_SCALE));int x1=fminf(right,ceilf((cx+content.w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((cy+content.h)*PAINT_SCALE));
   static const unsigned kernel[5]={1,4,6,4,1};float support=shadow->blur*1.5f;
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){unsigned blurred=0,clip_coverage=0;for(unsigned sy=0;sy<2;++sy)for(unsigned sx=0;sx<2;++sx){float sample_x=((float)px+(sx?.75f:.25f))/PAINT_SCALE-origin_x-translate_x;float sample_y=((float)py+(sy?.75f:.25f))/PAINT_SCALE-origin_y+scroll_y-translate_y;clip_coverage+=native_rounded_rect_contains_sample(&content,sample_x-content.x,sample_y-content.y);}
    if(!clip_coverage)continue;
    float sample_x=((float)px+.5f)/PAINT_SCALE-origin_x-translate_x;float sample_y=((float)py+.5f)/PAINT_SCALE-origin_y+scroll_y-translate_y;
    for(unsigned ky=0;ky<5;++ky)for(unsigned kx=0;kx<5;++kx){float sx=sample_x+((float)kx-2.0f)*(support*.5f),sy=sample_y+((float)ky-2.0f)*(support*.5f);int in_outer=native_rounded_rect_contains_sample(&outer,sx-outer.x,sy-outer.y);int in_inner=native_rounded_rect_contains_sample(&inner,sx-inner.x,sy-inner.y);if(in_outer&&!in_inner)blurred+=kernel[kx]*kernel[ky];}
    if(blurred)blend(px,py,shadow->color,(blurred*255u/256u)*clip_coverage/4u);
   }
  }
  else if(op->kind==NATIVE_DISPLAY_LIST_CONIC_GRADIENT){
   uint32_t count=op->weight;if(count<2||count>32||count>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY||op->id>NATIVE_DISPLAY_LIST_GRADIENT_STOP_CAPACITY-count)NATIVE_DISPLAY_LIST_ABORT();
   int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));int x1=fminf(right,ceilf((x+op->w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+op->h)*PAINT_SCALE));
   for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px){float css_x=(px+.5f)/PAINT_SCALE-origin_x-translate_x,css_y=(py+.5f)/PAINT_SCALE-origin_y+scroll_y-translate_y;blend(px,py,native_conic_gradient_color_at(op,css_x,css_y),255);}
  }
  }
 }
 if(clip_depth)NATIVE_DISPLAY_LIST_ABORT();
 native_display_list_restore_clip(base_clip);
 native_display_list_rounded_clip_count=0;
 paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);
#undef NATIVE_DISPLAY_LIST_ABORT
 return 1;
}
void paint_clip(int x,int y,int w,int h){left=x<0?0:x;top=y<0?0:y;right=x+w>(int)PAINT_WIDTH?(int)PAINT_WIDTH:x+w;bottom=y+h>(int)PAINT_HEIGHT?(int)PAINT_HEIGHT:y+h;}
static uint32_t native_display_list_source_over(uint32_t old,uint32_t argb,unsigned coverage){
 unsigned a=(argb>>24)*coverage/255;if(!a)return old;unsigned old_a=old>>24;unsigned out_a=a+(old_a*(255-a)+127)/255;if(!out_a)return 0;uint32_t out=(uint32_t)out_a<<24;
 for(unsigned shift=0;shift<24;shift+=8){unsigned src=(argb>>shift)&255,dst=(old>>shift)&255;unsigned numerator=src*a*255u+dst*old_a*(255u-a);unsigned channel=(numerator+out_a*127u)/(out_a*255u);out|=channel<<shift;}
 return out;
}
static float native_blend_channel(float backdrop,float source,uint32_t compositing_operator){
 switch(compositing_operator){
 case 2:return source*backdrop;
 case 3:return source+backdrop-source*backdrop;
 case 4:return fminf(source,backdrop);
 case 5:return fmaxf(source,backdrop);
 case 6:return backdrop<=0.5f?2.0f*source*backdrop:1.0f-2.0f*(1.0f-source)*(1.0f-backdrop);
 case 7:return source>=1.0f?1.0f:fminf(1.0f,backdrop/(1.0f-source));
 case 8:return source<=0.0f?0.0f:1.0f-fminf(1.0f,(1.0f-backdrop)/source);
 case 9:return source<=0.5f?2.0f*source*backdrop:1.0f-2.0f*(1.0f-source)*(1.0f-backdrop);
 case 10:{
  if(source<=0.5f)return backdrop-(1.0f-2.0f*source)*backdrop*(1.0f-backdrop);
  float curve=backdrop<=0.25f?((16.0f*backdrop-12.0f)*backdrop+4.0f)*backdrop:sqrtf(backdrop);
  return backdrop+(2.0f*source-1.0f)*(curve-backdrop);
 }
 case 11:return fabsf(backdrop-source);
 case 12:return backdrop+source-2.0f*backdrop*source;
 default:return source;
 }
}
static uint32_t native_display_list_blend_effect(uint32_t destination,uint32_t source,unsigned opacity,uint32_t compositing_operator){
 unsigned source_alpha=((source>>24)*opacity+127u)/255u,destination_alpha=destination>>24;
 if(!source_alpha)return destination;
 unsigned output_alpha=source_alpha+(destination_alpha*(255u-source_alpha)+127u)/255u;
 if(!output_alpha)return 0;
 uint32_t output=(uint32_t)output_alpha<<24;
 for(unsigned shift=0;shift<24;shift+=8){
  unsigned source_channel=(source>>shift)&255u,destination_channel=(destination>>shift)&255u;
  float blend_value=native_blend_channel((float)destination_channel/255.0f,(float)source_channel/255.0f,compositing_operator);
  unsigned blend_channel=(unsigned)lrintf(fminf(1.0f,fmaxf(0.0f,blend_value))*255.0f);
  uint64_t numerator=(uint64_t)(255u-source_alpha)*destination_alpha*destination_channel
      +(uint64_t)(255u-destination_alpha)*source_alpha*source_channel
      +(uint64_t)source_alpha*destination_alpha*blend_channel;
  unsigned channel=(unsigned)((numerator+(uint64_t)output_alpha*127u)/((uint64_t)output_alpha*255u));
  if(channel>255u)channel=255u;
  output|=(uint32_t)channel<<shift;
 }
 return output;
}
static void blend(int x,int y,uint32_t argb,unsigned coverage){
 if(x<left || x>=right || y<top || y>=bottom || x<0 || y<0 || x>=(int)PAINT_WIDTH || y>=(int)PAINT_HEIGHT)return;
 if(native_display_list_rounded_clip_count)coverage=coverage*native_rounded_clip_coverage(x,y)/255u;
 uint32_t* p=pixels()+y*PAINT_WIDTH+x;*p=native_display_list_source_over(*p,argb,coverage);
}
void paint_rect(float x,float y,float w,float h,uint32_t c){
 if(!isfinite(x)||!isfinite(y)||!isfinite(w)||!isfinite(h)||w<0||h<0||fabsf(x)>100000||fabsf(y)>100000||w>100000||h>100000)return;
 int x0=fmaxf(left,floorf(x*PAINT_SCALE)),y0=fmaxf(top,floorf(y*PAINT_SCALE));
 int x1=fminf(right,ceilf((x+w)*PAINT_SCALE)),y1=fminf(bottom,ceilf((y+h)*PAINT_SCALE));
 for(int py=y0;py<y1;++py)for(int px=x0;px<x1;++px)blend(px,py,c,255);
}
void paint_glyph(float x,float baseline,float size,unsigned id,uint32_t c,unsigned weight,const uint8_t* web_font_data,uint32_t web_font_size){
 if(!isfinite(x)||!isfinite(baseline)||!isfinite(size)||size<4||size>96||fabsf(x)>100000||fabsf(baseline)>100000)return;
 ++raster_work.glyph_calls;
 unsigned face=weight;
 static const unsigned char* const face_data[8]={native_roboto_start,native_roboto_bold_start,native_roboto_italic_start,native_roboto_bold_italic_start,native_source_code_pro_start,native_source_code_pro_bold_start,native_source_code_pro_italic_start,native_source_code_pro_bold_italic_start};
 stbtt_fontinfo* font=NULL;
 if(face<8){if(!font_ready[face]){if(!stbtt_InitFont(&fonts[face],face_data[face],0))abort();font_ready[face]=1;}font=&fonts[face];}
 else if(face<NATIVE_WEB_FONT_BASE+NATIVE_WEB_FONT_COUNT){unsigned slot=face-NATIVE_WEB_FONT_BASE;if(web_font_data&&!native_register_web_font(face,web_font_data,web_font_size))return;if(!native_web_font_data[slot])return;if(!native_web_font_ready[slot]){if(!stbtt_InitFont(&native_web_fonts[slot],native_web_font_data[slot],0))return;native_web_font_ready[slot]=1;}font=&native_web_fonts[slot];}
 if(!font)return;
 if(id>=(unsigned)font->numGlyphs)abort();
 int px=(int)floorf(x*PAINT_SCALE),py=(int)floorf(baseline*PAINT_SCALE),sz=(int)roundf(size*PAINT_SCALE);
 int phase=(int)floorf((x*PAINT_SCALE-px)*4);struct cache* g=0;
 float scale=stbtt_ScaleForMappingEmToPixels(font,sz);
 int bx0,by0,bx1,by1;
 stbtt_GetGlyphBitmapBoxSubpixel(font,id,scale,scale,phase/4.f,0,&bx0,&by0,&bx1,&by1);
 if(bx1-bx0<0||by1-by0<0||bx1-bx0>512||by1-by0>512)abort();
 if(px+bx1<=left||px+bx0>=right||py+by1<=top||py+by0>=bottom||bx1==bx0||by1==by0){++raster_work.glyph_culled;return;}
 for(unsigned i=0;i<256;++i)if(cache[i].data && cache[i].id==id && cache[i].weight==face && cache[i].size==sz && cache[i].phase==phase){g=&cache[i];break;}
 if(!g){g=&cache[next++%256];free(g->data);memset(g,0,sizeof(*g));g->id=id;g->weight=face;g->size=sz;g->phase=phase;
  ++raster_work.bitmap_requests;
  g->data=stbtt_GetGlyphBitmapSubpixel(font,scale,scale,phase/4.f,0,id,&g->w,&g->h,&g->x,&g->y);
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
void paint_alpha_mask(float x,float y,float w,float h,uint32_t color,uint32_t const* image,unsigned iw,unsigned ih)
{
 if (!image || !iw || !ih || iw>512 || ih>512 || (size_t)iw*ih>65536
     || !isfinite(x) || !isfinite(y) || !isfinite(w) || !isfinite(h)
     || fabsf(x)>100000 || fabsf(y)>100000 || w<=0 || h<=0 || w>100000 || h>100000)
  return;
 int x0=fmaxf(left,floorf(x*PAINT_SCALE)), y0=fmaxf(top,floorf(y*PAINT_SCALE));
 int x1=fminf(right,ceilf((x+w)*PAINT_SCALE)), y1=fminf(bottom,ceilf((y+h)*PAINT_SCALE));
 for (int py=y0;py<y1;++py) for (int px=x0;px<x1;++px) {
  float u=((px+.5f)/PAINT_SCALE-x)/w, v=((py+.5f)/PAINT_SCALE-y)/h;
  unsigned ix=u<=0?0:u>=1?iw-1:(unsigned)(u*iw);
  unsigned iy=v<=0?0:v>=1?ih-1:(unsigned)(v*ih);
  blend(px,py,color,image[(size_t)iy*iw+ix]>>24);
 }
}
void paint_rgba_repeated(float x,float y,float w,float h,uint32_t const* image,unsigned iw,unsigned ih,unsigned repeat_x,unsigned repeat_y){
 if(!image||!iw||!ih||iw>512||ih>512||(size_t)iw*ih>65536||!isfinite(x)||!isfinite(y)||!isfinite(w)||!isfinite(h)||w<=0||h<=0||fabsf(x)>100000||fabsf(y)>100000||w>100000||h>100000)return;
 for(int py=top;py<bottom;++py)for(int px=left;px<right;++px){
  float u=((px+.5f)/PAINT_SCALE-x)/w,v=((py+.5f)/PAINT_SCALE-y)/h;
  if(repeat_x)u-=floorf(u);else if(u<0||u>=1)continue;
  if(repeat_y)v-=floorf(v);else if(v<0||v>=1)continue;
  int ix=(int)(u*iw),iy=(int)(v*ih);if(ix<0||ix>=(int)iw||iy<0||iy>=(int)ih)continue;
  blend(px,py,image[(size_t)iy*iw+ix],255);
 }
}
void paint_begin(void){struct paint_frame* f=(void*)paint_frame;uint32_t rev=__atomic_load_n(&f->revision,__ATOMIC_RELAXED);__atomic_store_n(&f->revision,rev+1,__ATOMIC_RELEASE);f->width=PAINT_WIDTH;f->height=PAINT_HEIGHT;f->stride=PAINT_WIDTH*4;paint_clip(0,0,PAINT_WIDTH,PAINT_HEIGHT);}
static unsigned finish_paint(unsigned mobile_rows){
 struct paint_frame* f=(void*)paint_frame;uint32_t rev=__atomic_load_n(&f->revision,__ATOMIC_RELAXED);
 __atomic_store_n(&f->revision,rev+1,__ATOMIC_RELEASE);
#ifdef LADYBIRD_DESKTOP_WINDOW
 static unsigned desktop_publish_logs;
 if(!display_mode_ready()){
  if(desktop_publish_logs++<8)microkit_dbg_puts("BROWSER|FRAME-DEFER|display-mode-not-ready\n");
  return rev+1;
 }
 if(browser_window_frame<=1){
  if(desktop_publish_logs++<8)microkit_dbg_puts("BROWSER|FRAME-DEFER|window-frame-not-ready\n");
  return rev+1;
 }
 unsigned height=desktop_surface_height();
 if(!height){
  if(desktop_publish_logs++<8)microkit_dbg_puts("BROWSER|FRAME-DEFER|zero-height\n");
  return rev+1;
 }
 if(!ladybird_publish_rgb888((const struct ladybird_argb_frame*)f,sizeof(*f),
       (struct ladybird_rgb_frame*)browser_window_frame,0x400000u,1120u,height)){
  if(desktop_publish_logs++<8)microkit_dbg_puts("BROWSER|FRAME-REJECT|rgb-publish\n");
  return rev+1;
 }
 if(desktop_publish_logs++<2)microkit_dbg_puts("BROWSER|FRAME-PUBLISHED|rgb888\n");
 microkit_notify(0);
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
 if(!mobile_active)return rev+1;
 if(!ladybird_publish_mobile_rgb888_rows((const struct ladybird_mobile_argb_frame*)f,sizeof(*f),
       (struct ladybird_mobile_rgb_frame*)mobile_browser_frame,0x800000u,mobile_height*3u,mobile_rows))return rev+1;
 static unsigned mobile_publish_probe_logs;
 if(mobile_publish_probe_logs++<8){struct ladybird_mobile_rgb_frame const* output=(const struct ladybird_mobile_rgb_frame*)mobile_browser_frame;unsigned const probes[][2]={{108,330},{612,330},{63,510},{357,510}};microkit_dbg_puts("PAINT|MOBILE-PUBLISH-PROBE");for(unsigned i=0;i<4;++i){unsigned x=probes[i][0],y=probes[i][1];size_t pixel=(size_t)y*output->width+x;microkit_dbg_puts("|");mobile_debug_hex(x);microkit_dbg_puts(",");mobile_debug_hex(y);microkit_dbg_puts("=");mobile_debug_hex((uint32_t)output->pixels[pixel*3]<<16|(uint32_t)output->pixels[pixel*3+1]<<8|output->pixels[pixel*3+2]);}microkit_dbg_puts("\n");}
 mobile_publish_state();microkit_notify(0);
#endif
 return rev+1;
}
unsigned paint_end(void){
#ifdef LADYBIRD_MOBILE_WINDOW
 return finish_paint(mobile_height*3u);
#else
 return finish_paint(0);
#endif
}
#ifdef LADYBIRD_MOBILE_WINDOW
unsigned paint_end_mobile_toolbar(unsigned rows){return finish_paint(rows);}
#endif
uint64_t paint_hash(void){uint64_t hash=1469598103934665603ULL;for(unsigned i=0;i<PAINT_WIDTH*PAINT_HEIGHT;++i){hash^=pixels()[i];hash*=1099511628211ULL;}return hash;}
unsigned paint_present(void){
#ifdef LADYBIRD_DESKTOP_WINDOW
 return 0;
#elif defined(LADYBIRD_MOBILE_WINDOW)
 return 0;
#else
 return microkit_msginfo_get_label(microkit_ppcall(0,microkit_msginfo_new(0,0)));
#endif
}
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
microkit_msginfo protected(microkit_channel channel,microkit_msginfo info){
 if(channel!=1 || microkit_msginfo_get_label(info)!=0x494e || microkit_msginfo_get_count(info)!=4)return microkit_msginfo_new(1,0);
 unsigned kind=microkit_mr_get(0);int a=(int32_t)microkit_mr_get(1),b=(int32_t)microkit_mr_get(2),flags=(int32_t)microkit_mr_get(3);
 if(kind<1||kind>5)return microkit_msginfo_new(1,0);
 if((kind==1&&(a<0||a>=1600||b<0||b>=1000))||(kind==2&&(a<0||a>1))||(kind==3&&(a<0||a>255||b<0||b>2||flags<0||flags>7))||(kind==4&&(a<-120||a>120||b<0||b>=1600||flags<0||flags>=1000)))return microkit_msginfo_new(1,0);
 native_browser_event(kind,a,b,flags);
 return microkit_msginfo_new(0,0);
}

extern void native_browser_pump(void);
void notified(microkit_channel channel){
#ifdef LADYBIRD_DESKTOP_WINDOW
 if(desktop_mode_changed())native_browser_desktop_resize();
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
 static unsigned mobile_notify_count;
 static unsigned mobile_late_wake_probe;
 if(mobile_notify_count++<64||channel==1){microkit_dbg_puts("BROWSER|NOTIFY|channel=");mobile_debug_hex(channel);microkit_dbg_puts("\n");}
 if(mobile_notify_count>64&&(channel==1||channel==2)&&mobile_late_wake_probe++<80){
  uint32_t *queue=(void*)mobile_browser_input;
  microkit_dbg_puts("BROWSER|WAKE-QUEUE|channel=");mobile_debug_hex(channel);
  microkit_dbg_puts("|head=");mobile_debug_hex(__atomic_load_n(queue+2,__ATOMIC_ACQUIRE));
  microkit_dbg_puts("|tail=");mobile_debug_hex(mobile_input_tail);microkit_dbg_puts("\n");
 }
 // Notifications can coalesce across the UI, timer, and worker channels.
 // Consume the shared input ring on every browser wake before handling it.
 if(mobile_input_pending())mobile_input_poll();
#endif
#ifdef LADYBIRD_DESKTOP_WINDOW
 // The manager's notification can coalesce with a frame or timer wake.
 // Drain the shared ring on every browser wake, as the mobile adapter does.
 if(desktop_input_pending())desktop_input_poll();
#endif
#ifdef LADYBIRD_MOBILE_WINDOW
 if(channel==1)mobile_input_poll();
#endif
 if(channel==2){
#ifdef LADYBIRD_MOBILE_WINDOW
  // Input notifications can coalesce while the UI is publishing full frames.
  // Drain any records at the next browser tick as a bounded-latency fallback.
  if(mobile_input_pending())mobile_input_poll();
  if(mobile_active)native_browser_frame();
#else
  native_browser_frame();
#endif
  return;
 }
 if(channel==3)native_browser_pump();
}

void https_notify(void){microkit_notify(3);}
