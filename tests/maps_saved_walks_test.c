/* SPDX-License-Identifier: Apache-2.0 */
#include <assert.h>
#include <stdint.h>
#include <stdbool.h>
#include <string.h>
#include <math.h>
#include <stdio.h>
#include "../experiments/comaps-native/saved_walks.h"
int main(void){
 struct saved_walks w={0};assert(saved_walks_valid(&w,4));w.pad[0]=1;assert(!saved_walks_valid(&w,4));memset(&w,0,sizeof(w));
 w.magic=SAVED_WALK_MAGIC;w.count=1;struct saved_walk*p=&w.items[0];strcpy(p->name,"Public test walk");strcpy(p->labels[0],"Start");strcpy(p->labels[1],"End");p->ends[0]=p->ends[2]=9.5;p->ends[1]=p->ends[3]=53.6;p->region=3;p->version=1;assert(saved_walks_valid(&w,4));
 p->ends[0]=NAN;assert(!saved_walks_valid(&w,4));p->ends[0]=181;assert(!saved_walks_valid(&w,4));p->ends[0]=9.5;p->version=0;assert(!saved_walks_valid(&w,4));p->version=1;p->region=4;assert(!saved_walks_valid(&w,4));p->region=3;memset(p->name,'x',64);assert(!saved_walks_valid(&w,4));p->name[63]=0;assert(saved_walks_valid(&w,4));p->version=0x100000001ULL;assert(saved_walks_valid(&w,4));p->reserved=1;assert(!saved_walks_valid(&w,4));p->reserved=0;for(unsigned i=1;i<SAVED_WALK_MAX;i++)w.items[i]=*p;w.count=SAVED_WALK_MAX;assert(saved_walks_valid(&w,4));w.count=7;assert(!saved_walks_valid(&w,4));
 puts("PASS saved walk schema, finite coordinates, names, region and capacity validation");
}
