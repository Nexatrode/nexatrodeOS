#!/usr/bin/env python3
"""Compile upstream worker realm and script-fetch units for the worker ELF candidate."""

import hashlib
import json
import subprocess
import sys
from pathlib import Path

from prepare import HERE, STAGE, extract_upstream_function
sys.path.insert(0, str(HERE.parent / "ladybird-native-network-next"))
import message_port_adapter


SOURCES = {
    "NativeWorkerVMInitialize": "native_worker_vm_initialize.cpp",
    "NativeWorkerModuleHooks": "source/Libraries/LibWeb/Bindings/MainThreadVM.cpp",
    "NativeWorkerProfile": "native_worker_profile.cpp",
    "NativeWorkerPageClientAllocator": "native_worker_page_client_allocator.cpp",
    "NativeWorkerExposedInterfaces": "native_worker_exposed_interfaces.cpp",
    "NativeWorkerGlobalScopeMethods": "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp",
    "NativeWorkerBase64": "source/Libraries/LibWeb/HTML/UniversalGlobalScope.cpp",
    "NativeWorkerMessagePort": "source/Libraries/LibWeb/HTML/MessagePort.cpp",
    "HTMLWorkerAgent": "source/Libraries/LibWeb/HTML/Scripting/WorkerAgent.cpp",
    "HTMLSerializedEnvironmentSettingsObject": "source/Libraries/LibWeb/HTML/Scripting/SerializedEnvironmentSettingsObject.cpp",
    "HTMLSerializedPolicyContainer": "source/Libraries/LibWeb/HTML/SerializedPolicyContainer.cpp",
    "HTMLEmbedderPolicy": "source/Libraries/LibWeb/HTML/EmbedderPolicy.cpp",
    "ContentSecurityPolicySerializedPolicy": "source/Libraries/LibWeb/ContentSecurityPolicy/SerializedPolicy.cpp",
    "ContentSecurityPolicySerializedDirective": "source/Libraries/LibWeb/ContentSecurityPolicy/Directives/SerializedDirective.cpp",
    "HTMLScriptFetching": "source/Libraries/LibWeb/HTML/Scripting/Fetching.cpp",
    "HTMLWorkerNavigator": "source/Libraries/LibWeb/HTML/WorkerNavigator.cpp",
    "HTMLNavigatorID": "source/Libraries/LibWeb/HTML/NavigatorID.cpp",
    "StorageNavigatorStorage": "source/Libraries/LibWeb/StorageAPI/NavigatorStorage.cpp",
    "HTMLWorkerLocation": "source/Libraries/LibWeb/HTML/WorkerLocation.cpp",
    "HTMLWorkerDebugConsole": "source/Libraries/LibWeb/HTML/WorkerDebugConsoleClient.cpp",
    "HTMLEnvironmentSettingsSnapshot": "source/Libraries/LibWeb/HTML/Scripting/EnvironmentSettingsSnapshot.cpp",
    "WebAssemblyModule": "source/Libraries/LibWeb/WebAssembly/WebAssemblyModule.cpp",
    "GlobalPrivacyControl": "source/Libraries/LibWeb/GPC/GlobalPrivacyControl.cpp",
    "BindingDedicatedWorkerGlobalScope": "generated/LibWeb/Bindings/DedicatedWorkerGlobalScope.cpp",
    "BindingWorkerGlobalScope": "generated/LibWeb/Bindings/WorkerGlobalScope.cpp",
    "BindingWorkerNavigator": "generated/LibWeb/Bindings/WorkerNavigator.cpp",
    "BindingWorkerLocation": "generated/LibWeb/Bindings/WorkerLocation.cpp",
    "BindingGlobalPrivacyControl": "generated/LibWeb/Bindings/GlobalPrivacyControl.cpp",
    "BindingIntrinsics": "generated/LibWeb/Bindings/IntrinsicDefinitions.cpp",
}


