/* SPDX-License-Identifier: Apache-2.0
 * Public offline search: one 16 KiB page, fixed directory and eight results.
 * Each page is hashed independently under an authenticated container root.
 */
#pragma once
#include "search.h"
void map_sha256(const void*,size_t,uint8_t[32]);
#define MAP_ADDRESS_HEADER 32768u
#define MAP_ADDRESS_PAGE 16384u
#define MAP_ADDRESS_PAGES 480u
#define MAP_ADDRESS_ROWS 64u
struct map_address_entry {char name[96],address[96],category[32];float x,y;uint32_t kind,reserved;uint64_t osm_id,pad;};
struct map_address_desc {uint8_t digest[32],bloom[32];};
struct map_address_header {uint32_t count,pages;struct map_address_desc page[MAP_ADDRESS_PAGES];};
struct map_address_results {uint64_t revision;uint32_t count,more;struct map_address_entry entry[8];};
_Static_assert(sizeof(struct map_address_entry)==256,"address record ABI");
/* Latin-1 folding plus ASCII case/spacing. Other UTF-8 remains byte exact. */
static inline void map_address_fold(char*out,const char*in,size_t cap){
 size_t n=0;bool space=false;
 while(*in&&n+1<cap){unsigned c=(unsigned char)*in++;
  if(c==0xc3&&(unsigned char)*in>=0x80&&(unsigned char)*in<=0xbf){unsigned d=(unsigned char)*in++;if((d>=0x80&&d<=0x85)||(d>=0xa0&&d<=0xa5))c='a';else if(d==0x87||d==0xa7)c='c';else if((d>=0x88&&d<=0x8b)||(d>=0xa8&&d<=0xab))c='e';else if((d>=0x8c&&d<=0x8f)||(d>=0xac&&d<=0xaf))c='i';else if(d==0x91||d==0xb1)c='n';else if((d>=0x92&&d<=0x96)||(d>=0xb2&&d<=0xb6))c='o';else if((d>=0x99&&d<=0x9c)||(d>=0xb9&&d<=0xbc))c='u';else{if(n+2>=cap)break;out[n++]=(char)0xc3;c=d;}}
  if(c==' '||c=='\t'||c==','||c=='/'||c=='-'){space=n!=0;continue;}
  if(space){if(n+2>=cap)break;out[n++]=' ';space=false;}out[n++]=c>='A'&&c<='Z'?c+32:c;
 }out[n]=0;
}
static inline void map_address_text(const struct map_address_entry*e,char out[256]){char raw[256];size_t n=0;const char*part[]={e->name,e->address,e->category};for(unsigned i=0;i<3;i++){for(const char*p=part[i];*p&&n+1<sizeof(raw);p++)raw[n++]=*p;if(n+1<sizeof(raw))raw[n++]=' ';}raw[n]=0;map_address_fold(out,raw,256);}
static inline unsigned map_address_bit(const char*p){return ((unsigned char)p[0]*31u+(unsigned char)p[1]*17u+(unsigned char)p[2])&255;}
static inline void map_address_bloom(uint8_t*b,const char*t){for(unsigned i=0;t[i]&&t[i+1]&&t[i+2];i++){unsigned k=map_address_bit(t+i);b[k/8]|=1u<<(k%8);}}
static inline bool map_address_maybe(const uint8_t*b,const char*q){for(unsigned i=0;q[i]&&q[i+1]&&q[i+2];i++){if(q[i]==' '||q[i+1]==' '||q[i+2]==' ')continue;unsigned k=map_address_bit(q+i);if(!(b[k/8]&(1u<<(k%8))))return false;}return true;}
static inline bool map_address_header_read(struct map_address_header*out,const void*raw,size_t size){
 const uint8_t*p=raw;uint32_t v[6];if(size!=MAP_ADDRESS_HEADER||memcmp(p,"NXADDR01",8))return false;memcpy(v,p+8,24);
 if(v[0]!=1||!v[1]||v[1]>MAP_ADDRESS_PAGES*64||v[2]!=(v[1]+63)/64||v[3]!=256||v[4]!=MAP_ADDRESS_PAGE||v[5]!=MAP_ADDRESS_HEADER)return false;
 for(unsigned i=32;i<64;i++)if(p[i])return false;for(unsigned i=64+v[2]*64;i<MAP_ADDRESS_HEADER;i++)if(p[i])return false;
 memset(out,0,sizeof(*out));out->count=v[1];out->pages=v[2];memcpy(out->page,p+64,v[2]*64);return true;
}
static inline bool map_address_page_read(const struct map_address_header*h,unsigned page,const void*bytes,size_t size,const double bounds[4]){
 if(page>=h->pages||size!=MAP_ADDRESS_PAGE)return false;uint8_t hash[32],bloom[32]={0};map_sha256(bytes,size,hash);if(memcmp(hash,h->page[page].digest,32))return false;
 unsigned count=h->count-page*64;if(count>64)count=64;const struct map_address_entry*e=bytes;
 for(unsigned i=0;i<count;i++){if(!e[i].name[0]||!memchr(e[i].name,0,96)||!memchr(e[i].address,0,96)||!memchr(e[i].category,0,32)||e[i].kind>3||e[i].reserved||e[i].pad||!e[i].osm_id||!isfinite(e[i].x)||!isfinite(e[i].y)||e[i].x<bounds[0]||e[i].y<bounds[1]||e[i].x>bounds[2]||e[i].y>bounds[3])return false;char text[256];map_address_text(&e[i],text);map_address_bloom(bloom,text);}
 for(unsigned i=count*256;i<MAP_ADDRESS_PAGE;i++)if(((const uint8_t*)bytes)[i])return false;
 return !memcmp(bloom,h->page[page].bloom,32);
}
/* Numeric terms must not match the middle of a larger house/postal number.
 * Non-numeric terms retain substring matching for interactive typing. */
