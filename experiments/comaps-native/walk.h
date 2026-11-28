/* SPDX-License-Identifier: Apache-2.0
 * Bounded native walking preview. Graph edges, not rendered geometry, define
 * connectivity. One indexed heap entry per vertex; no recursion/allocation.
 */
#pragma once
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <string.h>
#include <math.h>
#define WALK_NODES 131072u
#define WALK_ARCS 196608u
#define WALK_BYTES (3u*1024*1024)
#define WALK_PATH 4096u
#define WALK_BATCH 128u
#define WALK_STEPS 128u
#define WALK_NAMES 4096u
#define WALK_NAME 64u
struct walk_node {float x,y;uint32_t first,count;};
struct walk_arc {uint32_t to,cm;};
struct walk_graph {const struct walk_node*node;const struct walk_arc*arc;unsigned nodes,arcs;const uint32_t*arc_names;const char*names;unsigned name_count;};
struct walk_point {float x,y;};
static inline struct walk_point walk_point_from_view(unsigned width,unsigned top,unsigned bottom,double cx,double cy,double units,double x,double y){return (struct walk_point){cx+(x-width*.5)*units,cy+((top+(double)bottom)*.5-y)*units};}
enum {WALK_IDLE=0,WALK_WORK=1,WALK_READY=2,WALK_NO_PATH=3,WALK_TOO_FAR=4,WALK_CAPACITY=5,WALK_CANCELLED=6,WALK_BAD_GRAPH=7,WALK_OUTSIDE=8};
enum {WALK_START=0,WALK_CONTINUE,WALK_LEFT,WALK_RIGHT,WALK_UTURN,WALK_ARRIVE};
struct walk_direction {uint32_t first,last,cm,kind;char name[WALK_NAME];};
struct walk_result {uint64_t revision,cm;uint32_t status,count,visited,total,snap_start_cm,snap_end_cm;struct walk_point points[WALK_PATH];uint32_t steps;struct walk_direction directions[WALK_STEPS];};
struct walk_job {uint64_t distance[WALK_NODES];uint32_t parent[WALK_NODES],parent_arc[WALK_NODES],heap[WALK_NODES],position[WALK_NODES];uint8_t closed[WALK_NODES];unsigned size,start,end;uint32_t path[WALK_PATH];struct walk_result result;};
_Static_assert(sizeof(struct walk_node)==16&&sizeof(struct walk_arc)==8,"walking v1 ABI");
static inline bool walk_graph_read(struct walk_graph*g,const void*bytes,size_t length,const double*b){
 uint32_t h[6];if(length<128||length>WALK_BYTES||memcmp(bytes,"NXWALK01",8))return false;memcpy(h,(const uint8_t*)bytes+8,24);
 if((h[0]!=1&&h[0]!=2)||h[1]<2||h[1]>WALK_NODES||!h[2]||h[2]>WALK_ARCS||h[3]!=16||h[4]!=8||h[5]!=128)return false;
 uint32_t names=0,stride=0;size_t base=128+(size_t)h[1]*16+(size_t)h[2]*8;
 if(h[0]==2){memcpy(&names,(const uint8_t*)bytes+32,4);memcpy(&stride,(const uint8_t*)bytes+36,4);if(!names||names>WALK_NAMES||stride!=WALK_NAME)return false;}
 if(length!=base+(h[0]==2?(size_t)h[2]*4+(size_t)names*WALK_NAME:0))return false;
 for(unsigned i=h[0]==2?40:32;i<128;i++)if(((const uint8_t*)bytes)[i])return false;
 const struct walk_node*n=(const void*)((const uint8_t*)bytes+128);const struct walk_arc*a=(const void*)(n+h[1]);unsigned at=0;
 for(unsigned i=0;i<h[1];i++){if(!isfinite(n[i].x)||!isfinite(n[i].y)||n[i].x<b[0]||n[i].y<b[1]||n[i].x>b[2]||n[i].y>b[3]||n[i].first!=at||n[i].count>64||n[i].count>h[2]-at)return false;at+=n[i].count;}
 if(at!=h[2])return false;for(unsigned i=0;i<h[2];i++)if(a[i].to>=h[1]||!a[i].cm||a[i].cm>500000)return false;
 const uint32_t*an=h[0]==2?(const void*)((const uint8_t*)bytes+base):NULL;const char*text=an?(const void*)(an+h[2]):NULL;
 if(an){for(unsigned i=0;i<h[2];i++)if(an[i]>=names)return false;for(unsigned i=0;i<names;i++){const char*s=text+i*WALK_NAME;const char*end=memchr(s,0,WALK_NAME);if(!end)return false;for(const char*p=s;p<end;p++)if((unsigned char)*p<32||(unsigned char)*p==127)return false;for(const char*p=end;p<s+WALK_NAME;p++)if(*p)return false;}}
 if(g)*g=(struct walk_graph){n,a,h[1],h[2],an,text,names};return true;
}
static inline const char*walk_arc_name(const struct walk_graph*g,unsigned arc){const char*s=g->arc_names?g->names+g->arc_names[arc]*WALK_NAME:NULL;return s&&*s?s:"Unnamed path";}
static inline const char*walk_action(unsigned kind){return kind==WALK_START?"Start on":kind==WALK_LEFT?"Turn left onto":kind==WALK_RIGHT?"Turn right onto":kind==WALK_UTURN?"Turn back onto":kind==WALK_ARRIVE?"Arrive at destination":"Continue onto";}
/* Bearings use short baselines to avoid treating tiny digitization bends as
 * turns. Only junctions or road-name changes introduce a new instruction. */
