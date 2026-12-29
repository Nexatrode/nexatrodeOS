/* SPDX-License-Identifier: BSD-2-Clause */
#include "native_modules.h"

#include "link_transport.h"
#include "native_script_budget.h"
#include "scripts.h"
#include <AK/Vector.h>
#include <LibGC/Root.h>
#include <LibJS/Module.h>
#include <LibJS/Runtime/ModuleRequest.h>
#include <LibJS/SourceTextModule.h>
#include <LibWeb/Bindings/ExceptionOrUtils.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/AttributeNames.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/Scripting/Fetching.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/ModuleScript.h>
#include <LibWeb/HTML/Scripting/Script.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/MimeSniff/MimeType.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/Platform/EventLoopPlugin.h>
#include <LibWeb/SRI/SRI.h>
#include <LibWeb/WebIDL/Promise.h>
#include <stdio.h>

namespace NativeModules {
using namespace Web;

static unsigned pending_module_fetches;
static constexpr unsigned max_pending_module_fetches = 16;
static constexpr size_t max_module_records = 64;

class CachedModule final : public JS::Cell {
    GC_CELL(CachedModule, JS::Cell);
    GC_DECLARE_ALLOCATOR(CachedModule);
public:
    CachedModule(ByteString key, ByteString type, JS::Realm& module_realm, JS::Module& module, bool include_credentials)
        : url(move(key))
        , module_type(move(type))
        , realm(&module_realm)
        , record(&module)
        , include_credentials(include_credentials)
    {
    }

    ByteString url;
    ByteString module_type;
    GC::Ptr<JS::Realm> realm;
    GC::Ptr<JS::Module> record;
    bool include_credentials { false };

private:
    void visit_edges(Visitor& visitor) override
    {
        Base::visit_edges(visitor);
        visitor.visit(realm);
        visitor.visit(record);
    }
};
GC_DEFINE_ALLOCATOR(CachedModule);

static Vector<GC::Root<CachedModule>> module_records;

static GC::Ptr<JS::Module> cached_module(StringView url, StringView module_type, JS::Realm& realm)
{
    for (auto const& entry : module_records) {
        if (entry->realm.ptr() == &realm && entry->url == url && entry->module_type == module_type)
            return entry->record;
    }
    return nullptr;
}

static bool cache_module(StringView url, StringView module_type, JS::Realm& realm, JS::Module& module, bool include_credentials = false)
{
    if (module_records.size() >= max_module_records)
        return false;
    auto entry = realm.heap().allocate<CachedModule>(ByteString(url), ByteString(module_type), realm, module, include_credentials);
    module_records.append(GC::Root<CachedModule> { *entry });
    return true;
}

static bool javascript_mime(Web::Fetch::Infrastructure::Response& response);

static bool module_cors_response_allowed(Web::Fetch::Infrastructure::Response& response, StringView request_origin, bool include_credentials)
{
    auto allow_origin = response.header_list()->get("Access-Control-Allow-Origin"sv);
    if (!allow_origin.has_value() || (allow_origin.value() != request_origin && (include_credentials || allow_origin.value() != "*"sv)))
        return false;
    if (!include_credentials)
        return true;
    auto allow_credentials = response.header_list()->get("Access-Control-Allow-Credentials"sv);
    return allow_credentials.has_value() && allow_credentials->equals_ignoring_ascii_case("true"sv);
}

static bool module_include_credentials(JS::Module& module)
{
    for (auto const& entry : module_records) {
        if (entry->record.ptr() == &module)
            return entry->include_credentials;
    }
    return false;
}

static bool module_response_stays_on_requested_origin(Web::Fetch::Infrastructure::Response& response, StringView target_origin)
{
    // The native transport exposes the final URL here. Keep every module on
    // the origin selected by the module map, including same-origin requests;
    // otherwise a same-origin URL could redirect around the CORS gate.
    return !response.url_list().is_empty()
        && response.url_list().first().origin().serialize().to_byte_string() == target_origin;
}

void fetch_external(Web::HTML::HTMLScriptElement& element, URL::URL url,
    GC::Ref<ExternalScriptCompletion> completion)
{
    auto& document = element.document();
    auto document_url = document.url();
    bool cross_origin = url.origin() != document_url.origin();
    bool credentialed = false;
    if (auto crossorigin = element.attribute(HTML::AttributeNames::crossorigin); crossorigin.has_value())
        credentialed = crossorigin->bytes_as_string_view().equals_ignoring_ascii_case("use-credentials"sv);
    ByteString integrity_metadata;
    if (auto integrity = element.attribute(HTML::AttributeNames::integrity); integrity.has_value())
        integrity_metadata = integrity->bytes_as_string_view();
    if (url.includes_credentials()
        || (url.scheme() != "https"sv && url.scheme() != "resource"sv)
        || (cross_origin && (document_url.scheme() != "https"sv || url.scheme() != "https"sv))) {
        printf("MODULE|REJECTED|external-root-origin|credentials=%u|document-https=%u|target-https=%u|cross-origin=%u\n",
            url.includes_credentials() ? 1u : 0u,
            document_url.scheme() == "https"sv ? 1u : 0u,
            url.scheme() == "https"sv ? 1u : 0u,
            cross_origin ? 1u : 0u);
        Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(element.heap(), [completion] {
            completion->function()(nullptr);
        }));
        return;
    }
    if (!NativeScripts::active(document) || pending_module_fetches >= max_pending_module_fetches) {
        printf("MODULE|LIMIT|external-script-fetch\n");
        NativeScripts::error(element);
        return;
    }

