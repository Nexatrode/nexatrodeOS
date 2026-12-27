#!/usr/bin/env python3
"""Build an isolated browser-side dedicated-worker mailbox candidate.

This keeps the normal browser image unchanged. It compiles an alternate
WindowHost and MessagePort object plus a bounded lifecycle receiver, then links
them with the existing worker service image inputs for integration checking.
"""

import hashlib
import json
import subprocess
from pathlib import Path

from prepare import HERE, STAGE
from prepare import extract_upstream_function


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def compile_variant(base_command_path: Path, source: Path, output: Path,
                    include_dir: Path | None = None,
                    defines: tuple[str, ...] = ()) -> list[str]:
    command = json.loads(base_command_path.read_text())
    command[command.index("-c") + 1] = str(source)
    command[-1] = str(output)
    if include_dir is not None:
        command[1:1] = ["-I", str(include_dir)]
    if defines:
        index = command.index("-c")
        command[index:index] = list(defines)
    subprocess.run(command, check=True)
    return command


def build(target: str = "desktop") -> dict:
    if target not in {"desktop", "mobile"}:
        raise ValueError("worker browser target must be desktop or mobile")
    candidate_dir = STAGE / f"profile/native-worker-{target}-browser-candidate"
    candidate_dir.mkdir(parents=True, exist_ok=True)
    overlay = candidate_dir / "overlay/LibWeb/HTML"
    overlay.mkdir(parents=True, exist_ok=True)
    worker_agent_header = STAGE / "source/Libraries/LibWeb/HTML/WorkerAgentParent.h"
    worker_agent_header_text = worker_agent_header.read_text()
    declaration = "    static WEB_API void did_close_worker(WorkerAgentOwnerToken);"
    if worker_agent_header_text.count(declaration) != 1:
        raise RuntimeError("WorkerAgentParent lifecycle declaration changed")
    worker_agent_header_text = worker_agent_header_text.replace(
        declaration, declaration + "\n    void request_termination();", 1
    )
    (overlay / "WorkerAgentParent.h").write_text(worker_agent_header_text)

    # The normal bounded browser intentionally omits Worker from its compact
    # global-object setup. A worker mailbox candidate needs the actual upstream
    # constructor and generated bindings to reach PageClient::start_worker_agent.
    # Build those bindings only into this isolated candidate image.
    worker_binding_source = STAGE / "generated/LibWeb/Bindings/Worker.cpp"
    worker_binding_object = STAGE / "worker-agent-browser-binding-worker-candidate.o"
    worker_binding_command = json.loads((STAGE / "binding_Window.command.json").read_text())
    worker_binding_command[worker_binding_command.index("-c") + 1] = str(worker_binding_source)
    worker_binding_command[-1] = str(worker_binding_object)
    subprocess.run(worker_binding_command, check=True)

    # Worker construction serializes the parent environment; the compact
    # default profile omits these upstream lifecycle methods and the worker
    # event-handler mixin methods because no Worker is exposed there.
    abstract_worker_source = STAGE / "source/Libraries/LibWeb/HTML/AbstractWorker.cpp"
    abstract_worker_object = STAGE / "worker-agent-browser-abstract-worker-candidate.o"
    abstract_worker_command = json.loads((STAGE / "HTML_Worker.command.json").read_text())
    abstract_worker_command[abstract_worker_command.index("-c") + 1] = str(abstract_worker_source)
    abstract_worker_command[-1] = str(abstract_worker_object)
    subprocess.run(abstract_worker_command, check=True)

    # Connect Worker.terminate() to the native PageClient close request. These
    # replacements are confined to the composed worker candidate.
    worker_source = STAGE / "source/Libraries/LibWeb/HTML/Worker.cpp"
    worker_text = worker_source.read_text()
    todo = "    // FIXME: The terminate() method steps are to terminate a worker given this's worker.\n    return {};"
    if worker_text.count(todo) != 1:
        raise RuntimeError("upstream Worker::terminate insertion point changed")
    worker_text = worker_text.replace(
        todo,
        "    if (m_agent)\n        m_agent->request_termination();\n    return {};",
        1,
    )
    worker_candidate_source = candidate_dir / "NativeWorkerCandidate.cpp"
    worker_candidate_source.write_text(worker_text)
    worker_candidate_object = STAGE / "worker-agent-browser-worker-candidate.o"
    compile_variant(STAGE / "HTML_Worker.command.json", worker_candidate_source,
        worker_candidate_object, candidate_dir / "overlay")

    parent_source = STAGE / "profile/NativeWorkerAgentParent.cpp"
    parent_text = parent_source.read_text()
    namespace_close = parent_text.rfind("\n}")
    if namespace_close < 0 or parent_text.find("\n}", namespace_close + 1) >= 0:
        raise RuntimeError("WorkerAgentParent namespace close changed")
    parent_method = (
        "\nvoid WorkerAgentParent::request_termination()\n{\n"
        "    if (m_agent_id == 0)\n        return;\n"
        "    auto agent_id = m_agent_id;\n    m_agent_id = 0;\n"
        "    Bindings::principal_host_defined_page(m_outside_settings->realm()).client().close_worker_agent(agent_id, m_owner_token);\n"
        "}\n"
    )
    parent_text = parent_text[:namespace_close] + parent_method + parent_text[namespace_close:]
    parent_candidate_source = candidate_dir / "NativeWorkerAgentParentCandidate.cpp"
    parent_candidate_source.write_text(parent_text)
    parent_candidate_object = STAGE / "worker-agent-browser-parent-candidate.o"
    compile_variant(STAGE / "HTML_WorkerAgentParent.command.json", parent_candidate_source,
        parent_candidate_object, candidate_dir / "overlay")

    environment_source = (STAGE / "source/Libraries/LibWeb/HTML/Scripting/Environments.cpp").read_text()
    serialize_method = extract_upstream_function(
        environment_source, "SerializedEnvironmentSettingsObject EnvironmentSettingsObject::serialize()"
    )
    environment_candidate_source = candidate_dir / "NativeWorkerEnvironmentSerialization.cpp"
    environment_candidate_source.write_text(
        "#include <LibWeb/HTML/Scripting/Environments.h>\n"
        "#include <LibWeb/HTML/Scripting/SerializedEnvironmentSettingsObject.h>\n"
        "#include <LibWeb/HTML/Window.h>\n"
        "#include <LibWeb/HTML/WorkerGlobalScope.h>\n"
        "#include <LibWeb/HTML/PolicyContainers.h>\n"
        "#include <LibWeb/DOM/Document.h>\n"
        "namespace Web::HTML {\n" + serialize_method + "\n}\n"
    )
    environment_candidate_object = STAGE / "worker-agent-browser-environment-candidate.o"
    environment_command = json.loads((STAGE / "HTML_WorkerAgentParent.command.json").read_text())
    environment_command[environment_command.index("-c") + 1] = str(environment_candidate_source)
    environment_command[-1] = str(environment_candidate_object)
    (STAGE / "worker-agent-browser-environment-candidate.command.json").write_text(json.dumps(environment_command, indent=2) + "\n")
    subprocess.run(environment_command, check=True)

    intrinsic_source = (STAGE / "profile/LinkIntrinsics.cpp").read_text()
    worker_intrinsics = (STAGE / "generated/LibWeb/Bindings/IntrinsicDefinitions.cpp").read_text()
    import re
    factory = re.findall(
        r"template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<WorkerPrototype>\(JS::Realm& realm\)\n\{.*?^\}",
        worker_intrinsics, re.M | re.S,
    )
    if len(factory) != 1 or "WorkerPrototype" in intrinsic_source:
        raise RuntimeError("upstream Worker intrinsic factory changed or was already selected")
    intrinsic_source = intrinsic_source.replace(
        "#include <LibWeb/Bindings/ImageConstructor.h>",
        "#include <LibWeb/Bindings/ImageConstructor.h>\n#include <LibWeb/Bindings/Worker.h>",
        1,
    )
    close = intrinsic_source.rfind("}\n")
    if close < 0:
        raise RuntimeError("candidate intrinsic namespace close was not found")
    intrinsic_source = intrinsic_source[:close] + factory[0] + "\n" + intrinsic_source[close:]
    candidate_intrinsic_source = candidate_dir / "NativeWorkerLinkIntrinsics.cpp"
    candidate_intrinsic_source.write_text(intrinsic_source)
    candidate_intrinsic_object = STAGE / "worker-agent-browser-intrinsics-candidate.o"
    intrinsic_command = json.loads((STAGE / "LinkIntrinsics.command.json").read_text())
    intrinsic_command[intrinsic_command.index("-c") + 1] = str(candidate_intrinsic_source)
    intrinsic_command[-1] = str(candidate_intrinsic_object)
    subprocess.run(intrinsic_command, check=True)

    scripts_source = (STAGE / "profile/NativeScripts.cpp").read_text()
    include = "#include <LibWeb/Bindings/HTMLScriptElement.h>"
    marker = "doc.set_ready_to_run_scripts();"
    if scripts_source.count(include) != 1 or scripts_source.count(marker) != 1:
        raise RuntimeError("native script profile insertion points changed")
    scripts_source = scripts_source.replace(
        include, include + "\n#include <LibWeb/Bindings/Worker.h>", 1
    )
    scripts_source = scripts_source.replace(
        marker,
        'doc.realm().global_object().define_intrinsic_accessor("Worker"_utf16_fly_string,JS::Attribute::Configurable,[](auto& realm)->JS::Value{return &Bindings::ensure_web_constructor<Bindings::WorkerPrototype>(realm,"Worker"_fly_string);});\n' + marker,
        1,
    )
    candidate_scripts_source = candidate_dir / "NativeWorkerScriptsCandidate.cpp"
    candidate_scripts_source.write_text(scripts_source)
    candidate_scripts_object = STAGE / "worker-agent-browser-scripts-candidate.o"
    scripts_command = json.loads((STAGE / "Scripts.command.json").read_text())
    scripts_command[scripts_command.index("-c") + 1] = str(candidate_scripts_source)
    scripts_command[-1] = str(candidate_scripts_object)
    subprocess.run(scripts_command, check=True)

    # HeadlessPageClient is the actual PageClient used by WindowHost. Add a
    # single bounded Start slot to this candidate only; the production object
    # and header stay unchanged until a composed two-domain test passes.
    headless = (STAGE / "headless_page.h").read_text()
    headless = headless.replace(
        "#include <LibWeb/HTML/WorkerAgentParent.h>",
        "#include <LibWeb/HTML/WorkerAgentParent.h>\n"
        "#include <LibWeb/HTML/WorkerAgentTypes.h>\n"
        "#include <worker_agent_microkit_transport.h>\n"
        "#include <worker_agent_wire.h>\n"
        "#include <stdio.h>\n",
        1,
    )
    headless = headless.replace("class HeadlessPageClient final :", "class HeadlessPageClient :", 1)
    declaration = "namespace NativeWeb {\n"
    if headless.count(declaration) != 1:
        raise RuntimeError("generated PageClient namespace changed")
    headless = headless.replace(declaration, declaration + '''
int encode_native_worker_start_request(Web::HTML::WorkerAgentStartRequest const&,
    u8* output, u32 output_capacity, u32* output_length);
bool native_worker_browser_slot_available();
void native_worker_browser_track_worker(u64 agent_id, u64 owner_token);
void native_worker_browser_terminate_worker(u64 agent_id, u64 owner_token);
u64 native_worker_browser_allocate_agent_id();
''', 1)
    start = headless.index("    virtual Web::HTML::WorkerAgentId start_worker_agent(")
    end = headless.index("    virtual void close_worker_agent(", start)
    headless = headless[:start] + '''    virtual Web::HTML::WorkerAgentId start_worker_agent(Web::HTML::WorkerAgentStartRequest&& request) override
    {
        printf("NEXA-WORKER|START|owner=%llu|slot-free=%u\\n", (unsigned long long)request.owner_token, native_worker_browser_slot_available());
        static u8 payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
        if (native_worker_browser_slot_available() && request.owner_token != 0) {
            auto agent_id = native_worker_browser_allocate_agent_id();
            printf("NEXA-WORKER|AGENT-ID|id=%llu\\n", (unsigned long long)agent_id);
            printf("NEXA-WORKER|BROWSER-MAILBOX|addr=%p\\n", (void*)browser_worker_agent_page);
            u32 payload_length = 0;
            auto encoded = encode_native_worker_start_request(
                request, payload, sizeof(payload), &payload_length);
            printf("NEXA-WORKER|ENCODE|status=%d|bytes=%u\\n", encoded, payload_length);
            if (encoded == LADYBIRD_WORKER_STATUS_OK) {
                auto published = native_worker_agent_publish(
                        LADYBIRD_WORKER_START, LADYBIRD_WORKER_STATUS_OK, agent_id,
                        request.owner_token, 1, 1, payload, payload_length);
                printf("NEXA-WORKER|PUBLISH|status=%d\\n", published);
                if (published == LADYBIRD_WORKER_STATUS_OK) {
                    native_worker_browser_track_worker(agent_id, request.owner_token);
                    return agent_id;
                }
            }
        }
        printf("NEXA-WORKER|START-FAILED|owner=%llu\\n", (unsigned long long)request.owner_token);
        Web::HTML::WorkerAgentParent::did_fail_loading_worker_script(request.owner_token);
        return {};
    }
''' + headless[end:]
    # Keep this PageClient's vtable distinct from the base browser's linked
    # HeadlessPageClient, whose implementation intentionally rejects workers.
    headless = headless.replace("HeadlessPageClient", "NativeWorkerPageClient")
    close_noop = "virtual void close_worker_agent(Web::HTML::WorkerAgentId, Web::HTML::WorkerAgentOwnerToken) override { }"
    if headless.count(close_noop) != 1:
        raise RuntimeError("candidate worker close hook changed")
    headless = headless.replace(
        close_noop,
        "virtual void close_worker_agent(Web::HTML::WorkerAgentId agent_id, Web::HTML::WorkerAgentOwnerToken owner_token) override { native_worker_browser_terminate_worker(agent_id, owner_token); }",
        1,
    )
    headless = headless.replace(
        'virtual Gfx::Palette palette() const override { deny("headless-palette"); }',
        "virtual Gfx::Palette palette() const override;",
    )
    header = candidate_dir / "native_worker_headless_page.h"
    header.write_text(headless)

    window_source = (HERE / "window_host.cpp").read_text()
    if window_source.count('#include "headless_page.h"') != 1:
        raise RuntimeError("WindowHost no longer has one headless PageClient include")
    window_source = window_source.replace(
        '#include "headless_page.h"', '#include "native_worker_headless_page.h"', 1
    )
    window_source = window_source.replace(
        "NativeWeb::HeadlessPageClient", "NativeWeb::NativeWorkerPageClient"
    )
    window_cpp = candidate_dir / "NativeWorkerWindowHostCandidate.cpp"
    window_cpp.write_text(window_source)
    window_obj = STAGE / "worker-agent-browser-window-host-candidate.o"
    window_command = compile_variant(
        STAGE / "WindowHost.command.json", window_cpp, window_obj,
        candidate_dir,
    )
    window_command_path = STAGE / "worker-agent-browser-window-host-candidate.command.json"
    window_command_path.write_text(json.dumps(window_command, indent=2) + "\n")

    page_client_source = candidate_dir / "NativeWorkerPageClient.cpp"
    page_client_text = (STAGE / "profile/HeadlessPageClient.cpp").read_text()
    page_client_text = page_client_text.replace(
        '#include "HeadlessPageClient.h"', '#include "native_worker_headless_page.h"', 1
    ).replace("HeadlessPageClient", "NativeWorkerPageClient")
    page_client_text = page_client_text.replace(
        "NativeWorkerPageClient::~NativeWorkerPageClient() = default;", ""
    )
    page_client_source.write_text(page_client_text)
    page_client_object = STAGE / "worker-agent-browser-page-client-candidate.o"
    page_client_command = compile_variant(
        STAGE / "HeadlessClientWithVTable.command.json",
        page_client_source,
        page_client_object,
        candidate_dir,
    )
    page_client_command_path = STAGE / "worker-agent-browser-page-client-candidate.command.json"
    page_client_command_path.write_text(json.dumps(page_client_command, indent=2) + "\n")
    serialized_environment_object = STAGE / "worker-support-HTMLSerializedEnvironmentSettingsObject.o"
    if not serialized_environment_object.is_file():
        raise FileNotFoundError("worker environment serialization codec object is missing")
    serialized_policy_object = STAGE / "worker-support-HTMLSerializedPolicyContainer.o"
    if not serialized_policy_object.is_file():
        raise FileNotFoundError("worker policy serialization codec object is missing")
    embedder_policy_object = STAGE / "worker-support-HTMLEmbedderPolicy.o"
    csp_policy_object = STAGE / "worker-support-ContentSecurityPolicySerializedPolicy.o"
    csp_directive_object = STAGE / "worker-support-ContentSecurityPolicySerializedDirective.o"

    # Use the existing native MessagePort adapter, and run lifecycle dispatch
    # after each bounded MessagePort poll. Message packets are consumed by the
    # port objects first; only worker STARTED/FAILED remains in the event lane.
    import sys
    sys.path.insert(0, str(HERE.parent / "ladybird-native-network-next"))
    import message_port_adapter
    message_root = candidate_dir / "overlay"
    message_source = candidate_dir / "NativeWorkerMessagePortBrowserCandidate.cpp"
    message_port_adapter.write_overlay(
        STAGE / "source/Libraries/LibWeb", message_root, message_source,
        native_worker_mailbox_candidate=True,
    )
    message_text = message_source.read_text()
    message_text = message_text.replace(
        '#include <worker_agent_microkit_transport.h>',
        '#include <worker_agent_microkit_transport.h>\n'
        'extern "C" void native_worker_browser_poll_lifecycle();',
        1,
    )
    marker = """        port.flush_pending_outgoing_messages();
    });
}"""
    if message_text.count(marker) != 1:
        raise RuntimeError("MessagePort polling hook shape changed")
    message_text = message_text.replace(marker, """        port.flush_pending_outgoing_messages();
    });
    native_worker_browser_poll_lifecycle();
}""", 1)
    message_source.write_text(message_text)
    message_obj = STAGE / "worker-agent-browser-message-port-candidate.o"
    message_command = json.loads((STAGE / "HTML_MessagePort.command.json").read_text())
    message_command[message_command.index("-c") + 1] = str(message_source)
    message_command[-1] = str(message_obj)
    message_command[1:1] = ["-I", str(message_root)]
    subprocess.run(message_command, check=True)

    lifecycle_source = HERE / "native_worker_browser_lifecycle.cpp"
    lifecycle_obj = STAGE / "worker-agent-browser-lifecycle-candidate.o"
    lifecycle_command = json.loads((STAGE / "HTML_WorkerAgentParent.command.json").read_text())
    lifecycle_command[lifecycle_command.index("-c") + 1] = str(lifecycle_source)
    lifecycle_command[-1] = str(lifecycle_obj)
    subprocess.run(lifecycle_command, check=True)

    import worker_agent_transport_build
    transport_records = worker_agent_transport_build.build()
    browser_transport = Path(transport_records["browser"]["object"])
    codec_manifest = json.loads((STAGE / "worker-agent-start-request-codec-candidate.json").read_text())
    codec_obj = Path(codec_manifest["object"])
    if sha(codec_obj) != codec_manifest["sha256"]:
        raise RuntimeError("stale worker start codec object")
    base_link = json.loads((STAGE / f"{target}-link-command.json").read_text())
    replaced = [STAGE / "WindowHost.o", STAGE / "HTML_MessagePort.o",
                STAGE / "LinkIntrinsics.o", STAGE / "Scripts.o",
                STAGE / "HTML_Worker.o", STAGE / "HTML_WorkerAgentParent.o"]
    if any(str(path) not in base_link for path in replaced):
        raise RuntimeError("desktop link command changed its browser integration objects")
    for path in replaced:
        base_link.remove(str(path))
    # Keep the Worker terminate path in this isolated integration candidate.
    artifact = STAGE / f"ladybird_{target}_worker_candidate.elf"
    base_link[base_link.index("-o") + 1] = str(artifact)
    base_link[base_link.index("-o") + 2:base_link.index("-o") + 2] = [
        str(window_obj), str(page_client_object), str(message_obj), str(lifecycle_obj), str(browser_transport), str(codec_obj), str(serialized_environment_object), str(serialized_policy_object), str(embedder_policy_object), str(csp_policy_object), str(csp_directive_object),
        str(worker_binding_object), str(candidate_intrinsic_object), str(candidate_scripts_object),
        str(abstract_worker_object), str(environment_candidate_object),
        str(worker_candidate_object), str(parent_candidate_object)
    ]
    link_path = STAGE / f"{target}-worker-link-candidate.command.json"
    link_path.write_text(json.dumps(base_link, indent=2) + "\n")
    subprocess.run(base_link, check=True)

    result = {
        "artifact": str(artifact),
        "sha256": sha(artifact),
        "target": target,
        "base_build_manifest_sha256": sha(STAGE / "build.json"),
        "linked_candidate": True,
        "runtime_tested": False,
        "scope": f"{target} PageClient Start and terminate requests compiled and linked against the worker mailbox candidate",
        "worker_limit": "one dedicated worker at a time; sequential slot reuse passed in the composed disposable runtime; concurrent workers are not connected",
        "remaining": ("integrate the worker-enabled browser and service domain into the desktop product composition"
                      if target == "desktop" else
                      "compose this mobile candidate with the isolated worker service and verify it in a disposable phone runtime"),
        "objects": [str(window_obj), str(page_client_object), str(message_obj), str(lifecycle_obj), str(browser_transport), str(codec_obj), str(serialized_environment_object), str(serialized_policy_object), str(embedder_policy_object), str(csp_policy_object), str(csp_directive_object),
                    str(worker_binding_object), str(candidate_intrinsic_object), str(candidate_scripts_object),
                    str(abstract_worker_object), str(environment_candidate_object),
                    str(worker_candidate_object), str(parent_candidate_object)],
        "commands": [str(link_path), str(STAGE / "worker-agent-browser-window-host-candidate.command.json"), str(page_client_command_path)],
    }
    manifest_name = "worker-agent-browser-candidate.json" if target == "desktop" else "worker-agent-mobile-browser-candidate.json"
    (STAGE / manifest_name).write_text(json.dumps(result, indent=2) + "\n")
    return result


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target", choices=("desktop", "mobile"), default="desktop")
    print(json.dumps(build(parser.parse_args().target), indent=2))
