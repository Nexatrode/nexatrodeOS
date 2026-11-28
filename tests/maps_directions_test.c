/* SPDX-License-Identifier: Apache-2.0 */
#include "../experiments/comaps-native/walk.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static struct walk_job job;
static _Alignas(8) unsigned char raw[128+8*16+6*8+6*4+3*64];
static void quoted(const char*s){putchar('"');for(;*s;s++){if(*s=='"'||*s=='\\')putchar('\\');putchar(*s);}putchar('"');}
int main(int argc,char**argv){
 memcpy(raw,"NXWALK01",8);uint32_t h[]={2,8,6,16,8,128,3,64};memcpy(raw+8,h,sizeof(h));
 struct walk_node*n=(void*)(raw+128);struct walk_arc*a=(void*)(n+8);uint32_t*ids=(void*)(a+6);char*names=(void*)(ids+6);
 strcpy(names,"Main Street");strcpy(names+64,"East Road");strcpy(names+128,"Side path");
 n[0]=(struct walk_node){0,0,0,1};n[1]=(struct walk_node){.001,0,1,3};n[2]=(struct walk_node){.001,.001,4,1};n[3]=(struct walk_node){.002,.001,5,1};n[4]=(struct walk_node){.002,.002,6,0};
 /* A bridge crossing uses a separate OSM ID despite identical coordinates. */
 n[5]=(struct walk_node){.001,0,6,0};n[6]=(struct walk_node){.0005,-.001,6,0};n[7]=(struct walk_node){.0015,-.001,6,0};
 a[0]=(struct walk_arc){1,10000};a[1]=(struct walk_arc){2,11000};a[2]=(struct walk_arc){6,20000};a[3]=(struct walk_arc){7,20000};a[4]=(struct walk_arc){3,12000};a[5]=(struct walk_arc){4,13000};ids[4]=ids[5]=1;ids[2]=ids[3]=2;
 double bounds[]={-1,-1,1,1};struct walk_graph g;assert(walk_graph_read(&g,raw,sizeof(raw),bounds));
 walk_begin(&job,&g,(struct walk_point){0,0},(struct walk_point){.002,.002},75600,7);while(job.result.status==WALK_WORK)walk_step(&job,&g,7);
 struct walk_result*r=&job.result;assert(r->status==WALK_READY&&r->cm==46000&&r->steps==4);
 assert(r->directions[0].kind==WALK_START&&r->directions[0].cm==10000&&!strcmp(r->directions[0].name,"Main Street"));
 assert(r->directions[1].kind==WALK_LEFT&&r->directions[1].first==1&&r->directions[1].last==2&&r->directions[1].cm==11000);
 assert(r->directions[2].kind==WALK_RIGHT&&r->directions[2].cm==25000&&!strcmp(r->directions[2].name,"East Road"));
 assert(r->directions[3].kind==WALK_ARRIVE&&!r->directions[3].cm);
 unsigned total=0;for(unsigned i=0;i<r->steps;i++)total+=r->directions[i].cm;assert(total==r->cm);
 walk_begin(&job,&g,(struct walk_point){.002,.002},(struct walk_point){0,0},75600,8);while(r->status==WALK_WORK)walk_step(&job,&g,8);assert(r->status==WALK_NO_PATH&&!r->steps);
 /* The disconnected bridge node is never used to connect paths. */
 assert(n[5].x==n[1].x&&n[5].y==n[1].y&&!n[5].count);
 ids[0]=3;assert(!walk_graph_read(NULL,raw,sizeof(raw),bounds));ids[0]=0;
 names[63]='x';assert(!walk_graph_read(NULL,raw,sizeof(raw),bounds));names[63]=0;
 names[0]='\n';assert(!walk_graph_read(NULL,raw,sizeof(raw),bounds));names[0]='M';
 assert(!walk_graph_read(NULL,raw,sizeof(raw)-1,bounds));
 /* More than 127 real instructions fails explicitly rather than truncating. */
 static _Alignas(8) unsigned char chain[128+140*16+139*8+139*4+2*64];memcpy(chain,"NXWALK01",8);uint32_t ch[]={2,140,139,16,8,128,2,64};memcpy(chain+8,ch,sizeof(ch));
 struct walk_node*cn=(void*)(chain+128);struct walk_arc*ce=(void*)(cn+140);uint32_t*ci=(void*)(ce+139);char*ct=(void*)(ci+139);strcpy(ct,"First");strcpy(ct+64,"Second");
 for(unsigned i=0;i<140;i++){cn[i]=(struct walk_node){i*.00001,0,i<139?i:139,i<139?1:0};if(i<139){ce[i]=(struct walk_arc){i+1,100};ci[i]=i%2;}}
 assert(walk_graph_read(&g,chain,sizeof(chain),bounds));walk_begin(&job,&g,(struct walk_point){0,0},(struct walk_point){cn[139].x,0},75600,9);while(r->status==WALK_WORK)walk_step(&job,&g,9);assert(r->status==WALK_CAPACITY&&!r->count&&!r->steps);
 puts("PASS named directions, left/right turns, exact segment distances, one-way access, separate bridge IDs, malformed metadata and directions capacity");
 if(argc==2){
  FILE*f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);long size=ftell(f);rewind(f);void*data=malloc(size);assert(data&&fread(data,1,size,f)==(size_t)size);fclose(f);assert(walk_graph_read(&g,data,size,bounds));
  walk_begin(&job,&g,(struct walk_point){-.0308397,-.0288312},(struct walk_point){-.0328922,-.0350426},75600,10);while(r->status==WALK_WORK)walk_step(&job,&g,10);assert(r->status==WALK_READY);
  printf("{\"cm\":%llu,\"memory\":%zu,\"path\":[",(unsigned long long)r->cm,sizeof(job)+WALK_BYTES);for(unsigned i=0;i<r->count;i++)printf("%s%u",i?",":"",job.path[i]);printf("],\"directions\":[");
  for(unsigned i=0;i<r->steps;i++){const struct walk_direction*d=&r->directions[i];printf("%s{\"first\":%u,\"last\":%u,\"cm\":%u,\"kind\":%u,\"name\":",i?",":"",d->first,d->last,d->cm,d->kind);quoted(d->name);putchar('}');}puts("]}");free(data);
 }
}
