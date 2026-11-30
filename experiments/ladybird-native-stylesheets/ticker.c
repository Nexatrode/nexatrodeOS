/* SPDX-License-Identifier: BSD-2-Clause
 * Bounded, low-priority software tick for this disposable HVF experiment.
 * Architectural counter only; no hardware mapping, IRQ, input or disk authority.
 */
#include <stdint.h>
#include <microkit.h>
#include <sel4/sel4.h>
void init(void){
 uint64_t frequency,now,next;__asm__ volatile("mrs %0,cntfrq_el0":"=r"(frequency));
 __asm__ volatile("mrs %0,cntpct_el0":"=r"(now));next=now+frequency/100;
 for(;;){__asm__ volatile("mrs %0,cntpct_el0":"=r"(now));if(now>=next){next=now+frequency/100;microkit_notify(0);microkit_notify(1);}seL4_Yield();}
}
void notified(microkit_channel channel){(void)channel;}
