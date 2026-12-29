/* SPDX-License-Identifier: BSD-2-Clause */
#include <microkit.h>
#include <stdint.h>
#include "worker_agent_microkit_transport.h"
#include "worker_agent_wire.h"

/* Microkit patches this setvar address during image construction. Keep a
 * nonzero sentinel in initialized data because startup clears BSS after the
 * patch; real shared pages are page-aligned and therefore greater than 1. */
uintptr_t browser_worker_agent_page = 1;

#ifndef LADYBIRD_WORKER_SERVICE
#define LADYBIRD_WORKER_SERVICE 0
#endif

#if !LADYBIRD_WORKER_SERVICE
uintptr_t browser_worker_agent_page_2 = 1;
#endif

#if LADYBIRD_WORKER_SERVICE
void native_worker_arm_wakeup(uint64_t delay_us)
{
    /* The sDDF timeout operation takes a relative delay in nanoseconds.
     * Web timers use signed 32-bit millisecond intervals. */
    microkit_mr_set(0, delay_us * 1000);
    (void)microkit_ppcall(LADYBIRD_WORKER_TIMER_CHANNEL, microkit_msginfo_new(1, 1));
}
#endif

static LadybirdWorkerAgentPage* shared_page(unsigned slot)
{
    uintptr_t address = browser_worker_agent_page;
#if !LADYBIRD_WORKER_SERVICE
    if (slot == 1)
        address = browser_worker_agent_page_2;
#else
    (void)slot;
#endif
    if (address <= 1 || (address & (_Alignof(LadybirdWorkerAgentPage) - 1)) != 0)
        return NULL;
    return (LadybirdWorkerAgentPage*)address;
}

int native_worker_slot_available(unsigned slot)
{
    return slot < LADYBIRD_WORKER_SLOT_COUNT && shared_page(slot) != NULL;
}

static unsigned worker_slot(uint64_t agent_id)
{
    return agent_id % LADYBIRD_WORKER_SLOT_COUNT;
}

static microkit_channel peer_channel_for_lane(uint16_t kind, unsigned slot)
{
    unsigned lane = kind == LADYBIRD_WORKER_START || kind == LADYBIRD_WORKER_MESSAGE
        || kind == LADYBIRD_WORKER_TERMINATE ? 0 : 1;
    return LADYBIRD_WORKER_SERVICE ? lane : 8 + slot * 2 + lane;
}

static LadybirdWorkerMailbox* mailbox_for_kind(LadybirdWorkerAgentPage* page,
    uint16_t kind)
{
    if (kind == LADYBIRD_WORKER_START || kind == LADYBIRD_WORKER_MESSAGE
        || kind == LADYBIRD_WORKER_TERMINATE)
        return &page->request;
    if (kind == LADYBIRD_WORKER_STARTED || kind == LADYBIRD_WORKER_START_FAILED
        || kind == LADYBIRD_WORKER_MESSAGE_EVENT || kind == LADYBIRD_WORKER_EXCEPTION
        || kind == LADYBIRD_WORKER_CLOSED)
        return &page->event;
    return NULL;
}

static int kind_is_local(uint16_t kind)
{
    int browser_command = kind == LADYBIRD_WORKER_START
        || kind == LADYBIRD_WORKER_MESSAGE || kind == LADYBIRD_WORKER_TERMINATE;
    return LADYBIRD_WORKER_SERVICE ? !browser_command : browser_command;
}

/* Publish one lifecycle or port packet and notify its peer. The caller owns
 * sequencing and must retry STATUS_FULL from its event-loop queue. */