def replace_function_body(source: str, signature: str, body: str) -> str:
    start = source.find(signature)
    if start < 0 or source.find(signature, start + 1) >= 0:
        raise RuntimeError(f"upstream function boundary changed: {signature}")
    opening = source.find("{", start)
    if opening < 0:
        raise RuntimeError(f"function body missing: {signature}")
    depth = 0
    index = opening
    state = "code"
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and next_char == "/":
                state = "line_comment"
                index += 1
            elif char == "/" and next_char == "*":
                state = "block_comment"
                index += 1
            elif char == '"':
                state = "string"
            elif char == "'":
                state = "char"
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return source[:opening + 1] + body + source[index:]
        elif state == "line_comment":
            if char == "\n":
                state = "code"
        elif state == "block_comment":
            if char == "*" and next_char == "/":
                state = "code"
                index += 1
        elif state in ("string", "char"):
            if char == "\\":
                index += 1
            elif (state == "string" and char == '"') or (state == "char" and char == "'"):
                state = "code"
        index += 1
    raise RuntimeError(f"unterminated function body: {signature}")


def remove_function(source: str, signature: str) -> str:
    start = source.find(signature)
    if start < 0 or source.find(signature, start + 1) >= 0:
        raise RuntimeError(f"upstream function boundary changed: {signature}")
    opening = source.find("{", start)
    if opening < 0:
        raise RuntimeError(f"function body missing: {signature}")
    depth = 0
    index = opening
    state = "code"
    while index < len(source):
        char = source[index]
        next_char = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and next_char == "/":
                state = "line_comment"
                index += 1
            elif char == "/" and next_char == "*":
                state = "block_comment"
                index += 1
            elif char == '"':
                state = "string"
            elif char == "'":
                state = "char"
            elif char == "{":
                depth += 1
            elif char == "}":
                depth -= 1
                if depth == 0:
                    return source[:start] + source[index + 1:]
        elif state == "line_comment":
            if char == "\n":
                state = "code"
        elif state == "block_comment":
            if char == "*" and next_char == "/":
                state = "code"
                index += 1
        elif state in ("string", "char"):
            if char == "\\":
                index += 1
            elif (state == "string" and char == '"') or (state == "char" and char == "'"):
                state = "code"
        index += 1
    raise RuntimeError(f"unterminated function body: {signature}")


