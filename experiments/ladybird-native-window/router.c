/* SPDX-License-Identifier: BSD-2-Clause
 * Trusted single-window router. Raw device queues are never mapped by the app.
 */
#include <microkit.h>
#include <stdint.h>
#include "input_handoff.h"
#include "scroll_route.h"
uintptr_t input_handoff;
static unsigned tail,dropped,x,y,modifiers;
static void deliver(unsigned kind,int a,int b,int flags){
 microkit_mr_set(0,kind);microkit_mr_set(1,(uint32_t)a);microkit_mr_set(2,(uint32_t)b);microkit_mr_set(3,(uint32_t)flags);
 microkit_msginfo reply=microkit_ppcall(1,microkit_msginfo_new(0x494e,4));
 if(microkit_msginfo_get_label(reply))microkit_dbg_puts("BROWSER_INPUT|FAIL|rejected delivery\n");
}
void init(void){} // Avoid racing the browser's startup diagnostics. Errors remain logged.
void notified(microkit_channel ch){
 if(ch)return;struct input_event_ring* ring=(void*)input_handoff;
 unsigned head=__atomic_load_n(&ring->head,__ATOMIC_ACQUIRE),lost=__atomic_load_n(&ring->dropped,__ATOMIC_ACQUIRE);
 if(head-tail>INPUT_EVENT_CAPACITY||lost!=dropped){tail=head;dropped=lost;modifiers=0;deliver(5,0,0,0);}
 int moved=0;
 while(tail!=head){struct input_event_record e=ring->events[tail++&INPUT_EVENT_MASK];if(e.reserved)continue;
  if(e.device==INPUT_DEVICE_TABLET){
   if(e.type==3 && e.value<=32767 && e.code<=1){unsigned value=e.value*(e.code?999u:1599u)/32767u;if(e.code)y=value;else x=value;moved=1;}
   else if(e.type==1 && e.code==272 && e.value<=1){if(moved){deliver(1,x,y,0);moved=0;}deliver(2,e.value,0,0);}
   else {unsigned kind;int amount,scroll_x,scroll_y;if(ladybird_native_window_scroll_route(e.type,e.code,(int32_t)e.value,x,y,&kind,&amount,&scroll_x,&scroll_y))deliver(kind,amount,scroll_x,scroll_y);}
  }else if(e.device==INPUT_DEVICE_KEYBOARD && e.type==1 && e.value<=2){
   unsigned mask=e.code==42?1:e.code==54?2:e.code==29?4:e.code==97?8:e.code==56?16:e.code==100?32:0;
   if(mask){if(e.value)modifiers|=mask;else modifiers&=~mask;}
   int flags=((modifiers&3)?1:0)|((modifiers&12)?2:0)|((modifiers&48)?4:0);
   deliver(3,e.code,e.value,flags);
  }
 }
 if(moved)deliver(1,x,y,0);
 __atomic_store_n(&ring->tail,tail,__ATOMIC_RELEASE);
}
