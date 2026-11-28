/* SPDX-License-Identifier: Apache-2.0
 * Real paged-query worker, mocked asynchronous disk completion only.
 */
#define MAP_IMPORT 1
#define MAP_LARGE_IMPORT 1
#include "../experiments/comaps-native/paged_format.h"
#include "../experiments/comaps-native/import_format.h"
#include "../experiments/comaps-native/address_search.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <stdatomic.h>
static struct map_store_page control;
static struct map_local_region local_regions[4];
static struct map_directory runtime_directory;
static unsigned region=3,runtime_region=3,phase;
static size_t target_length,offset;
static uint64_t target_offset,read_start;
static const uint8_t*target_digest;
static uintptr_t map_store_bytes;
static uint8_t*source;static size_t source_length;
static bool pending,finished;static unsigned error;
static struct map_store_page*page(void){return &control;}
static uint64_t us(void){static uint64_t n;return ++n;}
static void done(unsigned e){error=e;finished=true;}
static void read_next(void){assert(!pending&&target_length==MAP_ADDRESS_PAGE&&offset==0);pending=true;}
#include "../experiments/comaps-native/address_store.h"
static void query(const char*q){memset(control.query_text,0,49);strncpy(control.query_text,q,48);control.query_revision++;control.command=MAP_STORE_QUERY;finished=false;error=0;pending=false;assert(address_request());}
static void step(void){assert(pending);pending=false;uint64_t at=target_offset-MAP_IMPORT_EXTENT(3,0);assert(at>=MAP_ADDRESS_HEADER&&at+target_length<=source_length);memcpy((void*)map_store_bytes,source+at,target_length);uint8_t digest[32];map_sha256((void*)map_store_bytes,target_length,digest);if(memcmp(digest,target_digest,32)||!address_complete())done(MAP_STORE_CORRUPT);}
static void pump(void){for(unsigned i=0;!finished;i++){assert(i<MAP_ADDRESS_PAGES*2);step();}}
int main(int argc,char**argv){
 assert(argc==2);FILE*f=fopen(argv[1],"rb");assert(f);fseek(f,0,SEEK_END);source_length=ftell(f);rewind(f);source=malloc(source_length);assert(source&&fread(source,1,source_length,f)==source_length);fclose(f);map_store_bytes=(uintptr_t)calloc(1,MAP_ADDRESS_HEADER);assert(map_store_bytes);
 assert(map_address_header_read(&address_header,source,MAP_ADDRESS_HEADER));address_ready=true;runtime_directory.address_index=true;runtime_directory.bounds[0]=runtime_directory.bounds[1]=-1;runtime_directory.bounds[2]=runtime_directory.bounds[3]=1;
 query("landstrasse 92");pump();assert(!error);struct map_address_results*r=(void*)map_store_bytes;assert(r->count&&r->revision==control.query_revision&&!strcmp(r->entry[0].name,"Landstrasse 92"));
 query("a");for(unsigned n=0;n<3;n++)step();strcpy(control.query_text,"residence hotel");control.query_revision++;pump();assert(!error&&r->revision==control.query_revision&&r->count==1&&!strcmp(r->entry[0].name,"Residence Hotel"));
 query("a");step();control.query_text[0]=0;control.query_revision++;pump();assert(!error&&!r->count&&r->revision==control.query_revision);
 query("a");size_t at=target_offset-MAP_IMPORT_EXTENT(3,0);source[at]^=1;step();assert(error==MAP_STORE_CORRUPT);source[at]^=1;
 address_ready=false;query("cafe");assert(error==MAP_STORE_INVALID);
 free(source);free((void*)map_store_bytes);puts("PASS asynchronous real query worker: completion, replacement, cancellation, corruption and unopened-index rejection");
}
