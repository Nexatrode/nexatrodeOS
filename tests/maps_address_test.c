/* SPDX-License-Identifier: Apache-2.0 */
#include "../experiments/comaps-native/address_search.h"
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
static struct map_address_header header;
static struct map_address_results results;
static unsigned char page[MAP_ADDRESS_PAGE],directory[MAP_ADDRESS_HEADER];
int main(int argc,char**argv){
 assert(argc==2);FILE*f=fopen(argv[1],"rb");assert(f&&fread(directory,1,sizeof(directory),f)==sizeof(directory));assert(map_address_header_read(&header,directory,sizeof(directory)));assert(header.count>8192);
 double bounds[]={-1,-1,1,1};
 for(unsigned p=0;p<header.pages;p++){assert(fread(page,1,sizeof(page),f)==sizeof(page));assert(map_address_page_read(&header,p,page,sizeof(page),bounds));page[0]^=1;assert(!map_address_page_read(&header,p,page,sizeof(page),bounds));page[0]^=1;}
 const char*queries[]={"landstrasse 92","92 landstrasse","cafe","pharmacy","post mauren","residence hotel","stadtle 23","zzzznothing","a","92 landstrasse vaduz","9490 landstrasse 92"};
 for(unsigned q=0;q<sizeof(queries)/sizeof(*queries);q++){
  struct map_address_results full={0};memset(&results,0,sizeof(results));unsigned reads=0;char folded[49];map_address_fold(folded,queries[q],sizeof(folded));
  fseek(f,MAP_ADDRESS_HEADER,SEEK_SET);
  for(unsigned p=0;p<header.pages;p++){
   assert(fread(page,1,sizeof(page),f)==sizeof(page));unsigned n=header.count-p*64;if(n>64)n=64;const struct map_address_entry*e=(void*)page;
   bool maybe=map_address_maybe(header.page[p].bloom,folded);if(maybe)reads++;
   for(unsigned i=0;i<n;i++){map_address_add(&full,&e[i],queries[q]);if(maybe)map_address_add(&results,&e[i],queries[q]);}
  }
  assert(!memcmp(&full,&results,sizeof(full)));if(q<2){assert(results.count&&!strcmp(results.entry[0].name,"Landstrasse 92"));for(unsigned i=0;i<results.count;i++)assert(!strstr(results.entry[i].name,"292")&&!strstr(results.entry[i].name,"392"));}if(q==7)assert(!results.count);printf("query=%s rows=%u pages=%u/%u more=%u\n",queries[q],results.count,reads,header.pages,results.more);
 }
 directory[12]=0xff;assert(!map_address_header_read(&header,directory,sizeof(directory)));fclose(f);puts("PASS real address index, bloom completeness, bounded ranking and damaged pages");
}
