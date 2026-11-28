/* SPDX-License-Identifier: Apache-2.0 */
#include "../experiments/comaps-native/walk.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static struct walk_job job;
static struct walk_graph graph;
static unsigned char tiny[128+5*16+4*8];
static void run(unsigned a,unsigned b){walk_begin(&job,&graph,(struct walk_point){graph.node[a].x,graph.node[a].y},(struct walk_point){graph.node[b].x,graph.node[b].y},75600,1);unsigned n=0;while(job.result.status==WALK_WORK){walk_step(&job,&graph,1);assert(++n<10000);}}
int main(int argc,char**argv){
 struct walk_point touch=walk_point_from_view(360,64,658,0,0,.001,180,391);assert(fabs(touch.x)<1e-9&&fabs(touch.y+.03)<1e-6);
 touch=walk_point_from_view(560,64,324,0,0,.001,180,94);assert(fabs(touch.x+.1)<1e-6&&fabs(touch.y-.1)<1e-6);
 memcpy(tiny,"NXWALK01",8);uint32_t h[]={1,5,4,16,8,128};memcpy(tiny+8,h,sizeof(h));struct walk_node*n=(void*)(tiny+128);struct walk_arc*e=(void*)(n+5);
 /* Node 3 crosses node 1 in XY but has a distinct OSM ID and no connection. */
 n[0]=(struct walk_node){0,0,0,1};n[1]=(struct walk_node){.001,0,1,1};n[2]=(struct walk_node){.002,0,2,0};n[3]=(struct walk_node){.001,0,2,1};n[4]=(struct walk_node){.001,.001,3,1};e[0]=(struct walk_arc){1,10000};e[1]=(struct walk_arc){2,12000};e[2]=(struct walk_arc){4,9000};e[3]=(struct walk_arc){3,9000};double bounds[]={-1,-1,1,1};assert(walk_graph_read(&graph,tiny,sizeof(tiny),bounds));
 run(0,2);assert(job.result.status==WALK_READY&&job.result.cm==22000&&job.result.count==3);run(2,0);assert(job.result.status==WALK_NO_PATH);run(0,4);assert(job.result.status==WALK_NO_PATH);run(0,0);assert(job.result.status==WALK_READY&&job.result.cm==0&&job.result.count==1);
 walk_begin(&job,&graph,(struct walk_point){0,0},(struct walk_point){1,1},75600,2);assert(job.result.status==WALK_TOO_FAR);
 walk_begin(&job,&graph,(struct walk_point){0,0},(struct walk_point){.002,0},75600,2);walk_step(&job,&graph,3);assert(job.result.status==WALK_CANCELLED&&!job.result.count);
 e[0].to=5;assert(!walk_graph_read(NULL,tiny,sizeof(tiny),bounds));e[0].to=1;n[0].x=NAN;assert(!walk_graph_read(NULL,tiny,sizeof(tiny),bounds));
 /* Longer chains prove yielding and cancellation after real progress. */
 static unsigned char chain[128+4100*16+4099*8];memcpy(chain,"NXWALK01",8);uint32_t ch[]={1,4100,4099,16,8,128};memcpy(chain+8,ch,sizeof(ch));struct walk_node*cn=(void*)(chain+128);struct walk_arc*ce=(void*)(cn+4100);
 for(unsigned i=0;i<4100;i++){cn[i]=(struct walk_node){i*0.000001f,0,i<4099?i:4099,i<4099?1:0};if(i<4099)ce[i]=(struct walk_arc){i+1,100};}
 assert(walk_graph_read(&graph,chain,sizeof(chain),bounds));walk_begin(&job,&graph,(struct walk_point){0,0},(struct walk_point){cn[4099].x,0},75600,4);walk_step(&job,&graph,4);assert(job.result.status==WALK_WORK&&job.result.visited==WALK_BATCH);walk_step(&job,&graph,5);assert(job.result.status==WALK_CANCELLED&&!job.result.count);
 run(0,4099);assert(job.result.status==WALK_CAPACITY&&!job.result.count);
 if(argc==6){FILE*f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);long size=ftell(f);rewind(f);void*data=malloc(size);assert(data&&fread(data,1,size,f)==(size_t)size);fclose(f);assert(walk_graph_read(&graph,data,size,bounds));
  struct walk_point a={strtod(argv[2],NULL),strtod(argv[3],NULL)},b={strtod(argv[4],NULL),strtod(argv[5],NULL)};walk_begin(&job,&graph,a,b,75600,9);unsigned batches=0;while(job.result.status==WALK_WORK){walk_step(&job,&graph,9);assert(++batches<10000);}printf("{\"status\":%u,\"cm\":%llu,\"points\":%u,\"visited\":%u,\"batches\":%u,\"start\":%u,\"end\":%u,\"memory\":%zu}\n",job.result.status,(unsigned long long)job.result.cm,job.result.count,job.result.visited,batches,job.start,job.end,sizeof(job)+WALK_BYTES);free(data);
 }
 puts("PASS directed routes, grade-separated crossings, disconnected endpoints, identical endpoints, far endpoints, cancellation and malformed graphs");
}
