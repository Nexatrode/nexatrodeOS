/* SPDX-License-Identifier: BSD-2-Clause */

#include "NativeWorkerPageClient.h"
#include "broker.h"
#include "worker_agent_microkit_transport.h"
#include "worker_agent_wire.h"

#include <LibCore/EventLoop.h>
#include <LibGC/Root.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/WorkerAgentTypes.h>
#include <LibWeb/HTML/MessagePort.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/Page/Page.h>
#include <WebWorker/WorkerHost.h>
#include <stdio.h>

namespace NativeWeb {

static bool worker_event_loop_installed;
static bool worker_vm_installed;
static GC::Root<Web::Page> active_page;
static GC::Root<NativeWorkerPageClient> active_client;
static RefPtr<WebWorker::WorkerHost> active_worker_host;
static u64 active_agent_id;
static u64 active_owner_token;
static bool worker_slot_used;
static bool worker_termination_handled;

bool native_worker_service_reclaim_terminal_slot()
{
    if (!active_client || !active_client->terminal_event_published()
        || native_worker_agent_event_pending())
        return false;

    // A graph can fail while sibling module loads are still outstanding.
    // The old realm has been discarded before its terminal event is consumed.
    if (NativeHTTPS::pending())
        NativeHTTPS::cancel_all();
    active_worker_host = nullptr;
    active_client = {};
    active_page = {};
    active_agent_id = 0;
    active_owner_token = 0;
    worker_slot_used = false;
    worker_termination_handled = false;
    printf("NEXA-WORKER|SERVICE|SLOT-RECLAIMED\\n");
    return true;
}

bool native_worker_service_has_active_slot()
{
    return worker_slot_used;
}

// WorkerHost queues both script-fetch completion and worker tasks on Ladybird's
// platform loop. A worker protection domain has no Serenity Core process loop,
// so this candidate owns the loop and advances it from its Microkit dispatcher.
// Keep both objects alive for the lifetime of the worker VM: the platform
// plugin and Core::EventLoop each retain process-global state upstream.
static void ensure_worker_event_loop()
{
    static auto* event_loop = new Core::EventLoop;
    static auto* plugin = new Web::Platform::EventLoopPlugin;
    static bool installed = false;
    (void)event_loop;
    if (!installed) {
        Web::Platform::EventLoopPlugin::install(*plugin);
        installed = true;
        worker_event_loop_installed = true;
    }
}

// Pump a bounded number of queued callbacks for each Microkit notification.
// Returning after the budget lets other protection domains run; pending work
// must be rescheduled by the native service dispatcher before it blocks.
unsigned native_worker_service_pump(unsigned max_turns)
{
    printf("NEXA-WORKER|SERVICE|PUMP|enter|max=%u\\n", max_turns);
    if (max_turns == 0 || !worker_event_loop_installed)
        return 0;
    unsigned turns = 0;
    while (turns < max_turns) {
        NativeHTTPS::poll();
        Web::HTML::MessagePort::poll_native_worker_ports();
        auto& core_loop = Core::EventLoop::current();
        auto did_work = core_loop.pump(Core::EventLoop::WaitMode::PollForEvents);
        // Core's pump counts only callbacks present before it runs timers.
        // A timer can dispatch a message that aborts Fetch and queues a
        // deferred completion even when the count is zero.
        if (!did_work)
            did_work = core_loop.pump(Core::EventLoop::WaitMode::PollForEvents);
        if (worker_vm_installed) {
            auto& loop = Web::HTML::main_thread_event_loop();
            // The host pump counts deferred callbacks, while the HTML loop
            // can queue another task from a timer callback in that same pump.
            // Drain that work before waiting for another Microkit notification.
            if (loop.task_queue().has_runnable_tasks()) {
                loop.process();
                ++did_work;
            } else if (!loop.microtask_queue_empty()) {
                loop.perform_a_microtask_checkpoint();
                ++did_work;
            }
        }
        if (active_client)
            active_client->flush_pending_lifecycle_events();
        printf("NEXA-WORKER|SERVICE|PUMP-TURN|worked=%zu\\n", did_work);
        if (!did_work)
            break;
        ++turns;
    }
    NativeHTTPS::poll();
    Web::HTML::MessagePort::poll_native_worker_ports();
    printf("NEXA-WORKER|SERVICE|PUMP|done|turns=%u\\n", turns);
    return turns;
}

// The WorkerHost owns each agent's realm and module map. The private
// protection domain reuses the VM only after the preceding agent has closed.
bool native_worker_service_start_dedicated_agent(
    Web::HTML::WorkerAgentStartRequest&& request, Web::HTML::WorkerAgentId agent_id)
{
    if (agent_id == 0 || request.owner_token == 0
        || request.agent_type != Web::Bindings::AgentType::DedicatedWorker
        || (request.type != Web::Bindings::WorkerType::Classic
            && request.type != Web::Bindings::WorkerType::Module)
        || !request.caller_is_secure_context || request.url.includes_credentials()
        || !NativeHTTPS::allowed(request.url)
        || !request.outside_settings.origin.is_same_origin(request.url.origin())
        || worker_slot_used)
        return false;
    worker_slot_used = true;
    active_agent_id = agent_id;
    active_owner_token = request.owner_token;

    ensure_worker_event_loop();
    // This seL4 port deliberately supports one JS::VM per protection domain.
    // WorkerHost creates a fresh realm for each worker in that VM, so keep the
    // worker agent VM alive across completed workers instead of initializing a
    // second VM (which aborts in VM::create()).
    if (!worker_vm_installed) {
        Web::Bindings::initialize_main_thread_vm(request.agent_type);
        worker_vm_installed = true;
    }
    auto& vm = Web::Bindings::main_thread_vm();
    auto client = vm.heap().allocate<NativeWorkerPageClient>(agent_id, request.owner_token);
    auto page = Web::Page::create(vm, client);
    client->attach(*page);

    auto worker_host = make_ref_counted<WebWorker::WorkerHost>(
        request.url, request.type, move(request.name));
    active_page = GC::Root<Web::Page> { *page };
    active_client = GC::Root<NativeWorkerPageClient> { *client };
    active_worker_host = worker_host;

    worker_host->run(*page, move(request.outside_port), request.outside_settings,
        request.credentials, false, agent_id, request.owner_token);
    printf("NEXA-WORKER|SERVICE|HOST-RUN|agent=%llu\\n", (unsigned long long)agent_id);
    return true;
}

bool native_worker_service_handle_terminate()
{
    if (worker_termination_handled || !active_worker_host || !active_client
        || active_agent_id == 0 || active_owner_token == 0)
        return false;

    u32 payload_length = 0;
    u32 status = LADYBIRD_WORKER_STATUS_EMPTY;
    u64 sequence = 0;
    u16 kind = 0;
    u64 agent_id = 0;
    u64 owner_token = 0;
    u32 port_id = 0;
    auto received = native_worker_agent_receive(LADYBIRD_WORKER_TERMINATE,
        active_agent_id, active_owner_token, 0, nullptr, 0, &payload_length,
        &sequence, &status, &kind, &agent_id, &owner_token, &port_id);
    if (received != LADYBIRD_WORKER_STATUS_OK
        || kind != LADYBIRD_WORKER_TERMINATE || status != LADYBIRD_WORKER_STATUS_OK
        || agent_id != active_agent_id || owner_token != active_owner_token
        || port_id != 0 || payload_length != 0)
        return false;

    worker_termination_handled = true;
    printf("NEXA-WORKER|SERVICE|TERMINATE|agent=%llu|owner=%llu\\n",
        (unsigned long long)agent_id, (unsigned long long)owner_token);
    active_worker_host->close_for_native_termination();
    printf("NEXA-WORKER|SERVICE|CANCEL-FETCH|count=%u\n", NativeHTTPS::pending());
    NativeHTTPS::cancel_all();
    active_client->did_close_worker();
    active_client->flush_pending_lifecycle_events();
    printf("NEXA-WORKER|SERVICE|CLOSED|agent=%llu|owner=%llu\\n",
        (unsigned long long)agent_id, (unsigned long long)owner_token);
    return true;
}

}