def worker_module_hooks(upstream: str) -> str:
    # Reuse LibWeb's resolution, module map, and completion. Dynamic import
    # arrives without the startup graph's native fetch hook.
    start = upstream.index("    s_main_thread_vm->host_get_import_meta_properties =")
    end = upstream.index("    s_main_thread_vm->host_unrecognized_date_string =", start)
    hooks = upstream[start:end].replace("s_main_thread_vm->", "worker_vm.")
    hooks = hooks.replace("worker_vm.host_load_imported_module = [](", "worker_vm.host_load_imported_module = [&worker_vm](", 1)
    old_vm = "auto& vm = *s_main_thread_vm;"
    assert hooks.count(old_vm) == 1
    hooks = hooks.replace(old_vm, "auto& vm = worker_vm;")
    start = hooks.index("        // 2. If settingsObject")
    end = hooks.index("        // 3. Let referencingScript", start)
    hooks = hooks[:start] + hooks[end:]
    insert_at = hooks.index("        // 10. Let fetchOptions")
    hooks = hooks[:insert_at] + """        // The upstream fetcher adds an entry before starting I/O. Apply the
        // worker's lifetime limit before it can grow the map, including
        // failed entries. Cache hits and shared pending loads need no slot.
        auto module_type = HTML::module_type_from_module_request(module_request);
        if (!HTML::module_type_allowed(settings_object, module_type)
            || (!settings_object->module_map().get(url.value(), module_type.to_byte_string()).has_value()
                && !NativeWeb::reserve_worker_module())) {
            auto completion = JS::throw_completion(JS::TypeError::create(
                settings_object->realm(), "Native worker module type or module limit rejected the import"_string));
            JS::finish_loading_imported_module(referrer, module_request, payload, completion);
            return;
        }

""" + hooks[insert_at:]
    insert_at = hooks.index("        auto on_single_fetch_complete =")
    hooks = hooks[:insert_at] + """        if (!perform_fetch) {
            auto inside_settings = GC::Ref { as<HTML::WorkerEnvironmentSettingsObject>(*settings_object) };
            perform_fetch = HTML::create_perform_the_fetch_hook(vm.heap(),
                [inside_settings](GC::Ref<Fetch::Infrastructure::Request> request, HTML::TopLevelModule,
                    Fetch::Infrastructure::FetchAlgorithms::ProcessResponseConsumeBodyFunction process) -> WebIDL::ExceptionOr<void> {
                    NativeWeb::native_worker_perform_fetch(inside_settings, request, true, true, move(process));
                    return {};
                });
        }

""" + hooks[insert_at:]
    includes = """#include "native_worker_fetch.h"
#include <LibJS/Module.h>
#include <LibJS/SourceTextModule.h>
#include <LibJS/SyntheticModule.h>
#include <LibWeb/WebAssembly/WebAssemblyModule.h>
#include <LibJS/Runtime/NativeFunction.h>
#include <LibJS/Runtime/PrimitiveString.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/ExceptionOrUtils.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/Fetching.h>
#include <LibWeb/HTML/Scripting/ModuleMap.h>
#include <LibWeb/HTML/Scripting/ModuleScript.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
"""
    return includes + "\nnamespace Web::Bindings {\nvoid install_native_worker_module_hooks(JS::VM& worker_vm)\n{\n" + hooks + "}\n}\n"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> dict:
    base_command_path = STAGE / "HTML_WorkerAgentParent.command.json"
    if not base_command_path.is_file():
        raise FileNotFoundError("build the native worker lifecycle units first")
    base_command = json.loads(base_command_path.read_text())
    user_agent_source = STAGE / "source/Libraries/LibWeb/Loader/UserAgent.h"
    user_agent_text = user_agent_source.read_text()
    android_branch = '#elif defined(AK_OS_ANDROID)\n#    define OS_STRING "Android 10"\n'
    if user_agent_text.count(android_branch) != 1:
        raise RuntimeError("upstream UserAgent.h platform boundary changed")
    user_agent_text = user_agent_text.replace(
        android_branch,
        '#elif defined(AK_OS_NEXATRODE)\n#    define OS_STRING "NexatrodeOS"\n' + android_branch,
        1,
    )
    user_agent_overlay = STAGE / "worker-support-include/LibWeb/Loader/UserAgent.h"
    user_agent_overlay.parent.mkdir(parents=True, exist_ok=True)
    user_agent_overlay.write_text(user_agent_text)
    records = {}
    for name, relative in SOURCES.items():
        source = STAGE / relative
        if name in ("NativeWorkerVMInitialize", "NativeWorkerProfile", "NativeWorkerPageClientAllocator", "NativeWorkerExposedInterfaces"):
            source = HERE / relative
        if not source.is_file():
            raise FileNotFoundError(source)
        compile_source = source
        if name == "NativeWorkerModuleHooks":
            compile_source = STAGE / "profile/NativeWorkerModuleHooks.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(worker_module_hooks(source.read_text()))
        if name == "NativeWorkerPageClientAllocator":
            command = list(base_command)
            command[command.index("-c") + 1] = str(compile_source)
            command[-1] = str(STAGE / "worker-support-NativeWorkerPageClientAllocator.o")
            command[1:1] = ["-I", str(STAGE / "profile/native-worker-service-candidate")]
            output = Path(command[-1])
            command_path = STAGE / "worker-support-NativeWorkerPageClientAllocator.command.json"
            command_path.write_text(json.dumps(command, indent=2) + "\n")
            subprocess.run(command, check=True)
            records[name] = {"source": str(source), "source_sha256": sha(source), "compile_source": str(compile_source), "compile_source_sha256": sha(compile_source), "object": str(output), "sha256": sha(output)}
            continue
        if name == "NativeWorkerExposedInterfaces":
            command = list(base_command)
            command[command.index("-c") + 1] = str(compile_source)
            command[-1] = str(STAGE / "worker-support-NativeWorkerExposedInterfaces.o")
            command_path = STAGE / "worker-support-NativeWorkerExposedInterfaces.command.json"
            command_path.write_text(json.dumps(command, indent=2) + "\n")
            subprocess.run(command, check=True)
            output = Path(command[-1])
            records[name] = {"source": str(source), "source_sha256": sha(source), "compile_source": str(compile_source), "compile_source_sha256": sha(compile_source), "object": str(output), "sha256": sha(output)}
            continue
        if name == "NativeWorkerGlobalScopeMethods":
            upstream = STAGE / "source/Libraries/LibWeb/HTML/WindowOrWorkerGlobalScope.cpp"
            definitions = [
                extract_upstream_function(upstream.read_text(), "String WindowOrWorkerGlobalScopeMixin::origin() const"),
                extract_upstream_function(upstream.read_text(), "bool WindowOrWorkerGlobalScopeMixin::is_secure_context() const"),
                extract_upstream_function(upstream.read_text(), "bool WindowOrWorkerGlobalScopeMixin::cross_origin_isolated() const"),
            ]
            compile_source = STAGE / "profile/NativeWorkerGlobalScopeMethods.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(
                "#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>\n"
                "#include <LibWeb/HTML/Scripting/Environments.h>\n"
                "namespace Web::HTML {\n" + "\n\n".join(definitions) + "\n}\n"
            )
        if name == "NativeWorkerBase64":
            upstream = source.read_text()
            definitions = [
                extract_upstream_function(upstream, "WebIDL::ExceptionOr<String> UniversalGlobalScopeMixin::btoa(String const& data) const"),
                extract_upstream_function(upstream, "WebIDL::ExceptionOr<String> UniversalGlobalScopeMixin::atob(String const& data) const"),
            ]
            compile_source = STAGE / "profile/NativeWorkerBase64.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(
                "#include <AK/Base64.h>\n#include <AK/Utf8View.h>\n#include <LibTextCodec/Decoder.h>\n#include <LibWeb/DOM/EventTarget.h>\n"
                "#include <LibWeb/HTML/UniversalGlobalScope.h>\n#include <LibWeb/WebIDL/DOMException.h>\n"
                "#include <LibWeb/WebIDL/ExceptionOr.h>\n#include <LibWeb/WebIDL/Types.h>\n"
                "namespace Web::HTML {\n" + "\n\n".join(definitions) + "\n}\n"
            )
        if name == "NativeWorkerMessagePort":
            compile_source = STAGE / "profile/NativeWorkerMessagePort.cpp"
            overlay = STAGE / "profile/native-worker-message-port"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            message_port_adapter.write_overlay(
                STAGE / "source/Libraries/LibWeb", overlay, compile_source,
                native_worker_mailbox_candidate=True,
            )
        if name == "BindingIntrinsics":
            text = source.read_text()
            signatures = (
                "WEB_API void Intrinsics::create_web_prototype_and_constructor<DedicatedWorkerGlobalScopePrototype>(JS::Realm& realm)",
                "WEB_API void Intrinsics::create_web_prototype_and_constructor<WorkerGlobalScopePrototype>(JS::Realm& realm)",
                "WEB_API void Intrinsics::create_web_prototype_and_constructor<WorkerLocationPrototype>(JS::Realm& realm)",
                "WEB_API void Intrinsics::create_web_prototype_and_constructor<WorkerNavigatorPrototype>(JS::Realm& realm)",
            )
            definitions = []
            for signature in signatures:
                definitions.append("template<>\n" + extract_upstream_function(text, signature))
            includes = (
                "#include <LibWeb/Bindings/InterfaceObject.h>\n"
                "#include <LibWeb/Bindings/Intrinsics.h>\n"
                "#include <LibWeb/Bindings/EventTarget.h>\n"
                "#include <LibWeb/Bindings/DedicatedWorkerGlobalScope.h>\n"
                "#include <LibWeb/Bindings/WorkerGlobalScope.h>\n"
                "#include <LibWeb/Bindings/WorkerLocation.h>\n"
                "#include <LibWeb/Bindings/WorkerNavigator.h>\n"
                "#include <LibWeb/Bindings/WorkerGlobalScope.h>\n"
                "#include <LibWeb/Export.h>\n"
            )
            compile_source = STAGE / "profile/NativeWorkerIntrinsicDefinitions.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(includes + "\nnamespace Web::Bindings {\n\n" + "\n\n".join(definitions) + "\n\n}\n")
        if name == "HTMLScriptFetching":
            text = source.read_text()
            request_client_include = "#include <LibRequests/RequestClient.h>\n"
            if text.count(request_client_include) != 1:
                raise RuntimeError("upstream Fetching.cpp RequestClient boundary changed")
            thread_pool_include = "#include <LibThreading/ThreadPool.h>\n"
            if text.count(thread_pool_include) != 1:
                raise RuntimeError("upstream Fetching.cpp thread-pool boundary changed")
            text = text.replace(thread_pool_include, "", 1)
            crypto_include = "#include <LibCrypto/Hash/SHA2.h>\n"
            if text.count(crypto_include) != 1:
                raise RuntimeError("upstream Fetching.cpp bytecode-cache hash boundary changed")
            text = remove_function(text, "WebIDL::ExceptionOr<URL::URL> resolve_module_specifier(")
            text = remove_function(text, "WebIDL::ExceptionOr<Optional<URL::URL>> resolve_imports_match(")
            text = remove_function(text, "Optional<URL::URL> resolve_url_like_module_specifier(")
            text = replace_function_body(text,
                "static Optional<BytecodeCacheContext> bytecode_cache_context_for_request(",
                "\n    (void)request; (void)response; (void)response_url;\n    return {};\n")
            text = replace_function_body(text,
                "static ::Crypto::Hash::Digest<::Crypto::Hash::SHA256::DigestSize * 8> bytecode_cache_source_hash(",
                "\n    (void)source_code;\n    return {};\n")
            text = replace_function_body(text,
                "static ErrorOr<DecodedSourceTextInfo> decoded_source_text_info(",
                "\n    StringView input { bytes };\n"
                "    size_t length_in_code_units = 0;\n"
                "    TRY(fallback_decoder.process_code_points(input, [&](auto code_point) -> ErrorOr<void> {\n"
                "        length_in_code_units += code_point <= 0xffff ? 1 : 2;\n"
                "        return {};\n"
                "    }));\n"
                "    return DecodedSourceTextInfo { .hash = {}, .length_in_code_units = length_in_code_units };\n")
            text = replace_function_body(text,
                "static void schedule_bytecode_cache_generation(",
                "\n    (void)original_source_code; (void)type; (void)line_number_offset;\n    (void)cache_context; (void)install_target;\n")
            text = replace_function_body(text,
                "static void compile_remaining_functions_off_thread(",
                "\n    (void)executable; (void)source_code;\n")
            text = replace_function_body(text,
                "static void compile_off_thread(",
                "\n    auto const* utf16_data = source_code->utf16_data();\n"
                "    auto length = source_code->length_in_code_units();\n"
                "    auto* parsed = JS::RustIntegration::parse_program(utf16_data, length, type, line_number_offset);\n"
                "    OffThreadCompiledProgram result { .parsed = parsed };\n"
                "    if (parsed && !JS::RustIntegration::parsed_program_has_errors(parsed)) {\n"
                "        result.compiled = JS::RustIntegration::compile_parsed_program_off_thread(parsed, length);\n"
                "        result.parsed = nullptr;\n"
                "    }\n"
                "    on_compiled(result, move(source_code));\n")
            compile_source = STAGE / "profile/NativeWorkerScriptFetching.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(text.replace(request_client_include, "", 1))
        if name == "HTMLWorkerNavigator":
            text = source.read_text()
            for signature in (
                "GC::Ref<MediaCapabilitiesAPI::MediaCapabilities> WorkerNavigator::media_capabilities()",
                "GC::Ref<Serial::Serial> WorkerNavigator::serial()",
                "GC::Ref<ServiceWorker::ServiceWorkerContainer> WorkerNavigator::service_worker()",
                "GC::Ref<PermissionsAPI::Permissions> WorkerNavigator::permissions()",
            ):
                text = replace_function_body(text, signature, "\n    VERIFY_NOT_REACHED();\n")
            compile_source = STAGE / "profile/NativeWorkerNavigator.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(text)
        if name == "BindingWorkerNavigator":
            text = source.read_text()
            minimal = """
    [[maybe_unused]] auto& vm = realm.vm();
    [[maybe_unused]] u8 attributes = JS::Attribute::Enumerable | JS::Attribute::Configurable | JS::Attribute::Writable;
    object.set_prototype(realm.intrinsics().object_prototype());
    auto define_getter = [&](auto getter, auto name) {
        auto native_getter = JS::NativeFunction::create(realm, getter, 0, name, &realm, "get"sv);
        object.define_direct_accessor(name, native_getter, {}, attributes);
    };
    define_getter(app_code_name_getter, "appCodeName"_utf16_fly_string);
    define_getter(app_name_getter, "appName"_utf16_fly_string);
    define_getter(app_version_getter, "appVersion"_utf16_fly_string);
    define_getter(platform_getter, "platform"_utf16_fly_string);
    define_getter(user_agent_getter, "userAgent"_utf16_fly_string);
    define_getter(on_line_getter, "onLine"_utf16_fly_string);
    define_getter(language_getter, "language"_utf16_fly_string);
    define_getter(languages_getter, "languages"_utf16_fly_string);
    define_getter(hardware_concurrency_getter, "hardwareConcurrency"_utf16_fly_string);
    define_getter(device_memory_getter, "deviceMemory"_utf16_fly_string);
    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "WorkerNavigator"_string), JS::Attribute::Configurable);
"""
            text = replace_function_body(text,
                "void WorkerNavigatorPrototype::initialize(JS::Realm& realm, JS::Object& object)", minimal)
            compile_source = STAGE / "profile/NativeWorkerNavigatorBindings.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(text)
        if name == "BindingWorkerGlobalScope":
            text = source.read_text()
            minimal = """
    [[maybe_unused]] auto& vm = realm.vm();
    [[maybe_unused]] u8 default_attributes = JS::Attribute::Enumerable | JS::Attribute::Configurable | JS::Attribute::Writable;
    object.set_prototype(&ensure_web_prototype<EventTargetPrototype>(realm, "EventTarget"_fly_string));
    auto define_getter = [&](auto getter, auto name) {
        auto native_getter = JS::NativeFunction::create(realm, getter, 0, name, &realm, "get"sv);
        object.define_direct_accessor(name, native_getter, {}, default_attributes);
    };
    define_getter(self_getter, "self"_utf16_fly_string);
    define_getter(location_getter, "location"_utf16_fly_string);
    define_getter(navigator_getter, "navigator"_utf16_fly_string);
    define_getter(origin_getter, "origin"_utf16_fly_string);
    define_getter(performance_getter, "performance"_utf16_fly_string);
    define_getter(is_secure_context_getter, "isSecureContext"_utf16_fly_string);
    define_getter(cross_origin_isolated_getter, "crossOriginIsolated"_utf16_fly_string);
    object.define_native_function(realm, "importScripts"_utf16_fly_string, import_scripts, 0, default_attributes);
    object.define_native_function(realm, "btoa"_utf16_fly_string, btoa, 1, default_attributes);
    object.define_native_function(realm, "atob"_utf16_fly_string, atob, 1, default_attributes);
    object.define_native_function(realm, "queueMicrotask"_utf16_fly_string, queue_microtask, 1, default_attributes);
    object.define_native_function(realm, "setTimeout"_utf16_fly_string, set_timeout, 1, default_attributes);
    object.define_native_function(realm, "clearTimeout"_utf16_fly_string, clear_timeout, 0, default_attributes);
    object.define_native_function(realm, "setInterval"_utf16_fly_string, set_interval, 1, default_attributes);
    object.define_native_function(realm, "clearInterval"_utf16_fly_string, clear_interval, 0, default_attributes);
    object.define_native_function(realm, "fetch"_utf16_fly_string, fetch, 1, default_attributes);
    object.define_direct_property(vm.well_known_symbol_to_string_tag(), JS::PrimitiveString::create(vm, "WorkerGlobalScope"_string), JS::Attribute::Configurable);
"""
            text = replace_function_body(text,
                "void WorkerGlobalScopePrototype::initialize(JS::Realm& realm, JS::Object& object)", minimal)
            compile_source = STAGE / "profile/NativeWorkerGlobalScopeBindings.cpp"
            compile_source.parent.mkdir(parents=True, exist_ok=True)
            compile_source.write_text(text)
        output = STAGE / f"worker-support-{name}.o"
        command = list(base_command)
        command[command.index("-c") + 1] = str(compile_source)
        command[-1] = str(output)
        command[1:1] = [
            "-I", str(STAGE / "worker-support-include"),
            "-I", str(STAGE / "profile/native-worker-message-port"),
            "-I", str(HERE),
            "-I", str(HERE / "worker_support_include"),
        ]
        if name == "NativeWorkerMessagePort":
            # This object is linked only into the worker protection domain.
            # It must publish MESSAGE_EVENT packets toward the browser; the
            # browser-side candidate keeps the default MESSAGE command kind.
            command[1:1] = ["-DLADYBIRD_WORKER_SERVICE=1"]
        (STAGE / f"worker-support-{name}.command.json").write_text(
            json.dumps(command, indent=2) + "\n"
        )
        subprocess.run(command, check=True)
        records[name] = {
            "source": str(source),
            "source_sha256": sha(source),
            "compile_source": str(compile_source),
            "compile_source_sha256": sha(compile_source),
            "object": str(output),
            "sha256": sha(output),
        }
    manifest = {"scope": "upstream worker initialization, realms, and worker script fetch", "objects": records}
    (STAGE / "worker-agent-support-candidates.json").write_text(
        json.dumps(manifest, indent=2) + "\n"
    )
    return manifest


if __name__ == "__main__":
    result = build()
    print(json.dumps({name: record["sha256"] for name, record in result["objects"].items()}, indent=2))
