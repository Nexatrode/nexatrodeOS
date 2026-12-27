/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

/*
 * Fixed-size, two-way mailbox for the statically composed Ladybird worker
 * service. Each mailbox has one producer and one consumer. Publication state
 * uses acquire/release atomics because a mailbox is shared across protection
 * domains. Sequence and owner tokens reject stale slot traffic.
 *
 * The payload is a bounded native envelope, not an upstream IPC::Encoder
 * stream: Ladybird IPC buffers can carry host TransportHandle attachments,
 * which a byte-only shared page cannot transfer. Start reserves a logical
 * MessagePort ID in port_id; the native payload must encode worker settings
 * and a port descriptor without host handles. Message packets use the same
 * port_id. This header deliberately contains no Worker implementation and is
 * not wired into the current PageClient yet.
 */

#include <stddef.h>
#include <stdint.h>

#define LADYBIRD_WORKER_WIRE_MAGIC 0x4c574147u /* "LWAG" */
#define LADYBIRD_WORKER_WIRE_VERSION 3u
#define LADYBIRD_WORKER_MAILBOX_BYTES 1048576u
#define LADYBIRD_WORKER_PAGE_BYTES (2u * LADYBIRD_WORKER_MAILBOX_BYTES)
#define LADYBIRD_WORKER_PAYLOAD_BYTES (LADYBIRD_WORKER_MAILBOX_BYTES - 48u)
#define LADYBIRD_WORKER_PORT_DESCRIPTOR_MAGIC 0x4c575054u /* "LWPT" */
#define LADYBIRD_WORKER_PORT_DESCRIPTOR_VERSION 1u
#define LADYBIRD_WORKER_PORT_DESCRIPTOR_TAG 0xd1u

enum LadybirdWorkerCommand {
    LADYBIRD_WORKER_START = 1,
    LADYBIRD_WORKER_MESSAGE = 2,
    LADYBIRD_WORKER_TERMINATE = 3,
};

enum LadybirdWorkerEvent {
    LADYBIRD_WORKER_STARTED = 101,
    LADYBIRD_WORKER_START_FAILED = 102,
    LADYBIRD_WORKER_MESSAGE_EVENT = 103,
    LADYBIRD_WORKER_EXCEPTION = 104,
    LADYBIRD_WORKER_CLOSED = 105,
};

enum LadybirdWorkerStatus {
    LADYBIRD_WORKER_STATUS_EMPTY = 0,
    LADYBIRD_WORKER_STATUS_OK = 1,
    LADYBIRD_WORKER_STATUS_INVALID = 2,
    LADYBIRD_WORKER_STATUS_FULL = 3,
    LADYBIRD_WORKER_STATUS_FAILED = 4,
};

enum LadybirdWorkerMailboxState {
    LADYBIRD_WORKER_MAILBOX_EMPTY = 0,
    LADYBIRD_WORKER_MAILBOX_READY = 1,
};

typedef struct LadybirdWorkerMailbox {
    uint32_t magic;
    uint16_t version;
    uint16_t kind;
    uint32_t state;
    uint32_t status;
    uint32_t payload_length;
    uint32_t port_id;
    uint64_t agent_id;
    uint64_t owner_token;
    uint64_t sequence;
    uint8_t payload[LADYBIRD_WORKER_PAYLOAD_BYTES];
} LadybirdWorkerMailbox;

typedef struct LadybirdWorkerAgentPage {
    /* Browser -> worker: start, postMessage, and terminate. */
    LadybirdWorkerMailbox request;
    /* Worker -> browser: started/failed, postMessage, exception, and close. */
    LadybirdWorkerMailbox event;
} LadybirdWorkerAgentPage;

/* Attachment-free replacement for the IPC::TransportHandle stored by
 * upstream MessagePort::transfer_steps(). `port_id` must match the Start
 * packet's reserved port ID. */
typedef struct LadybirdWorkerPortDescriptor {
    uint32_t magic;
    uint16_t version;
    uint16_t flags;
    uint32_t port_id;
    uint32_t reserved;
} LadybirdWorkerPortDescriptor;

