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

static u64 active_agent_id;
static u64 active_owner_token;
static u64 last_received_sequence;
static u64 next_agent_id = 1;
static bool termination_pending;
static bool terminating;
static struct {
    u64 agent_id;
    u64 owner_token;
    u32 length;
    u8 payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
} waiting_start;

static bool native_worker_browser_slot_available()
{
    return active_agent_id == 0 && active_owner_token == 0;
}

static u64 native_worker_browser_allocate_agent_id()
{
    auto agent_id = next_agent_id++;
    if (agent_id == 0 || next_agent_id == 0) {
        next_agent_id = 0; // Exhaustion is terminal until this browser domain restarts.
        return 0;
    }
    return agent_id;
}

static void native_worker_browser_track_worker(u64 agent_id, u64 owner_token)
{
    if (agent_id == 0 || owner_token == 0 || !native_worker_browser_slot_available())
        return;
    active_agent_id = agent_id;
    active_owner_token = owner_token;
    last_received_sequence = 0;
    termination_pending = false;
    terminating = false;
}

Web::HTML::WorkerAgentId native_worker_browser_start(Web::HTML::WorkerAgentStartRequest&& request)
{
    if ((native_worker_browser_slot_available() || terminating) && !waiting_start.agent_id
        && request.owner_token != 0
        && request.agent_type == Web::Bindings::AgentType::DedicatedWorker
        && request.type == Web::Bindings::WorkerType::Classic
        && request.caller_is_secure_context && !request.url.includes_credentials()
        && NativeHTTPS::allowed(request.url)
        && request.outside_settings.origin.is_same_origin(request.url.origin())) {
        auto agent_id = native_worker_browser_allocate_agent_id();
        u32 payload_length = 0;
        if (agent_id != 0 && encode_native_worker_start_request(
                request, waiting_start.payload, sizeof(waiting_start.payload), &payload_length) == LADYBIRD_WORKER_STATUS_OK) {
            if (terminating) {
                waiting_start.agent_id = agent_id;
                waiting_start.owner_token = request.owner_token;
                waiting_start.length = payload_length;
                return agent_id;
            }
            auto status = native_worker_agent_publish(LADYBIRD_WORKER_START, LADYBIRD_WORKER_STATUS_OK,
                agent_id, request.owner_token, 1, 1, waiting_start.payload, payload_length);
            __builtin_memset(waiting_start.payload, 0, payload_length);
            if (status == LADYBIRD_WORKER_STATUS_OK) {
                native_worker_browser_track_worker(agent_id, request.owner_token);
                return agent_id;
            }
        }
    }
    Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(request.owner_token);
    return {};
}

void native_worker_browser_terminate_worker(u64 agent_id, u64 owner_token)
{
    if (agent_id && owner_token && agent_id == waiting_start.agent_id && owner_token == waiting_start.owner_token) {
        waiting_start = {};
        return;
    }
    if (agent_id == 0 || owner_token == 0 || agent_id != active_agent_id
        || owner_token != active_owner_token)
        return;
    termination_pending = true;
    terminating = true;
}

void native_worker_browser_release_worker(u64 owner_token)
{
    if (owner_token != 0 && owner_token == active_owner_token) {
        active_agent_id = 0;
        active_owner_token = 0;
        last_received_sequence = 0;
        termination_pending = false;
        terminating = false;
    }
}

void native_worker_browser_poll_lifecycle()
{
    if (native_worker_browser_slot_available() && waiting_start.agent_id) {
        auto status = native_worker_agent_publish(LADYBIRD_WORKER_START, LADYBIRD_WORKER_STATUS_OK,
            waiting_start.agent_id, waiting_start.owner_token, 1, 1, waiting_start.payload, waiting_start.length);
        if (status != LADYBIRD_WORKER_STATUS_FULL) {
            auto agent_id = waiting_start.agent_id;
            auto owner_token = waiting_start.owner_token;
            waiting_start = {};
            if (status == LADYBIRD_WORKER_STATUS_OK)
                native_worker_browser_track_worker(agent_id, owner_token);
            else
                Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(owner_token);
        }
    }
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
    if (kind == LADYBIRD_WORKER_MESSAGE_EVENT) {
        // A closed port no longer consumes an in-flight message. Acknowledge
        // it so the service can publish CLOSED on the same mailbox.
        if (terminating && result == LADYBIRD_WORKER_STATUS_FULL) {
            static u8 discarded_payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
            native_worker_agent_receive(LADYBIRD_WORKER_MESSAGE_EVENT, active_agent_id,
                active_owner_token, port_id, discarded_payload, sizeof(discarded_payload),
                &payload_length, &sequence, &status, &kind, &agent_id, &owner_token, &port_id);
            __builtin_memset(discarded_payload, 0, payload_length);
        }
        return;
    }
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
        if (!terminating)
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

extern "C" void native_worker_browser_navigation_started()
{
    // This callback is only for a new top-level document load. The same-
    // document fragment path returns before the PageClient notification.
    if (NativeWeb::active_owner_token && !NativeWeb::terminating)
        Web::HTML::WorkerAgentParent::terminate_native_owner(NativeWeb::active_owner_token);
}

extern "C" void native_worker_browser_retire_document(Web::DOM::Document& document)
{
    if (NativeWeb::active_owner_token && !NativeWeb::terminating)
        Web::HTML::WorkerAgentParent::retire_native_document(NativeWeb::active_owner_token, document);
    if (NativeWeb::waiting_start.owner_token)
        Web::HTML::WorkerAgentParent::retire_native_document(NativeWeb::waiting_start.owner_token, document);
}