    ++pending_module_fetches;
    auto request_origin = document_url.origin().serialize().to_byte_string();
    auto target_origin = url.origin().serialize().to_byte_string();
    NativeLinks::fetch(document, move(url), GC::create_function(document.heap(),
        [element = GC::Ref { element }, completion, cross_origin,
            request_origin = move(request_origin), target_origin = move(target_origin), credentialed,
            integrity_metadata = move(integrity_metadata)](bool success, Web::Fetch::Infrastructure::Response& response, ReadonlyBytes bytes) {
            VERIFY(pending_module_fetches);
            --pending_module_fetches;
            if (!NativeScripts::active(element->document())) {
                element->native_retire();
                printf("MODULE|STALE-COMPLETION-SUPPRESSED\n");
                return;
            }

            if (!module_response_stays_on_requested_origin(response, target_origin)
                || (cross_origin && !module_cors_response_allowed(response, request_origin, credentialed))) {
                printf("MODULE|CORS-REJECTED|external-root\n");
                completion->function()(nullptr);
                return;
            }
            auto address = response.url_list().first();
            auto filename = address.serialize().to_byte_string();
            if (!success || response.status() < 200 || response.status() >= 300
                || !javascript_mime(response) || bytes.is_empty()) {
                printf("MODULE|FETCH-REJECTED|status=%u|bytes=%zu\n", response.status(), bytes.size());
                completion->function()(nullptr);
                return;
            }
            if (!integrity_metadata.is_empty()) {
                auto owned_bytes = ByteBuffer::copy(bytes);
                if (owned_bytes.is_error()) {
                    printf("MODULE|INTEGRITY-REJECTED|external-root\n");
                    completion->function()(nullptr);
                    return;
                }
                auto integrity_matches = Web::SRI::do_bytes_match_metadata_list(owned_bytes.value(), integrity_metadata.view());
                if (integrity_matches.is_error() || !integrity_matches.value()) {
                    printf("MODULE|INTEGRITY-REJECTED|external-root\n");
                    completion->function()(nullptr);
                    return;
                }
            }

            if (!NativeScripts::reserve_external_source(element->document(), bytes.size())) {
                printf("SCRIPT|LIMIT|module-source-bytes\n");
                completion->function()(nullptr);
                return;
            }
            auto source = String::from_utf8(bytes);
            if (source.is_error()) {
                completion->function()(nullptr);
                return;
            }
            auto wrapper = Web::HTML::ModuleScript::create_a_javascript_module_script(
                filename, source.value().bytes_as_string_view(), element->document().relevant_settings_object(), address);
            if (wrapper.is_error()) {
                printf("MODULE|PARSE-ERROR|external-root\n");
                completion->function()(nullptr);
                return;
            }
            auto module_script = wrapper.release_value();
            if (!module_script->parse_error().is_null()) {
                printf("MODULE|PARSE-ERROR|external-root\n");
                module_script->set_error_to_rethrow(module_script->parse_error());
                completion->function()(module_script);
                return;
            }
            auto record = module_script->record();
            if (!record.has<GC::Ref<JS::SourceTextModule>>()
                || !cache_module(filename, "javascript-or-wasm"sv, element->realm(), *record.get<GC::Ref<JS::SourceTextModule>>(), credentialed)) {
                printf("MODULE|LIMIT|module-records\n");
                completion->function()(nullptr);
                return;
            }

            auto source_record = record.get<GC::Ref<JS::SourceTextModule>>();
            auto& loading = source_record->load_requested_modules({});
            WebIDL::react_to_promise(loading,
                GC::create_function(element->heap(), [element, module_script, source_record, completion](JS::Value) -> WebIDL::ExceptionOr<JS::Value> {
                    if (!NativeScripts::active(element->document()))
                        return JS::js_undefined();
                    auto linked = source_record->link(element->realm().vm());
                    if (linked.is_throw_completion())
                        module_script->set_error_to_rethrow(linked.release_error().value());
                    printf("MODULE|EXTERNAL-LINKED|status=%u\n", static_cast<unsigned>(source_record->status()));
                    completion->function()(module_script);
                    return JS::js_undefined();
                }),
                GC::create_function(element->heap(), [element, module_script, completion](JS::Value error) -> WebIDL::ExceptionOr<JS::Value> {
                    if (!NativeScripts::active(element->document()))
                        return JS::js_undefined();
                    module_script->set_error_to_rethrow(error);
                    printf("MODULE|EXTERNAL-LOAD-ERROR\n");
                    completion->function()(module_script);
                    return JS::js_undefined();
                }));
        }), true, true, credentialed);
}

