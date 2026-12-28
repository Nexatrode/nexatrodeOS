#!/usr/bin/env python3
"""Adapt upstream MessagePort for the native one-agent browser profile.

Keep same-agent delivery local. Worker startup ports use the attachment-free
logical descriptor from worker_agent_wire.h; actual cross-domain message
delivery remains gated on the Microkit worker service.
"""

from pathlib import Path


def replace_once(source: str, before: str, after: str) -> str:
    count = source.count(before)
    assert count == 1, (before[:100], count)
    return source.replace(before, after)


def adapt_header(source: str) -> str:
    for include in ("#include <LibCore/Socket.h>\n", "#include <LibIPC/File.h>\n", "#include <LibIPC/Transport.h>\n"):
        source = replace_once(source, include, "")
    for declaration in (
        "    void drain_transport();\n",
        "    ErrorOr<void> send_message_on_transport(SerializedTransferRecord const&);\n",
        "    void read_from_transport();\n",
        "    OwnPtr<IPC::Transport> m_transport;\n",
    ):
        source = replace_once(source, declaration, "")
    source = replace_once(
        source,
        "    void set_worker_event_target(GC::Ref<DOM::EventTarget>);\n",
        """    void set_worker_event_target(GC::Ref<DOM::EventTarget>);
    void set_native_worker_port_descriptor(u32 port_id) { VERIFY(port_id != 0); m_native_worker_port_id = port_id; }
    void set_native_worker_route(u64 agent_id, u64 owner_token, u32 port_id)
    {
        VERIFY(agent_id != 0 && owner_token != 0 && port_id != 0);
        m_native_worker_agent_id = agent_id;
        m_native_worker_owner_token = owner_token;
        m_native_worker_port_id = port_id;
    }
    u32 native_worker_port_id() const { return m_native_worker_port_id; }
    int publish_native_worker_message(SerializedTransferRecord const&);
    void poll_native_worker_messages();
    static void poll_native_worker_ports();
""",
    )
    source = replace_once(
        source,
        "    GC::Ptr<DOM::EventTarget> m_worker_event_target;\n",
        """    GC::Ptr<DOM::EventTarget> m_worker_event_target;
    u32 m_native_worker_port_id { 0 };
    u64 m_native_worker_agent_id { 0 };
    u64 m_native_worker_owner_token { 0 };
    u64 m_native_worker_sequence { 0 };
    u64 m_native_worker_receive_sequence { 0 };
""",
    )
    return source


