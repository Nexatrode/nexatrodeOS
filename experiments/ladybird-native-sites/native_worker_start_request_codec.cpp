/* SPDX-License-Identifier: BSD-2-Clause */

#include "worker_agent_wire.h"

#include <AK/MemoryStream.h>
#include <AK/Queue.h>
#include <LibIPC/Decoder.h>
#include <LibIPC/Encoder.h>
#include <LibIPC/Message.h>
#include <LibWeb/HTML/WorkerAgentTypes.h>

namespace NativeWeb {

// Encode Ladybird's complete upstream request only when its transferred
// MessagePort has already been represented by the attachment-free LWPT
// descriptor. This keeps host IPC handles and file descriptors out of the
// Microkit shared page while retaining upstream settings/storage-key codecs.
int encode_native_worker_start_request(
    Web::HTML::WorkerAgentStartRequest const& request,
    u8* output, u32 output_capacity, u32* output_length)
{
    if (output_length == nullptr)
        return LADYBIRD_WORKER_STATUS_INVALID;
    *output_length = 0;

    if (request.owner_token == 0 || request.outside_port.buffer().attachments().size() != 0)
        return LADYBIRD_WORKER_STATUS_INVALID;

    IPC::MessageBuffer message;
    IPC::Encoder encoder(message);
    auto encoded = encoder.encode(request);
    if (encoded.is_error() || !message.attachments().is_empty())
        return LADYBIRD_WORKER_STATUS_FAILED;

    auto bytes = message.data().span();
    if (bytes.size() > LADYBIRD_WORKER_PAYLOAD_BYTES
        || bytes.size() > output_capacity
        || (bytes.size() != 0 && output == nullptr))
        return LADYBIRD_WORKER_STATUS_FULL;

    for (size_t i = 0; i < bytes.size(); ++i)
        output[i] = bytes[i];
    *output_length = static_cast<u32>(bytes.size());
    return LADYBIRD_WORKER_STATUS_OK;
}

Optional<Web::HTML::WorkerAgentStartRequest> decode_native_worker_start_request(
    u8 const* input, u32 input_length)
{
    if (input == nullptr || input_length == 0
        || input_length > LADYBIRD_WORKER_PAYLOAD_BYTES)
        return {};

    AK::ReadonlyBytes bytes { input, input_length };
    FixedMemoryStream stream { bytes };
    Queue<IPC::Attachment> attachments;
    IPC::Decoder decoder { stream, attachments };
    auto decoded = decoder.decode<Web::HTML::WorkerAgentStartRequest>();
    if (decoded.is_error() || !stream.is_eof() || !attachments.is_empty())
        return {};

    auto request = decoded.release_value();
    if (request.owner_token == 0 || !request.outside_port.buffer().attachments().is_empty())
        return {};
    return Optional<Web::HTML::WorkerAgentStartRequest> { move(request) };
}

}
