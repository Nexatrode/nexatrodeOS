/* SPDX-License-Identifier: Apache-2.0
 * Demand-paged shortest path, fixed-slot LRU. WAIT returns the exact missing page;
 * the caller performs asynchronous I/O and supplies checked bytes, then resumes.
 * No pointers into a cache slot survive a yield or another cache lookup.
 */
#pragma once
#include "walk_paged.h"
enum {WPG_SCAN=0,WPG_INIT,WPG_POP,WPG_NODE,WPG_EDGES,WPG_CHAIN,WPG_POINTS,WPG_DIRECTIONS,WPG_DONE};
enum {WPG_WORKING=0,WPG_WAIT=1,WPG_FINISHED=2};
struct wpg_cache_entry {uint64_t age;uint32_t page;bool valid;uint64_t data[WPG_PAGE/8];};
struct wpg_job {struct wpg_header header;struct wpg_cache_entry cache[WPG_CACHE];struct walk_job*job;struct walk_point ends[2];double scale,best[2];unsigned snap[2],state,cursor,current,edge,chain,count,need;struct walk_node node;uint64_t clock,reads,hits,evictions;uint32_t path_names[WALK_PATH],path_cm[WALK_PATH],path_degree[WALK_PATH];};
static inline void wpg_fail(struct wpg_job*j,unsigned status){j->job->result.status=status;j->job->result.count=j->job->result.steps=0;j->state=WPG_DONE;j->need=UINT32_MAX;}
static inline const void*wpg_get(struct wpg_job*j,unsigned page){
 for(unsigned i=0;i<WPG_CACHE;i++)if(j->cache[i].valid&&j->cache[i].page==page){j->cache[i].age=++j->clock;j->hits++;return j->cache[i].data;}
 j->need=page;return NULL;
}
static inline bool wpg_supply(struct wpg_job*j,unsigned page,const void*bytes){
 if(page!=j->need||!wpg_page_read(&j->header,page,bytes)){wpg_fail(j,WALK_BAD_GRAPH);return false;}
 unsigned slot=0;for(unsigned i=0;i<WPG_CACHE;i++)if(!j->cache[i].valid){slot=i;break;}else if(j->cache[i].age<j->cache[slot].age)slot=i;
 if(j->cache[slot].valid)j->evictions++;j->cache[slot].valid=true;j->cache[slot].page=page;j->cache[slot].age=++j->clock;memcpy(j->cache[slot].data,bytes,WPG_PAGE);j->reads++;j->need=UINT32_MAX;return true;
}
static inline bool wpg_node_get(struct wpg_job*j,unsigned id,struct walk_node*out){if(id>=j->header.nodes){wpg_fail(j,WALK_BAD_GRAPH);return false;}const struct walk_node*p=wpg_get(j,id/1024);if(!p)return false;*out=p[id%1024];return true;}
static inline bool wpg_arc_get(struct wpg_job*j,unsigned id,struct wpg_arc*out){if(id>=j->header.arcs){wpg_fail(j,WALK_BAD_GRAPH);return false;}const struct wpg_arc*p=wpg_get(j,j->header.np+id/1024);if(!p)return false;*out=p[id%1024];return true;}
static inline const char*wpg_name_get(struct wpg_job*j,unsigned id){if(id>=j->header.names){wpg_fail(j,WALK_BAD_GRAPH);return NULL;}const char*p=wpg_get(j,j->header.np+j->header.ap+id/256);if(!p)return NULL;return p[id%256*64]?p+id%256*64:"Unnamed path";}
static inline void wpg_begin(struct wpg_job*j,struct walk_job*work,const struct wpg_header*h,struct walk_point a,struct walk_point b,double scale,uint64_t revision){
 memset(j,0,sizeof(*j));j->job=work;j->header=*h;j->ends[0]=a;j->ends[1]=b;j->scale=scale;j->best[0]=j->best[1]=1e100;j->need=UINT32_MAX;work->size=0;memset(&work->result,0,sizeof(work->result));work->result.revision=revision;work->result.total=h->nodes;work->result.status=WALK_WORK;
 if(!isfinite(a.x)||!isfinite(a.y)||!isfinite(b.x)||!isfinite(b.y)||!isfinite(scale)||scale<1000||scale>112000){wpg_fail(j,WALK_OUTSIDE);return;}
 for(unsigned i=0;i<2;i++)if(j->ends[i].x<h->bounds[0]||j->ends[i].x>h->bounds[2]||j->ends[i].y<h->bounds[1]||j->ends[i].y>h->bounds[3]){wpg_fail(j,WALK_OUTSIDE);return;}
}
static inline unsigned wpg_step(struct wpg_job*j,uint64_t revision){
 struct walk_job*w=j->job;struct walk_result*r=&w->result;unsigned settled=0;
 if(revision!=r->revision)wpg_fail(j,WALK_CANCELLED);
 for(unsigned budget=0;budget<1024&&j->state!=WPG_DONE;budget++){
  if(j->state==WPG_SCAN){
   struct walk_node n;if(!wpg_node_get(j,j->cursor,&n))break;
   for(unsigned e=0;e<2;e++){double x=(n.x-j->ends[e].x)*j->scale,y=(n.y-j->ends[e].y)*j->scale,d=x*x+y*y;if(d<j->best[e]){j->best[e]=d;j->snap[e]=j->cursor;}}
   if(++j->cursor==j->header.nodes){r->snap_start_cm=(unsigned)ceil(sqrt(j->best[0])*100);r->snap_end_cm=(unsigned)ceil(sqrt(j->best[1])*100);if(r->snap_start_cm>10000||r->snap_end_cm>10000){wpg_fail(j,WALK_TOO_FAR);break;}w->start=j->snap[0];w->end=j->snap[1];j->state=WPG_INIT;j->cursor=0;}
  }else if(j->state==WPG_INIT){unsigned i=j->cursor;w->distance[i]=UINT64_MAX;w->parent[i]=w->position[i]=UINT32_MAX;w->closed[i]=0;if(++j->cursor==j->header.nodes){w->distance[w->start]=0;walk_push(w,w->start);j->state=WPG_POP;}}
  else if(j->state==WPG_POP){if(settled==WALK_BATCH)break;if(!w->size){wpg_fail(j,WALK_NO_PATH);break;}j->current=walk_pop(w);j->state=WPG_NODE;}
  else if(j->state==WPG_NODE){
   if(!wpg_node_get(j,j->current,&j->node))break;w->closed[j->current]=1;r->visited++;settled++;
   if(j->current==w->end){r->cm=w->distance[w->end];j->chain=w->end;j->count=0;j->state=WPG_CHAIN;}else{j->edge=0;j->state=WPG_EDGES;}
  }else if(j->state==WPG_EDGES){
   if(j->edge==j->node.count){j->state=WPG_POP;continue;}struct wpg_arc e;if(!wpg_arc_get(j,j->node.first+j->edge,&e))break;
   if(!w->closed[e.to]){uint64_t cost=w->distance[j->current]+e.cm;if(cost<w->distance[e.to]){w->distance[e.to]=cost;w->parent[e.to]=j->current;w->parent_arc[e.to]=j->node.first+j->edge;walk_push(w,e.to);}}j->edge++;
  }else if(j->state==WPG_CHAIN){
   if(j->count==WALK_PATH){wpg_fail(j,WALK_CAPACITY);break;}w->path[j->count++]=j->chain;
   if(j->chain==w->start){for(unsigned i=0;i<j->count/2;i++){unsigned n=w->path[i];w->path[i]=w->path[j->count-1-i];w->path[j->count-1-i]=n;}j->cursor=0;j->state=WPG_POINTS;}
   else{j->chain=w->parent[j->chain];if(j->chain>=j->header.nodes){wpg_fail(j,WALK_BAD_GRAPH);break;}}
  }else if(j->state==WPG_POINTS){
   unsigned i=j->cursor;struct walk_node n;struct wpg_arc e;if(!wpg_node_get(j,w->path[i],&n))break;if(i&&!wpg_arc_get(j,w->parent_arc[w->path[i]],&e))break;
   r->points[i]=(struct walk_point){n.x,n.y};j->path_degree[i]=n.count;if(i){j->path_names[i]=e.name;j->path_cm[i]=e.cm;}
   if(++j->cursor==j->count){r->count=j->count;j->cursor=0;j->state=WPG_DIRECTIONS;}
  }else if(j->state==WPG_DIRECTIONS){
   unsigned i=j->cursor;if(i+1==j->count){struct walk_direction*d=&r->directions[r->steps++];memset(d,0,sizeof(*d));d->first=d->last=i;d->kind=WALK_ARRIVE;r->status=WALK_READY;j->state=WPG_DONE;break;}
   const char*name=wpg_name_get(j,j->path_names[i+1]);if(!name)break;unsigned kind=i?walk_turn(w,i):WALK_START;
   bool next=!i||strcmp(r->directions[r->steps-1].name,name)||(j->path_degree[i]>2&&kind!=WALK_CONTINUE);
   if(next){if(r->steps>=WALK_STEPS-1){wpg_fail(j,WALK_CAPACITY);break;}struct walk_direction*d=&r->directions[r->steps++];memset(d,0,sizeof(*d));d->first=i;d->kind=kind;strncpy(d->name,name,WALK_NAME-1);}
   struct walk_direction*d=&r->directions[r->steps-1];d->last=i+1;if(UINT32_MAX-d->cm<j->path_cm[i+1]){wpg_fail(j,WALK_CAPACITY);break;}d->cm+=j->path_cm[i+1];j->cursor++;
  }
 }
 return j->state==WPG_DONE?WPG_FINISHED:j->need!=UINT32_MAX?WPG_WAIT:WPG_WORKING;
}