static void finish(JS::ImportedModuleReferrer referrer, JS::ModuleRequest request,
    JS::ImportedModulePayload payload, JS::Realm& realm,
    JS::ThrowCompletionOr<GC::Ref<JS::Module>> const& result)
{
    // LibJS may synchronously continue the graph-loading algorithm here. Give
    // it the module execution context expected by the upstream HTML host.
    auto& vm = realm.vm();
    auto& stack = vm.interpreter_stack();
    auto* stack_mark = stack.top();
    auto* context = stack.allocate(0, ReadonlySpan<JS::Value> {}, 0);
    VERIFY(context);
    context->realm = realm;
    if (!result.is_error())
        context->script_or_module = result.value();
    vm.push_execution_context(*context);
    JS::finish_loading_imported_module(referrer, request, payload, result);
    vm.pop_execution_context();
    stack.deallocate(stack_mark);
}

static void fail(JS::ImportedModuleReferrer referrer, JS::ModuleRequest request,
    JS::ImportedModulePayload payload, JS::Realm& realm, Utf16String message)
{
    auto error = JS::TypeError::create(realm, message);
    finish(move(referrer), move(request), move(payload), realm,
        JS::throw_completion(error));
}

static bool javascript_mime(Web::Fetch::Infrastructure::Response& response)
{
    auto header = response.header_list()->get("Content-Type"sv);
    if (!header.has_value())
        return false;
    auto mime = header.value().to_lowercase();
    auto semicolon = mime.find(';');
    if (semicolon.has_value())
        mime = mime.substring(0, *semicolon);
    mime = mime.trim_whitespace();
    return mime == "text/javascript"sv || mime == "application/javascript"sv
        || mime == "text/ecmascript"sv || mime == "application/ecmascript"sv;
}

