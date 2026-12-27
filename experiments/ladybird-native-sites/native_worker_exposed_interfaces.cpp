#include <LibJS/Runtime/Object.h>
#include <LibWeb/Bindings/DedicatedWorkerGlobalScope.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/WorkerLocation.h>
#include <LibWeb/Bindings/WorkerNavigator.h>
#include <LibWeb/HTML/DedicatedWorkerGlobalScope.h>

namespace Web::Bindings {

void add_dedicated_worker_exposed_interfaces(JS::Object& global)
{
    static constexpr u8 attr = JS::Attribute::Writable | JS::Attribute::Configurable;
    global.define_intrinsic_accessor("DedicatedWorkerGlobalScope"_utf16_fly_string, attr, [](auto& realm) -> JS::Value {
        return &ensure_web_constructor<DedicatedWorkerGlobalScopePrototype>(realm, "DedicatedWorkerGlobalScope"_fly_string);
    });
    global.define_intrinsic_accessor("WorkerLocation"_utf16_fly_string, attr, [](auto& realm) -> JS::Value {
        return &ensure_web_constructor<WorkerLocationPrototype>(realm, "WorkerLocation"_fly_string);
    });
    global.define_intrinsic_accessor("WorkerNavigator"_utf16_fly_string, attr, [](auto& realm) -> JS::Value {
        return &ensure_web_constructor<WorkerNavigatorPrototype>(realm, "WorkerNavigator"_fly_string);
    });
}

}
