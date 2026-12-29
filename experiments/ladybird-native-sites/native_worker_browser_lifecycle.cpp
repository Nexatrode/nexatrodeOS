/* SPDX-License-Identifier: BSD-2-Clause */

#include "native_worker_browser_lifecycle.h"
#include "broker.h"
#include "worker_agent_microkit_transport.h"
#include "worker_agent_wire.h"

#include <LibWeb/HTML/WorkerAgentParent.h>
#include <LibWeb/HTML/WorkerAgentTypes.h>
#include <stdio.h>

namespace NativeWeb {

int encode_native_worker_start_request(Web::HTML::WorkerAgentStartRequest const&, u8*, u32, u32*);

struct WorkerSlot {
    u64 agent_id { 0 };
    u64 owner_token { 0 };
    u64 last_received_sequence { 0 };
    bool termination_pending { false };
    bool terminating { false };
    struct {
        u64 agent_id { 0 };
        u64 owner_token { 0 };
        u32 length { 0 };
        u8 payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
    } waiting;
};

static WorkerSlot slots[LADYBIRD_WORKER_SLOT_COUNT];
static u64 next_agent_generation = 1;

static u64 allocate_agent_id(unsigned slot)
{
    if (next_agent_generation > UINT64_MAX / LADYBIRD_WORKER_SLOT_COUNT)
        return 0;
    return next_agent_generation++ * LADYBIRD_WORKER_SLOT_COUNT + slot;
}

static void activate(WorkerSlot& slot, u64 agent_id, u64 owner_token)
{
    slot.agent_id = agent_id;
    slot.owner_token = owner_token;
    slot.last_received_sequence = 0;
    slot.termination_pending = false;
    slot.terminating = false;
}

static unsigned find_slot_for_start()
{
    // Prefer a vacant domain. A domain finishing termination may hold one
    // successor until its previous owner acknowledges the terminal event.
    unsigned closing = LADYBIRD_WORKER_SLOT_COUNT;
    for (unsigned i = 0; i < LADYBIRD_WORKER_SLOT_COUNT; ++i) {
        auto const& slot = slots[i];
        if (!native_worker_slot_available(i) || slot.waiting.agent_id)
            continue;
        if (!slot.agent_id)
            return i;
        if (slot.terminating && closing == LADYBIRD_WORKER_SLOT_COUNT)
            closing = i;
    }
    return closing;
}

Web::HTML::WorkerAgentId native_worker_browser_start(Web::HTML::WorkerAgentStartRequest&& request)
{
    auto index = find_slot_for_start();
    if (index < LADYBIRD_WORKER_SLOT_COUNT && request.owner_token != 0
        && request.agent_type == Web::Bindings::AgentType::DedicatedWorker
        && request.caller_is_secure_context && !request.url.includes_credentials()
        && NativeHTTPS::allowed(request.url)
        && request.outside_settings.origin.is_same_origin(request.url.origin())) {
        auto& slot = slots[index];
        auto& waiting = slot.waiting;
        auto agent_id = allocate_agent_id(index);
        u32 payload_length = 0;
        if (agent_id && encode_native_worker_start_request(
                request, waiting.payload, sizeof(waiting.payload), &payload_length) == LADYBIRD_WORKER_STATUS_OK) {
            if (slot.terminating) {
                waiting.agent_id = agent_id;
                waiting.owner_token = request.owner_token;
                waiting.length = payload_length;
                return agent_id;
            }
            auto status = native_worker_agent_publish(LADYBIRD_WORKER_START, LADYBIRD_WORKER_STATUS_OK,
                agent_id, request.owner_token, 1, 1, waiting.payload, payload_length);
            __builtin_memset(waiting.payload, 0, payload_length);
            if (status == LADYBIRD_WORKER_STATUS_OK) {
                activate(slot, agent_id, request.owner_token);
                return agent_id;
            }
        }
    }
    Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(request.owner_token);
    return {};
}

static void clear_waiting(WorkerSlot& slot)
{
    auto& waiting = slot.waiting;
    __builtin_memset(waiting.payload, 0, waiting.length);
    waiting.agent_id = 0;
    waiting.owner_token = 0;
    waiting.length = 0;
}

void native_worker_browser_terminate_worker(u64 agent_id, u64 owner_token)
{
    if (!agent_id || !owner_token)
        return;
    auto& slot = slots[agent_id % LADYBIRD_WORKER_SLOT_COUNT];
    if (agent_id == slot.waiting.agent_id && owner_token == slot.waiting.owner_token) {
        clear_waiting(slot);
        return;
    }
    if (agent_id == slot.agent_id && owner_token == slot.owner_token) {
        slot.termination_pending = true;
        slot.terminating = true;
    }
}

static void poll_worker(WorkerSlot& slot)
{
    auto& waiting = slot.waiting;
    if (!slot.agent_id && waiting.agent_id) {
        auto status = native_worker_agent_publish(LADYBIRD_WORKER_START, LADYBIRD_WORKER_STATUS_OK,
            waiting.agent_id, waiting.owner_token, 1, 1, waiting.payload, waiting.length);
        if (status != LADYBIRD_WORKER_STATUS_FULL) {
            auto agent_id = waiting.agent_id;
            auto owner_token = waiting.owner_token;
            clear_waiting(slot);
            if (status == LADYBIRD_WORKER_STATUS_OK)
                activate(slot, agent_id, owner_token);
            else
                Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(owner_token);
        }
    }
    if (!slot.agent_id)
        return;

    if (slot.termination_pending) {
        auto result = native_worker_agent_publish(LADYBIRD_WORKER_TERMINATE,
            LADYBIRD_WORKER_STATUS_OK, slot.agent_id, slot.owner_token,
            0, 2, nullptr, 0);
        if (result == LADYBIRD_WORKER_STATUS_OK)
            slot.termination_pending = false;
    }

    u32 payload_length = 0;
    u32 status = LADYBIRD_WORKER_STATUS_EMPTY;
    u64 sequence = 0;
    u16 kind = 0;
    u64 agent_id = 0;
    u64 owner_token = 0;
    u32 port_id = 0;
    auto result = native_worker_agent_receive(0, slot.agent_id,
        slot.owner_token, 0, nullptr, 0, &payload_length, &sequence,
        &status, &kind, &agent_id, &owner_token, &port_id);
    if (result != LADYBIRD_WORKER_STATUS_EMPTY)
        printf("NEXA-WORKER|BROWSER|RECEIVE|result=%u|kind=%u|status=%u|agent=%llu|owner=%llu|port=%u|sequence=%llu|bytes=%u\\n",
            result, kind, status, (unsigned long long)agent_id,
            (unsigned long long)owner_token, port_id,
            (unsigned long long)sequence, payload_length);
    if (result == LADYBIRD_WORKER_STATUS_EMPTY)
        return;
    if (result != LADYBIRD_WORKER_STATUS_OK
        && result != LADYBIRD_WORKER_STATUS_FULL) {
        return;
    }
    if (kind == LADYBIRD_WORKER_MESSAGE_EVENT) {
        // A closed port no longer consumes an in-flight message. Acknowledge
        // it so the service can publish CLOSED on the same mailbox.
        if (slot.terminating && result == LADYBIRD_WORKER_STATUS_FULL) {
            static u8 discarded_payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
            native_worker_agent_receive(LADYBIRD_WORKER_MESSAGE_EVENT, slot.agent_id,
                slot.owner_token, port_id, discarded_payload, sizeof(discarded_payload),
                &payload_length, &sequence, &status, &kind, &agent_id, &owner_token, &port_id);
            __builtin_memset(discarded_payload, 0, payload_length);
        }
        return;
    }
    if (kind != LADYBIRD_WORKER_STARTED && kind != LADYBIRD_WORKER_START_FAILED
        && kind != LADYBIRD_WORKER_CLOSED)
        return;
    if (payload_length > 64 || sequence <= slot.last_received_sequence)
        return;

    u8 payload[64] {};
    if (result == LADYBIRD_WORKER_STATUS_FULL) {
        result = native_worker_agent_receive(0, slot.agent_id,
            slot.owner_token, 0, payload, sizeof(payload), &payload_length,
            &sequence, &status, &kind, &agent_id, &owner_token, &port_id);
    }
    if (result != LADYBIRD_WORKER_STATUS_OK || agent_id != slot.agent_id
        || owner_token != slot.owner_token || port_id != 0
        || sequence <= slot.last_received_sequence)
        return;

    slot.last_received_sequence = sequence;
    auto completed_owner = slot.owner_token;
    if (kind == LADYBIRD_WORKER_STARTED && status == LADYBIRD_WORKER_STATUS_OK) {
        Web::HTML::WorkerAgentParent::did_finish_loading_worker_script(completed_owner);
    } else if (kind == LADYBIRD_WORKER_START_FAILED) {
        if (!slot.terminating)
            Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(completed_owner);
        activate(slot, 0, 0);
    } else if (kind == LADYBIRD_WORKER_CLOSED) {
        printf("NEXA-WORKER|BROWSER|CLOSED|agent=%llu|owner=%llu\\n",
            (unsigned long long)slot.agent_id,
            (unsigned long long)slot.owner_token);
        Web::HTML::WorkerAgentParent::did_close_worker(completed_owner);
        activate(slot, 0, 0);
    }
}

}

extern "C" void native_worker_browser_poll_lifecycle()
{
    for (auto& slot : NativeWeb::slots)
        NativeWeb::poll_worker(slot);
}

extern "C" void native_worker_browser_navigation_started()
{
    // This callback is only for a new top-level document load. The same-
    // document fragment path returns before the PageClient notification.
    for (auto& slot : NativeWeb::slots) {
        if (slot.owner_token && !slot.terminating)
            Web::HTML::WorkerAgentParent::terminate_native_owner(slot.owner_token);
    }
}

extern "C" void native_worker_browser_retire_document(Web::DOM::Document& document)
{
    for (auto& slot : NativeWeb::slots) {
        if (slot.owner_token && !slot.terminating)
            Web::HTML::WorkerAgentParent::retire_native_document(slot.owner_token, document);
        if (slot.waiting.owner_token)
            Web::HTML::WorkerAgentParent::retire_native_document(slot.waiting.owner_token, document);
    }
}
