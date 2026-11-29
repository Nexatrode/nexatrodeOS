/* SPDX-License-Identifier: BSD-2-Clause */
#include "native_realm.h"
#include <LibJS/Runtime/ExecutionContext.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/DOM/Document.h>
extern "C" uint64_t native_us();
namespace NativeDocument {
GC_DEFINE_ALLOCATOR(Settings);
static JS::VM* native_vm;
void set_vm(JS::VM& vm) { VERIFY(!native_vm); native_vm=&vm; }
Settings::Settings(NonnullOwnPtr<JS::ExecutionContext> context)
    : EnvironmentSettingsObject(move(context))
    , m_origin(URL::Origin::create_opaque())
    , m_policy(heap().allocate<Web::HTML::PolicyContainer>(heap()))
    , m_time(native_us()/1000.0)
{
    creation_url=URL::about_blank();
    execution_ready=true;
}
void Settings::visit_edges(Visitor& visitor)
{
    Base::visit_edges(visitor);
    visitor.visit(document);
    visitor.visit(m_policy);
}
}
namespace Web::Bindings {
JS::VM& main_thread_vm() { VERIFY(NativeDocument::native_vm); return *NativeDocument::native_vm; }
}