static inline int ladybird_worker_port_descriptor_is_valid(
    LadybirdWorkerPortDescriptor const* descriptor, uint32_t expected_port_id)
{
    return descriptor != NULL
        && descriptor->magic == LADYBIRD_WORKER_PORT_DESCRIPTOR_MAGIC
        && descriptor->version == LADYBIRD_WORKER_PORT_DESCRIPTOR_VERSION
        && descriptor->flags == 0
        && descriptor->port_id != 0
        && descriptor->port_id == expected_port_id
        && descriptor->reserved == 0;
}

static inline int ladybird_worker_mailbox_is_valid(
    LadybirdWorkerMailbox const* mailbox)
{
    if (mailbox == NULL || mailbox->magic != LADYBIRD_WORKER_WIRE_MAGIC
        || mailbox->version != LADYBIRD_WORKER_WIRE_VERSION
        || mailbox->state != LADYBIRD_WORKER_MAILBOX_READY
        || mailbox->sequence == 0
        || mailbox->owner_token == 0
        || mailbox->payload_length > LADYBIRD_WORKER_PAYLOAD_BYTES
        || mailbox->status == LADYBIRD_WORKER_STATUS_EMPTY
        || mailbox->status > LADYBIRD_WORKER_STATUS_FAILED)
        return 0;
    int valid_kind = mailbox->kind == LADYBIRD_WORKER_START
        || mailbox->kind == LADYBIRD_WORKER_MESSAGE
        || mailbox->kind == LADYBIRD_WORKER_TERMINATE
        || mailbox->kind == LADYBIRD_WORKER_STARTED
        || mailbox->kind == LADYBIRD_WORKER_START_FAILED
        || mailbox->kind == LADYBIRD_WORKER_MESSAGE_EVENT
        || mailbox->kind == LADYBIRD_WORKER_EXCEPTION
        || mailbox->kind == LADYBIRD_WORKER_CLOSED;
    if (!valid_kind)
        return 0;
    /* The browser allocates the agent ID before START, so every command and
     * event is validated against one nonzero identity from the outset. */
    if (mailbox->agent_id == 0)
        return 0;
    /* Start reserves the worker's implicit MessagePort ID. Message packets
     * name a logical port; other lifecycle packets use zero. */
    int is_message = mailbox->kind == LADYBIRD_WORKER_MESSAGE
        || mailbox->kind == LADYBIRD_WORKER_MESSAGE_EVENT;
    int needs_port = mailbox->kind == LADYBIRD_WORKER_START || is_message;
    if (needs_port != (mailbox->port_id != 0))
        return 0;
    /* Termination carries identity only; accepting an attached body would
     * make teardown parsing ambiguous and leave unused private bytes queued. */
    if (mailbox->kind == LADYBIRD_WORKER_TERMINATE && mailbox->payload_length != 0)
        return 0;
    return 1;
}

/* Zero a fresh mailbox or scrub it during worker teardown / OS lock. The
 * caller must quiesce both domains first; reset is not a concurrent cancel. */
static inline void ladybird_worker_mailbox_reset(LadybirdWorkerMailbox* mailbox)
{
    if (mailbox == NULL)
        return;
    __atomic_store_n(&mailbox->state, LADYBIRD_WORKER_MAILBOX_EMPTY,
        __ATOMIC_RELEASE);
    mailbox->magic = 0;
    mailbox->version = 0;
    mailbox->kind = 0;
    mailbox->status = LADYBIRD_WORKER_STATUS_OK;
    mailbox->payload_length = 0;
    mailbox->port_id = 0;
    mailbox->agent_id = 0;
    mailbox->owner_token = 0;
    mailbox->sequence = 0;
    for (uint32_t i = 0; i < LADYBIRD_WORKER_PAYLOAD_BYTES; ++i)
        mailbox->payload[i] = 0;
}

/* Publish a packet only into an empty mailbox. A successful release store is
 * the publication point; the receiver must acquire-load state before reading
 * any other field. The single-producer rule is part of this ABI. */
