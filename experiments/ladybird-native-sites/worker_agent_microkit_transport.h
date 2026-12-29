/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Compile worker_agent_microkit_transport.c once per protection domain.
 * Browser builds use the default role; the service build defines
 * LADYBIRD_WORKER_SERVICE=1. `browser_worker_agent_page` is the SDF setvar
 * symbol for the shared 2 MiB mailbox page. */
extern uintptr_t browser_worker_agent_page;

#define LADYBIRD_WORKER_SLOT_COUNT 2u

/* The browser keeps the slot in the low bits of each unique agent ID. */
int native_worker_slot_available(unsigned slot);

int native_worker_agent_publish(uint16_t kind, uint32_t status,
    uint64_t agent_id, uint64_t owner_token, uint32_t port_id, uint64_t sequence,
    uint8_t const* payload, uint32_t payload_length);

/* expected_kind==0 accepts the next active-agent packet in the lane assigned
 * to the compiled side. The worker service may request START with agent_id
 * and owner_token both zero to admit the next start packet. Actual kind,
 * assigned identity and packet metadata are returned after validation,
 * including the port ID and on a capacity retry. For expected_kind==0, a
 * port_id of zero accepts any port and returns its ID. */
int native_worker_agent_receive(uint16_t expected_kind, uint64_t agent_id,
    uint64_t owner_token, uint32_t port_id, uint8_t* payload,
    uint32_t payload_capacity,
    uint32_t* payload_length_out, uint64_t* sequence_out,
    uint32_t* status_out, uint16_t* actual_kind_out,
    uint64_t* actual_agent_id_out, uint64_t* actual_owner_token_out,
    uint32_t* actual_port_id_out);

/* Reset only after both domains have stopped using this slot. */
int native_worker_agent_reset(void);

/* True while the peer has not consumed a worker event. */
int native_worker_agent_event_pending(void);

#define LADYBIRD_WORKER_TIMER_CHANNEL 7
/* Worker service only. A zero delay replaces a pending timeout immediately. */
void native_worker_arm_wakeup(uint64_t delay_us);

#ifdef __cplusplus
}
#endif