static inline unsigned walk_turn(const struct walk_job*j,unsigned at){
 unsigned before=at-1,after=at+1;const struct walk_result*r=&j->result;double x=r->points[at].x,y=r->points[at].y;
 while(before&&hypot(x-r->points[before].x,y-r->points[before].y)<.00016)before--;
 while(after+1<r->count&&hypot(x-r->points[after].x,y-r->points[after].y)<.00016)after++;
 double ax=x-r->points[before].x,ay=y-r->points[before].y,bx=r->points[after].x-x,by=r->points[after].y-y;
 double angle=atan2(ax*by-ay*bx,ax*bx+ay*by)*180/3.141592653589793;
 return fabs(angle)>150?WALK_UTURN:angle>35?WALK_LEFT:angle< -35?WALK_RIGHT:WALK_CONTINUE;
}
static inline bool walk_directions(struct walk_job*j,const struct walk_graph*g){
 struct walk_result*r=&j->result;r->steps=0;
 for(unsigned i=0;i+1<r->count;i++){
  unsigned arc=j->parent_arc[j->path[i+1]];const char*name=walk_arc_name(g,arc);unsigned kind=i?walk_turn(j,i):WALK_START;
  bool next=!i||strcmp(r->directions[r->steps-1].name,name)||(g->node[j->path[i]].count>2&&kind!=WALK_CONTINUE);
  if(next){if(r->steps>=WALK_STEPS-1)return false;struct walk_direction*d=&r->directions[r->steps++];memset(d,0,sizeof(*d));d->first=i;d->kind=kind;strncpy(d->name,name,WALK_NAME-1);}
  struct walk_direction*d=&r->directions[r->steps-1];d->last=i+1;if(UINT32_MAX-d->cm<g->arc[arc].cm)return false;d->cm+=g->arc[arc].cm;
 }
 struct walk_direction*d=&r->directions[r->steps++];memset(d,0,sizeof(*d));d->first=d->last=r->count-1;d->kind=WALK_ARRIVE;return true;
}
static inline void walk_swap(struct walk_job*j,unsigned a,unsigned b){uint32_t n=j->heap[a];j->heap[a]=j->heap[b];j->heap[b]=n;j->position[j->heap[a]]=a;j->position[j->heap[b]]=b;}
static inline void walk_up(struct walk_job*j,unsigned at){while(at){unsigned p=(at-1)/2;if(j->distance[j->heap[p]]<=j->distance[j->heap[at]])break;walk_swap(j,p,at);at=p;}}
static inline void walk_push(struct walk_job*j,unsigned n){unsigned at=j->position[n];if(at==UINT32_MAX){at=j->size++;j->heap[at]=n;j->position[n]=at;}walk_up(j,at);}
static inline unsigned walk_pop(struct walk_job*j){unsigned n=j->heap[0];j->position[n]=UINT32_MAX;if(--j->size){j->heap[0]=j->heap[j->size];j->position[j->heap[0]]=0;unsigned at=0;for(;;){unsigned a=at*2+1;if(a>=j->size)break;unsigned b=a+1;if(b<j->size&&j->distance[j->heap[b]]<j->distance[j->heap[a]])a=b;if(j->distance[j->heap[at]]<=j->distance[j->heap[a]])break;walk_swap(j,at,a);at=a;}}return n;}
static inline unsigned walk_snap(const struct walk_graph*g,struct walk_point p,double scale,unsigned*cm){double best=1e100;unsigned found=0;for(unsigned i=0;i<g->nodes;i++){double x=(g->node[i].x-p.x)*scale,y=(g->node[i].y-p.y)*scale,d=x*x+y*y;if(d<best){best=d;found=i;}}*cm=best<1e12?(unsigned)ceil(sqrt(best)*100):UINT32_MAX;return found;}
static inline void walk_begin(struct walk_job*j,const struct walk_graph*g,struct walk_point a,struct walk_point b,double scale,uint64_t revision){
 memset(&j->result,0,sizeof(j->result));j->result.revision=revision;j->result.total=g->nodes;j->size=0;
 if(!isfinite(a.x)||!isfinite(a.y)||!isfinite(b.x)||!isfinite(b.y)||!isfinite(scale)||scale<1000||scale>112000){j->result.status=WALK_TOO_FAR;return;}
 j->start=walk_snap(g,a,scale,&j->result.snap_start_cm);j->end=walk_snap(g,b,scale,&j->result.snap_end_cm);
 if(j->result.snap_start_cm>10000||j->result.snap_end_cm>10000){j->result.status=WALK_TOO_FAR;return;}
 for(unsigned i=0;i<g->nodes;i++){j->distance[i]=UINT64_MAX;j->parent[i]=j->position[i]=UINT32_MAX;j->closed[i]=0;}j->distance[j->start]=0;walk_push(j,j->start);j->result.status=WALK_WORK;
}
static inline void walk_step(struct walk_job*j,const struct walk_graph*g,uint64_t revision){
 if(j->result.revision!=revision){j->size=0;j->result.count=j->result.steps=0;j->result.status=WALK_CANCELLED;return;}
 if(j->result.status!=WALK_WORK)return;
 for(unsigned step=0;step<WALK_BATCH;step++){
  if(!j->size){j->result.status=WALK_NO_PATH;return;}unsigned n=walk_pop(j);j->closed[n]=1;j->result.visited++;
  if(n==j->end){unsigned count=0,p=n;for(;;){if(count==WALK_PATH){j->result.status=WALK_CAPACITY;return;}j->path[count++]=p;if(p==j->start)break;p=j->parent[p];if(p>=g->nodes){j->result.status=WALK_BAD_GRAPH;return;}}
   for(unsigned i=0;i<count/2;i++){unsigned v=j->path[i];j->path[i]=j->path[count-1-i];j->path[count-1-i]=v;}for(unsigned i=0;i<count;i++){unsigned v=j->path[i];j->result.points[i]=(struct walk_point){g->node[v].x,g->node[v].y};}j->result.cm=j->distance[n];j->result.count=count;
   if(!walk_directions(j,g)){j->result.count=j->result.steps=0;j->result.status=WALK_CAPACITY;return;}j->result.status=WALK_READY;return;}
  const struct walk_node*v=&g->node[n];for(unsigned i=0;i<v->count;i++){const struct walk_arc*e=&g->arc[v->first+i];if(j->closed[e->to])continue;uint64_t d=j->distance[n]+e->cm;if(d<j->distance[e->to]){j->distance[e->to]=d;j->parent[e->to]=n;j->parent_arc[e->to]=v->first+i;walk_push(j,e->to);}}
 }
}
