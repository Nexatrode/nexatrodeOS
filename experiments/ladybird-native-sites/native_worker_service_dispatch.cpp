/* SPDX-License-Identifier: BSD-2-Clause */

#include "worker_agent_microkit_transport.h"
#include "worker_agent_wire.h"

#include <LibWeb/HTML/WorkerAgentTypes.h>
#include <stdio.h>

namespace NativeWeb {

AK::Optional<Web::HTML::WorkerAgentStartRequest> decode_native_worker_start_request(
    u8 const* input, u32 input_length);
bool native_worker_service_start_dedicated_agent(
    Web::HTML::WorkerAgentStartRequest&& request, Web::HTML::WorkerAgentId agent_id);
void native_worker_service_pump(bool timer_woke);
bool native_worker_service_handle_terminate();
bool native_worker_service_reclaim_terminal_slot();
bool native_worker_service_has_active_slot();

static u8 start_payload[LADYBIRD_WORKER_PAYLOAD_BYTES];

static void publish_start_failure(u64 agent_id, u64 owner_token, u64 sequence)
{
    static constexpr u8 failure_reason = 1; // Native admission or request decoding failed.
    (void)native_worker_agent_publish(LADYBIRD_WORKER_START_FAILED,
        LADYBIRD_WORKER_STATUS_FAILED, agent_id, owner_token, 0,
        sequence, &failure_reason, sizeof(failure_reason));
}

static void admit_start_request()
{
    // A terminated worker keeps the service slot until the browser consumes
    // its terminal event. If a new START arrived first, leave it in the
    // request lane; channel 1 will retry admission after the ACK.
    if (native_worker_service_reclaim_terminal_slot())
        printf("NEXA-WORKER|SERVICE|REUSE-READY\\n");
    if (native_worker_service_has_active_slot())
        return;
    printf("NEXA-WORKER|SERVICE|ADMIT-ENTER\n");
    u32 payload_length = 0;
    u64 request_sequence = 0;
    u32 status = LADYBIRD_WORKER_STATUS_EMPTY;
    u16 kind = 0;
    u64 packet_agent_id = 0;
    u64 packet_owner_token = 0;
    u32 port_id = 0;
    auto receive_status = native_worker_agent_receive(LADYBIRD_WORKER_START,
        0, 0, 0, start_payload, sizeof(start_payload), &payload_length,
        &request_sequence, &status, &kind, &packet_agent_id,
        &packet_owner_token, &port_id);
    printf("NEXA-WORKER|SERVICE|RECEIVE|status=%u|kind=%u|agent=%llu|owner=%llu|port=%u|bytes=%u\n",
        receive_status, kind, (unsigned long long)packet_agent_id,
        (unsigned long long)packet_owner_token, port_id, payload_length);
    if (receive_status != LADYBIRD_WORKER_STATUS_OK
        || kind != LADYBIRD_WORKER_START || packet_agent_id == 0
        || status != LADYBIRD_WORKER_STATUS_OK || packet_owner_token == 0
        || request_sequence == 0 || port_id == 0)
        return;

    auto agent_id = packet_agent_id;

    printf("NEXA-WORKER|SERVICE|DECODE-BEGIN|bytes=%u\n", payload_length);
    auto request = decode_native_worker_start_request(start_payload, payload_length);
    printf("NEXA-WORKER|SERVICE|DECODE-DONE|ok=%u\n", request.has_value());
    if (!request.has_value() || request->owner_token != packet_owner_token) {
        publish_start_failure(agent_id, packet_owner_token, 1);
        return;
    }

    auto started = native_worker_service_start_dedicated_agent(request.release_value(), agent_id);
    printf("NEXA-WORKER|SERVICE|START|ok=%u|agent=%llu\n", started, (unsigned long long)agent_id);
    if (!started) {
        publish_start_failure(agent_id, packet_owner_token, 1);
        return;
    }
}

// Worker-agent requests arrive on channel 0. The separately mapped worker
// HTTPS client uses channel 6 for broker completions. Keep each doorbell
// isolated so network traffic can never be mistaken for a worker command.
void dispatch_microkit_notification(unsigned channel)
{
    printf("NEXA-WORKER|SERVICE|NOTIFY|channel=%u\n", channel);
    if (channel == 0) {
        admit_start_request();
        (void)native_worker_service_handle_terminate();
    }
    // Channel 1 is the acknowledgement lane for browser-consumed worker
    // events. Re-pump here so a lifecycle event queued behind a MessagePort
    // packet is retried as soon as the browser frees the shared event slot.
    if (channel == 1 && native_worker_service_reclaim_terminal_slot()) {
        printf("NEXA-WORKER|SERVICE|ACK-RECLAIM\\n");
        admit_start_request();
    }
    if (channel == 0 || channel == 1 || channel == 6 || channel == LADYBIRD_WORKER_TIMER_CHANNEL)
        native_worker_service_pump(channel == LADYBIRD_WORKER_TIMER_CHANNEL);
}

}

extern "C" void init(void)
{
}

extern "C" void notified(unsigned channel)
{
    NativeWeb::dispatch_microkit_notification(channel);
}