int native_worker_agent_publish(uint16_t kind, uint32_t status,
    uint64_t agent_id, uint64_t owner_token, uint32_t port_id, uint64_t sequence,
    uint8_t const* payload, uint32_t payload_length)
{
    unsigned slot = worker_slot(agent_id);
    LadybirdWorkerAgentPage* page = shared_page(slot);
    LadybirdWorkerMailbox* mailbox;
    if (page == NULL) {
        microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-INVALID|page-null\n");
        return LADYBIRD_WORKER_STATUS_INVALID;
    }
    if (!kind_is_local(kind)) {
        microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-INVALID|kind-not-local\n");
        return LADYBIRD_WORKER_STATUS_INVALID;
    }
    mailbox = mailbox_for_kind(page, kind);
    if (mailbox == NULL)
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (!ladybird_worker_mailbox_publish(mailbox, kind, status, agent_id,
            owner_token, port_id, sequence, payload, payload_length)) {
        uint32_t state = __atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE);
        int valid = ladybird_worker_mailbox_is_valid(mailbox);
        if (state == LADYBIRD_WORKER_MAILBOX_READY && valid) {
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-FAILED|mailbox-full\\n");
            return LADYBIRD_WORKER_STATUS_FULL;
        }
        if (state == LADYBIRD_WORKER_MAILBOX_EMPTY)
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-FAILED|empty-invalid\\n");
        else if (state == LADYBIRD_WORKER_MAILBOX_READY)
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-FAILED|ready-corrupt\\n");
        else
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|PUBLISH-FAILED|bad-state\\n");
        return LADYBIRD_WORKER_STATUS_INVALID;
    }
    microkit_channel peer_channel = peer_channel_for_lane(kind, slot);
    if (LADYBIRD_WORKER_SERVICE) {
        if (kind == LADYBIRD_WORKER_MESSAGE_EVENT)
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|service-event-channel-1\n");
        else
            microkit_dbg_puts("NEXA-WORKER|TRANSPORT|service-other-event-channel-1\n");
    } else if (kind == LADYBIRD_WORKER_MESSAGE) {
        microkit_dbg_puts("NEXA-WORKER|TRANSPORT|browser-message-channel-8\n");
    } else {
        microkit_dbg_puts("NEXA-WORKER|TRANSPORT|browser-other-message-channel-8\n");
    }
    microkit_notify(peer_channel);
    return LADYBIRD_WORKER_STATUS_OK;
}

/* Consume the one packet addressed to this side. `expected_kind` prevents
 * lifecycle and MessagePort traffic from being confused on a shared lane.
 * The length and sequence outputs are set after identity validation even
 * when capacity is too small, allowing a bounded retry without data loss. */