static bool json_mime(Web::Fetch::Infrastructure::Response& response)
{
    auto header = response.header_list()->get("Content-Type"sv);
    if (!header.has_value())
        return false;
    auto mime = Web::MimeSniff::MimeType::parse(header.value());
    return mime.has_value() && mime->is_json();
}

static void load(JS::ImportedModuleReferrer referrer, JS::ModuleRequest request,
    GC::Ptr<JS::GraphLoadingState::HostDefined> load_state,
    JS::ImportedModulePayload payload)
{
    (void)load_state;
    JS::Realm* realm = nullptr;
    GC::Ptr<Web::HTML::EnvironmentSettingsObject> settings;
    GC::Ptr<Web::DOM::Document> document;
    GC::Ptr<Web::HTML::Script> referring_script;
    Optional<URL::URL> base_url;
    bool dynamic_import = payload.has<GC::Ref<JS::PromiseCapability>>();
    bool include_credentials = false;

    if (referrer.has<GC::Ref<JS::CyclicModule>>()) {
        auto& referring_module = *referrer.get<GC::Ref<JS::CyclicModule>>();
        include_credentials = module_include_credentials(referring_module);
        realm = &referring_module.realm();
        auto* host_defined = referring_module.host_defined();
        if (!host_defined || !host_defined->fast_is<Web::HTML::ModuleScript>()) {
            fail(move(referrer), move(request), move(payload), *realm,
                "Module has no browser settings object"_utf16);
            return;
        }
        auto& script = as<Web::HTML::ModuleScript>(*host_defined);
        referring_script = &script;
        settings = &script.settings_object();
        document = settings->responsible_document();
        base_url = script.base_url();
    } else if (referrer.has<GC::Ref<JS::Script>>()) {
        auto& js_script = *referrer.get<GC::Ref<JS::Script>>();
        realm = &js_script.realm();
        if (!dynamic_import) {
            fail(move(referrer), move(request), move(payload), *realm,
                "Static module import requires a module referrer"_utf16);
            return;
        }
        auto* host_defined = js_script.host_defined();
        if (!host_defined || !host_defined->fast_is<Web::HTML::Script>()) {
            fail(move(referrer), move(request), move(payload), *realm,
                "Dynamic import has no browser script settings"_utf16);
            return;
        }
        auto& script = as<Web::HTML::Script>(*host_defined);
        referring_script = &script;
        settings = &script.settings_object();
        document = settings->responsible_document();
        base_url = script.base_url();
    } else {
        realm = referrer.get<GC::Ref<JS::Realm>>().ptr();
        fail(move(referrer), move(request), move(payload), *realm,
            "Module import without an active document script is disabled"_utf16);
        return;
    }

    if (!document || !base_url.has_value() || !NativeScripts::active(*document)) {
        fail(move(referrer), move(request), move(payload), *realm,
            "Module document is no longer active"_utf16);
        return;
    }

    ByteString module_type("javascript-or-wasm");
    for (auto const& attribute : request.attributes) {
        if (attribute.key != "type"sv) {
            fail(move(referrer), move(request), move(payload), *realm,
                "Unsupported import attribute"_utf16);
            return;
        }
        if (attribute.value == "json"sv)
            module_type = ByteString("json");
        else if (attribute.value != "javascript-or-wasm"sv) {
            fail(move(referrer), move(request), move(payload), *realm,
                "Unsupported imported module type"_utf16);
            return;
        }
    }

    auto specifier = request.module_specifier.view().to_utf8_but_should_be_ported_to_utf16();
    auto resolved = Web::Bindings::throw_dom_exception_if_needed(realm->vm(), [&] {
        return Web::HTML::resolve_module_specifier(*referring_script, specifier);
    });
    if (resolved.is_error()) {
        JS::ThrowCompletionOr<GC::Ref<JS::Module>> failure { resolved.release_error() };
        finish(move(referrer), move(request), move(payload), *realm, failure);
        return;
    }
    auto requested_url = resolved.release_value();
    bool cross_origin = requested_url.origin() != document->origin();
    bool same_packaged_origin = requested_url.scheme() == "resource"sv && requested_url.origin() == base_url->origin();
    bool allowed_https_origin = requested_url.scheme() == "https"sv && document->url().scheme() == "https"sv;
    if (requested_url.includes_credentials()
        || (requested_url.scheme() != "https"sv && requested_url.scheme() != "resource"sv)
        || (!same_packaged_origin && !allowed_https_origin)) {
        fail(move(referrer), move(request), move(payload), *realm,
            "Module URL must use HTTPS or the packaged resource origin"_utf16);
        return;
    }

    auto filename = requested_url.to_byte_string();
    if (auto record = cached_module(filename, module_type, *realm)) {
        printf("MODULE|CACHE-HIT|type=%s|url=%s\n", module_type.characters(), filename.characters());
        finish(move(referrer), move(request), move(payload), *realm, GC::Ref<JS::Module> { *record });
        return;
    }
    if (module_records.size() >= max_module_records) {
        fail(move(referrer), move(request), move(payload), *realm,
            "Native module map capacity exceeded"_utf16);
        return;
    }
    if (pending_module_fetches >= max_pending_module_fetches) {
        fail(move(referrer), move(request), move(payload), *realm,
            "Too many pending module fetches"_utf16);
        return;
    }

    ++pending_module_fetches;
    auto request_origin = document->origin().serialize().to_byte_string();
    auto target_origin = requested_url.origin().serialize().to_byte_string();
    NativeLinks::fetch(*document, requested_url, GC::create_function(document->heap(),
        [document = GC::Ref { *document }, referrer = move(referrer), request = move(request), payload = move(payload),
            realm = GC::Ref { *realm }, settings = GC::Ref { *settings },
            requested_url = move(requested_url), filename = move(filename), module_type = move(module_type),
            cross_origin, request_origin = move(request_origin), target_origin = move(target_origin), include_credentials](
            bool success, Web::Fetch::Infrastructure::Response& response, ReadonlyBytes bytes) mutable {
            VERIFY(pending_module_fetches);
            --pending_module_fetches;
            if (!NativeScripts::active(*document)) {
                printf("MODULE|STALE-COMPLETION-SUPPRESSED\n");
                return;
            }
            // The graph loader can request the same URL concurrently through
            // different parents. Whichever fetch completes first owns the
            // module-map entry; later completions resolve to that same record.
            if (auto existing = cached_module(filename, module_type, *realm)) {
                printf("MODULE|CACHE-HIT|type=%s|url=%s\n", module_type.characters(), filename.characters());
                finish(move(referrer), move(request), move(payload), *realm,
                    GC::Ref<JS::Module> { *existing });
                return;
            }
            if (!module_response_stays_on_requested_origin(response, target_origin)
                || (cross_origin && !module_cors_response_allowed(response, request_origin, include_credentials))) {
                printf("MODULE|CORS-REJECTED|dependency\n");
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module failed CORS validation"_utf16);
                return;
            }
            bool valid_mime = module_type == "json"sv ? json_mime(response) : javascript_mime(response);
            if (!success || response.status() < 200 || response.status() >= 300
                || !valid_mime || bytes.is_empty()) {
                printf("MODULE|FETCH-REJECTED|status=%u|bytes=%zu\n", response.status(), bytes.size());
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module fetch failed validation"_utf16);
                return;
            }

            if (!NativeScripts::reserve_external_source(*document, bytes.size())) {
                printf("SCRIPT|LIMIT|module-source-bytes\n");
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module exceeds the document source budget"_utf16);
                return;
            }
            auto source = String::from_utf8(bytes);
            if (source.is_error()) {
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module is not valid UTF-8"_utf16);
                return;
            }

            auto wrapper = module_type == "json"sv
                ? Web::HTML::ModuleScript::create_a_json_module_script(filename, source.value().bytes_as_string_view(), *settings)
                : Web::HTML::ModuleScript::create_a_javascript_module_script(filename, source.value().bytes_as_string_view(), *settings, requested_url);
            if (wrapper.is_exception()) {
                fail(move(referrer), move(request), move(payload), *realm,
                    "Could not create imported module"_utf16);
                return;
            }
            auto module_script = wrapper.release_value();
            if (!module_script || !module_script->parse_error().is_null()) {
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module has a syntax error"_utf16);
                return;
            }
            auto record = module_script->record();
            GC::Ptr<JS::Module> imported_module;
            if (record.has<GC::Ref<JS::SourceTextModule>>())
                imported_module = &*record.get<GC::Ref<JS::SourceTextModule>>();
            else if (module_type == "json"sv && record.has<GC::Ref<JS::SyntheticModule>>())
                imported_module = &*record.get<GC::Ref<JS::SyntheticModule>>();
            if (!imported_module) {
                fail(move(referrer), move(request), move(payload), *realm,
                    "Imported module type is unsupported"_utf16);
                return;
            }
            GC::Root<JS::Module> imported_module_root { *imported_module };
            if (!cache_module(filename, module_type, *realm, *imported_module_root, include_credentials)) {
                fail(move(referrer), move(request), move(payload), *realm,
                    "Native module map capacity exceeded"_utf16);
                return;
            }
            printf("MODULE|PARSED|type=%s|url=%s\n", module_type.characters(), filename.characters());
            finish(move(referrer), move(request), move(payload), *realm,
                GC::Ref<JS::Module> { *imported_module_root });
        }), true, true, include_credentials);
}

