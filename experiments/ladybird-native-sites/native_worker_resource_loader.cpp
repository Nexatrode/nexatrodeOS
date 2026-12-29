/* SPDX-License-Identifier: BSD-2-Clause */

#include "broker.h"

#include <AK/StringBuilder.h>
#include <LibJS/Runtime/VM.h>
#include <LibWeb/Bindings/MainThreadVM.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/Loader/LoadRequest.h>
#include <LibWeb/Loader/ResourceLoader.h>
#include <LibWeb/Platform/EventLoopPlugin.h>

namespace Web {

static RefPtr<ResourceLoader> s_worker_resource_loader;

void ResourceLoader::initialize_packaged(GC::Heap& heap)
{
    VERIFY(!s_worker_resource_loader);
    s_worker_resource_loader = adopt_ref(*new ResourceLoader(heap));
}

bool ResourceLoader::is_initialized()
{
    return s_worker_resource_loader;
}

ResourceLoader& ResourceLoader::the()
{
    return *s_worker_resource_loader;
}

ResourceLoader::ResourceLoader(GC::Heap& heap)
    : m_heap(heap)
    , m_user_agent("Ladybird-NexatrodeOS/0.1"_string)
    , m_platform("NexatrodeOS"_string)
    , m_navigator_compatibility_mode(NavigatorCompatibilityMode::Chrome)
{
}

// LibWeb holds a weak reference to the platform request for AbortController.
// Keep it alive through the broker callback, and detach it before calling back.
struct WorkerNetworkRequest : RefCounted<WorkerNetworkRequest> {
    unsigned ticket { 0 };
    RefPtr<Requests::Request> handle;
};

RefPtr<Requests::Request> ResourceLoader::load(LoadRequest& request,
    GC::Root<OnHeadersReceived> on_headers, GC::Root<OnDataReceived> on_data,
    GC::Root<OnCachedBodyAvailable>, GC::Root<OnComplete> on_complete)
{
    auto& realm = *Bindings::main_thread_vm().current_realm();
    auto settings = GC::make_root(HTML::principal_realm_settings_object(realm));
    auto fail = [&](StringView message) -> RefPtr<Requests::Request> {
        Platform::EventLoopPlugin::the().deferred_invoke(GC::create_function(m_heap,
            [settings, on_complete, message] {
                if (!settings->discarded())
                    on_complete->function()(false, {}, message);
            }));
        return nullptr;
    };

    // This protection domain has only HTTPS authority. All requests stay in
    // its lane and share the broker's bounded queue with worker script loads.
    if (settings->discarded() || !request.url().has_value()
        || request.url()->scheme() != "https"sv || request.url()->includes_credentials()
        || !request.source_url().has_value() || !NativeHTTPS::allowed(*request.url()))
        return fail("Worker Fetch requires an allowed HTTPS URL"sv);
    if (!request.method().is_one_of("GET"sv, "HEAD"sv, "OPTIONS"sv, "POST"sv, "PUT"sv, "PATCH"sv, "DELETE"sv)
        || request.body().size() > 16 * 1024)
        return fail("Worker Fetch method or body exceeds the native transport profile"sv);

    Optional<ByteString> origin;
    StringBuilder headers;
    for (auto const& header : request.headers().headers()) {
        auto name = header.name.view();
        auto value = header.value.view();
        if (name.equals_ignoring_ascii_case("origin"sv)) {
            origin = header.value;
            continue;
        }
        if (name.equals_ignoring_ascii_case("cookie"sv) || name.equals_ignoring_ascii_case("cookie2"sv)
            || name.equals_ignoring_ascii_case("authorization"sv) || name.equals_ignoring_ascii_case("proxy-authorization"sv))
            return fail("Worker Fetch has no credential-header authority"sv);
        if (name.equals_ignoring_ascii_case("host"sv) || name.equals_ignoring_ascii_case("user-agent"sv)
            || name.equals_ignoring_ascii_case("accept"sv) || name.equals_ignoring_ascii_case("accept-encoding"sv)
            || name.equals_ignoring_ascii_case("connection"sv) || name.equals_ignoring_ascii_case("content-length"sv)
            || name.equals_ignoring_ascii_case("transfer-encoding"sv))
            continue;
        if (name.contains('\r') || name.contains('\n') || value.contains('\r') || value.contains('\n')
            || headers.length() + name.length() + value.length() + 4 > 1024)
            return fail("Worker Fetch headers exceed the native transport profile"sv);
        headers.append(name);
        headers.append(": "sv);
        headers.append(value);
        headers.append("\r\n"sv);
    }
    if (origin.has_value() && *origin == "null"sv)
        return fail("Worker Fetch cannot forward an opaque origin"sv);

    auto state = adopt_ref(*new WorkerNetworkRequest);
    auto completion = GC::create_function(m_heap,
        [this, state, settings, on_headers, on_data, on_complete](bool ok, URL::URL const&,
            HTTP::HeaderList const& response_headers, ReadonlyBytes body, unsigned status) {
            --m_pending_loads;
            state->handle = nullptr;
            if (settings->discarded())
                return;

            HTML::TemporaryExecutionContext context { *settings, HTML::TemporaryExecutionContext::CallbacksEnabled::Yes };
            if (ok) {
                on_headers->function()(response_headers, status, {}, {}, {});
                on_data->function()(Requests::ResponseData::from_bytes(body));
            }
            on_complete->function()(ok, {}, ok ? Optional<StringView> {} : "Worker HTTPS request failed"sv);
        });
    ++m_pending_loads;
    state->ticket = NativeHTTPS::fetch_worker_resource(*request.url(), completion,
        move(origin), request.method().view(), headers.to_byte_string(), request.body().bytes());
    if (!state->ticket)
        return nullptr;

    state->handle = Requests::Request::create_native_cancelable([state] {
        auto keep_alive = state->handle;
        NativeHTTPS::cancel(state->ticket);
        return true;
    });
    return state->handle;
}

}
