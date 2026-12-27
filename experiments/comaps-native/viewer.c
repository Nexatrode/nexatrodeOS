/* SPDX-License-Identifier: Apache-2.0
 * Diskless CoMaps-data bring-up viewer. All pixels and input run in the guest.
 * No CoMaps Drape renderer, routing, search, location or host map service.
 */
#include <microkit.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <errno.h>
#include <math.h>
#include "mwm.h"
#include "raster.h"
#include "styles.h"
#include "../../tests/input/input_handoff.h"
#include "../../tests/input/slint_frame.h"
#define STB_TRUETYPE_IMPLEMENTATION
#include "stb_truetype.h"
#include "labels.h"
#include "interaction.h"
#include "search.h"
static void search_run(void);
static const char *search_name(unsigned);
static unsigned search_kind(unsigned);
#ifdef MAP_STORAGE
#include "storage_format.h"
#include "regions_generated.h"
#include "spatial.h"
#ifdef MAP_IMPORT
#include "import_format.h"
#ifdef MAP_FILES
#include "../files-picker/protocol.h"
uintptr_t files_request,files_state;
static uint64_t files_open_serial;
static void files_poll(void);
#endif
#define REGION_STEP 40u
#define REGION_NAME_Y 17
#define REGION_FONT 16
#define REGION_INFO_Y 33
static struct map_local_region import_regions[4];
#ifdef MAP_LARGE_IMPORT
#include "paged_view.h"
#include "address_search.h"
#include "walk.h"
static struct walk_result route_display;
static struct walk_point route_ends[2];
static bool route_open,route_busy,route_step_pending;
static unsigned route_have,route_pick;
static uint64_t route_revision,route_elapsed,route_draw_at;
static unsigned route_step=UINT32_MAX,route_offset;
static bool route_steps,route_chooser,route_map_changed;
static unsigned route_endpoint_target;
static void route_endpoint_named(unsigned,struct walk_point,const char*),route_restore_walk(void);
static void private_walk_draw(void),private_walk_choose(unsigned),private_walk_save(void);
static bool private_walk_button(void);
static char route_labels[2][WALK_NAME];
static void route_cancel(bool),route_poll(void),route_reply(void);
static bool route_button(unsigned);
static void route_draw_panel(void),route_draw_path(void);
static struct map_address_results address_hits;
static struct map_address_entry address_selection;
static bool address_selected,address_loading,address_marker_pending,address_failed,address_query_pending;
static uint64_t address_query_revision,address_latency,address_pages;
static unsigned address_pending_command,address_pending_region;
static void address_poll(void);
static void search_run(void);
static const char *search_name(unsigned);
static unsigned search_kind(unsigned);
#else
static bool region_spatial(unsigned r){return r==2;}
#endif
static struct map_local_pack import_preview;
static unsigned import_state;
static void import_request(unsigned),import_metadata(void),import_reply(void);
static bool import_busy(void){return import_state==1||import_state==3||import_state==4||import_state==8;}
#endif
#ifndef MAP_IMPORT
static bool region_spatial(unsigned r){return r==2;}
#endif
#ifndef REGION_STEP
#define REGION_STEP 48u
#define REGION_NAME_Y 20
#define REGION_FONT 18
#define REGION_INFO_Y 38
#endif
uintptr_t map_store_control,map_store_bytes;
static unsigned loaded_region=MAP_REGION_COUNT,requested_region,storage_state=1,storage_error;
static uint64_t storage_sequence,storage_generation;
static bool region_picker,load_cancelled,spatial_loading,spatial_refresh,load_detail;
static unsigned spatial_queue[MAP_PAGE_COUNT],spatial_count,spatial_next;
static double spatial_view[4],loaded_view[4];
static unsigned loaded_lod;
static struct map_search_entry region_names[MAP_SEARCH_CATALOGUE_MAX];
static unsigned region_name_count;
static bool region_names_ready,search_jump;
static struct {char name[96];float x,y;unsigned geometry;bool valid;} spatial_selection;
static struct map_io_times load_io;
static uint64_t load_started,load_read_us,load_hash_us,load_decode_us,load_bytes,load_finished,load_progress_draw;
static void spatial_begin(bool),spatial_maybe(void),spatial_reply(void),storage_cancel(void);
static bool recovering=true;
static struct offline_map maps[2],*current_map=&maps[0],*candidate=&maps[1];
#define map (*current_map)
static void storage_request(unsigned,unsigned);
static void storage_reply(void);
#else
static struct offline_map map;
#endif
#ifdef MAP_MOBILE
static unsigned map_height=720;
static bool active;
#define W 360
#define H map_height
#define TOP 64
#define BOTTOM (H-52)
#define BUTTON_LEFT (W-166)
#define BUTTON_STEP 54
#define BUTTON_WIDTH 46
#define SCALE 3
#elif defined(MAP_DESKTOP)
#include "../desktop-gpu/display_protocol.h"
uintptr_t desktop_display_mode;
static unsigned map_height=520;
static bool active;
#define W 560
#define H map_height
#define TOP 64
#define BOTTOM (H-36)
#define BUTTON_LEFT (W-166)
#define BUTTON_STEP 54
#define BUTTON_WIDTH 46
#else
static bool active=true;
#define W 1280
#define H 800
#define TOP 92
#define BOTTOM 756
#define BUTTON_LEFT 1000
#define BUTTON_STEP 85
#define BUTTON_WIDTH 70
#endif
#ifndef SCALE
#define SCALE 2
#endif
uintptr_t map_frame, map_heap, input_handoff, ui_focus, ui_pointer;
extern const unsigned char map_blob[], map_blob_end[], map_font[];
static unsigned char *pixels;
static stbtt_fontinfo font;
static uint32_t input_tail,dropped,frames;
static int mx,my;
static bool held,changed;
static struct map_gesture gesture;
static struct map_labels last_layout;
static unsigned label_features[MAP_MAX_LABELS],selected_feature;
static uint64_t selection_revision;
static char selection_title[100];
static struct map_search search;
#include "private_state.h"
static bool search_open,search_keyboard,search_shift,search_ctrl;
static int search_pressed=-1,search_scroll;
#ifdef MAP_MOBILE
uintptr_t maps_ui_state;
#endif
static void publish_search_state(void){
#ifdef MAP_MOBILE
    uint32_t *p=(void*)maps_ui_state;uint32_t rev=__atomic_load_n(p,__ATOMIC_RELAXED);
    __atomic_store_n(p,rev+1,__ATOMIC_RELEASE);atomic_thread_fence(memory_order_seq_cst);
    p[1]=active&&((search_open&&search_keyboard)||private_keyboard());p[2]=search_open||private_keyboard();p[3]=private_keyboard();
    __atomic_store_n(p,rev+2,__ATOMIC_RELEASE);
#endif
}
static double cx,cy,units,initial_units;
static unsigned zoom_level;
#ifdef MAP_PROFILE
uintptr_t map_observation;
static uint64_t input_events,input_at;
static void profile(uint64_t start,uint64_t *phases,uint64_t rendered,uint64_t notified) {
    _Atomic uint64_t *p=(void*)map_observation;
    uint64_t revision=atomic_load_explicit(p,memory_order_relaxed);
    atomic_store_explicit(p,revision+1,memory_order_release);atomic_thread_fence(memory_order_seq_cst);
    p[1]=0x4e584d4150303031ULL;p[2]=input_events;p[3]=frames;p[4]=active;
    p[5]=(uint64_t)(int64_t)(cx*1e9);p[6]=(uint64_t)(int64_t)(cy*1e9);p[7]=(uint64_t)(units*1e12);p[8]=zoom_level;
    p[9]=H;p[10]=last_layout.count;
#ifdef MAP_STORAGE
    p[11]=loaded_region<MAP_REGION_COUNT?loaded_region+1:0;p[12]=requested_region+1;
    p[13]=storage_state;p[14]=storage_error;p[15]=storage_generation;
#ifdef MAP_IMPORT
    struct map_store_page *ip=(void*)map_store_control;
    #ifdef MAP_FILES
    struct files_state *fp=(void*)files_state;p[976]=fp->open;p[977]=fp->status;p[978]=fp->serial;p[979]=fp->reads;p[980]=fp->denied;
#endif
    #ifdef MAP_LARGE_IMPORT
    p[984]=ip->peak_buffered;p[985]=MAP_FILE_LIMIT;p[986]=sizeof(maps);p[987]=sizeof(region_names);memcpy((void*)(p+988),&ip->import_times,sizeof(ip->import_times));
    _Static_assert(988*8+sizeof(ip->import_times)<=8192,"bounded import timing observations");
#endif
    p[960]=0x4e584d494d503031ULL;p[961]=import_state;p[962]=ip->import_phase;p[963]=ip->catalog_generation;p[968]=0;
    for(unsigned i=0;i<4;i++){p[964+i]=import_regions[i].version;if(import_regions[i].present)p[968]|=1u<<i;}
    p[969]=import_preview.region;p[970]=import_preview.version;p[971]=ip->progress;
#endif
    p[880]=region_picker;p[881]=spatial_loading;p[882]=spatial_next;p[883]=spatial_count;
    p[884]=map.feature_count;p[885]=map.point_count;p[886]=load_read_us;p[887]=load_hash_us;p[888]=load_decode_us;
    p[889]=load_finished;p[890]=load_bytes;p[891]=loaded_lod;p[892]=load_cancelled;
    p[893]=region_names_ready;p[894]=region_name_count;
#ifdef MAP_LARGE_IMPORT
 p[1004]=viewer_addresses;p[1005]=address_loading||address_query_pending;p[1006]=address_pages;p[1007]=address_latency;p[1008]=sizeof(struct map_address_header)+MAP_ADDRESS_PAGE+sizeof(address_hits);p[1009]=address_query_revision;p[1010]=address_selected;
 p[1011]=0x4e5857414c4b3031ULL;p[1012]=viewer_routing;p[1013]=route_open;p[1014]=route_pick;p[1015]=route_have;p[1016]=route_busy||route_step_pending;p[1017]=route_display.status;p[1018]=route_display.count;p[1019]=route_display.cm;p[1020]=route_display.visited;p[1021]=route_elapsed;p[1022]=route_revision;p[1023]=route_display.total;
 for(unsigned i=0;i<2;i++){p[680+i*2]=(int64_t)(route_ends[i].x*1e9);p[681+i*2]=(int64_t)(route_ends[i].y*1e9);}p[684]=route_display.snap_start_cm;p[685]=route_display.snap_end_cm;p[686]=sizeof(struct walk_job)+WALK_BYTES;
 p[687]=route_display.steps;p[688]=route_step<route_display.steps?route_step+1:0;p[689]=route_steps;p[690]=route_offset;p[691]=174;
 memcpy((void*)(p+858),route_labels,sizeof(route_labels));memset((void*)(p+696),0,WALK_NAME);
 p[692]=p[693]=p[694]=p[695]=0;if(route_step<route_display.steps){const struct walk_direction*d=&route_display.directions[route_step];p[692]=d->kind;p[693]=d->cm;p[694]=d->first;p[695]=d->last;memcpy((void*)(p+696),d->name,WALK_NAME);}
 p[874]=viewer_routing_paged;p[875]=ip->route_reads;p[876]=ip->route_evictions;p[877]=ip->route_cache_bytes;p[878]=ip->route_phase;p[879]=ip->route_memory;
#endif
    _Static_assert(901*sizeof(uint64_t)+sizeof(load_io)<=8192,"bounded disk timing summary");
    p[900]=0x4e584d494f303031ULL;memcpy((void*)(p+901),&load_io,sizeof(load_io));
#endif
    _Static_assert(464*8+MAP_MAX_LABELS*4*4<=4096,"bounded label rectangles after timing history");
    uint32_t *rect=(void*)(p+464);
    for(unsigned i=0;i<last_layout.count;++i){struct map_label_rect r=last_layout.rect[i];rect[i*4]=r.left;rect[i*4+1]=r.top;rect[i*4+2]=r.right;rect[i*4+3]=r.bottom;}
    _Static_assert((536+MAP_MAX_LABELS*6)*8<=8192,"bounded public selection metadata");
    p[512]=0x4e584d4445543031ULL;p[513]=selected_feature;p[514]=selection_revision;
    p[515]=held;p[516]=gesture.dragging;p[517]=last_layout.count;p[518]=BOTTOM-94;p[519]=active;
    memset((void*)(p+520),0,96);
    if(selected_feature&&selected_feature<=map.feature_count)memcpy((void*)(p+520),map.features[selected_feature-1].name,96);
    for(unsigned i=0;i<last_layout.count;i++){
        struct map_label_rect r=last_layout.rect[i];unsigned n=536+i*6;
        p[n]=label_features[i]+1;p[n+1]=r.left;p[n+2]=r.top;p[n+3]=r.right;p[n+4]=r.bottom;
        p[n+5]=map.features[label_features[i]].geometry;
    }
    _Static_assert(720+MAP_SEARCH_RESULTS*16<=1024,"bounded public search observations");
    p[704]=0x4e584d5345413031ULL;p[705]=search_open;p[706]=search_keyboard;p[707]=search.count;
    p[708]=search.cursor;p[709]=search.offset;p[710]=search.indexed;p[711]=search.more;
    memset((void*)(p+712),0,56);memcpy((void*)(p+712),search.query,sizeof(search.query));
    for(unsigned i=0;i<search.count;i++){
        unsigned n=720+i*16,id=search.result[i];
        p[n]=id+1;p[n+1]=search_kind(id);p[n+2]=search.rank[i];memcpy((void*)(p+n+3),search_name(id),96);
    }
#ifdef MAP_PRIVATE
    p[848]=0x4e584d5052495631ULL;p[849]=private_mode;p[850]=mp_opened();p[851]=places.count;p[852]=private_busy;p[853]=private_generation;
    unsigned cleared=1;const uint8_t *pv=(void*)&private_data;for(unsigned i=0;i<sizeof(private_data);i++)if(pv[i])cleared=0;
    for(unsigned i=0;i<sizeof(private_password);i++)if(private_password[i]||private_confirm[i])cleared=0;
#ifdef MAP_LARGE_IMPORT
    for(unsigned i=0;i<sizeof(private_walk_pending);i++)if(((uint8_t*)&private_walk_pending)[i])cleared=0;
    p[952]=walks.count;p[953]=route_endpoint_target;p[954]=route_chooser;p[955]=route_map_changed;p[956]=private_walk_target;p[957]=private_walk_naming;p[958]=loaded_region<MAP_REGION_COUNT?import_regions[loaded_region].version:0;
#endif
    p[854]=cleared&&mp_cleared();p[855]=private_viewed;p[856]=private_ready;
#ifdef MAP_SESSION_PRIVATE
    p[857]=private_session_epoch;
#endif
#endif
    if(start){unsigned slot=frames%32;uint64_t data[14]={frames,input_events,input_at,start,phases[0],phases[1],phases[2],rendered,notified,zoom_level,(uint64_t)(int64_t)(cx*1e9),(uint64_t)(int64_t)(cy*1e9),(uint64_t)(units*1e12),0};
        for(unsigned i=0;i<14;i++)p[16+slot*14+i]=data[i];}
    atomic_store_explicit(p,revision+2,memory_order_release);
}
#endif
static size_t heap_used;
struct glyph { int code,size,w,h,x,y;unsigned char *alpha; };
static struct glyph glyphs[256];static unsigned next_glyph;
void *sbrk(ptrdiff_t amount) {
    if(amount<0||(size_t)amount>16*1024*1024-heap_used){errno=ENOMEM;return (void*)-1;}
    void *p=(void*)(map_heap+heap_used);heap_used+=amount;return p;
}
static int serial_put(char c,FILE *f){(void)f;microkit_dbg_putc(c);return 0;}
static int serial_get(FILE *f){(void)f;return _FDEV_EOF;}
static FILE console=FDEV_SETUP_STREAM(serial_put,serial_get,NULL,_FDEV_SETUP_RW);
FILE *const stdin=&console,*const stdout=&console,*const stderr=&console;
void _exit(int code){printf("COMAPS|FAIL|exit=%d\n",code);__builtin_trap();}
static uint64_t us(void){uint64_t t,f;__asm__ volatile("mrs %0,cntpct_el0":"=r"(t));__asm__ volatile("mrs %0,cntfrq_el0":"=r"(f));return t/f*1000000+(t%f)*1000000/f;}
static void pixel(int x,int y,uint32_t colour,unsigned alpha) {
    if(x<0||y<0||x>=W*SCALE||y>=H*SCALE)return;
    unsigned char *p=pixels+((size_t)y*W*SCALE+x)*3;
    for(unsigned i=0;i<3;i++)p[i]=(p[i]*(255-alpha)+((colour>>(16-8*i))&255)*alpha+127)/255;
}
static void fill(int x,int y,int width,int height,uint32_t colour) {
    map_fill_rgb(pixels,W*SCALE,H*SCALE,x*SCALE,y*SCALE,(x+width)*SCALE,(y+height)*SCALE,colour);
}
static int text(int x,int y,int size,uint32_t colour,const char *s) {
    float pen=x*SCALE,scale=stbtt_ScaleForPixelHeight(&font,size*SCALE);
    while(*s) {
        unsigned cp=map_codepoint(&s);
        struct glyph *g=NULL;
        for(unsigned i=0;i<256;i++)if(glyphs[i].code==(int)cp&&glyphs[i].size==size){g=&glyphs[i];break;}
        if(!g){g=&glyphs[next_glyph++%256];free(g->alpha);g->code=cp;g->size=size;
            g->alpha=stbtt_GetCodepointBitmap(&font,scale,scale,cp,&g->w,&g->h,&g->x,&g->y);}
        if(g->alpha)for(int yy=0;yy<g->h;yy++)for(int xx=0;xx<g->w;xx++)pixel((int)pen+g->x+xx,y*SCALE+g->y+yy,colour,g->alpha[yy*g->w+xx]);
        int advance,bearing;stbtt_GetCodepointHMetrics(&font,cp,&advance,&bearing);pen+=advance*scale;
    }
    return (int)(pen/SCALE)-x;
}
static void selection_clear(void){
#ifdef MAP_LARGE_IMPORT
 address_selected=false;
#endif
 if(selected_feature){selected_feature=0;selection_revision++;changed=true;}}