static inline int ladybird_worker_mailbox_publish(
    LadybirdWorkerMailbox* mailbox, uint16_t kind, uint32_t status,
    uint64_t agent_id, uint64_t owner_token, uint32_t port_id, uint64_t sequence,
    uint8_t const* payload, uint32_t payload_length)
{
    if (mailbox == NULL || owner_token == 0 || sequence == 0
        || payload_length > LADYBIRD_WORKER_PAYLOAD_BYTES
        || (payload_length != 0 && payload == NULL)
        || status == LADYBIRD_WORKER_STATUS_EMPTY
        || status > LADYBIRD_WORKER_STATUS_FAILED
        || !(kind == LADYBIRD_WORKER_START
            || kind == LADYBIRD_WORKER_MESSAGE
            || kind == LADYBIRD_WORKER_TERMINATE
            || kind == LADYBIRD_WORKER_STARTED
            || kind == LADYBIRD_WORKER_START_FAILED
            || kind == LADYBIRD_WORKER_MESSAGE_EVENT
            || kind == LADYBIRD_WORKER_EXCEPTION
            || kind == LADYBIRD_WORKER_CLOSED))
        return 0;
    int is_message = kind == LADYBIRD_WORKER_MESSAGE
        || kind == LADYBIRD_WORKER_MESSAGE_EVENT;
    int needs_port = kind == LADYBIRD_WORKER_START || is_message;
    /* The browser allocates the agent ID before publishing START so both
     * domains use the same identity for the entire worker lifetime. */
    if (agent_id == 0
        || (needs_port != (port_id != 0))
        || (kind == LADYBIRD_WORKER_TERMINATE && payload_length != 0))
        return 0;
    if (__atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE)
        != LADYBIRD_WORKER_MAILBOX_EMPTY)
        return 0;

    mailbox->magic = LADYBIRD_WORKER_WIRE_MAGIC;
    mailbox->version = LADYBIRD_WORKER_WIRE_VERSION;
    mailbox->kind = kind;
    mailbox->status = status;
    mailbox->payload_length = payload_length;
    mailbox->port_id = port_id;
    mailbox->agent_id = agent_id;
    mailbox->owner_token = owner_token;
    mailbox->sequence = sequence;
    for (uint32_t i = 0; i < payload_length; ++i)
        mailbox->payload[i] = payload[i];
    __atomic_store_n(&mailbox->state, LADYBIRD_WORKER_MAILBOX_READY,
        __ATOMIC_RELEASE);
    return 1;
}

/* Validate a published packet against the exact active slot generation.
 * Callers must acquire-load state before invoking this validator. */
static inline int ladybird_worker_mailbox_matches(
    LadybirdWorkerMailbox const* mailbox, uint64_t agent_id,
    uint64_t owner_token, uint32_t port_id, uint64_t sequence, uint16_t kind)
{
    return ladybird_worker_mailbox_is_valid(mailbox)
        && mailbox->agent_id == agent_id
        && mailbox->owner_token == owner_token
        && mailbox->port_id == port_id
        && mailbox->sequence == sequence
        && mailbox->kind == kind;
}

/* Acknowledge a consumed packet and erase its payload before reusing it. */
static inline int ladybird_worker_mailbox_consume(
    LadybirdWorkerMailbox* mailbox, uint64_t agent_id,
    uint64_t owner_token, uint32_t port_id, uint64_t sequence, uint16_t kind)
{
    if (mailbox == NULL
        || __atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE)
            != LADYBIRD_WORKER_MAILBOX_READY
        || !ladybird_worker_mailbox_matches(mailbox, agent_id, owner_token, port_id,
            sequence, kind))
        return 0;
    uint32_t length = mailbox->payload_length;
    if (length > LADYBIRD_WORKER_PAYLOAD_BYTES)
        length = LADYBIRD_WORKER_PAYLOAD_BYTES;
    for (uint32_t i = 0; i < length; ++i)
        mailbox->payload[i] = 0;
    mailbox->magic = 0;
    mailbox->version = 0;
    mailbox->kind = 0;
    mailbox->status = LADYBIRD_WORKER_STATUS_OK;
    mailbox->payload_length = 0;
    mailbox->port_id = 0;
    mailbox->agent_id = 0;
    mailbox->owner_token = 0;
    mailbox->sequence = 0;
    __atomic_store_n(&mailbox->state, LADYBIRD_WORKER_MAILBOX_EMPTY,
        __ATOMIC_RELEASE);
    return 1;
}

/* Publish one structured-clone message on the dedicated worker's implicit
 * MessagePort. The shared request lane is browser -> worker; the event lane
 * is worker -> browser. This helper deliberately rejects lifecycle packet
 * kinds so message traffic cannot impersonate Start/Started/Close. */
