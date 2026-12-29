/* SPDX-License-Identifier: BSD-2-Clause */

#include <AK/RefPtr.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/ExceptionReporter.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/HTML/Scripting/WorkerAgent.h>
#include <LibWeb/Loader/ResourceLoader.h>

namespace NativeDocument {
void set_vm(JS::VM&);
}

namespace Web::Bindings {

void install_native_worker_module_hooks(JS::VM&);

void initialize_main_thread_vm(AgentType type)
{
    VERIFY(type == AgentType::DedicatedWorker);
    auto vm = JS::VM::create();
    vm->set_agent(HTML::WorkerAgent::create(vm->heap(), JS::Agent::CanBlock::Yes));
    NativeDocument::set_vm(*vm);
    ResourceLoader::initialize_packaged(vm->heap());
    install_native_worker_module_hooks(*vm);
    vm->set_dynamic_imports_allowed(true);

    // Follow LibWeb's HostEnqueuePromiseJob path in the standalone worker VM.
    // LibJS's default queue does not enter the job's realm after a native
    // HTTPS callback unwinds, and can call JavaScript with an empty stack.
    auto& worker_vm = *vm;
    vm->host_enqueue_promise_job = [&worker_vm](GC::Ref<GC::Function<JS::ThrowCompletionOr<JS::Value>()>> job, JS::Realm* realm) {
        GC::Ptr<HTML::EnvironmentSettingsObject> settings;
        if (realm)
            settings = &HTML::principal_realm_settings_object(*realm);
        GC::Ptr<HTML::EnvironmentSettingsObject> owner = settings;
        if (!owner && worker_vm.has_running_execution_context()) {
            if (auto* current_realm = worker_vm.current_realm())
                owner = &HTML::principal_realm_settings_object(*current_realm);
        }

        auto script_or_module = worker_vm.get_active_script_or_module();
        HTML::queue_a_microtask(nullptr, GC::create_function(worker_vm.heap(), [job, settings, owner, script_or_module, &worker_vm] {
            if (owner && owner->discarded())
                return;
            if (settings) {
                HTML::TemporaryExecutionContext context { *settings, HTML::TemporaryExecutionContext::CallbacksEnabled::Yes };
                auto& script = settings->realm_execution_context().script_or_module;
                script = script_or_module;
                auto result = job->function()();
                script = Empty {};
                if (result.is_error())
                    HTML::report_exception(result, settings->realm());
                return;
            }

            // A realm-less Promise job may still call a native JS function.
            auto context = JS::ExecutionContext::create(0, ReadonlySpan<JS::Value> {}, 0);
            context->script_or_module = script_or_module;
            worker_vm.push_execution_context(*context);
            auto result = job->function()();
            worker_vm.pop_execution_context();
            if (result.is_error() && owner)
                HTML::report_exception(result, owner->realm());
        }));
    };
    vm->host_promise_job_queue_is_empty = [] { return HTML::main_thread_event_loop().microtask_queue_empty(); };
    vm->ref();
}

}
