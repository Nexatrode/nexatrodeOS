#!/usr/bin/env python3
"""Generate the Microkit callback adapter for upstream WebWorker::WorkerHost."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ladybird-native-network-next"))
import message_port_adapter


def replace_once(source: str, before: str, after: str) -> str:
    count = source.count(before)
    assert count == 1, (before[:120], count)
    return source.replace(before, after)


def remove_function(source: str, signature: str) -> str:
    start = source.find(signature)
    assert start >= 0 and source.find(signature, start + 1) < 0, signature
    opening = source.find("{", start)
    assert opening >= 0, signature
    depth = 0
    index = opening
    state = "code"
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and following == "/":
                state = "line"
                index += 1
            elif char == "/" and following == "*":
                state = "block"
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
        elif state == "line":
            if char == "\n":
                state = "code"
        elif state == "block":
            if char == "*" and following == "/":
                state = "code"
                index += 1
        elif state in ("string", "char"):
            if char == "\\":
                index += 1
            elif (state == "string" and char == '"') or (state == "char" and char == "'"):
                state = "code"
        index += 1
    raise AssertionError(f"unterminated function: {signature}")


def remove_braced_block(source: str, opening_text: str) -> str:
    assert source.count(opening_text) >= 1, (opening_text, source.count(opening_text))
    start = source.index(opening_text)
    opening = source.index("{", start)
    depth = 0
    index = opening
    state = "code"
    while index < len(source):
        char = source[index]
        following = source[index + 1] if index + 1 < len(source) else ""
        if state == "code":
            if char == "/" and following == "/":
                state = "line"
                index += 1
            elif char == "/" and following == "*":
                state = "block"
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
                    line_start = source.rfind("\n", 0, start) + 1
                    line_end = source.find("\n", index + 1)
                    if line_end < 0:
                        line_end = len(source)
                    return source[:line_start] + source[line_end + (line_end < len(source)):]
        elif state == "line" and char == "\n":
            state = "code"
        elif state == "block" and char == "*" and following == "/":
            state = "code"
            index += 1
        elif state in ("string", "char"):
            if char == "\\":
                index += 1
            elif (state == "string" and char == '"') or (state == "char" and char == "'"):
                state = "code"
        index += 1
    raise AssertionError(f"unterminated block: {opening_text}")


def adapt_worker_host(source: str) -> str:
    source = replace_once(
        source,
        "#include <WebWorker/PageHost.h>\n",
        '#include "NativeWorkerPageClient.h"\n#include "native_worker_fetch.h"\n',
    )
    source = replace_once(
        source,
        "as<WebWorker::PageHost>(page->client()).did_fail_loading_worker_script();",
        "static_cast<NativeWeb::NativeWorkerPageClient&>(page->client()).did_fail_loading_worker_script();",
    )
    source = replace_once(
        source,
        "as<WebWorker::PageHost>(page->client()).did_finish_loading_worker_script(Web::HTML::is_secure_context(*inside_settings));",
        "static_cast<NativeWeb::NativeWorkerPageClient&>(page->client()).did_finish_loading_worker_script(Web::HTML::is_secure_context(*inside_settings));",
    )
    source = replace_once(source, "    m_is_shared = is_shared;", "    (void)is_shared;\n    m_is_shared = false;\n    is_shared = false;")
    source = replace_once(
        source,
        "Web::Bindings::RequestCredentials credentials, bool is_shared)",
        "Web::Bindings::RequestCredentials credentials, bool is_shared, u64 native_agent_id, u64 native_owner_token)",
    )
    source = replace_once(
        source,
        "outside_settings_snapshot, url = m_url, is_shared]",
        "outside_settings_snapshot, url = m_url, is_shared, native_agent_id, native_owner_token]",
    )
    transfer_call = "inside_port->transfer_receiving_steps(decoder));"
    assert source.count(transfer_call) >= 1
    source = source.replace(
        transfer_call,
        transfer_call + "\n            inside_port->set_native_worker_route(native_agent_id, native_owner_token, 1);"
        "\n            protected_this->m_native_port = GC::Root<Web::HTML::MessagePort> { *inside_port };",
        1,
    )
    source = replace_once(source, "    m_worker_global_scope = worker_global_scope;",
        "    m_worker_global_scope = worker_global_scope;\n    worker_global_scope->set_type(m_type);")
    while "if (is_shared) {" in source:
        source = remove_braced_block(source, "if (is_shared) {")
    source = replace_once(
        source,
        "            if (is_shared)\n                return realm.heap().allocate<Web::HTML::SharedWorkerGlobalScope>(realm, page);\n",
        "",
    )
    source = replace_once(
        source,
        "auto destination = is_shared ? Web::Fetch::Infrastructure::Request::Destination::SharedWorker\n                                 : Web::Fetch::Infrastructure::Request::Destination::Worker;",
        "auto destination = Web::Fetch::Infrastructure::Request::Destination::Worker;",
    )
    source = replace_once(
        source,
        "auto perform_fetch_function = [inside_settings, worker_global_scope, is_shared]",
        "auto perform_fetch_function = [inside_settings, worker_global_scope, is_shared, "
        "is_module = m_type == Web::Bindings::WorkerType::Module, remaining_scripts = 32u]",
    )
    source = replace_once(
        source,
        "ProcessResponseConsumeBodyFunction process_custom_fetch_response) ->",
        "ProcessResponseConsumeBodyFunction process_custom_fetch_response) mutable ->",
    )
    source = replace_once(
        source,
        "        Web::Fetch::Infrastructure::FetchAlgorithms::Input fetch_algorithms_input {};",
        "        Web::Fetch::Infrastructure::FetchAlgorithms::Input fetch_algorithms_input {};\n"
        "        if (!remaining_scripts) {\n"
        "            auto error = Web::Fetch::Infrastructure::Response::network_error(vm, "
        "\"Native worker module graph exceeds 32 scripts\"_string);\n"
        "            process_custom_fetch_response(error, Web::Fetch::Infrastructure::FetchAlgorithms::ConsumeBodyFailureTag {});\n"
        "            return {};\n"
        "        }\n"
        "        --remaining_scripts;",
    )
    source = replace_once(
        source,
        "            Web::Fetch::Fetching::fetch(realm, request, Web::Fetch::Infrastructure::FetchAlgorithms::create(vm, move(fetch_algorithms_input)));\n            return {};",
        "            NativeWeb::native_worker_perform_fetch(inside_settings, request, true, is_module,\n"
        "                move(fetch_algorithms_input.process_response_consume_body));\n            return {};",
    )
    source = replace_once(
        source,
        "        Web::Fetch::Fetching::fetch(realm, request, Web::Fetch::Infrastructure::FetchAlgorithms::create(vm, move(fetch_algorithms_input)));",
        "        NativeWeb::native_worker_perform_fetch(inside_settings, request, false, is_module,\n"
        "            move(fetch_algorithms_input.process_response_consume_body));",
    )
    source = replace_once(
        source,
        "            // 1. Set worker global scope's url to response's url.",
        "            if (response->is_network_error()) {\n"
        "                process_custom_fetch_response_function->function()(response, body_bytes);\n"
        "                return;\n"
        "            }\n\n"
        "            // 1. Set worker global scope's url to response's url.",
    )
    startup_abort = ("            dbgln(\"Failed to run worker script\");\n"
                     "            // FIXME: Abort the worker properly\n"
                     "            TODO();")
    assert source.count(startup_abort) == 2
    source = source.replace(startup_abort, "            on_complete->function()(nullptr);")
    # The first native worker service is dedicated-worker-only. Remove the
    # shared-worker callbacks from this image so its transitive link closure
    # does not pull unsupported shared-owner machinery into the mobile and
    # desktop profiles.
    source = remove_function(source, "void WorkerHost::connect_shared_worker(")
    source = remove_function(source, "void WorkerHost::connect_shared_worker_impl(")
    source = remove_function(source, "void WorkerHost::flush_pending_shared_worker_connections(")
    namespace_close = source.rfind("\n}")
    if namespace_close < 0 or source.find("\n}", namespace_close + 1) >= 0:
        raise RuntimeError("WorkerHost namespace close changed")
    source = source[:namespace_close] + (
        "\nvoid WorkerHost::close_for_native_termination()\n"
        "{\n"
        "    if (m_inside_settings)\n"
        "        m_inside_settings->discard_environment();\n"
        "    if (m_native_port)\n"
        "        m_native_port->close();\n"
        "    if (m_worker_global_scope) {\n"
        "        auto& global = as<Web::HTML::DedicatedWorkerGlobalScope>(*m_worker_global_scope);\n"
        "        global.clear_map_of_active_timers();\n"
        "        global.close();\n"
        "    }\n"
        "}\n"
    ) + source[namespace_close:]
    return source


def make_worker_page_client_header(headless_page_header: str, template: str) -> str:
    # The regular browser client is intentionally final. This private service
    # adapter inherits its established headless PageClient defaults and adds
    # only worker lifecycle publication; no browser-window behavior is exposed.
    assert headless_page_header.count("HeadlessPageClient final") == 1
    adapted_base = headless_page_header.replace("HeadlessPageClient final", "HeadlessPageClient", 1)
    return adapted_base + "\n" + template


def adapt_worker_host_header(source: str) -> str:
    source = replace_once(source, "    GC::Root<Web::HTML::WorkerGlobalScope> m_worker_global_scope;",
        "    GC::Root<Web::HTML::WorkerGlobalScope> m_worker_global_scope;\n"
        "    GC::Root<Web::HTML::MessagePort> m_native_port;")
    source = replace_once(
        source,
        "Web::Bindings::RequestCredentials, bool is_shared);",
        "Web::Bindings::RequestCredentials, bool is_shared, u64 native_agent_id, u64 native_owner_token);",
    )
    return replace_once(
        source,
        "    void connect_shared_worker(Web::HTML::TransferDataEncoder message_port_data, Web::HTML::SerializedEnvironmentSettingsObject);",
        "    void connect_shared_worker(Web::HTML::TransferDataEncoder message_port_data, Web::HTML::SerializedEnvironmentSettingsObject);\n"
        "    void close_for_native_termination();",
    )


def write_candidate(upstream_worker_host: Path, headless_page_header: Path,
    template: Path, output_root: Path, source_output: Path) -> None:
    output_root.mkdir(parents=True, exist_ok=True)
    header = output_root / "NativeWorkerPageClient.h"
    header.write_text(make_worker_page_client_header(
        headless_page_header.read_text(), template.read_text()))
    stage = upstream_worker_host.parents[3]
    overlay = output_root / "overlay"
    message_port_adapter.write_overlay(
        stage / "source/Libraries/LibWeb", overlay,
        output_root / "NativeWorkerMessagePort.cpp",
        native_worker_mailbox_candidate=True,
    )
    worker_host_header = output_root / "WebWorker/WorkerHost.h"
    worker_host_header.parent.mkdir(parents=True, exist_ok=True)
    worker_host_header.write_text(adapt_worker_host_header(upstream_worker_host.with_name("WorkerHost.h").read_text()))
    source_output.write_text(adapt_worker_host(upstream_worker_host.read_text()))
