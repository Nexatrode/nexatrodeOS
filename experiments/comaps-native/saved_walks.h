/* SPDX-License-Identifier: Apache-2.0
 * Private endpoint plans, never persisted graph paths or turn instructions.
 * Coordinates are absolute longitude / Mercator degrees, independent of origin.
 */
#pragma once
#define SAVED_WALK_MAX 6u
#define SAVED_WALK_MAGIC 0x31534b4c4157584eULL
struct saved_walk {char name[64],labels[2][64];double ends[4];uint32_t region,reserved;uint64_t version;uint8_t graph[32],identity[16];};
struct saved_walks {uint64_t magic;uint32_t count,reserved;struct saved_walk items[SAVED_WALK_MAX];uint8_t pad[48];};
_Static_assert(sizeof(struct saved_walk)==288&&sizeof(struct saved_walks)==1792,"saved walks ABI");
static inline bool saved_walks_valid(const struct saved_walks*w,unsigned regions){
 if(!w->magic){const uint8_t*p=(const void*)w;for(unsigned i=0;i<sizeof(*w);i++)if(p[i])return false;return true;}
 if(w->magic!=SAVED_WALK_MAGIC||w->reserved||w->count>SAVED_WALK_MAX)return false;
 for(unsigned i=0;i<w->count;i++){const struct saved_walk*r=&w->items[i];
  if(!r->name[0]||!memchr(r->name,0,64)||!r->labels[0][0]||!r->labels[1][0]||!memchr(r->labels[0],0,64)||!memchr(r->labels[1],0,64)||r->region>=regions||r->reserved||!r->version)return false;
  for(unsigned j=0;j<4;j++)if(!isfinite(r->ends[j])||fabs(r->ends[j])>(j%2?181:180))return false;
 }
 return true;
}