static void selection_set(unsigned feature) {
    if(feature>=map.feature_count||!map.features[feature].name[0])return;
    #ifdef MAP_LARGE_IMPORT
    address_selected=false;
    route_open=route_steps=false;
#endif
    selected_feature=feature+1;selection_revision++;changed=true;
    const char *name=map.features[feature].name;size_t keep=strlen(name);bool ellipsis=false;
    for(;;){
        snprintf(selection_title,sizeof(selection_title),"%.*s%s",(int)keep,name,ellipsis?"…":"");
        struct map_label_rect bounds;
        if(!map_text_bounds(&font,19*SCALE,selection_title,&bounds)||bounds.right-bounds.left<=(W-84)*SCALE||!keep)break;
        keep--;while(keep&&((unsigned char)name[keep]&192)==128)keep--;ellipsis=true;
    }
}
static void select_at(int x,int y) {
    for(unsigned i=0;i<last_layout.count;i++){
        struct map_label_rect r=last_layout.rect[i];
        if(x*SCALE>=r.left&&x*SCALE<r.right&&y*SCALE>=r.top&&y*SCALE<r.bottom){selection_set(label_features[i]);return;}
    }
#ifdef MAP_MOBILE
    /* Exact label hits win. Nearby touch misses get at least a 44-pixel target;
     * overlapping enlarged targets choose the nearest label center. */
    int best=-1;int64_t distance=INT64_MAX;
    for(unsigned i=0;i<last_layout.count;i++){
        struct map_label_rect r=last_layout.rect[i];int px=(r.left+r.right)/2,py=(r.top+r.bottom)/2;
        int width=r.right-r.left,height=r.bottom-r.top;if(width<44*SCALE)width=44*SCALE;if(height<44*SCALE)height=44*SCALE;
        int64_t dx=x*SCALE-px,dy=y*SCALE-py;
        if(dx>=-width/2&&dx<=width/2&&dy>=-height/2&&dy<=height/2&&dx*dx+dy*dy<distance){distance=dx*dx+dy*dy;best=(int)i;}
    }
    if(best>=0){selection_set(label_features[best]);return;}
#endif
    selection_clear();
}
static double sx(double x){return W/2+(x-cx)/units;}
static double sy(double y){return (TOP+BOTTOM)/2-(y-cy)/units;}
static bool visible(struct map_feature *f){return sx(f->maxx)>=0&&sx(f->minx)<W&&sy(f->miny)>=TOP&&sy(f->maxy)<BOTTOM;}
static unsigned style(const struct map_feature *f) {
    unsigned result=0;
    for(unsigned i=0;i<f->type_count;i++) {
        unsigned t=f->types[i];unsigned s=t<sizeof(map_styles)?map_styles[t]:0;
        if(!result||s==1||s==3||s==5)result=s;
    }
    return result;
}
static const char *search_name(unsigned id){
#ifdef MAP_LARGE_IMPORT
 if(viewer_addresses&&id<address_hits.count)return address_hits.entry[id].name;
#endif
 return map_search_name(&search,&map,id);
}
static unsigned search_kind(unsigned id){
#ifdef MAP_LARGE_IMPORT
 if(viewer_addresses&&id<address_hits.count)return address_hits.entry[id].kind;
#endif
 return map_search_geometry(&search,&map,id);
}
static void search_run(void){
#ifdef MAP_LARGE_IMPORT
 if(viewer_addresses&&region_names_ready){
  address_failed=false;search.count=search.cursor=search.offset=0;search.more=false;memset(&address_hits,0,sizeof(address_hits));
  struct map_store_page*p=(void*)map_store_control;memcpy(p->query_text,search.query,49);__atomic_store_n(&p->query_revision,++address_query_revision,__ATOMIC_RELEASE);
  address_query_pending=search.query[0]&&!address_loading;address_poll();return;
 }
#endif
 map_search_run(&search,&map);
}
#ifdef MAP_LARGE_IMPORT
static void address_poll(void){
 if(!address_query_pending||address_loading||route_busy||route_step_pending||storage_state||!search_open)return;
#ifdef MAP_PRIVATE
 if(private_busy)return;
#endif
 address_query_pending=false;address_loading=true;struct map_store_page*p=(void*)map_store_control;p->command=MAP_STORE_QUERY;p->region=loaded_region;p->requested_us=us();__atomic_store_n(&p->sequence,++storage_sequence,__ATOMIC_RELEASE);microkit_notify(2);
}
#endif
static bool search_eligible(const struct map_feature *f){unsigned s=style(f);return (f->geometry==0&&s==8)||(f->geometry==1&&(s==4||s==5));}
static void search_rebuild(void){
    map_search_build(&search,&map,search_eligible);
#ifdef MAP_STORAGE
    if(region_spatial(loaded_region)&&region_names_ready){search.catalogue=region_names;search.indexed=region_name_count;
#ifdef MAP_LARGE_IMPORT
 if(viewer_addresses)search.catalogue=NULL;
#endif
 }
#endif
}
static unsigned search_rows(void){int rows=((int)BOTTOM-(TOP+82))/48;return rows<1?1:rows>MAP_SEARCH_RESULTS?MAP_SEARCH_RESULTS:(unsigned)rows;}
static void search_clamp(void){
    unsigned rows=search_rows(),max=search.count>rows?search.count-rows:0;if(search.offset>max)search.offset=max;
    if(search.cursor<search.offset)search.cursor=search.offset;
    if(search.cursor>=search.offset+rows)search.cursor=search.offset+rows-1;
}
static void search_close(void){
#ifdef MAP_LARGE_IMPORT
 route_endpoint_target=0;address_query_pending=false;if(address_loading){struct map_store_page*p=(void*)map_store_control;p->query_text[0]=0;__atomic_store_n(&p->query_revision,++address_query_revision,__ATOMIC_RELEASE);}
#endif
 search_open=search_keyboard=false;search_shift=search_ctrl=false;search_pressed=-1;held=false;map_gesture_cancel(&gesture);changed=true;}