int native_worker_agent_receive(uint16_t expected_kind, uint64_t agent_id,
    uint64_t owner_token, uint32_t port_id, uint8_t* payload,
    uint32_t payload_capacity,
    uint32_t* payload_length_out, uint64_t* sequence_out, uint32_t* status_out,
    uint16_t* actual_kind_out, uint64_t* actual_agent_id_out,
    uint64_t* actual_owner_token_out, uint32_t* actual_port_id_out)
{
    unsigned slot = worker_slot(agent_id);
    LadybirdWorkerAgentPage* page = shared_page(slot);
    LadybirdWorkerMailbox* mailbox;
    if (payload_length_out == NULL || sequence_out == NULL || status_out == NULL
        || actual_kind_out == NULL || actual_agent_id_out == NULL
        || actual_owner_token_out == NULL || actual_port_id_out == NULL)
        return LADYBIRD_WORKER_STATUS_INVALID;
    *payload_length_out = 0;
    *sequence_out = 0;
    *status_out = LADYBIRD_WORKER_STATUS_EMPTY;
    *actual_kind_out = 0;
    *actual_agent_id_out = 0;
    *actual_owner_token_out = 0;
    *actual_port_id_out = 0;
    if (page == NULL || (expected_kind != 0 && kind_is_local(expected_kind)))
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (expected_kind != LADYBIRD_WORKER_START
        && (agent_id == 0 || owner_token == 0))
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (expected_kind == 0) {
        mailbox = LADYBIRD_WORKER_SERVICE ? &page->request : &page->event;
    } else {
        mailbox = mailbox_for_kind(page, expected_kind);
        if (mailbox == NULL)
            return LADYBIRD_WORKER_STATUS_INVALID;
    }
    if (__atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE)
        != LADYBIRD_WORKER_MAILBOX_READY)
        return LADYBIRD_WORKER_STATUS_EMPTY;
    int is_start_admission = expected_kind == LADYBIRD_WORKER_START
        && LADYBIRD_WORKER_SERVICE && agent_id == 0 && owner_token == 0;
    if (!ladybird_worker_mailbox_is_valid(mailbox))
        return LADYBIRD_WORKER_STATUS_INVALID;
    /* The request/event lane is shared by MessagePort and lifecycle packets.
     * A valid packet of another kind belongs to a different consumer; leave
     * it in place without reporting a malformed envelope. */
    if (expected_kind != 0 && mailbox->kind != expected_kind)
        return LADYBIRD_WORKER_STATUS_EMPTY;
    if (kind_is_local(mailbox->kind)
        || (!is_start_admission && (mailbox->agent_id != agent_id
            || mailbox->owner_token != owner_token)))
        return LADYBIRD_WORKER_STATUS_INVALID;
    uint16_t actual_kind = mailbox->kind;
    uint32_t length = mailbox->payload_length;
    uint64_t sequence = mailbox->sequence;
    uint32_t status = mailbox->status;
    *payload_length_out = length;
    *sequence_out = sequence;
    *status_out = status;
    *actual_kind_out = actual_kind;
    *actual_agent_id_out = mailbox->agent_id;
    *actual_owner_token_out = mailbox->owner_token;
    *actual_port_id_out = mailbox->port_id;
    if (expected_kind != 0 && expected_kind != LADYBIRD_WORKER_START
        && expected_kind != LADYBIRD_WORKER_MESSAGE
        && expected_kind != LADYBIRD_WORKER_MESSAGE_EVENT && port_id != 0)
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (expected_kind == LADYBIRD_WORKER_START && port_id != 0
        && port_id != mailbox->port_id)
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (expected_kind != 0 && (expected_kind == LADYBIRD_WORKER_MESSAGE
        || expected_kind == LADYBIRD_WORKER_MESSAGE_EVENT)
        && (port_id == 0 || port_id != mailbox->port_id))
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (expected_kind == 0 && port_id != 0 && port_id != mailbox->port_id)
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (length > payload_capacity || (length != 0 && payload == NULL))
        return LADYBIRD_WORKER_STATUS_FULL;
    for (uint32_t i = 0; i < length; ++i)
        payload[i] = mailbox->payload[i];
    /* Start admission deliberately receives with agent_id=owner_token=0,
     * before the service has adopted the request. Consume against the
     * identity validated in the packet, or that one permitted wildcard would
     * never be acknowledged. */
    if (!ladybird_worker_mailbox_consume(mailbox, *actual_agent_id_out,
            *actual_owner_token_out, *actual_port_id_out,
            sequence, actual_kind))
        return LADYBIRD_WORKER_STATUS_INVALID;
    /* The acknowledgement is sent over the same paired channel that delivered
     * this packet, waking a producer that may have a queued next message. */
    microkit_notify(peer_channel_for_lane(actual_kind, slot));
    return LADYBIRD_WORKER_STATUS_OK;
}

/* Start a fresh single-agent slot only after both domains have been quiesced.
 * This is intentionally not called from the current browser build. */
int native_worker_agent_reset(void)
{
    LadybirdWorkerAgentPage* page = shared_page(0);
    if (page == NULL)
        return LADYBIRD_WORKER_STATUS_INVALID;
    if (__atomic_load_n(&page->request.state, __ATOMIC_ACQUIRE)
            != LADYBIRD_WORKER_MAILBOX_EMPTY
        || __atomic_load_n(&page->event.state, __ATOMIC_ACQUIRE)
            != LADYBIRD_WORKER_MAILBOX_EMPTY)
        return LADYBIRD_WORKER_STATUS_FULL;
    ladybird_worker_mailbox_reset(&page->request);
    ladybird_worker_mailbox_reset(&page->event);
    return LADYBIRD_WORKER_STATUS_OK;
}

int native_worker_agent_event_pending(void)
{
    LadybirdWorkerAgentPage* page = shared_page(0);
    if (page == NULL)
        return 0;
    return __atomic_load_n(&page->event.state, __ATOMIC_ACQUIRE)
        == LADYBIRD_WORKER_MAILBOX_READY;
}