def adapt_source(source: str, native_worker_mailbox_candidate: bool = False) -> str:
    for include in (
        "#include <AK/ByteReader.h>\n", "#include <AK/MemoryStream.h>\n",
        "#include <LibCore/System.h>\n", "#include <LibIPC/Decoder.h>\n",
        "#include <LibIPC/Encoder.h>\n", "#include <LibIPC/Transport.h>\n",
        "#include <LibIPC/TransportHandle.h>\n",
    ):
        source = replace_once(source, include, "")
    source = replace_once(
        source,
        "#include <LibWeb/HTML/StructuredSerialize.h>\n",
        "#include <LibWeb/HTML/StructuredSerialize.h>\n#include <worker_agent_wire.h>\n"
        + ("#include <worker_agent_microkit_transport.h>\n" if native_worker_mailbox_candidate else ""),
    )

    start = source.index("WebIDL::ExceptionOr<void> MessagePort::transfer_steps(")
    end = source.index("void MessagePort::disentangle()", start)
    replacement = """WebIDL::ExceptionOr<void> MessagePort::transfer_steps(HTML::TransferDataEncoder& data_holder)
{
    if (m_remote_port && m_native_worker_port_id == 0)
        return WebIDL::DataCloneError::create(realm(), "Transferring an entangled MessagePort requires the native IPC service"_utf16);
    m_has_been_shipped = true;
    data_holder.encode(m_pending_incoming_messages);
    data_holder.encode(m_pending_outgoing_messages);
    data_holder.encode(m_should_shutdown_on_enable);
    if (m_native_worker_port_id != 0) {
        data_holder.encode<u8>(LADYBIRD_WORKER_PORT_DESCRIPTOR_TAG);
        data_holder.encode<uint32_t>(LADYBIRD_WORKER_PORT_DESCRIPTOR_MAGIC);
        data_holder.encode<uint16_t>(LADYBIRD_WORKER_PORT_DESCRIPTOR_VERSION);
        data_holder.encode<uint16_t>(0);
        data_holder.encode<uint32_t>(m_native_worker_port_id);
        data_holder.encode<uint32_t>(0);
    } else {
        data_holder.encode<u8>(0);
    }
    return {};
}

WebIDL::ExceptionOr<void> MessagePort::transfer_receiving_steps(HTML::TransferDataDecoder& data_holder)
{
    m_has_been_shipped = true;
    m_pending_incoming_messages = data_holder.decode<Vector<SerializedTransferRecord>>();
    m_pending_outgoing_messages = data_holder.decode<Vector<SerializedTransferRecord>>();
    m_should_shutdown_on_enable = data_holder.decode<bool>();
    auto tag = data_holder.decode<u8>();
    if (tag == LADYBIRD_WORKER_PORT_DESCRIPTOR_TAG) {
        LadybirdWorkerPortDescriptor descriptor {
            .magic = data_holder.decode<u32>(),
            .version = data_holder.decode<u16>(),
            .flags = data_holder.decode<u16>(),
            .port_id = data_holder.decode<u32>(),
            .reserved = data_holder.decode<u32>(),
        };
        if (!ladybird_worker_port_descriptor_is_valid(&descriptor, descriptor.port_id))
            return WebIDL::DataCloneError::create(realm(), "Invalid native worker port descriptor"_utf16);
        m_native_worker_port_id = descriptor.port_id;
    } else if (tag != 0) {
        return WebIDL::DataCloneError::create(realm(), "Unsupported native MessagePort transport tag"_utf16);
    }
    return {};
}

"""
    source = source[:start] + replacement + source[end:]

    source = replace_once(source, "    return m_transport;", "    return m_remote_port || m_native_worker_port_id != 0;")
    source = replace_once(source, "    if (m_transport) {\n        m_transport->close_after_sending_all_pending_messages();\n        m_transport.clear();\n    }\n\n", "")
    old = """    auto paired = MUST(IPC::Transport::create_paired());
    m_transport = move(paired.local);
    m_remote_port->m_transport = MUST(paired.remote_handle.create_transport());

    m_transport->set_up_read_hook([strong_this = GC::make_root(this)]() {
        strong_this->read_from_transport();
    });

    m_remote_port->m_transport->set_up_read_hook([remote_port = GC::make_root(m_remote_port)]() {
        remote_port->read_from_transport();
    });

    flush_pending_outgoing_messages();
    m_remote_port->flush_pending_outgoing_messages();"""
    source = replace_once(source, old, "    flush_pending_outgoing_messages();\n    m_remote_port->flush_pending_outgoing_messages();")

    old = """    if (!m_transport) {
        if (!is_detached())
            m_pending_outgoing_messages.append(move(serialize_with_transfer_result));
        return {};
    }

    // 7. Add a task that runs the following steps to the port message queue of targetPort:
    post_port_message(serialize_with_transfer_result);"""
    new = """    if (!m_remote_port) {
        if (!is_detached())
            m_pending_outgoing_messages.append(move(serialize_with_transfer_result));
        return {};
    }

    // Preserve asynchronous delivery through the recipient's posted-message queue.
    target_port->queue_message_task(move(serialize_with_transfer_result));"""
    source = replace_once(source, old, new)

    if native_worker_mailbox_candidate:
        # Terminating a native worker closes its implicit port. A message
        # already in the event-loop queue must not run against that realm.
        source = replace_once(source,
            "    // 1. Let finalTargetPort be the MessagePort in whose port message queue the task now finds itself.",
            "    if (m_native_worker_agent_id && is_detached())\n        return;\n\n"
            "    // 1. Let finalTargetPort be the MessagePort in whose port message queue the task now finds itself.")
        # This is deliberately an unlinked candidate until the worker PD is
        # composed. The first native message profile accepts only structured
        # records with no IPC attachments; transfer-list semantics are rejected
        # before serialization can detach user objects.
        guard = """    // 5. Let serializeWithTransferResult be StructuredSerializeWithTransfer(message, transfer). Rethrow any exceptions.
    auto serialize_with_transfer_result = TRY(structured_serialize_with_transfer(vm, message, transfer));"""
        candidate_guard = """    if (m_native_worker_agent_id != 0 && !transfer.is_empty())
        return WebIDL::DataCloneError::create(realm, "Native worker messages do not yet support transferables"_utf16);

    // 5. Let serializeWithTransferResult be StructuredSerializeWithTransfer(message, transfer). Rethrow any exceptions.
    auto serialize_with_transfer_result = TRY(structured_serialize_with_transfer(vm, message, transfer));"""
        source = replace_once(source, guard, candidate_guard)

        native_route = """    if (doomed) {
        return {};
    }

    if (m_native_worker_agent_id != 0) {
        flush_pending_outgoing_messages();
        if (!m_pending_outgoing_messages.is_empty()) {
            if (m_pending_outgoing_messages.size() >= 32)
                return WebIDL::DataCloneError::create(realm, "Native worker message queue is full"_utf16);
            m_pending_outgoing_messages.append(move(serialize_with_transfer_result));
            return {};
        }
        auto status = publish_native_worker_message(serialize_with_transfer_result);
        if (status == LADYBIRD_WORKER_STATUS_FULL) {
            m_pending_outgoing_messages.append(move(serialize_with_transfer_result));
            return {};
        }
        if (status != LADYBIRD_WORKER_STATUS_OK)
            return WebIDL::DataCloneError::create(realm, "Native worker message cannot be represented by the bounded mailbox"_utf16);
        return {};
    }

    if (!m_remote_port) {
        if (!is_detached())
            m_pending_outgoing_messages.append(move(serialize_with_transfer_result));
        return {};
    }

    // Preserve asynchronous delivery through the recipient's posted-message queue.
    target_port->queue_message_task(move(serialize_with_transfer_result));"""
        # The regular local adapter block was installed just above. Replace it
        # with the native candidate route while retaining local behavior.
        source = replace_once(source, new, native_route)

    start = source.index("ErrorOr<void> MessagePort::send_message_on_transport(")
    end = source.index("void MessagePort::dispatch_pending_messages()", start)
    if native_worker_mailbox_candidate:
        source = source[:start] + """int MessagePort::publish_native_worker_message(SerializedTransferRecord const& record)
{
    if (m_native_worker_agent_id == 0 || m_native_worker_owner_token == 0 || m_native_worker_port_id == 0)
        return LADYBIRD_WORKER_STATUS_INVALID;
    IPC::MessageBuffer buffer;
    IPC::Encoder encoder(buffer);
    MUST(encoder.encode(record));
    if (!buffer.attachments().is_empty())
        return LADYBIRD_WORKER_STATUS_FAILED;
    auto bytes = buffer.data().span();
    if (bytes.size() > LADYBIRD_WORKER_PAYLOAD_BYTES)
        return LADYBIRD_WORKER_STATUS_FAILED;
    auto sequence = m_native_worker_sequence + 1;
    if (sequence == 0)
        return LADYBIRD_WORKER_STATUS_FAILED;
    // The same MessagePort adapter is compiled into both protection domains.
    // A message emitted by a worker is a MESSAGE_EVENT on the browser's event
    // lane; a message emitted by the browser is a MESSAGE command on the
    // worker's request lane. Keep the two directions explicit at compile time.
#if defined(LADYBIRD_WORKER_SERVICE)
    constexpr auto outbound_kind = LADYBIRD_WORKER_MESSAGE_EVENT;
#else
    constexpr auto outbound_kind = LADYBIRD_WORKER_MESSAGE;
#endif
    auto status = native_worker_agent_publish(outbound_kind,
        LADYBIRD_WORKER_STATUS_OK, m_native_worker_agent_id,
        m_native_worker_owner_token, m_native_worker_port_id, sequence,
        bytes.data(), static_cast<u32>(bytes.size()));
    dbgln("NEXA-WORKER|PORT-PUBLISH|kind={}|agent={}|owner={}|port={}|sequence={}|status={}",
        static_cast<unsigned>(outbound_kind), m_native_worker_agent_id,
        m_native_worker_owner_token, m_native_worker_port_id, sequence,
        static_cast<int>(status));
    if (status == LADYBIRD_WORKER_STATUS_OK)
        m_native_worker_sequence = sequence;
    return status;
}

void MessagePort::flush_pending_outgoing_messages()
{
    if (m_native_worker_agent_id != 0) {
        while (!m_pending_outgoing_messages.is_empty()) {
            auto status = publish_native_worker_message(m_pending_outgoing_messages.first());
            if (status == LADYBIRD_WORKER_STATUS_FULL)
                break;
            if (status != LADYBIRD_WORKER_STATUS_OK) {
                dbgln("Native worker mailbox rejected a queued MessagePort record");
                break;
            }
            m_pending_outgoing_messages.remove(0);
        }
        return;
    }
    if (!m_remote_port)
        return;
    auto pending_outgoing_messages = move(m_pending_outgoing_messages);
    for (auto& pending_message : pending_outgoing_messages)
        m_remote_port->queue_message_task(move(pending_message));
}

void MessagePort::poll_native_worker_messages()
{
#if defined(LADYBIRD_WORKER_SERVICE)
    constexpr u16 inbound_kind = LADYBIRD_WORKER_MESSAGE;
#else
    constexpr u16 inbound_kind = LADYBIRD_WORKER_MESSAGE_EVENT;
#endif
    if (m_native_worker_agent_id == 0 || m_native_worker_owner_token == 0
        || m_native_worker_port_id == 0 || is_detached())
        return;

    u32 payload_length = 0;
    u32 status = LADYBIRD_WORKER_STATUS_EMPTY;
    u64 sequence = 0;
    u16 actual_kind = 0;
    u64 actual_agent_id = 0;
    u64 actual_owner_token = 0;
    u32 actual_port_id = 0;
    auto receive_status = native_worker_agent_receive(
        inbound_kind, m_native_worker_agent_id,
        m_native_worker_owner_token, m_native_worker_port_id, nullptr, 0,
        &payload_length, &sequence, &status, &actual_kind,
        &actual_agent_id, &actual_owner_token, &actual_port_id);
    if (receive_status == LADYBIRD_WORKER_STATUS_EMPTY)
        return;
    if (receive_status != LADYBIRD_WORKER_STATUS_FULL
        || payload_length > LADYBIRD_WORKER_PAYLOAD_BYTES) {
        dbgln("Native worker mailbox returned an invalid message envelope");
        return;
    }

    Vector<u8> payload;
    payload.resize(payload_length);
    receive_status = native_worker_agent_receive(
        inbound_kind, m_native_worker_agent_id,
        m_native_worker_owner_token, m_native_worker_port_id,
        payload.data(), payload_length, &payload_length, &sequence, &status,
        &actual_kind, &actual_agent_id, &actual_owner_token, &actual_port_id);
    if (receive_status != LADYBIRD_WORKER_STATUS_OK
        || actual_kind != inbound_kind
        || actual_agent_id != m_native_worker_agent_id
        || actual_owner_token != m_native_worker_owner_token
        || actual_port_id != m_native_worker_port_id
        || sequence <= m_native_worker_receive_sequence) {
        dbgln("Native worker mailbox rejected message identity or sequence");
        return;
    }

    FixedMemoryStream stream { payload.span(), FixedMemoryStream::Mode::ReadOnly };
    Queue<IPC::Attachment> attachments;
    IPC::Decoder decoder { stream, attachments };
    auto record_or_error = decoder.decode<SerializedTransferRecord>();
    if (record_or_error.is_error()) {
        dbgln("Native worker mailbox contained an invalid serialized message");
        return;
    }
    auto record = record_or_error.release_value();
    if (!record.transfer_data_holders.is_empty()) {
        dbgln("Native worker mailbox message unexpectedly contains attachments");
        return;
    }
    m_native_worker_receive_sequence = sequence;
    m_pending_incoming_messages.append(move(record));
    if (m_enabled)
        dispatch_pending_messages();
}

void MessagePort::poll_native_worker_ports()
{
    for_each_message_port([](MessagePort& port) {
        port.poll_native_worker_messages();
        port.flush_pending_outgoing_messages();
    });
}

""" + source[end:]
    else:
        source = source[:start] + """void MessagePort::flush_pending_outgoing_messages()
{
    if (!m_remote_port)
        return;
    auto pending_outgoing_messages = move(m_pending_outgoing_messages);
    for (auto& pending_message : pending_outgoing_messages)
        m_remote_port->queue_message_task(move(pending_message));
}

void MessagePort::poll_native_worker_messages()
{
}

void MessagePort::poll_native_worker_ports()
{
}

""" + source[end:]

    start = source.index("void MessagePort::drain_transport()")
    end = source.index("void MessagePort::post_message_task_steps(", start)
    source = source[:start] + source[end:]
    source = replace_once(source, "        if (m_transport) {\n            read_from_transport();\n        } else {\n            dispatch_pending_messages();\n        }", "        dispatch_pending_messages();")
    return source


