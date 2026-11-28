/* SPDX-License-Identifier: Apache-2.0
 * Runs in map_store, never on the rendering/input PD. At most one bounded
 * page in flight. A changed revision supersedes the old query at completion.
 */
#include "address_search.h"
static struct map_address_header address_header;
static struct map_address_results address_results;
static uint64_t address_revision,address_started;
static unsigned address_page,address_reads;
static char address_query[49];
static bool address_ready;
static void address_reset(void){
 address_revision=__atomic_load_n(&page()->query_revision,__ATOMIC_ACQUIRE);memcpy(address_query,page()->query_text,49);address_query[48]=0;
 memset(&address_results,0,sizeof(address_results));address_results.revision=address_revision;address_page=address_reads=0;address_started=us();
}
static void address_next(void){
 if(address_revision!=__atomic_load_n(&page()->query_revision,__ATOMIC_ACQUIRE))address_reset();
 char folded[49];map_address_fold(folded,address_query,sizeof(folded));
 while(folded[0]&&address_page<address_header.pages&&!map_address_maybe(address_header.page[address_page].bloom,folded))address_page++;
 if(!folded[0]||address_page==address_header.pages){
  memcpy((void*)map_store_bytes,&address_results,sizeof(address_results));target_length=sizeof(address_results);page()->query_reply=address_revision;page()->query_pages=address_reads;page()->query_us=us()-address_started;done(MAP_STORE_OK);return;
 }
 const struct map_segment*s=&runtime_directory.segments[MAP_PAGE_COUNT];target_length=MAP_ADDRESS_PAGE;target_offset=MAP_IMPORT_EXTENT(region,local_regions[region].bank)+s->offset+MAP_ADDRESS_HEADER+(uint64_t)address_page*MAP_ADDRESS_PAGE;target_digest=address_header.page[address_page].digest;offset=0;phase=2;read_start=us();address_reads++;read_next();
}
static bool address_request(void){
 if(!address_ready||runtime_region!=region){done(MAP_STORE_INVALID);return true;}address_reset();address_next();return true;
}
static bool address_complete(void){
 if(page()->command==MAP_STORE_SEARCH&&runtime_region==region&&local_regions[region].present==2&&runtime_directory.address_index){
  if(!map_address_header_read(&address_header,(void*)map_store_bytes,target_length)||runtime_directory.segments[MAP_PAGE_COUNT].length!=MAP_ADDRESS_HEADER+(uint64_t)address_header.pages*MAP_ADDRESS_PAGE)return false;
  address_ready=true;page()->query_count=address_header.count;return true;
 }
 if(page()->command!=MAP_STORE_QUERY)return true;
 double b[]={runtime_directory.bounds[0]-runtime_directory.origin[0]-.001,runtime_directory.bounds[1]-runtime_directory.origin[1]-.001,runtime_directory.bounds[2]-runtime_directory.origin[0]+.001,runtime_directory.bounds[3]-runtime_directory.origin[1]+.001};
 if(!map_address_page_read(&address_header,address_page,(void*)map_store_bytes,target_length,b))return false;
 if(address_revision==__atomic_load_n(&page()->query_revision,__ATOMIC_ACQUIRE)){
  unsigned n=address_header.count-address_page*64;if(n>64)n=64;const struct map_address_entry*e=(void*)map_store_bytes;for(unsigned i=0;i<n;i++)map_address_add(&address_results,&e[i],address_query);address_page++;
 }
 address_next();return true;
}
