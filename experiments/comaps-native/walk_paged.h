/* SPDX-License-Identifier: Apache-2.0
 * Authenticated-by-directory page hashes detect damage, not map authorship.
 */
#pragma once
#include "walk.h"
void map_sha256(const void*,size_t,uint8_t[32]);
#define WPG_PAGE 16384u
#define WPG_PAGES 504u
#define WPG_NODES 131072u
#define WPG_ARCS 262144u
#define WPG_CACHE 64u
struct wpg_header {uint32_t nodes,arcs,names,pages,np,ap,sp;double bounds[4],origin[2];char label[64];uint8_t hash[WPG_PAGES][32];};
struct wpg_arc {uint32_t to,cm,name,reserved;};
static inline bool wpg_zero(const uint8_t*p,size_t n){for(size_t i=0;i<n;i++)if(p[i])return false;return true;}
static inline bool wpg_string(const char*s){const char*e=memchr(s,0,64);if(!e)return false;for(const char*p=s;p<e;p++)if((unsigned char)*p<32||(unsigned char)*p==127)return false;return wpg_zero((const void*)e,64-(e-s));}
static inline bool wpg_header_read(struct wpg_header*out,const void*bytes,size_t n,size_t length,const double*b,const double*origin){
 if(n!=WPG_PAGE||memcmp(bytes,"NXWPG001",8))return false;const uint8_t*p=bytes;uint32_t v[10];uint64_t size;memcpy(v,p+8,40);memcpy(&size,p+48,8);
 if(v[0]!=1||v[1]<2||v[1]>WPG_NODES||!v[2]||v[2]>WPG_ARCS||!v[3]||v[3]>WALK_NAMES||v[4]!=WPG_PAGE||v[5]>WPG_PAGES||v[6]!=(v[1]+1023)/1024||v[7]!=(v[2]+1023)/1024||v[8]!=(v[3]+255)/256||v[5]!=v[6]+v[7]+v[8]||v[9]||size!=length||size!=(uint64_t)(v[5]+1)*WPG_PAGE)return false;
 double bounds[4],o[2];memcpy(bounds,p+56,32);memcpy(o,p+88,16);for(unsigned i=0;i<4;i++)if(!isfinite(bounds[i])||fabs(bounds[i])>181||(b&&fabs(bounds[i]-b[i])>1e-10))return false;
 for(unsigned i=0;i<2;i++)if(!isfinite(o[i])||fabs(o[i])>180||(origin&&fabs(o[i]-origin[i])>1e-10))return false;
 if(bounds[0]>=bounds[2]||bounds[1]>=bounds[3]||!wpg_string((const char*)p+104)||!p[104]||!wpg_zero(p+168,88)||!wpg_zero(p+256+v[5]*32,WPG_PAGE-256-v[5]*32))return false;
 if(out){memset(out,0,sizeof(*out));out->nodes=v[1];out->arcs=v[2];out->names=v[3];out->pages=v[5];out->np=v[6];out->ap=v[7];out->sp=v[8];memcpy(out->bounds,bounds,32);memcpy(out->origin,o,16);memcpy(out->label,p+104,64);memcpy(out->hash,p+256,v[5]*32);}return true;
}
static inline bool wpg_page_read(const struct wpg_header*h,unsigned index,const void*bytes){
 if(index>=h->pages)return false;uint8_t hash[32];map_sha256(bytes,WPG_PAGE,hash);if(memcmp(hash,h->hash[index],32))return false;
 unsigned count,stride;
 if(index<h->np){count=h->nodes-index*1024;if(count>1024)count=1024;stride=16;const struct walk_node*n=bytes;for(unsigned i=0;i<count;i++)if(!isfinite(n[i].x)||!isfinite(n[i].y)||n[i].x<h->bounds[0]-1e-6||n[i].x>h->bounds[2]+1e-6||n[i].y<h->bounds[1]-1e-6||n[i].y>h->bounds[3]+1e-6||n[i].first>h->arcs||n[i].count>64||n[i].count>h->arcs-n[i].first)return false;}
 else if(index<h->np+h->ap){count=h->arcs-(index-h->np)*1024;if(count>1024)count=1024;stride=16;const struct wpg_arc*a=bytes;for(unsigned i=0;i<count;i++)if(a[i].to>=h->nodes||!a[i].cm||a[i].cm>500000||a[i].name>=h->names||a[i].reserved)return false;}
 else{count=h->names-(index-h->np-h->ap)*256;if(count>256)count=256;stride=64;for(unsigned i=0;i<count;i++)if(!wpg_string((const char*)bytes+i*64))return false;}
 return wpg_zero((const uint8_t*)bytes+count*stride,WPG_PAGE-count*stride);
}
static inline bool wpg_file_read(const void*bytes,size_t length,const double*b,const double*o){
 static struct wpg_header header;if(length<WPG_PAGE||!wpg_header_read(&header,bytes,WPG_PAGE,length,b,o))return false;
 for(unsigned i=0;i<header.pages;i++)if(!wpg_page_read(&header,i,(const uint8_t*)bytes+(i+1)*WPG_PAGE))return false;
 unsigned at=0;const struct walk_node*n=(const void*)((const uint8_t*)bytes+WPG_PAGE);for(unsigned i=0;i<header.nodes;i++){if(n[i].first!=at)return false;at+=n[i].count;}return at==header.arcs;
}