def write_overlay(
    upstream_root: Path,
    output_root: Path,
    source_output: Path,
    native_worker_mailbox_candidate: bool = False,
) -> None:
    header = output_root / "LibWeb/HTML/MessagePort.h"
    header.parent.mkdir(parents=True, exist_ok=True)
    header.write_text(adapt_header((upstream_root / "HTML/MessagePort.h").read_text()))
    source_output.write_text(adapt_source(
        (upstream_root / "HTML/MessagePort.cpp").read_text(),
        native_worker_mailbox_candidate=native_worker_mailbox_candidate,
    ))


def adapt_worker_agent_parent(source: str) -> str:
    """Encode the worker's implicit port as a logical native descriptor."""
    source = replace_once(
        source,
        "    m_message_port->entangle_with(*m_outside_port);\n",
        "    m_message_port->entangle_with(*m_outside_port);\n"
        "    m_message_port->set_native_worker_port_descriptor(1);\n",
    )
    source = replace_once(
        source,
        "    m_agent_id = Bindings::principal_host_defined_page(realm).client().start_worker_agent(move(request));\n",
        "    m_agent_id = Bindings::principal_host_defined_page(realm).client().start_worker_agent(move(request));\n"
        "    if (m_agent_id != 0)\n"
        "        m_outside_port->set_native_worker_route(m_agent_id, m_owner_token, m_message_port->native_worker_port_id());\n",
    )
    return source

