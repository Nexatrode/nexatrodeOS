/* SPDX-License-Identifier: BSD-2-Clause */

#include "native_worker_fetch.h"
#include "broker.h"

#include <AK/StringBuilder.h>
#include <LibCore/ImmutableBytes.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Bodies.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <stdio.h>

namespace NativeWeb {

void native_worker_perform_fetch(
    GC::Ref<Web::HTML::WorkerEnvironmentSettingsObject> settings,
    GC::Ref<Web::Fetch::Infrastructure::Request> request,
    Web::Fetch::Infrastructure::FetchAlgorithms::ProcessResponseConsumeBodyFunction process)
{
    auto& realm = settings->realm();
    auto& vm = realm.vm();
    auto const& url = request->url();
    printf("NEXA-WORKER|SERVICE|FETCH|url=%s|method=%s\\n",
        url.serialize().to_byte_string().characters(), request->method().characters());

    // Worker script requests and imported classic scripts are GETs in this
    // profile. Keep the broker request shape explicit; unsupported methods,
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
    if (request->method() != "GET"sv || !headers_valid) {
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
        [settings, process_response](bool ok, URL::URL const& final_url,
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
            response->set_body(Web::Fetch::Infrastructure::byte_sequence_as_body(realm, body));
            auto immutable_body = Core::ImmutableBytes::copy(body);
            if (immutable_body.is_error()) {
                auto failure = Web::Fetch::Infrastructure::Response::network_error(vm,
                    "Native worker response could not be retained"_string);
                process_response->function()(failure, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});
                return;
            }
            process_response->function()(response, immutable_body.release_value());
        });

    auto ticket = NativeHTTPS::fetch(url, NativeHTTPS::MAX_RESPONSE_BYTES,
        move(completion), {}, "GET"sv, headers.to_byte_string());
    printf("NEXA-WORKER|SERVICE|FETCH-TICKET|id=%u\\n", ticket);
}

}
