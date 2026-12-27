// The window profile compiles only the environment-settings methods it uses.
// Keep the worker entry point on the same upstream module-type allowlist.
#include <AK/StringView.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/NavigatorConcurrentHardware.h>
#include <LibWeb/HTML/NavigatorDeviceMemory.h>

namespace Web::HTML {

bool module_type_allowed(EnvironmentSettingsObject const&, AK::StringView module_type)
{
    return module_type == "javascript-or-wasm"sv
        || module_type == "css"sv
        || module_type == "json"sv;
}

WebIDL::UnsignedLongLong NavigatorConcurrentHardwareMixin::hardware_concurrency()
{
    // The Microkit worker domain is provisioned with the four-node seL4 SMP
    // configuration; expose that bounded logical processor count.
    return 4;
}

WebIDL::Double NavigatorDeviceMemoryMixin::device_memory() const
{
    // Match the upstream API's coarse, privacy-reduced device-memory bucket.
    return 4.0;
}

}
