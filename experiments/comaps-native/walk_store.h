/* SPDX-License-Identifier: Apache-2.0
 * Storage-worker graph cache and cooperative, bounded routing activations.
 * Parent lock erases this entire writable image along with endpoints/results.
 */
#include "walk.h"
static uint64_t walk_cache_words[WALK_BYTES/8];
static struct walk_graph walk_graph;
static struct walk_job walk_job;
static bool walk_cached;
static uint64_t walk_started,walk_requested_revision;
static void walk_publish(void){
 memcpy((void*)map_store_bytes,&walk_job.result,sizeof(walk_job.result));target_length=sizeof(walk_job.result);page()->route_reply=walk_job.result.revision;page()->route_us=us()-walk_started;done(MAP_STORE_OK);
}
static void walk_continue(void){walk_step(&walk_job,&walk_graph,__atomic_load_n(&page()->route_revision,__ATOMIC_ACQUIRE));walk_publish();}
static void walk_start(void){
 float v[4];memcpy(v,page()->route_endpoints,sizeof(v));double latitude=atan(sinh(runtime_directory.origin[1]*3.141592653589793/180));double scale=111194.9266*cos(latitude);walk_started=us();
 walk_begin(&walk_job,&walk_graph,(struct walk_point){v[0],v[1]},(struct walk_point){v[2],v[3]},scale,walk_requested_revision);walk_continue();
}
static bool walk_loaded(void){
 if(page()->command!=MAP_STORE_ROUTE)return true;
 double b[]={runtime_directory.bounds[0]-runtime_directory.origin[0]-.001,runtime_directory.bounds[1]-runtime_directory.origin[1]-.001,runtime_directory.bounds[2]-runtime_directory.origin[0]+.001,runtime_directory.bounds[3]-runtime_directory.origin[1]+.001};
 if(target_length>WALK_BYTES)return false;memcpy(walk_cache_words,(void*)map_store_bytes,target_length);
 if(!walk_graph_read(&walk_graph,walk_cache_words,target_length,b))return false;walk_cached=true;walk_start();return true;
}
static bool walk_request(void){
 page()->route_reply=__atomic_load_n(&page()->route_revision,__ATOMIC_ACQUIRE);
 if(runtime_region!=region||!runtime_directory.routing){done(MAP_STORE_INVALID);return true;}
 if(page()->command==MAP_STORE_ROUTE_STEP){if(!walk_cached){done(MAP_STORE_INVALID);return true;}walk_continue();return true;}
 walk_requested_revision=page()->route_reply;
 if(walk_cached){walk_start();return true;}
 const struct map_segment*s=&runtime_directory.segments[MAP_PAGE_COUNT+1];target_length=s->length;target_offset=MAP_IMPORT_EXTENT(region,local_regions[region].bank)+s->offset;target_digest=s->digest;offset=0;phase=2;read_start=us();read_next();return true;
}
