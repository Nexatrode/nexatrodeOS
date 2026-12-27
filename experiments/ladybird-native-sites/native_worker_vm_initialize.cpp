/* SPDX-License-Identifier: BSD-2-Clause */

#include <AK/RefPtr.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/HTML/Scripting/WorkerAgent.h>

namespace NativeDocument {
void set_vm(JS::VM&);
}

namespace Web::Bindings {

void initialize_main_thread_vm(AgentType type)
{
    VERIFY(type == AgentType::DedicatedWorker);
    auto vm = JS::VM::create();
    vm->set_agent(HTML::WorkerAgent::create(vm->heap(), JS::Agent::CanBlock::Yes));
    NativeDocument::set_vm(*vm);
    vm->ref();
}

}
