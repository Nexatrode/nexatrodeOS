/* SPDX-License-Identifier: BSD-2-Clause */

#include "worker_agent_microkit_transport.h"
#include "worker_agent_wire.h"

#include <LibWeb/HTML/WorkerAgentParent.h>
#include <stdio.h>

namespace NativeWeb {

static u64 active_agent_id;
static u64 active_owner_token;
static u64 last_received_sequence;
static u64 next_agent_id = 1;
static bool termination_pending;

bool native_worker_browser_slot_available()
{
    return active_agent_id == 0 && active_owner_token == 0;
}

u64 native_worker_browser_allocate_agent_id()
{
    auto agent_id = next_agent_id++;
    if (agent_id == 0 || next_agent_id == 0) {
        next_agent_id = 0; // Exhaustion is terminal until this browser domain restarts.
        return 0;
    }
    return agent_id;
}

void native_worker_browser_track_worker(u64 agent_id, u64 owner_token)
{
    if (agent_id == 0 || owner_token == 0 || !native_worker_browser_slot_available())
        return;
    active_agent_id = agent_id;
    active_owner_token = owner_token;
    last_received_sequence = 0;
    termination_pending = false;
}

void native_worker_browser_terminate_worker(u64 agent_id, u64 owner_token)
{
    if (agent_id == 0 || owner_token == 0 || agent_id != active_agent_id
        || owner_token != active_owner_token)
        return;
    termination_pending = true;
}

void native_worker_browser_release_worker(u64 owner_token)
{
    if (owner_token != 0 && owner_token == active_owner_token) {
        active_agent_id = 0;
        active_owner_token = 0;
        last_received_sequence = 0;
        termination_pending = false;
    }
}

void native_worker_browser_poll_lifecycle()
{
    if (!active_agent_id || !active_owner_token)
        return;

    if (termination_pending) {
        auto result = native_worker_agent_publish(LADYBIRD_WORKER_TERMINATE,
            LADYBIRD_WORKER_STATUS_OK, active_agent_id, active_owner_token,
            0, 2, nullptr, 0);
        if (result == LADYBIRD_WORKER_STATUS_OK)
            termination_pending = false;
    }

    u32 payload_length = 0;
    u32 status = LADYBIRD_WORKER_STATUS_EMPTY;
    u64 sequence = 0;
    u16 kind = 0;
    u64 agent_id = 0;
    u64 owner_token = 0;
    u32 port_id = 0;
    auto result = native_worker_agent_receive(0, active_agent_id,
        active_owner_token, 0, nullptr, 0, &payload_length, &sequence,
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
    if (kind == LADYBIRD_WORKER_MESSAGE_EVENT)
        return; // MessagePort::poll_native_worker_ports owns this packet kind.
    if (kind != LADYBIRD_WORKER_STARTED && kind != LADYBIRD_WORKER_START_FAILED
        && kind != LADYBIRD_WORKER_CLOSED)
        return;
    if (payload_length > 64 || sequence <= last_received_sequence)
        return;

    u8 payload[64] {};
    if (result == LADYBIRD_WORKER_STATUS_FULL) {
        result = native_worker_agent_receive(0, active_agent_id,
            active_owner_token, 0, payload, sizeof(payload), &payload_length,
            &sequence, &status, &kind, &agent_id, &owner_token, &port_id);
    }
    if (result != LADYBIRD_WORKER_STATUS_OK || agent_id != active_agent_id
        || owner_token != active_owner_token || port_id != 0
        || sequence <= last_received_sequence)
        return;

    last_received_sequence = sequence;
    auto completed_owner = active_owner_token;
    if (kind == LADYBIRD_WORKER_STARTED && status == LADYBIRD_WORKER_STATUS_OK) {
        Web::HTML::WorkerAgentParent::did_finish_loading_worker_script(completed_owner);
    } else if (kind == LADYBIRD_WORKER_START_FAILED) {
        Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(completed_owner);
        native_worker_browser_release_worker(completed_owner);
    } else if (kind == LADYBIRD_WORKER_CLOSED) {
        printf("NEXA-WORKER|BROWSER|CLOSED|agent=%llu|owner=%llu\\n",
            (unsigned long long)active_agent_id,
            (unsigned long long)active_owner_token);
        Web::HTML::WorkerAgentParent::did_close_worker(completed_owner);
        native_worker_browser_release_worker(completed_owner);
    }
}

}

extern "C" void native_worker_browser_poll_lifecycle()
{
    NativeWeb::native_worker_browser_poll_lifecycle();
}
