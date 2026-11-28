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
#define WALK_NODES 65536u
#define WALK_ARCS 196608u
#define WALK_BYTES (3u*1024*1024)
#define WALK_PATH 4096u
#define WALK_BATCH 128u
struct walk_node {float x,y;uint32_t first,count;};
struct walk_arc {uint32_t to,cm;};
struct walk_graph {const struct walk_node*node;const struct walk_arc*arc;unsigned nodes,arcs;};
struct walk_point {float x,y;};
static inline struct walk_point walk_point_from_view(unsigned width,unsigned top,unsigned bottom,double cx,double cy,double units,double x,double y){return (struct walk_point){cx+(x-width*.5)*units,cy+((top+(double)bottom)*.5-y)*units};}
enum {WALK_IDLE=0,WALK_WORK=1,WALK_READY=2,WALK_NO_PATH=3,WALK_TOO_FAR=4,WALK_CAPACITY=5,WALK_CANCELLED=6,WALK_BAD_GRAPH=7};
struct walk_result {uint64_t revision,cm;uint32_t status,count,visited,total,snap_start_cm,snap_end_cm;struct walk_point points[WALK_PATH];};
struct walk_job {uint64_t distance[WALK_NODES];uint32_t parent[WALK_NODES],heap[WALK_NODES],position[WALK_NODES];uint8_t closed[WALK_NODES];unsigned size,start,end;struct walk_result result;};
_Static_assert(sizeof(struct walk_node)==16&&sizeof(struct walk_arc)==8,"walking v1 ABI");
static inline bool walk_graph_read(struct walk_graph*g,const void*bytes,size_t length,const double*b){
 uint32_t h[6];if(length<128||length>WALK_BYTES||memcmp(bytes,"NXWALK01",8))return false;memcpy(h,(const uint8_t*)bytes+8,24);
 if(h[0]!=1||h[1]<2||h[1]>WALK_NODES||!h[2]||h[2]>WALK_ARCS||h[3]!=16||h[4]!=8||h[5]!=128||length!=128+(size_t)h[1]*16+(size_t)h[2]*8)return false;
 for(unsigned i=32;i<128;i++)if(((const uint8_t*)bytes)[i])return false;
 const struct walk_node*n=(const void*)((const uint8_t*)bytes+128);const struct walk_arc*a=(const void*)(n+h[1]);unsigned at=0;
 for(unsigned i=0;i<h[1];i++){if(!isfinite(n[i].x)||!isfinite(n[i].y)||n[i].x<b[0]||n[i].y<b[1]||n[i].x>b[2]||n[i].y>b[3]||n[i].first!=at||n[i].count>64||n[i].count>h[2]-at)return false;at+=n[i].count;}
 if(at!=h[2])return false;for(unsigned i=0;i<h[2];i++)if(a[i].to>=h[1]||!a[i].cm||a[i].cm>500000)return false;
 if(g)*g=(struct walk_graph){n,a,h[1],h[2]};return true;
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
 if(j->result.revision!=revision){j->size=0;j->result.count=0;j->result.status=WALK_CANCELLED;return;}
 if(j->result.status!=WALK_WORK)return;
 for(unsigned step=0;step<WALK_BATCH;step++){
  if(!j->size){j->result.status=WALK_NO_PATH;return;}unsigned n=walk_pop(j);j->closed[n]=1;j->result.visited++;
  if(n==j->end){unsigned count=0,p=n;for(;;){if(count==WALK_PATH){j->result.status=WALK_CAPACITY;return;}j->result.points[count++]=(struct walk_point){g->node[p].x,g->node[p].y};if(p==j->start)break;p=j->parent[p];if(p>=g->nodes){j->result.status=WALK_BAD_GRAPH;return;}}
   for(unsigned i=0;i<count/2;i++){struct walk_point v=j->result.points[i];j->result.points[i]=j->result.points[count-1-i];j->result.points[count-1-i]=v;}j->result.cm=j->distance[n];j->result.count=count;j->result.status=WALK_READY;return;}
  const struct walk_node*v=&g->node[n];for(unsigned i=0;i<v->count;i++){const struct walk_arc*e=&g->arc[v->first+i];if(j->closed[e->to])continue;uint64_t d=j->distance[n]+e->cm;if(d<j->distance[e->to]){j->distance[e->to]=d;j->parent[e->to]=n;walk_push(j,e->to);}}
 }
}