void install(Web::DOM::Document& document)
{
    module_records.clear();
    auto& vm = document.vm();
    vm.host_load_imported_module = [](JS::ImportedModuleReferrer referrer,
        JS::ModuleRequest const& request, GC::Ptr<JS::GraphLoadingState::HostDefined> state,
        JS::ImportedModulePayload payload) {
        load(move(referrer), request, state, move(payload));
    };
    vm.host_get_supported_import_attributes = [] {
        return Vector<Utf16String> { "type"_utf16 };
    };
    vm.host_get_import_meta_properties = [](JS::SourceTextModule& module_record) {
        HashMap<JS::PropertyKey, JS::Value> properties;
        auto* host_defined = module_record.host_defined();
        if (host_defined && host_defined->fast_is<Web::HTML::ModuleScript>()) {
            auto& module_script = as<Web::HTML::ModuleScript>(*host_defined);
            if (module_script.base_url().has_value()) {
                auto& module_vm = module_record.realm().vm();
                properties.set("url"_utf16_fly_string,
                    JS::PrimitiveString::create(module_vm, module_script.base_url()->serialize()));
                auto resolve_steps = [module_script = GC::Ref { as<Web::HTML::Script>(module_script) }](JS::VM& vm) -> JS::ThrowCompletionOr<JS::Value> {
                    auto specifier = TRY(vm.argument(0).to_string(vm));
                    auto resolved_url = TRY(Web::Bindings::throw_dom_exception_if_needed(vm, [&] {
                        return Web::HTML::resolve_module_specifier(*module_script, specifier);
                    }));
                    return JS::PrimitiveString::create(vm, resolved_url.serialize());
                };
                auto resolve_function = JS::NativeFunction::create(module_record.realm(), move(resolve_steps), 1, module_vm.names.resolve);
                properties.set("resolve"_utf16_fly_string, resolve_function);
            }
        }
        return properties;
    };
    vm.set_dynamic_imports_allowed(true);
}

}