static void search_begin(void){
    if(!map.feature_count)return;
    #ifdef MAP_LARGE_IMPORT
    if(route_busy||route_step_pending)route_cancel(false);route_open=route_steps=false;
#endif
    if(!search_open){selection_clear();search.query[0]=0;search_run();}
    search_open=search_keyboard=true;held=false;map_gesture_cancel(&gesture);search_pressed=-1;
#ifdef MAP_STORAGE
    region_picker=false;
#endif
    changed=true;
}
static void clipped_text(int x,int y,int size,uint32_t colour,const char *source,int width,bool tail){
    char display[104];size_t start=0,keep=strlen(source);bool ellipsis=false;
    for(;;){
        snprintf(display,sizeof(display),"%s%.*s%s",ellipsis&&tail?"…":"",(int)keep,source+start,ellipsis&&!tail?"…":"");
        struct map_label_rect r;
        if(!map_text_bounds(&font,size*SCALE,display,&r)||r.right-r.left<=width*SCALE||!keep)break;
        if(tail){start++;while(source[start]&&((unsigned char)source[start]&192)==128)start++;keep=strlen(source+start);}
        else {keep--;while(keep&&((unsigned char)source[keep]&192)==128)keep--;}
        ellipsis=true;
    }
    text(x,y,size,colour,display);
}
static void draw_search(void){
    fill(0,TOP,W,BOTTOM-TOP,0x071521);fill(8,TOP+8,W-64,42,0x123143);fill(8,TOP+48,W-64,2,0x34cddd);
    clipped_text(16,TOP+35,17,search.query[0]?0xe9f7fb:0x91b5c5,search.query[0]?search.query:"Address, place or category",W-86,true);
    fill(W-48,TOP+8,40,42,0x183c4a);text(W-38,TOP+37,25,0x92e3e0,"×");
    const char *scope="Search this region offline";
#ifdef MAP_LARGE_IMPORT
    if(route_endpoint_target)scope=route_endpoint_target==1?"Choose walking start · offline search":"Choose walking destination · offline search";
#endif
#ifdef MAP_STORAGE
    if(region_spatial(loaded_region))scope="Search whole region offline";
#endif
    const char *status=!search.query[0]?scope:!search.count?"No matches in this region":search.more?"First 8 matches · choose a result":"Choose a result";
    #ifdef MAP_LARGE_IMPORT
 if(viewer_addresses)status=address_failed?"Search index damaged · reinstall region":(address_loading||address_query_pending)?"Searching offline…":!search.query[0]?"Offline addresses and places":!search.count?"No matches in this region":search.more?"Top 8 matches · refine your search":"Choose a result";
#endif
    text(12,TOP+71,13,0x91b5c5,status);search_clamp();
    for(unsigned row=0;row<search_rows()&&row+search.offset<search.count;row++){
        unsigned i=row+search.offset,id=search.result[i];int y=TOP+82+row*48;
        fill(8,y,W-16,44,i==search.cursor?0x183c4a:0x102433);
        clipped_text(18,y+22,18,0xe9f7fb,search_name(id),W-44,false);
#ifdef MAP_LARGE_IMPORT
        if(viewer_addresses){const struct map_address_entry*e=&address_hits.entry[id];char subtitle[132];snprintf(subtitle,sizeof(subtitle),"%s%s%s",e->category,e->address[0]?" · ":"",e->address);clipped_text(18,y+39,12,0x91b5c5,subtitle,W-44,false);}else
#endif
        text(18,y+39,12,0x91b5c5,search_kind(id)==0?"Place":"Road");
    }
    if(search.count>search_rows()){
        int track=BOTTOM-(TOP+82)-6,thumb=track*search_rows()/search.count;
        fill(W-5,TOP+82,2,track,0x183c4a);fill(W-5,TOP+82+track*search.offset/search.count,2,thumb,0x34cddd);
    }
}
/* Clip in double precision before converting large world coordinates to int. */
static void line(double x1,double y1,double x2,double y2,unsigned width,uint32_t colour) {
    double dx=x2-x1,dy=y2-y1,t0=0,t1=1,p[4]={-dx,dx,-dy,dy},q[4]={x1,W-x1,y1-TOP,BOTTOM-1-y1};
    for(unsigned i=0;i<4;i++) {
        if(p[i]==0){if(q[i]<0)return;continue;}
        double t=q[i]/p[i];if(p[i]<0){if(t>t1)return;if(t>t0)t0=t;}else{if(t<t0)return;if(t<t1)t1=t;}
    }
    double ax=(x1+t0*dx)*SCALE,ay=(y1+t0*dy)*SCALE;
    dx=(t1-t0)*dx*SCALE;dy=(t1-t0)*dy*SCALE;
    int steps=(int)fmax(fabs(dx),fabs(dy))+1;
    for(int i=0;i<=steps;i++) {
        int x=(int)(ax+dx*i/steps),y=(int)(ay+dy*i/steps);
        for(int yy=y-(int)width;yy<=y+(int)width;yy++)for(int xx=x-(int)width;xx<=x+(int)width;xx++)
            if(yy>=TOP*SCALE&&yy<BOTTOM*SCALE)pixel(xx,yy,colour,255);
    }
}
static void triangle(struct map_point a,struct map_point b,struct map_point c,uint32_t colour) {
    double x[3]={sx(a.x),sx(b.x),sx(c.x)},y[3]={sy(a.y),sy(b.y),sy(c.y)};
    double min=fmin(y[0],fmin(y[1],y[2])),max=fmax(y[0],fmax(y[1],y[2]));
    int begin=(int)fmax(TOP,ceil(min)),end=(int)fmin(BOTTOM-1,floor(max));
    for(int row=begin;row<=end;row++) {
        double left=W,right=0;unsigned hits=0;
        for(unsigned i=0;i<3;i++){unsigned j=(i+1)%3;
            if((y[i]<=row&&y[j]>row)||(y[j]<=row&&y[i]>row)){
                double at=x[i]+(x[j]-x[i])*(row-y[i])/(y[j]-y[i]);left=fmin(left,at);right=fmax(right,at);hits++;
            }}
        if(hits>=2){int l=(int)fmax(0,ceil(left)),r=(int)fmin(W-1,floor(right));if(r>=l)fill(l,row,r-l+1,1,colour);}
    }
}
static void reset(void) {
#ifdef MAP_PRIVATE
    private_viewed=0;
#endif
    search_close();
    selection_clear();held=false;map_gesture_cancel(&gesture);
    last_layout.count=0;
#ifdef MAP_STORAGE
    if(loaded_region<MAP_REGION_COUNT&&loaded_region!=0){cx=0;cy=0;initial_units=fmax((map.maxx-map.minx)/W,(map.maxy-map.miny)/(BOTTOM-TOP))*1.05;}
    else
#endif
    {
    cx=-5.346-map.origin_x;
    cy=38.797-map.origin_y;
    initial_units=.066/(BOTTOM-TOP);
    }
    units=initial_units;zoom_level=0;changed=true;
}
static void zoom(int direction) {
#ifdef MAP_STORAGE
    if(storage_state==2&&storage_error==MAP_STORE_CAPACITY){storage_state=0;storage_error=0;}
#endif
    if(direction>0&&zoom_level<6){units/=1.5;zoom_level++;}
    if(direction<0&&zoom_level>0){units*=1.5;zoom_level--;}
    last_layout.count=0;changed=true;
}
static void draw(void) {
    if(!changed||!active)return;changed=false;uint64_t started=us(),phases[3];
    publish_search_state();
    slint_frame_header_t *h=(void*)map_frame;
    unsigned before=atomic_load_explicit(&h->revision,memory_order_relaxed);
    atomic_store_explicit(&h->revision,before+1,memory_order_release);atomic_thread_fence(memory_order_seq_cst);
    fill(0,TOP,W,BOTTOM-TOP,0xe9e5d8);
    unsigned drawn=0,labels=0;
    if(!search_open
#ifdef MAP_PRIVATE
       &&!private_mode
#endif
    ){
    for(unsigned pass=0;pass<3;pass++) { for(unsigned i=0;i<map.feature_count;i++) {
        struct map_feature *f=&map.features[i];if(!visible(f))continue;
        unsigned s=style(f);struct map_point *p=map.points+f->first;
        if(f->geometry==2 && pass==0) {
            if(s!=1&&s!=2&&s!=9&&s!=7)continue;
            uint32_t colour=(s==1||s==7)?0x9bcbd6:s==2?0xb6d3ab:0xd4d1b8;
            for(unsigned n=0;n+2<f->count;n+=3)triangle(p[n],p[n+1],p[n+2],colour);drawn++;
        } else if(f->geometry==2&&pass==1&&s==3) {
            for(unsigned n=0;n+2<f->count;n+=3)triangle(p[n],p[n+1],p[n+2],0xb9b3ab);drawn++;
        } else if(f->geometry==1&&pass==2&&s>=4&&s<=7) {
            unsigned width=s==5?3:s==4?1:1;uint32_t colour=s==5?0xd19d62:s==4?0xffffff:s==6?0x657174:0x47889c;
            for(unsigned n=1;n<f->count;n++)line(sx(p[n-1].x),sy(p[n-1].y),sx(p[n].x),sy(p[n].y),width,colour);drawn++;
        }
    }
    phases[pass]=us();}
    /* Places precede streets. Reserve measured glyph/shadow rectangles with
     * padding, and suppress repeated names across segmented road features. */
    struct map_labels layout={0};
    for(unsigned priority=0;priority<2;++priority)for(unsigned i=0;i<map.feature_count&&layout.count<MAP_MAX_LABELS;i++) {
        struct map_feature *f=&map.features[i];unsigned s=style(f);
        if(!f->name[0]||!f->count||!visible(f)||!(priority==0?(f->geometry==0&&s==8):(f->geometry==1&&(s==4||s==5)&&zoom_level>=1)))continue;
        struct map_point p=map.points[f->first+f->count/2];int anchor_x=sx(p.x),anchor_y=sy(p.y);
        if(anchor_x<0||anchor_x>=W||anchor_y<TOP||anchor_y>=BOTTOM)continue;
        int size=s==8?21:15;struct map_label_rect glyph;
        if(!map_text_bounds(&font,size*SCALE,f->name,&glyph))continue;
        int x=anchor_x-(glyph.right+glyph.left)/(2*SCALE);
        for(unsigned attempt=0;attempt<3;++attempt){int y=anchor_y+(attempt==0?-4:attempt==1?size+8:-size-12);
            struct map_label_rect bounds={x*SCALE+glyph.left-3*SCALE,y*SCALE+glyph.top-3*SCALE,x*SCALE+glyph.right+4*SCALE,y*SCALE+glyph.bottom+4*SCALE};
            int label_bottom=selected_feature?BOTTOM-98:BOTTOM-4;
            if(!map_label_admit(&layout,f->name,bounds,(struct map_label_rect){4*SCALE,(TOP+4)*SCALE,(W-4)*SCALE,label_bottom*SCALE}))continue;
            label_features[layout.count-1]=i;
            text(x+1,y+1,size,0xffffff,f->name);text(x,y,size,0x334752,f->name);break;
        }
    }
    labels=layout.count;
    last_layout=layout;
    #ifdef MAP_LARGE_IMPORT
    if(viewer_routing)route_draw_path();
#endif
    if(selected_feature&&selected_feature<=map.feature_count
#ifdef MAP_LARGE_IMPORT
       &&!route_open
#endif
    ){
        struct map_feature *f=&map.features[selected_feature-1];struct map_point p=map.points[f->first+f->count/2];
        int x=sx(p.x),y=sy(p.y);
        if(x>=10&&x<W-10&&y>=TOP+10&&y<(int)BOTTOM-104){
            for(int yy=-9;yy<=9;yy++)for(int xx=-9;xx<=9;xx++)if(xx*xx+yy*yy<=81)fill(x+xx,y+yy,1,1,xx*xx+yy*yy>36?0xffffff:0x19bfd1);
        }
        int top=BOTTOM-94;fill(6,top,W-12,88,0x102c3a);fill(6,top,W-12,2,0x34cddd);
        text(18,top+27,19,0xe9f7fb,selection_title);text(W-40,top+29,26,0x92e3e0,"×");
        unsigned s=style(f);
#ifdef MAP_LARGE_IMPORT
        if(address_selected){clipped_text(18,top+49,14,0x91b5c5,address_selection.category,W-28,false);clipped_text(18,top+72,13,0x91b5c5,address_selection.address[0]?address_selection.address:"Offline map point",W-28,false);}else {
#endif
        text(18,top+49,14,0x91b5c5,s==8?"Place · offline map":s==4||s==5?"Road · offline map":"Offline map feature");
        double lon=map.origin_x+p.x,lat=atan(sinh((map.origin_y+p.y)*3.141592653589793/180))*180/3.141592653589793;
        char coordinates[80];snprintf(coordinates,sizeof(coordinates),"Map point: %.5f, %.5f",lat,lon);text(18,top+72,13,0x91b5c5,coordinates);
#ifdef MAP_LARGE_IMPORT
        }
#endif
    }
    }else{last_layout.count=0;phases[0]=phases[1]=phases[2]=us();
#ifdef MAP_PRIVATE
        if(private_mode)private_draw();else
#endif
        draw_search();}
#ifdef MAP_PRIVATE
    if(!private_mode&&!search_open)private_card();
#ifdef MAP_LARGE_IMPORT
    if(route_open&&!private_mode&&!search_open&&!region_picker)route_draw_panel();
#endif
#endif
    fill(0,0,W,TOP,0x0b202d);
#if defined(MAP_DESKTOP) || defined(MAP_MOBILE)
#ifdef MAP_STORAGE
    text(12,27,20,0xe9f7fb,map_regions[loaded_region<MAP_REGION_COUNT?loaded_region:requested_region].name);
    char load_status[64];snprintf(load_status,sizeof(load_status),"Loading %u/%u · tap region to cancel",spatial_next,spatial_count);
    text(12,51,13,0x91b5c5,storage_state==1?load_status:storage_state==3?"Saving selection…":storage_state==2?"Load failed · tap region":
#ifdef MAP_LARGE_IMPORT
    viewer_routing_paged?"Full-region walking":
#endif
    "Offline · regions");
#else
    text(16,27,22,0xe9f7fb,"Gibraltar");text(16,51,14,0x91b5c5,"CoMaps · offline");
#endif
#else
    text(28,35,29,0xe9f7fb,"CoMaps data · Gibraltar");text(29,67,18,0x91b5c5,"Offline native experiment");
#endif
#ifdef MAP_STORAGE
    if(region_picker&&!search_open){
        fill(6,TOP+4,W-12,MAP_REGION_COUNT*REGION_STEP+56,0x0b202d);
#ifdef MAP_IMPORT
        if(import_state){
            fill(8,TOP+8,W-16,220,0x183c4a);
            text(18,TOP+34,20,0xe9f7fb,"Local offline region");
            if(import_state==2){
                text(18,TOP+65,18,0xe9f7fb,import_preview.name);char info[96];snprintf(info,sizeof(info),"Version %llu · %.2f MB",(unsigned long long)import_preview.version,import_preview.length/1e6);text(18,TOP+89,15,0x91b5c5,info);
                text(18,TOP+113,13,0x91b5c5,"Local pack · publisher not verified");
                fill(16,TOP+136,W-32,38,0x245566);text(28,TOP+162,17,0x92e3e0,import_regions[import_preview.region].present?"Install update":"Import region");
            }else{
                text(18,TOP+72,16,import_state==6?0xffa6ad:0x91b5c5,import_state==6?"Pack rejected · current maps retained":import_state==5?"Installed and verified":import_state==7?"Import cancelled":"Validating and installing…");
                text(18,TOP+105,13,0x91b5c5,"Previous version kept until durable commit");
                if(import_busy()){struct map_store_page *p=(void*)map_store_control;char progress[100];snprintf(progress,sizeof(progress),"%s · %llu / %llu KB",(p->import_phase==14||p->import_phase==15)?"Finishing":(p->import_phase==12||p->import_phase==32)?"Checking":(p->import_phase==11||p->import_phase==31)?"Installing":"Reading",(unsigned long long)(p->progress/1024),(unsigned long long)(import_preview.length/1024));text(18,TOP+135,15,0x92e3e0,progress);fill(18,TOP+145,W-36,5,0x081b28);uint64_t value=p->progress;if(value>import_preview.length)value=import_preview.length;if(import_preview.length)fill(18,TOP+145,(W-36)*value/import_preview.length,5,0x3acbd5);fill(16,TOP+180,W-32,34,0x245566);text(28,TOP+204,16,0x92e3e0,(p->import_phase==14||p->import_phase==15)?"Finishing safely":p->cancel_sequence==p->sequence?"Cancelling safely":"Cancel import");}
            }
            if(!import_busy()){fill(16,TOP+180,W-32,34,0x245566);text(28,TOP+204,16,0x92e3e0,"Back to regions");}
        }else{
#endif
        for(unsigned i=0;i<MAP_REGION_COUNT;i++){
            int y=TOP+6+(int)i*REGION_STEP;fill(8,y,W-16,REGION_STEP-4,i==loaded_region?0x245566:0x183c4a);
            text(16,y+REGION_NAME_Y,REGION_FONT,0xe9f7fb,map_regions[i].name);
            char info[80];snprintf(info,sizeof(info),"%s · %.2f MB%s",
#ifdef MAP_IMPORT
                !import_regions[i].present?"Not installed":
#endif
                i==loaded_region?"Current":"Installed",(map_regions[i].length)/1e6,region_spatial(i)?" · chunked":"");text(16,y+REGION_INFO_Y,12,0x91b5c5,info);
        }
#ifndef MAP_IMPORT
        text(16,TOP+MAP_REGION_COUNT*48+25,13,0x91b5c5,"Fixed memory · validated before switching");
        text(16,TOP+MAP_REGION_COUNT*48+45,13,0x91b5c5,"Offline regions · whole-region name search");
        fill(12,TOP+MAP_REGION_COUNT*48+57,W-24,34,0x183c4a);text(24,TOP+MAP_REGION_COUNT*48+80,16,0x92e3e0,storage_state==1?"Cancel loading":"Close region manager");
#endif
#ifdef MAP_IMPORT
        int action_y=TOP+MAP_REGION_COUNT*REGION_STEP+14;
        fill(12,action_y,W/2-16,38,0x183c4a);text(24,action_y+25,16,0x92e3e0,"Close");
        fill(W/2+4,action_y,W/2-16,38,0x245566);text(W/2+12,action_y+25,16,0x92e3e0,
#ifdef MAP_FILES
        "Choose from Files"
#else
        "Import local pack"
#endif
        );
        }
#endif
    }else if(storage_state==2&&!search_open){
        fill(6,TOP+6,W-12,54,0x472b32);
        text(14,TOP+28,16,0xffa6ad,storage_error==MAP_STORE_CAPACITY?"View too dense · zoom in":"Region unavailable or damaged");
        text(14,TOP+49,13,0xe9f7fb,loaded_region<MAP_REGION_COUNT?"Choose a region to retry. Current map retained.":"Choose another offline region to continue.");
    }
#endif
    int search_x=BUTTON_LEFT-46;fill(search_x,14,42,42,0x183c4a);
    for(int yy=-7;yy<=7;yy++)for(int xx=-7;xx<=7;xx++)if(xx*xx+yy*yy>=36&&xx*xx+yy*yy<=49)fill(search_x+17+xx,30+yy,1,1,0x92e3e0);
    for(int i=0;i<7;i++)fill(search_x+22+i,35+i,2,2,0x92e3e0);
    const char *buttons[]={"−","+","Fit"};
    for(unsigned i=0;i<3;i++){int x=BUTTON_LEFT+i*BUTTON_STEP;fill(x,14,BUTTON_WIDTH,42,0x183c4a);text(x+12,44,23,0x92e3e0,buttons[i]);}
    fill(0,BOTTOM,W,H-BOTTOM,0x0b202d);
#ifdef MAP_MOBILE
    text(12,H-30,12,0x9cbfc9,"© OpenStreetMap contributors");
    text(12,H-12,12,0x9cbfc9,"CoMaps Project");
    char status[80];snprintf(status,sizeof(status),"Zoom %u",zoom_level);if(
#ifdef MAP_LARGE_IMPORT
 !viewer_routing
#else
 true
#endif
 )text(W-75,H-12,14,0x91d9d7,status);
#elif defined(MAP_DESKTOP)
    text(12,H-13,12,0x9cbfc9,"© OpenStreetMap contributors · CoMaps Project");
    char status[80];snprintf(status,sizeof(status),"Zoom %u",zoom_level);if(
#ifdef MAP_LARGE_IMPORT
 !viewer_routing
#else
 true
#endif
 )text(W-75,H-13,14,0x91d9d7,status);
#else
    text(22,785,18,0x9cbfc9,"© OpenStreetMap contributors · ODbL · CoMaps Project / Apache-2.0");
    char status[150];snprintf(status,sizeof(status),"Zoom %u · %u features · drag to pan",zoom_level,drawn);text(895,784,16,0x91d9d7,status);
#endif
#ifdef MAP_PRIVATE
    fill(W-175,H-31,78,27,0x183c4a);text(W-166,H-12,14,0x92e3e0,"SAVED");
#endif
#ifdef MAP_LARGE_IMPORT
    if(viewer_routing){fill(W-90,H-31,82,27,0x183c4a);text(W-82,H-12,14,0x92e3e0,"WALK");}
#endif
    h->width=W*SCALE;h->height=H*SCALE;h->stride_bytes=W*SCALE*3;h->format=SLINT_FRAME_FORMAT_RGB8;
    atomic_store_explicit(&h->damage_y,0,memory_order_relaxed);atomic_store_explicit(&h->damage_height,H*SCALE,memory_order_relaxed);
    atomic_store_explicit(&h->revision,before+2,memory_order_release);
    uint64_t rendered=us();microkit_notify(0);uint64_t notified=us();frames++;
#ifdef MAP_PROFILE
    profile(started,phases,rendered,notified);
#else
    (void)phases;(void)rendered;(void)notified;
#endif
    printf("COMAPS|FRAME|n=%u|zoom=%u|cx=%.9f|cy=%.9f|units=%.12f|features=%u|labels=%u|us=%llu\n",frames,zoom_level,cx,cy,units,drawn,labels,(unsigned long long)(us()-started));
}
static void publish_pointer(void) {
#if defined(MAP_DESKTOP) || defined(MAP_MOBILE)
    return; /* The trusted manager owns the global pointer. */
#else
    _Atomic uint32_t *p=(void*)ui_pointer;
    uint32_t revision=atomic_load_explicit(p,memory_order_relaxed);
    atomic_store_explicit(p,revision+1,memory_order_release);
    atomic_thread_fence(memory_order_seq_cst);
    atomic_store_explicit(p+1,mx*SCALE,memory_order_relaxed);
    atomic_store_explicit(p+2,my*SCALE,memory_order_relaxed);
    atomic_store_explicit(p+3,1,memory_order_relaxed);
    atomic_store_explicit(p,revision+2,memory_order_release);
    microkit_notify(0);
#endif
}
static void constrain(void) {
    cx=fmax(map.minx-map.origin_x,fmin(map.maxx-map.origin_x,cx));
    cy=fmax(map.miny-map.origin_y,fmin(map.maxy-map.origin_y,cy));
}
#ifdef MAP_LARGE_IMPORT
static void address_marker(void){
 if(map.feature_count==MAP_MAX_FEATURES||map.point_count==MAP_MAX_POINTS)return;
 unsigned id=map.feature_count++;struct map_feature*f=&map.features[id];memset(f,0,sizeof(*f));f->first=map.point_count++;f->count=1;f->minx=f->maxx=address_selection.x;f->miny=f->maxy=address_selection.y;memcpy(f->name,address_selection.name,96);map.points[f->first]=(struct map_point){address_selection.x,address_selection.y};selection_set(id);address_selected=true;
}
#endif
static void search_accept(unsigned i){
    if(i>=search.count)return;unsigned id=search.result[i];
#ifdef MAP_STORAGE
    if(storage_state==1||storage_state==3)return;
#ifdef MAP_LARGE_IMPORT
    if(viewer_addresses){
      if(route_endpoint_target){if(address_loading||id>=address_hits.count)return;unsigned which=route_endpoint_target-1;struct map_address_entry*e=&address_hits.entry[id];struct walk_point p={e->x,e->y};char name[96];memcpy(name,e->name,96);search_close();route_endpoint_named(which,p,name);return;}
      if(address_loading||id>=address_hits.count)return;address_selection=address_hits.entry[id];search_close();zoom_level=5;units=initial_units;for(unsigned n=0;n<zoom_level;n++)units/=1.5;
      cx=address_selection.x;cy=address_selection.y-49*units;constrain();last_layout.count=0;search_jump=true;address_marker_pending=true;spatial_selection.valid=false;requested_region=loaded_region;spatial_begin(true);spatial_selection.valid=false;return;
    }
#endif
    if(search.catalogue){
        const struct map_search_entry e=search.catalogue[id];
#ifdef MAP_LARGE_IMPORT
        if(route_endpoint_target){unsigned which=route_endpoint_target-1;search_close();route_endpoint_named(which,(struct walk_point){e.x,e.y},e.name);return;}
#endif
        search_close();zoom_level=3;units=initial_units;for(unsigned n=0;n<zoom_level;n++)units/=1.5;
        cx=e.x;cy=e.y-49*units;constrain();last_layout.count=0;
        memcpy(spatial_selection.name,e.name,96);spatial_selection.x=e.x;spatial_selection.y=e.y;spatial_selection.geometry=e.geometry;
        search_jump=true;
        memset(&load_io,0,sizeof(load_io));load_started=us();load_read_us=load_hash_us=load_decode_us=load_bytes=load_finished=0;
        requested_region=loaded_region;spatial_begin(true);return;
    }
#endif
    if(id>=map.feature_count)return;
    const struct map_feature *f=&map.features[id];struct map_point p=map.points[f->first+f->count/2];
#ifdef MAP_LARGE_IMPORT
    if(route_endpoint_target){unsigned which=route_endpoint_target-1;char name[96];memcpy(name,f->name,96);search_close();route_endpoint_named(which,(struct walk_point){p.x,p.y},name);return;}
#endif
    search_close();unsigned level=f->geometry==0?2:3;if(zoom_level<level)zoom_level=level;
    units=initial_units;for(unsigned n=0;n<zoom_level;n++)units/=1.5;
    cx=p.x;cy=p.y-49*units;constrain();last_layout.count=0;selection_set(id);changed=true;
}
static void search_character(unsigned cp){
#ifdef MAP_PRIVATE
    if(private_keyboard()){private_character(cp);return;}
#endif
    if(!search_open)return;
    if(cp==10||cp==13){if(search.count)search_accept(search.cursor);else {search_keyboard=false;changed=true;}return;}
    if(map_search_character(&search,cp)){search_run();changed=true;}
}
static unsigned key_character(unsigned code,bool shift){
    static const char letters[]="qwertyuiopasdfghjklzxcvbnm";
    unsigned at=code>=16&&code<=25?code-16:code>=30&&code<=38?code-30+10:code>=44&&code<=50?code-44+19:99;
    if(at<26)return (unsigned)letters[at]-(shift?32:0);
    if(code>=2&&code<=11)return (unsigned)(shift?"!@#$%^&*()":"1234567890")[code-2];
    switch(code){case 12:return shift?'_':'-';case 13:return shift?'+':'=';case 39:return shift?':':';';case 40:return shift?'"':'\'';case 51:return shift?'<':',';case 52:return shift?'>':'.';case 53:return shift?'?':'/';case 57:return ' ';default:return 0;}
}
#ifdef MAP_PRIVATE
#include "private.h"
#endif
static void map_key(unsigned code,unsigned value) {
    if(code==42||code==54){search_shift=value!=0;return;}if(code==29||code==97){search_ctrl=value!=0;return;}
#ifdef MAP_PRIVATE
    private_last_activity=us()/1000;if(private_key(code,value))return;
#endif
    if(value==0||value>2)return;
    if(search_ctrl&&code==33){search_begin();return;}
    if(search_open){
        if(code==1){search_close();return;}
        if(search_ctrl){if(code==22){search.query[0]=0;search_run();changed=true;}return;}
        if(code==14||code==111){search_character(8);return;}if(code==28){search_character(10);return;}
        if(code==103||code==108){if(search.count){if(code==103&&search.cursor)search.cursor--;else if(code==108&&search.cursor+1<search.count)search.cursor++;unsigned rows=search_rows();if(search.cursor<search.offset)search.offset=search.cursor;if(search.cursor>=search.offset+rows)search.offset=search.cursor-rows+1;changed=true;}return;}
        unsigned cp=key_character(code,search_shift);if(cp)search_character(cp);return;
    }
    if(code==31||code==53){search_begin();return;}
    if(code==1){selection_clear();held=false;map_gesture_cancel(&gesture);}
    else if(code==13||code==78)zoom(1);else if(code==12||code==74)zoom(-1);
    else if(code==35||code==102)reset();
    else if(code==105){cx-=80*units;changed=true;}else if(code==106){cx+=80*units;changed=true;}
    else if(code==103){cy+=80*units;changed=true;}else if(code==108){cy-=80*units;changed=true;}
    constrain();if(code==103||code==105||code==106||code==108)last_layout.count=0;
}
static void motion(void) {
    int dx,dy;if(held&&map_gesture_move(&gesture,mx,my,&dx,&dy)){
#ifdef MAP_PRIVATE
        if(private_mode==1){private_scroll+=dy;while(private_scroll<=-24){if(private_offset+private_rows()<places.count)private_offset++;private_scroll+=24;}while(private_scroll>=24){if(private_offset)private_offset--;private_scroll-=24;}changed=true;return;}
#endif
        if(search_open){search_scroll+=dy;while(search_scroll<=-24){if(search.offset+search_rows()<search.count)search.offset++;search_scroll+=24;}while(search_scroll>=24){if(search.offset)search.offset--;search_scroll-=24;}changed=true;return;}
        cx-=dx*units;cy+=dy*units;constrain();last_layout.count=0;changed=true;
    }
}
#ifdef MAP_LARGE_IMPORT
#include "walk_view.h"
#include "saved_walks_view.h"
#endif
static void map_button(unsigned value) {
#ifdef MAP_IMPORT
    if(import_busy()){if(import_state==8)return;if(value&&my>=TOP+180&&my<TOP+214){struct map_store_page *p=(void*)map_store_control;__atomic_store_n(&p->cancel_sequence,p->sequence,__ATOMIC_RELEASE);changed=true;}return;}
    if(value&&region_picker&&import_state){
        if(import_state==2&&my>=TOP+136&&my<TOP+174){import_request(MAP_IMPORT_READ);return;}
        if(my>=TOP+180&&my<TOP+214){
#ifdef MAP_FILES
            struct map_store_page*p=(void*)map_store_control;__atomic_store_n(&p->cancel_sequence,p->sequence,__ATOMIC_RELEASE);microkit_notify(2);
#endif
            import_state=0;changed=true;}return;
    }
#endif
#ifdef MAP_PRIVATE
    #ifdef MAP_LARGE_IMPORT
    if(viewer_routing&&route_button(value))return;
#endif
    if(private_button(value))return;
#endif
    if(!value){
        motion();bool tap=map_gesture_end(&gesture);held=false;
        if(search_open){if(tap&&search_pressed>=0&&my>=TOP+82&&my<(int)BOTTOM){unsigned row=(my-TOP-82)/48;if(row<search_rows()&&(unsigned)search_pressed==search.offset+row)search_accept((unsigned)search_pressed);}search_pressed=-1;return;}
#ifdef MAP_STORAGE
        if(storage_state==1||storage_state==3)return;
#endif
        if(tap&&my>=TOP&&my<(int)BOTTOM){
#ifdef MAP_LARGE_IMPORT
          if(route_pick){route_endpoint(route_pick-1,walk_point_from_view(W,TOP,BOTTOM,cx,cy,units,mx,my));return;}
#endif
          select_at(mx,my);
        }
        return;
    }
    held=false;map_gesture_cancel(&gesture);
    if(my>=14&&my<=56&&mx>=BUTTON_LEFT-46&&mx<BUTTON_LEFT){search_begin();return;}
#ifdef MAP_STORAGE
    if(my>=0&&my<TOP&&mx<BUTTON_LEFT){search_close();region_picker=!region_picker;changed=true;return;}
    if(region_picker){
#ifdef MAP_IMPORT
        if(my>=TOP+MAP_REGION_COUNT*REGION_STEP+14&&my<TOP+MAP_REGION_COUNT*REGION_STEP+52){
            if(mx>=W/2){
#ifdef MAP_FILES
        import_state=8;struct files_request*r=(void*)files_request;__atomic_store_n(&r->open,++files_open_serial,__ATOMIC_RELEASE);microkit_notify(6);
#else
        import_request(MAP_IMPORT_PROBE);
#endif
}else{region_picker=false;changed=true;}return;
        }
#endif
        if(my>=TOP+MAP_REGION_COUNT*48+57&&my<TOP+MAP_REGION_COUNT*48+91){if(storage_state==1)storage_cancel();region_picker=false;changed=true;return;}
        if(my>=TOP+6&&my<TOP+6+MAP_REGION_COUNT*REGION_STEP&&storage_state!=1&&storage_state!=3){
            unsigned region=(unsigned)(my-TOP-6)/REGION_STEP;
#ifdef MAP_IMPORT
            if(!import_regions[region].present){changed=true;return;}
#endif
            region_picker=false;held=false;
            recovering=false;storage_request(MAP_STORE_LOAD,region);return;
        }
        region_picker=false;changed=true;return;
    }
    if(loaded_region==MAP_REGION_COUNT)return;
    if(storage_state==2&&!search_open&&my>=TOP+6&&my<TOP+60)return;
#endif
    if(search_open&&my>=(int)TOP&&my<(int)BOTTOM){
        search_pressed=-1;
        if(my<TOP+58){if(mx>=W-52)search_close();else{search_keyboard=true;changed=true;}return;}
        if(my>=TOP+82){unsigned row=(my-TOP-82)/48;if(row<search_rows()&&search.offset+row<search.count){search_pressed=(int)(search.offset+row);search_scroll=0;held=true;map_gesture_begin(&gesture,mx,my);}}
        return;
    }
    if(selected_feature&&my>=(int)BOTTOM-94&&my<(int)BOTTOM-6){
        if(mx>=W-56&&my<(int)BOTTOM-50)selection_clear();return;
    }
    if(my>=TOP&&my<(int)BOTTOM){held=true;map_gesture_begin(&gesture,mx,my);}
    else if(my>=14&&my<=56&&mx>=BUTTON_LEFT){if(mx>=BUTTON_LEFT+2*BUTTON_STEP)reset();else if(mx>=BUTTON_LEFT+BUTTON_STEP)zoom(1);else zoom(-1);}
}
#if defined(MAP_DESKTOP) || defined(MAP_MOBILE)
static void set_height(unsigned height) {
    if(map_height==height)return;
    map_height=height;initial_units=.066/(BOTTOM-TOP);
#ifdef MAP_STORAGE
    if(loaded_region!=0)initial_units=fmax((map.maxx-map.minx)/W,(map.maxy-map.miny)/(BOTTOM-TOP))*1.05;
#endif
    double factor=1.;
    for(unsigned i=0;i<zoom_level;i++)factor*=1.5;
    units=initial_units/factor;changed=true;held=false;map_gesture_cancel(&gesture);last_layout.count=0;
}
#ifdef MAP_DESKTOP
static void resize(void) {
    const struct display_mode *p=(void*)desktop_display_mode;
    uint32_t first=__atomic_load_n(&p->revision,__ATOMIC_ACQUIRE);struct display_mode mode=*p;
    atomic_thread_fence(memory_order_acquire);
    if(first&&!(first&1)&&first==__atomic_load_n(&p->revision,__ATOMIC_ACQUIRE)&&mode.scale==2&&mode.app_height>=360&&mode.app_height<=520)set_height(mode.app_height);
}
#endif
static void input(void) {
#ifdef MAP_PROFILE
    input_at=us();
#endif
#ifdef MAP_DESKTOP
    resize();
#endif
    uint32_t *q=(void*)input_handoff;uint32_t head=__atomic_load_n(q+2,__ATOMIC_ACQUIRE);
    if(head-input_tail>224){
#ifdef MAP_PRIVATE
        private_lock();
#endif
        input_tail=head;held=false;active=false;search_keyboard=search_shift=search_ctrl=false;map_gesture_cancel(&gesture);}
    while(input_tail!=head){
        uint32_t e[4];uint32_t *slot=q+4+(input_tail++%224)*4;memcpy(e,slot,sizeof(e));
#ifdef MAP_PRIVATE
        private_wipe(slot,sizeof(e));
#endif
        unsigned device=e[0]&65535,kind=e[0]>>16;
#ifdef MAP_PROFILE
        input_events++;
#endif
#ifdef MAP_MOBILE
        if(device==3){
            if(kind==0){held=false;
#ifdef MAP_PRIVATE
                if(!e[2]){private_lock();bool was=active;active=true;draw();active=was;}
#endif
                active=e[2]!=0;search_keyboard=search_shift=search_ctrl=false;map_gesture_cancel(&gesture);}
            else if(kind==1&&e[2]>=320&&e[2]<=720)set_height(e[2]);
            else if(active&&kind==2){
#ifdef MAP_PRIVATE
                if(private_keyboard())private_lock();
#endif
                search_keyboard=false;changed=true;}
            else if(active&&kind==3){
#ifdef MAP_PRIVATE
                if(private_keyboard())private_clear_input();else
#endif
                {search.query[0]=0;search_run();}changed=true;}
            continue;
        }
#else
        if(device==2){held=false;
#ifdef MAP_PRIVATE
            if(!e[2]){private_lock();bool was=active;active=true;draw();active=was;}
#endif
            active=e[2]!=0;search_keyboard=search_shift=search_ctrl=false;map_gesture_cancel(&gesture);continue;}
#endif
        if(!active)continue;
#ifdef MAP_IMPORT
        /* Drain app input during the single in-flight transaction. Parent
         * focus/lock/resize controls above still run; a search/region command
         * must never replace the shared storage request before completion. */
        if(import_busy()){if(device==1&&kind==1&&e[1]==272&&e[2]){mx=(int16_t)e[3]/SCALE;my=(int16_t)(e[3]>>16)/SCALE;map_button(1);}continue;}
#endif
        if(device==4&&kind==0){search_character(e[1]);continue;}
        if(device==0&&kind==1){map_key(e[1],e[2]);continue;}
        if(device!=1)continue;
        mx=(int16_t)(e[3]&65535)/SCALE;my=(int16_t)(e[3]>>16)/SCALE;
        if(kind==3&&held)motion();
        else if(kind==1&&e[1]==272&&e[2]<=1)map_button(e[2]);
        else if(kind==2&&e[1]==8){
#ifdef MAP_PRIVATE
            if(private_mode){if(private_mode==1){if((int32_t)e[2]<0&&private_offset+private_rows()<places.count)private_offset++;else if((int32_t)e[2]>0&&private_offset)private_offset--;changed=true;}continue;}
#endif
            if(search_open){if((int32_t)e[2]<0&&search.offset+search_rows()<search.count)search.offset++;else if((int32_t)e[2]>0&&search.offset)search.offset--;changed=true;}else zoom((int32_t)e[2]>0?1:-1);}
    }
    __atomic_store_n(q+3,input_tail,__ATOMIC_RELEASE);
#ifdef MAP_STORAGE
    spatial_maybe();
#endif
    #ifdef MAP_LARGE_IMPORT
    address_poll();route_poll();
#endif
    draw();publish_search_state();
#ifdef MAP_PROFILE
    profile(0,NULL,0,0);
#endif
}
#else
static void input(void) {
    struct input_event_ring *q=(void*)input_handoff;
    uint32_t head=__atomic_load_n(&q->head,__ATOMIC_ACQUIRE),lost=__atomic_load_n(&q->dropped,__ATOMIC_ACQUIRE);
    if(head-input_tail>INPUT_EVENT_CAPACITY||lost!=dropped){input_tail=head;dropped=lost;held=false;map_gesture_cancel(&gesture);}
    while(input_tail!=head) {
        struct input_event_record e=q->events[input_tail++&INPUT_EVENT_MASK];if(e.reserved)continue;
        if(e.device==INPUT_DEVICE_TABLET) {
            if(e.type==3&&e.code<=1&&e.value<=32767){if(e.code==0)mx=e.value*(W-1)/32767;else my=e.value*(H-1)/32767;}
            if((e.type==0||e.type==3)&&held)motion();
            if(e.type==1&&e.code==272&&e.value<=1)map_button(e.value);
            if(e.type==2&&e.code==8)zoom((int32_t)e.value>0?1:-1);
        } else if(e.device==INPUT_DEVICE_KEYBOARD&&e.type==1&&e.value<=2)map_key(e.code,e.value);
    }
    __atomic_store_n(&q->tail,input_tail,__ATOMIC_RELEASE);publish_pointer();
#ifdef MAP_STORAGE
    spatial_maybe();
#endif
    draw();
}
#endif
void init(void) {
    uint64_t started=us();
#ifndef MAP_STORAGE
    if(!map_load(&map,map_blob,(size_t)(map_blob_end-map_blob))){printf("COMAPS|FAIL|map=%s|record=%u\n",map.error,map.records);__builtin_trap();}
    search_rebuild();
    printf("COMAPS|MAP|region=Gibraltar|records=%u|points=%u|inner=%u|outer=%u|load_us=%llu\n",map.records,map.point_count,map.inner,map.outer,(unsigned long long)(us()-started));
#else
    (void)started;
#endif
    pixels=(unsigned char*)map_frame+sizeof(slint_frame_header_t);
    if(!stbtt_InitFont(&font,map_font,stbtt_GetFontOffsetForIndex(map_font,0)))__builtin_trap();
    #if !defined(MAP_DESKTOP) && !defined(MAP_MOBILE)
    *(uint32_t*)ui_focus=1;mx=W/2;my=H/2;publish_pointer();
#endif
    reset();
#ifdef MAP_STORAGE
#ifdef MAP_LARGE_IMPORT
    viewer_builtin();
#endif
    storage_request(MAP_STORE_BOOT,0);
#endif
    draw();
#ifdef MAP_PROFILE
    profile(0,NULL,0,0);
#endif
#ifdef MAP_PRIVATE
    private_tick();
#endif
    printf("COMAPS|READY|offline|no network\n");
}
#ifdef MAP_STORAGE
static void storage_cancel(void){
    load_cancelled=true;spatial_refresh=false;changed=true;
}
static void spatial_send(void){
    struct map_store_page *p=(void*)map_store_control;p->command=MAP_STORE_PAGE;p->region=requested_region;p->chunk=spatial_queue[spatial_next];p->length=p->progress=0;p->requested_us=us();
    __atomic_store_n(&p->sequence,++storage_sequence,__ATOMIC_RELEASE);microkit_notify(2);changed=true;
}
static void spatial_begin(bool refresh){
#ifdef MAP_LARGE_IMPORT
 if(address_selected&&refresh)address_marker_pending=true;
#endif
    spatial_refresh=refresh;spatial_loading=true;storage_state=1;storage_error=0;load_cancelled=false;load_progress_draw=us();
    spatial_selection.valid=search_jump||(refresh&&selected_feature&&selected_feature<=map.feature_count);
    if(spatial_selection.valid&&!search_jump){const struct map_feature *f=&map.features[selected_feature-1];struct map_point p=map.points[f->first+f->count/2];memcpy(spatial_selection.name,f->name,96);spatial_selection.x=p.x;spatial_selection.y=p.y;spatial_selection.geometry=f->geometry;}
    search_jump=false;
    selection_clear();search_close();search.query[0]=0;search_run();held=false;map_gesture_cancel(&gesture);
    memset(candidate,0,sizeof(*candidate));candidate->origin_x=map_spatial_origin[0];candidate->origin_y=map_spatial_origin[1];
    candidate->minx=map_spatial_bounds[0];candidate->miny=map_spatial_bounds[1];candidate->maxx=map_spatial_bounds[2];candidate->maxy=map_spatial_bounds[3];
    spatial_count=spatial_next=0;load_detail=refresh&&zoom_level>=3;
    if(!load_detail){spatial_queue[spatial_count++]=0;}
    else{
        double dx=W*units*.75,dy=(BOTTOM-TOP)*units*.75;
        spatial_view[0]=cx-dx;spatial_view[1]=cy-dy;spatial_view[2]=cx+dx;spatial_view[3]=cy+dy;
        for(unsigned i=1;i<MAP_PAGE_COUNT;i++){
            // Empty cells have no geometry and need no disk/hash round trip.
            if(map_pages[i].length==16)continue;
            const double *b=map_pages[i].bounds;double ox=candidate->origin_x,oy=candidate->origin_y;
            if(!(b[2]<spatial_view[0]+ox||b[3]<spatial_view[1]+oy||b[0]>spatial_view[2]+ox||b[1]>spatial_view[3]+oy))spatial_queue[spatial_count++]=i;
        }
        if(!spatial_count){spatial_queue[spatial_count++]=0;}
    }
    spatial_send();
}
static void spatial_reply(void){
    struct map_store_page *p=(void*)map_store_control;uint64_t start=us();
    if(!spatial_loading||spatial_next>=spatial_count||p->chunk!=spatial_queue[spatial_next]||p->length!=map_pages[p->chunk].length||
       !map_page_append(candidate,(void*)map_store_bytes,p->length,load_detail?spatial_view:NULL)){
        storage_state=2;storage_error=candidate->error?MAP_STORE_CAPACITY:MAP_STORE_CORRUPT;spatial_loading=false;changed=true;return;
    }
    load_decode_us+=us()-start;spatial_next++;
    if(spatial_next<spatial_count){spatial_send();return;}
    struct offline_map *old=current_map;current_map=candidate;candidate=old;loaded_region=requested_region;spatial_loading=false;
    #ifdef MAP_LARGE_IMPORT
    bool address_jump=viewer_addresses&&spatial_refresh&&address_marker_pending;address_marker_pending=false;
#endif
    loaded_lod=load_detail?1:0;memcpy(loaded_view,spatial_view,sizeof(loaded_view));search_rebuild();
    if(!spatial_refresh)reset();
    else if(spatial_selection.valid){for(unsigned i=0;i<map.feature_count;i++){struct map_feature *f=&map.features[i];struct map_point p=map.points[f->first+f->count/2];if(f->geometry==spatial_selection.geometry&&!strcmp(f->name,spatial_selection.name)&&p.x==spatial_selection.x&&p.y==spatial_selection.y){selection_set(i);break;}}}
    spatial_selection.valid=false;
#ifdef MAP_LARGE_IMPORT
    if(address_jump)address_marker();
#endif
    printf("COMAPS|SPATIAL|pages=%u|features=%u|points=%u|read_us=%llu|hash_us=%llu|decode_us=%llu\n",spatial_count,map.feature_count,map.point_count,(unsigned long long)load_read_us,(unsigned long long)load_hash_us,(unsigned long long)load_decode_us);
    if(spatial_refresh||(recovering&&storage_generation)){recovering=false;storage_state=0;load_finished=us()-load_started;changed=true;}
    else{recovering=false;storage_request(MAP_STORE_COMMIT,loaded_region);}
}
static void spatial_maybe(void){
    #ifdef MAP_LARGE_IMPORT
    if(address_loading||route_busy||route_step_pending)return;
#endif
    if(!active||!region_spatial(loaded_region)||storage_state||held||search_open||region_picker)return;
#ifdef MAP_PRIVATE
    if(private_mode||private_busy)return;
#endif
    double dx=W*units*.5,dy=(BOTTOM-TOP)*units*.5;
    bool detail=zoom_level>=3;
    if(detail==loaded_lod&&(!detail||(cx-dx>=loaded_view[0]&&cy-dy>=loaded_view[1]&&cx+dx<=loaded_view[2]&&cy+dy<=loaded_view[3])))return;
    memset(&load_io,0,sizeof(load_io));load_started=us();load_read_us=load_hash_us=load_decode_us=load_bytes=load_finished=0;requested_region=loaded_region;spatial_begin(true);
}
static void storage_request(unsigned command,unsigned region) {
#ifdef MAP_LARGE_IMPORT
    if(route_busy){route_cancel(true);address_pending_command=command;address_pending_region=region;return;}
    route_cancel(true);
    if(address_loading){address_pending_command=command;address_pending_region=region;search.query[0]=0;search_run();return;}
#endif
    struct map_store_page *p=(void*)map_store_control;
    if(command==MAP_STORE_LOAD){
#ifdef MAP_LARGE_IMPORT
 address_selection.osm_id=0;address_marker_pending=false;address_query_pending=false;
#endif
        memset(&load_io,0,sizeof(load_io));load_started=us();load_read_us=load_hash_us=load_decode_us=load_bytes=load_finished=0;load_cancelled=false;
#ifdef MAP_LARGE_IMPORT
        if(import_regions[region].present==2){command=MAP_STORE_DIRECTORY;region_names_ready=false;}
        else
#endif
        if(region==2){
#ifdef MAP_LARGE_IMPORT
            viewer_builtin();region_names_ready=false;
#endif
            if(region_names_ready){requested_region=region;spatial_refresh=false;spatial_begin(false);return;}
            command=MAP_STORE_SEARCH;
        }
    }
    requested_region=region;storage_error=0;storage_state=command==MAP_STORE_COMMIT?3:1;held=false;
    map_gesture_cancel(&gesture);if(command!=MAP_STORE_COMMIT){selection_clear();search_close();search.query[0]=0;search_run();}
    p->command=command;p->region=region;p->length=0;p->requested_us=us();
    __atomic_store_n(&p->sequence,++storage_sequence,__ATOMIC_RELEASE);microkit_notify(2);changed=true;
}
#ifdef MAP_IMPORT
#include "import_view.h"
#endif
static void storage_reply(void) {
    struct map_store_page *p=(void*)map_store_control;
    if(__atomic_load_n(&p->complete,__ATOMIC_ACQUIRE)!=storage_sequence)return;
    storage_generation=p->generation;
#ifdef MAP_LARGE_IMPORT
    if(p->command==MAP_STORE_ROUTE||p->command==MAP_STORE_ROUTE_STEP){route_reply();return;}
#endif
#ifdef MAP_LARGE_IMPORT
    if(p->command==MAP_STORE_QUERY){
      address_loading=false;search.count=0;address_pages=p->query_pages;address_latency=p->query_us;
      if(p->result){storage_error=p->result;address_failed=true;search.more=false;}
      else if(p->query_reply==address_query_revision&&search_open){
       memcpy(&address_hits,(void*)map_store_bytes,sizeof(address_hits));if(address_hits.revision!=address_query_revision||address_hits.count>8){storage_error=MAP_STORE_CORRUPT;address_hits.count=0;}
       search.count=address_hits.count;search.more=address_hits.more;for(unsigned i=0;i<search.count;i++){search.result[i]=i;search.rank[i]=map_address_rank(&address_hits.entry[i],search.query);}
      }
      if(address_pending_command){unsigned c=address_pending_command,r=address_pending_region;address_pending_command=0;storage_request(c,r);}
      else if(p->query_reply!=address_query_revision&&search_open)search_run();
      changed=true;draw();return;
    }
#endif
#ifdef MAP_IMPORT
    if(p->command>=MAP_IMPORT_PROBE&&p->command<=MAP_IMPORT_COMMIT){import_reply();return;}
    if(p->command==MAP_STORE_BOOT)import_metadata();
#endif
    if(load_cancelled){spatial_loading=false;load_cancelled=false;storage_state=loaded_region<MAP_REGION_COUNT?0:2;changed=true;draw();return;}
    if(p->command==MAP_STORE_LOAD||p->command==MAP_STORE_PAGE){
        struct map_io_times *a=&load_io,*b=&p->io;
        a->requests+=b->requests;a->wait_us+=b->wait_us;a->copy_us+=b->copy_us;a->issue_us+=b->issue_us;a->dispatch_us+=b->dispatch_us;a->viewer_us+=us()-p->done_us;a->empty_irqs+=b->empty_irqs;a->ack_us+=b->ack_us;if(b->max_ack_us>a->max_ack_us)a->max_ack_us=b->max_ack_us;
        if(b->max_wait_us>a->max_wait_us){a->max_wait_us=b->max_wait_us;memcpy(a->worst,b->worst,sizeof(a->worst));}
        if(b->max_copy_us>a->max_copy_us)a->max_copy_us=b->max_copy_us;if(b->max_issue_us>a->max_issue_us)a->max_issue_us=b->max_issue_us;
        for(unsigned i=0;i<8;i++)a->bins[i]+=b->bins[i];
        load_read_us+=p->read_us;load_hash_us+=p->hash_us;load_bytes+=p->length;}
    if(p->result||p->region>=MAP_REGION_COUNT){storage_error=p->result?p->result:MAP_STORE_INVALID;storage_state=2;spatial_loading=false;changed=true;}
    else if(p->command==MAP_STORE_BOOT){storage_request(MAP_STORE_LOAD,(unsigned)p->region);}
#ifdef MAP_LARGE_IMPORT
    else if(p->command==MAP_STORE_DIRECTORY){
        if(p->length!=MAP_DIRECTORY_BYTES||!viewer_directory((void*)map_store_bytes,p->region)){storage_state=2;storage_error=MAP_STORE_CORRUPT;changed=true;}
        else storage_request(MAP_STORE_SEARCH,p->region);
    }
#endif
    else if(p->command==MAP_STORE_SEARCH){
        double bounds[]={map_spatial_bounds[0]-map_spatial_origin[0]-.001,map_spatial_bounds[1]-map_spatial_origin[1]-.001,map_spatial_bounds[2]-map_spatial_origin[0]+.001,map_spatial_bounds[3]-map_spatial_origin[1]+.001};
        #ifdef MAP_LARGE_IMPORT
        if(viewer_addresses){if(p->result||p->length!=MAP_ADDRESS_HEADER||!p->query_count){storage_state=2;storage_error=MAP_STORE_CORRUPT;changed=true;}else{region_name_count=p->query_count;region_names_ready=true;spatial_begin(false);}}
        else
#endif
        if(!region_spatial(p->region)||p->length!=map_search_pin.length||!map_search_catalogue_read(region_names,&region_name_count,(void*)map_store_bytes,p->length,bounds)){
            storage_state=2;storage_error=MAP_STORE_CORRUPT;changed=true;
        }else{region_names_ready=true;spatial_begin(false);}
    }
    else if(p->command==MAP_STORE_PAGE){spatial_reply();}
    else if(p->command==MAP_STORE_LOAD){
        uint64_t decode_start=us();
        if(p->region!=requested_region||p->length!=map_regions[requested_region].length||p->length>MAP_FILE_LIMIT||!map_load(candidate,(void*)map_store_bytes,p->length)){
            storage_state=2;storage_error=MAP_STORE_CORRUPT;changed=true;
        }else{
            struct offline_map *old=current_map;current_map=candidate;candidate=old;loaded_region=requested_region;search_rebuild();reset();
            printf("COMAPS|LOADED|region=%s|records=%u|points=%u\n",map_regions[loaded_region].name,map.records,map.point_count);
            if(recovering&&storage_generation){recovering=false;storage_state=0;changed=true;}
            else {recovering=false;storage_request(MAP_STORE_COMMIT,loaded_region);}
        }
        load_decode_us+=us()-decode_start;
    }else if(p->command==MAP_STORE_COMMIT){storage_state=0;changed=true;load_finished=us()-load_started;
#ifdef MAP_PRIVATE
        private_restore();
#endif
    }
    // Chunk completions advance the loader, not the camera. Repainting the
    // retained map for every page dominated larger-region latency. Keep input
    // redraws immediate; cap progress-only redraws at 10 Hz.
    if(spatial_loading&&storage_state==1&&us()-load_progress_draw<100000){
#ifdef MAP_PROFILE
        profile(0,NULL,0,0);
#endif
        return;
    }
#ifdef MAP_LARGE_IMPORT
    if(private_walk_target&&storage_state==0&&!spatial_loading)route_restore_walk();
#endif
    load_progress_draw=us();spatial_maybe();draw();
#ifdef MAP_PROFILE
    profile(0,NULL,0,0);
#endif
}
#endif
#ifdef MAP_FILES
static void files_poll(void){
    const struct files_state*s=(void*)files_state;unsigned rev=__atomic_load_n(&s->revision,__ATOMIC_ACQUIRE);unsigned open=s->open,status=s->status;uint64_t serial=s->serial;atomic_thread_fence(memory_order_acquire);
    if(!rev||(rev&1)||rev!=__atomic_load_n(&s->revision,__ATOMIC_ACQUIRE))return;
    if(import_state==8&&serial==files_open_serial&&!open){if(status==1)import_request(MAP_IMPORT_PROBE);else if(status==2){import_state=0;changed=true;draw();}}
    // Directory traversal yields between entries rather than blocking input.
    if(open)microkit_notify(6);
}
#endif
void notified(microkit_channel channel){
#ifdef MAP_FILES
    if(channel==6){files_poll();return;}
#endif
    if(channel==1)input();
#ifdef MAP_STORAGE
    else if(channel==2){
#ifdef MAP_PRIVATE
        if(private_busy)private_reply();else
#endif
        storage_reply();
#ifdef MAP_LARGE_IMPORT
        address_poll();route_poll();
#endif
        }
#ifdef MAP_PRIVATE
    else if(channel==4)private_tick();
#endif
#endif
}