static inline bool map_address_token(const char*text,const char*token){
 bool numeric=true;size_t n=strlen(token);for(size_t i=0;i<n;i++)if(token[i]<'0'||token[i]>'9')numeric=false;
 const char*p=text;while((p=strstr(p,token))){if(!numeric||((p==text||p[-1]<'0'||p[-1]>'9')&&(p[n]<'0'||p[n]>'9')))return true;p++;}return false;
}
static inline int map_address_rank(const struct map_address_entry*e,const char*query){
 char text[256],q[49],name[96];map_address_text(e,text);map_address_fold(q,query,sizeof(q));if(!q[0])return -1;map_address_fold(name,e->name,sizeof(name));if(!strcmp(name,q))return 0;
 char*token=q;while(*token){char*end=strchr(token,' ');if(end)*end=0;if(!map_address_token(text,token))return -1;if(!end)break;token=end+1;}
 map_address_fold(q,query,sizeof(q));return !strncmp(name,q,strlen(q))?1:2;
}
static inline bool map_address_before(const struct map_address_entry*a,const struct map_address_entry*b,const char*q){int x=map_address_rank(a,q),y=map_address_rank(b,q);if(x!=y)return x<y;int n=strcmp(a->name,b->name);return n?n<0:a->osm_id<b->osm_id;}
static inline void map_address_add(struct map_address_results*r,const struct map_address_entry*e,const char*q){
 if(map_address_rank(e,q)<0)return;unsigned at=r->count;for(unsigned i=0;i<r->count;i++){if(e->osm_id==r->entry[i].osm_id)return;if(at==r->count&&map_address_before(e,&r->entry[i],q))at=i;}
 if(r->count==8){r->more=1;if(at==8)return;}unsigned end=r->count<8?r->count++:7;for(unsigned i=end;i>at;i--)r->entry[i]=r->entry[i-1];r->entry[at]=*e;
}
