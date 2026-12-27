# SPDX-License-Identifier: BSD-2-Clause
"""Adapt upstream Fetch cancellation to NexatrodeOS HTTPS broker tickets."""
from pathlib import Path


def replace_once(source: str, before: str, after: str) -> str:
    count = source.count(before)
    assert count == 1, (before, count)
    return source.replace(before, after)


def adapt_load_request(source: str) -> str:
    source = replace_once(
        source,
        "#include <LibWeb/Page/Page.h>",
        "#include <LibWeb/Page/Page.h>\n#include <LibWeb/Fetch/Infrastructure/NativeCancelHandle.h>",
    )
    source = replace_once(
        source,
        "    HTTP::HeaderList const& headers() const { return m_headers; }",
        "    HTTP::HeaderList const& headers() const { return m_headers; }\n"
        "    void set_native_cancel_handle(NativeFetch::CancelHandle handle) { m_native_cancel_handle = move(handle); }\n"
        "    NativeFetch::CancelHandle take_native_cancel_handle() { return move(m_native_cancel_handle); }",
    )
    return replace_once(
        source,
        "    Optional<URL::URL> m_source_url;",
        "    Optional<URL::URL> m_source_url;\n    NativeFetch::CancelHandle m_native_cancel_handle;",
    )


def adapt_controller_header(source: str) -> str:
    source = replace_once(
        source,
        "#include <LibWeb/Forward.h>",
        "#include <LibWeb/Forward.h>\n#include <LibWeb/Fetch/Infrastructure/NativeCancelHandle.h>",
    )
    source = replace_once(
        source,
        "    void set_pending_request(RefPtr<Requests::Request> const&);",
        "    void set_pending_request(RefPtr<Requests::Request> const&);\n"
        "    void set_native_cancel_handle(NativeFetch::CancelHandle handle) { m_native_cancel_handle = move(handle); }\n"
        "    void clear_native_cancel_handle() { m_native_cancel_handle.clear(); }",
    )
    return replace_once(
        source,
        "    WeakPtr<Requests::Request> m_pending_request;",
        "    WeakPtr<Requests::Request> m_pending_request;\n    NativeFetch::CancelHandle m_native_cancel_handle;",
    )


def adapt_controller_source(source: str) -> str:
    source = replace_once(
        source,
        "    m_state = State::Aborted;",
        "    m_state = State::Aborted;\n    m_native_cancel_handle.cancel();",
    )
    return replace_once(
        source,
        "    VERIFY(m_state == State::Stopped);\n    if (m_pending_request) {",
        "    VERIFY(m_state == State::Stopped);\n    m_native_cancel_handle.cancel();\n    if (m_pending_request) {",
    )


def adapt_fetching(source: str) -> str:
    source = replace_once(
        source,
        "auto on_complete = GC::create_function(vm.heap(), [&vm, &realm, pending_response, stream, fetched_data_receiver](bool success, Requests::RequestTimingInfo const&, Optional<StringView> error_message) {",
        "auto on_complete = GC::create_function(vm.heap(), [controller = fetch_params.controller(), &vm, &realm, pending_response, stream, fetched_data_receiver](bool success, Requests::RequestTimingInfo const&, Optional<StringView> error_message) {\n"
        "        controller->clear_native_cancel_handle();",
    )
    return replace_once(
        source,
        "    fetch_params.controller()->set_pending_request(network_request);",
        "    fetch_params.controller()->set_native_cancel_handle(load_request.take_native_cancel_handle());\n"
        "    fetch_params.controller()->set_pending_request(network_request);",
    )


def adapt_resource_loader(source: str) -> str:
    return replace_once(
        source,
        "  if(cors)NativeHTTPS::fetch_cors(*request.url(),65536,callback,origin);else NativeHTTPS::fetch(*request.url(),65536,callback);return nullptr;",
        "  auto ticket=cors?NativeHTTPS::fetch_cors(*request.url(),65536,callback,origin):NativeHTTPS::fetch(*request.url(),65536,callback);\n"
        "  if(ticket)request.set_native_cancel_handle(NativeFetch::CancelHandle(ticket));\n"
        "  return nullptr;",
    )


def write_overlay(upstream_root: Path, output_root: Path) -> None:
    loader = upstream_root / "Loader/LoadRequest.h"
    controller = upstream_root / "Fetch/Infrastructure/FetchController.h"
    overlay_loader = output_root / "LibWeb/Loader/LoadRequest.h"
    overlay_controller = output_root / "LibWeb/Fetch/Infrastructure/FetchController.h"
    helper = output_root / "LibWeb/Fetch/Infrastructure/NativeCancelHandle.h"
    for path in (overlay_loader, overlay_controller, helper):
        path.parent.mkdir(parents=True, exist_ok=True)
    overlay_loader.write_text(adapt_load_request(loader.read_text()))
    overlay_controller.write_text(adapt_controller_header(controller.read_text()))
    helper.write_text((Path(__file__).parent / "native_cancel_handle.h").read_text())
