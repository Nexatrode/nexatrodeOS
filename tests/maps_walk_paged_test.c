/* SPDX-License-Identifier: Apache-2.0 */
#include "../experiments/comaps-native/walk_paged_job.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static struct walk_job work;
static struct wpg_job job;
static struct wpg_header header;
static _Alignas(8) unsigned char page[WPG_PAGE];
int main(int argc,char**argv){
 assert(argc==6);FILE*f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);size_t length=ftell(f);rewind(f);unsigned char*data=malloc(length);assert(data&&fread(data,1,length,f)==length);fclose(f);
 assert(wpg_header_read(&header,data,WPG_PAGE,length,NULL,NULL));assert(wpg_file_read(data,length,header.bounds,header.origin));
 struct walk_point a={strtod(argv[2],NULL),strtod(argv[3],NULL)},b={strtod(argv[4],NULL),strtod(argv[5],NULL)};
 wpg_begin(&job,&work,&header,a,b,75600,7);unsigned steps=0,settled_before=0;
 while(work.result.status==WALK_WORK){unsigned state=wpg_step(&job,7);assert(work.result.visited-settled_before<=128);settled_before=work.result.visited;
  if(state==WPG_WAIT){memcpy(page,data+(job.need+1)*WPG_PAGE,WPG_PAGE);assert(wpg_supply(&job,job.need,page));}
  assert(++steps<3000000);
 }
 printf("{\"status\":%u,\"cm\":%llu,\"points\":%u,\"directions\":%u,\"visited\":%u,\"reads\":%llu,\"evictions\":%llu,\"cache_bytes\":%u,\"job_bytes\":%zu,\"steps\":%u}\n",work.result.status,(unsigned long long)work.result.cm,work.result.count,work.result.steps,work.result.visited,(unsigned long long)job.reads,(unsigned long long)job.evictions,WPG_CACHE*WPG_PAGE,sizeof(job)+sizeof(work),steps);
 if(work.result.status==WALK_READY){uint64_t total=0;unsigned at=0;for(unsigned i=0;i<work.result.steps;i++){struct walk_direction*d=&work.result.directions[i];assert(d->first==at&&d->last>=at&&d->last<work.result.count);at=d->last;total+=d->cm;}assert(total==work.result.cm&&at==work.result.count-1);}
 /* Cancellation after actual page reads, followed by a clean new request. */
 wpg_begin(&job,&work,&header,a,b,75600,8);
 if(work.result.status==WALK_WORK){assert(wpg_step(&job,8)==WPG_WAIT);assert(wpg_supply(&job,job.need,data+(job.need+1)*WPG_PAGE));assert(wpg_step(&job,9)==WPG_FINISHED&&work.result.status==WALK_CANCELLED&&!work.result.steps&&!work.result.count);
  wpg_begin(&job,&work,&header,a,b,75600,10);assert(wpg_step(&job,10)==WPG_WAIT);memcpy(page,data+(job.need+1)*WPG_PAGE,WPG_PAGE);page[0]^=1;assert(!wpg_supply(&job,job.need,page)&&work.result.status==WALK_BAD_GRAPH);
 }
 /* Even a self-consistent hash cannot make malformed records acceptable. */
 static struct wpg_header bad;bad=header;
 memcpy(page,data+WPG_PAGE,WPG_PAGE);uint32_t count=65;memcpy(page+12,&count,4);map_sha256(page,WPG_PAGE,bad.hash[0]);assert(!wpg_page_read(&bad,0,page));
 unsigned arcpage=header.np;memcpy(page,data+(arcpage+1)*WPG_PAGE,WPG_PAGE);memcpy(page,&header.nodes,4);map_sha256(page,WPG_PAGE,bad.hash[arcpage]);assert(!wpg_page_read(&bad,arcpage,page));
 memcpy(page,data+(arcpage+1)*WPG_PAGE,WPG_PAGE);page[12]=1;map_sha256(page,WPG_PAGE,bad.hash[arcpage]);assert(!wpg_page_read(&bad,arcpage,page));
 unsigned namepage=header.np+header.ap;memcpy(page,data+(namepage+1)*WPG_PAGE,WPG_PAGE);memset(page,'x',64);map_sha256(page,WPG_PAGE,bad.hash[namepage]);assert(!wpg_page_read(&bad,namepage,page));
 memcpy(page,data,WPG_PAGE);uint32_t large=WPG_NODES+1;memcpy(page+12,&large,4);assert(!wpg_header_read(NULL,page,WPG_PAGE,length,NULL,NULL));
 memcpy(page,data,WPG_PAGE);page[168]=1;assert(!wpg_header_read(NULL,page,WPG_PAGE,length,NULL,NULL));assert(!wpg_header_read(NULL,data,WPG_PAGE,length-1,NULL,NULL));
 free(data);puts("PASS paged graph, bounded cache, yielding, directions distance totals, cancellation and corrupt pages");
}
