/* SPDX-License-Identifier: BSD-2-Clause */

#include "native_worker_fetch.h"
#include "broker.h"

#include <AK/StringBuilder.h>
#include <LibCore/ImmutableBytes.h>
#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/MIME.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <stdio.h>

namespace NativeWeb {

static constexpr unsigned MAX_WORKER_MODULES = 32;
static unsigned remaining_modules;

void reset_worker_module_budget(bool has_module_entry_point)
{
    remaining_modules = MAX_WORKER_MODULES - (has_module_entry_point ? 1 : 0);
}

bool reserve_worker_module()
{
    if (remaining_modules == 0)
        return false;
    --remaining_modules;
    return true;
}

static bool worker_request_allowed(
    Web::HTML::WorkerEnvironmentSettingsObject& settings,
    GC::Ref<Web::Fetch::Infrastructure::Request> request,
    URL::URL const& url, bool is_dependency, u8 redirect_count = 0)
{
    auto origin = settings.origin();
    if (settings.discarded() || url.includes_credentials() || !origin.is_same_origin(url.origin()) || !NativeHTTPS::allowed(url))
        return false;

    auto policy = is_dependency ? settings.policy_container() : request->client()->policy_container();
    auto check = Web::Fetch::Infrastructure::Request::create(settings.vm());
    check->set_url(url);
    check->set_origin(origin);
    check->set_client(&settings);
    check->set_mode(request->mode());
    check->set_redirect_count(redirect_count);
    using Destination = Web::Fetch::Infrastructure::Request::Destination;
    auto destination = request->destination();
    if (is_dependency && destination == Destination::Worker)
        destination = Destination::Script;
    check->set_destination(destination);
    check->set_policy_container(policy);
    return Web::ContentSecurityPolicy::should_request_be_blocked_by_content_security_policy(settings.realm(), check)
        == Web::ContentSecurityPolicy::Directives::Directive::Result::Allowed;
}

void native_worker_perform_fetch(
    GC::Ref<Web::HTML::WorkerEnvironmentSettingsObject> settings,
    GC::Ref<Web::Fetch::Infrastructure::Request> request,
    bool is_dependency, bool is_module,
    Web::Fetch::Infrastructure::FetchAlgorithms::ProcessResponseConsumeBodyFunction process)
{
    auto& realm = settings->realm();
    auto& vm = realm.vm();
    auto const& url = request->url();
    printf("NEXA-WORKER|SERVICE|FETCH|url=%s|method=%s\\n",
        url.serialize().to_byte_string().characters(), request->method().characters());

    // Worker script requests are GETs in this profile. Keep the broker request shape explicit; unsupported methods,
    // missing URLs, and unbounded headers become an upstream network error.
    StringBuilder headers;
    bool headers_valid = true;
    for (auto const& header : request->header_list()->headers()) {
        auto name = header.name.view();
        auto value = header.value.view();
        if (name.contains('\r') || name.contains('\n') || value.contains('\r')
            || value.contains('\n') || headers.length() + name.length() + value.length() + 4 > 1024) {
            headers_valid = false;
            break;
        }
        headers.append(name);
        headers.append(":"sv);
        headers.append(" "sv);
        headers.append(value);
        headers.append("\r\n"sv);
    }
    if (request->method() != "GET"sv || !headers_valid ||
        !worker_request_allowed(*settings, request, url, is_dependency)) {
        auto response = Web::Fetch::Infrastructure::Response::network_error(vm,
            "Native worker request was not supported by the HTTPS broker"_string);
        process(response, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});
        return;
    }

    // Keep the upstream callback's captures visible to LibGC. Nesting an
    // AK::Function inside the broker callback hides its out-of-line captures
    // when a collection runs while the HTTPS request is in flight.
    auto process_response = GC::create_function(vm.heap(), move(process));
    auto completion = GC::create_function(vm.heap(),
        [settings, process_response, is_dependency, is_module](bool ok, URL::URL const& final_url,
            HTTP::HeaderList const& response_headers, ReadonlyBytes body,
            unsigned status) mutable {
            if (settings->discarded())
                return;
            auto& realm = settings->realm();
            // The Microkit HTTPS notification invokes this completion from the
            // worker's native dispatcher, outside Ladybird's JS execution
            // stack. Fetch response processing can run JS-visible algorithms,
            // so establish the same temporary realm context used by upstream
            // Fetch's asynchronous body receiver before touching the VM.
            Web::HTML::TemporaryExecutionContext execution_context {
                realm, Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes
            };
            auto& vm = realm.vm();
            if (!ok) {
                auto response = Web::Fetch::Infrastructure::Response::network_error(vm,
                    "Native worker HTTPS request failed"_string);
                process_response->function()(response, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});
                return;
            }

            auto response = Web::Fetch::Infrastructure::Response::create(vm);
            response->set_url_list({ final_url });
            response->set_header_list(HTTP::HeaderList::create(response_headers.headers()));
            response->set_status(status);
            if (is_module) {
                // This worker realm exposes JavaScript and JSON modules. Keep
                // Wasm and CSS out until their worker globals are available.
                auto mime = Web::Fetch::Infrastructure::extract_mime_type(response->header_list());
                if (!mime.has_value() || !(is_dependency ? mime->is_javascript() || mime->is_json() : mime->is_javascript())) {
                    process_response->function()(response, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});
                    return;
                }
            }
            auto immutable_body = Core::ImmutableBytes::copy(body);
            if (immutable_body.is_error()) {
                auto failure = Web::Fetch::Infrastructure::Response::network_error(vm,
                    "Native worker response could not be retained"_string);
                process_response->function()(failure, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});
                return;
            }
            process_response->function()(response, immutable_body.release_value());
        });

    // A static module graph may retain the source and compiled code for each
    // unique dependency. Bound each source separately from the graph count.
    auto response_limit = is_module ? 256 * 1024 : NativeHTTPS::MAX_RESPONSE_BYTES;
    auto completion_root = GC::make_root(completion);
    auto redirect_check = GC::create_function(vm.heap(), [settings, request, is_dependency](URL::URL const& target, u8 redirect_count) {
        return worker_request_allowed(*settings, request, target, is_dependency, redirect_count);
    });
    auto ticket = NativeHTTPS::fetch_worker_script(url, response_limit,
        GC::Ref { *completion_root }, redirect_check, headers.to_byte_string());
    printf("NEXA-WORKER|SERVICE|FETCH-TICKET|id=%u\\n", ticket);
}

}