static inline int ladybird_worker_port_publish(
    LadybirdWorkerAgentPage* page, int from_browser, uint64_t agent_id,
    uint64_t owner_token, uint32_t port_id, uint64_t sequence, uint8_t const* payload,
    uint32_t payload_length)
{
    if (page == NULL || agent_id == 0 || port_id == 0)
        return LADYBIRD_WORKER_STATUS_INVALID;
    LadybirdWorkerMailbox* mailbox = from_browser ? &page->request : &page->event;
    uint16_t kind = from_browser ? (uint16_t)LADYBIRD_WORKER_MESSAGE
                                 : (uint16_t)LADYBIRD_WORKER_MESSAGE_EVENT;
    if (!ladybird_worker_mailbox_publish(mailbox, kind,
            LADYBIRD_WORKER_STATUS_OK, agent_id, owner_token, port_id, sequence,
            payload, payload_length))
        return __atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE)
                == LADYBIRD_WORKER_MAILBOX_READY
            && ladybird_worker_mailbox_is_valid(mailbox)
            ? LADYBIRD_WORKER_STATUS_FULL
            : LADYBIRD_WORKER_STATUS_INVALID;
    return LADYBIRD_WORKER_STATUS_OK;
}

/* Consume one message from the peer's lane. Capacity failure leaves the
 * mailbox published so the receiver can retry with a sufficiently large
 * bounded buffer. `sequence_out` is returned only after identity validation. */
static inline int ladybird_worker_port_receive(
    LadybirdWorkerAgentPage* page, int receiving_in_browser,
    uint64_t agent_id, uint64_t owner_token, uint32_t port_id, uint8_t* payload,
    uint32_t payload_capacity, uint32_t* payload_length_out,
    uint64_t* sequence_out)
{
    if (page == NULL || agent_id == 0 || payload_length_out == NULL
        || sequence_out == NULL)
        return LADYBIRD_WORKER_STATUS_INVALID;
    *payload_length_out = 0;
    *sequence_out = 0;
    LadybirdWorkerMailbox* mailbox = receiving_in_browser ? &page->event : &page->request;
    if (__atomic_load_n(&mailbox->state, __ATOMIC_ACQUIRE)
        != LADYBIRD_WORKER_MAILBOX_READY)
        return LADYBIRD_WORKER_STATUS_EMPTY;
    uint16_t kind = receiving_in_browser ? (uint16_t)LADYBIRD_WORKER_MESSAGE_EVENT
                                         : (uint16_t)LADYBIRD_WORKER_MESSAGE;
    if (!ladybird_worker_mailbox_is_valid(mailbox)
        || mailbox->agent_id != agent_id
        || mailbox->owner_token != owner_token
        || mailbox->port_id != port_id
        || mailbox->kind != kind)
        return LADYBIRD_WORKER_STATUS_INVALID;
    uint32_t length = mailbox->payload_length;
    uint64_t sequence = mailbox->sequence;
    *payload_length_out = length;
    *sequence_out = sequence;
    if (length > payload_capacity || (length != 0 && payload == NULL))
        return LADYBIRD_WORKER_STATUS_FULL;
    for (uint32_t i = 0; i < length; ++i)
        payload[i] = mailbox->payload[i];
    if (!ladybird_worker_mailbox_consume(mailbox, agent_id, owner_token, port_id,
            sequence, kind))
        return LADYBIRD_WORKER_STATUS_INVALID;
    return LADYBIRD_WORKER_STATUS_OK;
}

#if defined(__cplusplus)
static_assert(sizeof(LadybirdWorkerMailbox) == LADYBIRD_WORKER_MAILBOX_BYTES);
static_assert(sizeof(LadybirdWorkerAgentPage) == LADYBIRD_WORKER_PAGE_BYTES);
static_assert(sizeof(LadybirdWorkerPortDescriptor) == 16);
static_assert(offsetof(LadybirdWorkerMailbox, payload) == 48);
#else
_Static_assert(sizeof(LadybirdWorkerMailbox) == LADYBIRD_WORKER_MAILBOX_BYTES,
    "worker mailbox ABI must remain 1 MiB");
_Static_assert(sizeof(LadybirdWorkerAgentPage) == LADYBIRD_WORKER_PAGE_BYTES,
    "worker-agent shared page must remain 2 MiB");
_Static_assert(sizeof(LadybirdWorkerPortDescriptor) == 16,
    "worker port descriptor ABI must remain 16 bytes");
_Static_assert(offsetof(LadybirdWorkerMailbox, payload) == 48,
    "worker mailbox payload offset changed");
#endif
