/* SPDX-License-Identifier: BSD-2-Clause */
#include "browser_storage_rpc.h"

#include <stdio.h>
#include <string.h>

extern "C" int browser_vault_request(uint64_t label, uint64_t count,
    uint64_t const* arguments, uint64_t* reply_label, uint64_t* reply_count,
    uint64_t* results);

extern "C" {
uintptr_t browser_transfer = 0;
}

namespace NativeWeb {
namespace {
constexpr size_t TRANSFER_PAYLOAD_MAX = 4036;
constexpr size_t LOG_RECORD_CAPACITY = 1280;
constexpr size_t MAX_SNAPSHOT_SIZE = (LOG_RECORD_CAPACITY - 1) * TRANSFER_PAYLOAD_MAX;
constexpr uint64_t REQUEST_BEGIN = 0x460;
constexpr uint64_t REQUEST_CHUNK = 0x461;
constexpr uint64_t REQUEST_COMMIT = 0x462;
constexpr uint64_t REQUEST_ABORT = 0x463;
constexpr uint64_t REQUEST_SIZE = 0x464;
constexpr uint64_t REQUEST_READ_RECORD = 0x465;
#ifdef NATIVE_BROWSER_STORAGE_FAILURE_TEST
constexpr uint64_t REQUEST_BROWSER_STORAGE_TEST_FAIL_NEXT_BEGIN = 0x466;
#endif
#ifdef NATIVE_BROWSER_STORAGE_COW_INTERRUPTION_TEST
constexpr uint64_t REQUEST_BROWSER_STORAGE_TEST_INTERRUPT_NEXT_UPDATE = 0x467;
#endif
#ifdef NATIVE_BROWSER_STORAGE_LEGACY_TEST
#endif
constexpr uint64_t REPLY_OK = 0x300;
constexpr uint64_t RECORD_FRAGMENT = 1;
constexpr uint64_t RECORD_COMMIT = 2;

struct TransferPage {
    uint32_t length;
    uint8_t payload[TRANSFER_PAYLOAD_MAX];
};
static_assert(sizeof(TransferPage) <= 4096);

TransferPage& transfer_page()
{
    return *reinterpret_cast<TransferPage*>(browser_transfer);
}

void clear_bytes(void* pointer, size_t length)
{
    volatile uint8_t* bytes = static_cast<volatile uint8_t*>(pointer);
    for (size_t i = 0; i < length; ++i)
        bytes[i] = 0;
}

bool request(uint64_t label, size_t argument_count, uint64_t const* arguments,
    size_t expected_reply_count, uint64_t* results = nullptr)
{
    uint64_t reply_label = 0;
    uint64_t reply_count = 0;
    uint64_t local_results[6] = {};
    auto* output = results ? results : local_results;
    auto call_ok = browser_vault_request(label, argument_count, arguments, &reply_label,
        &reply_count, output);
    auto reply_ok = call_ok && reply_label == REPLY_OK && reply_count == expected_reply_count;
    if (!reply_ok)
        printf("BROWSER_STORAGE|RPC-FAIL|request=%llu|call=%u|reply=%llu|count=%llu|expected=%zu\\n",
            static_cast<unsigned long long>(label), static_cast<unsigned>(call_ok),
            static_cast<unsigned long long>(reply_label),
            static_cast<unsigned long long>(reply_count), expected_reply_count);
    return reply_ok;
}

void abort_append()
{
    request(REQUEST_ABORT, 0, nullptr, 0);
    clear_bytes(&transfer_page(), sizeof(TransferPage));
}
}

void browser_storage_clear_transfer_page()
{
    if (browser_transfer)
        clear_bytes(&transfer_page(), sizeof(TransferPage));
}

#ifdef NATIVE_BROWSER_STORAGE_FAILURE_TEST
bool browser_storage_test_fail_next_begin()
{
    if (!browser_transfer)
        return false;
    browser_storage_clear_transfer_page();
    return request(REQUEST_BROWSER_STORAGE_TEST_FAIL_NEXT_BEGIN, 0, nullptr, 0);
}
#endif

#ifdef NATIVE_BROWSER_STORAGE_COW_INTERRUPTION_TEST
bool browser_storage_test_interrupt_next_update(unsigned phase)
{
    if (!browser_transfer || phase < 1 || phase > 3)
        return false;
    browser_storage_clear_transfer_page();
    uint64_t argument = phase;
    return request(REQUEST_BROWSER_STORAGE_TEST_INTERRUPT_NEXT_UPDATE, 1,
        &argument, 0);
}
#endif

#ifdef NATIVE_BROWSER_STORAGE_CORRUPTION_TEST
bool browser_storage_test_profile_is_rejected_on_corruption()
{
    static uint8_t snapshot[256 * 1024];
    size_t length = 0;
    auto loaded = browser_storage_load_snapshot(snapshot, sizeof(snapshot), length);
    clear_bytes(snapshot, sizeof(snapshot));
    if (loaded)
        return false;
    printf("BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault\\n");
    return true;
}
#endif


bool browser_storage_load_snapshot(uint8_t* output, size_t capacity, size_t& length)
{
    length = 0;
    if (!browser_transfer) {
        printf("BROWSER_STORAGE|TRANSFER-NULL|read\\n");
        return false;
    }
    if (!output && capacity)
        return false;
    browser_storage_clear_transfer_page();

    uint64_t values[6] = {};
    if (!request(REQUEST_SIZE, 0, nullptr, 1, values))
        return false;
    auto visible_slots = values[0];
    if (visible_slots > LOG_RECORD_CAPACITY)
        return false;

    uint64_t transaction = 0;
    uint32_t stream_length = 0;
    uint32_t stream_written = 0;
    uint16_t fragment_count = 0;
    uint16_t next_fragment = 0;
    bool active = false;

    for (uint64_t slot = 0; slot < visible_slots; ++slot) {
        uint64_t args[] = {slot};
        if (!request(REQUEST_READ_RECORD, 1, args, 6, values))
            goto fail;

        auto kind = values[0];
        auto record_transaction = values[1];
        auto stream_offset = values[2];
        auto record_length = values[3];
        auto record_fragment = values[4];
        auto record_fragments = values[5];
        auto& page = transfer_page();
        if (page.length > TRANSFER_PAYLOAD_MAX)
            goto fail;

        if (kind == RECORD_FRAGMENT) {
            if (!active) {
                if (record_transaction == 0 || record_fragments == 0 || record_fragments >= 0xffff
                    || record_fragment != 0 || stream_offset != 0 || record_length > capacity
                    || record_length > MAX_SNAPSHOT_SIZE)
                    goto fail;
                transaction = record_transaction;
                stream_length = static_cast<uint32_t>(record_length);
                fragment_count = static_cast<uint16_t>(record_fragments);
                stream_written = 0;
                next_fragment = 0;
                active = true;
            }
            if (record_transaction != transaction || record_fragments != fragment_count
                || record_length != stream_length || record_fragment != next_fragment
                || stream_offset != stream_written || page.length == 0
                || stream_written > stream_length || page.length > stream_length - stream_written)
                goto fail;
            memcpy(output + stream_written, page.payload, page.length);
            stream_written += page.length;
            ++next_fragment;
            clear_bytes(&page, sizeof(page));
            continue;
        }

        if (kind != RECORD_COMMIT || !active || record_transaction != transaction
            || record_fragments != fragment_count || record_fragment != 0xffff
            || stream_offset != transaction || record_length != stream_length
            || next_fragment != fragment_count || stream_written != stream_length || page.length != 0)
            goto fail;

        length = stream_length;
        active = false;
        transaction = 0;
        stream_length = stream_written = 0;
        fragment_count = next_fragment = 0;
        clear_bytes(&page, sizeof(page));
    }

    if (active)
        goto fail;
    browser_storage_clear_transfer_page();
    return true;

fail:
    clear_bytes(output, capacity);
    length = 0;
    browser_storage_clear_transfer_page();
    return false;
}

bool browser_storage_commit_snapshot(uint8_t const* bytes, size_t length)
{
    if (!browser_transfer) {
        printf("BROWSER_STORAGE|TRANSFER-NULL|write\\n");
        return false;
    }
    if (!bytes || length == 0 || length > MAX_SNAPSHOT_SIZE
        || length > UINT32_MAX)
        return false;
    browser_storage_clear_transfer_page();
    uint64_t values[6] = {};
    uint64_t begin_args[] = {length};
    if (!request(REQUEST_BEGIN, 1, begin_args, 0)) {
        browser_storage_clear_transfer_page();
        return false;
    }

    for (size_t offset = 0; offset < length;) {
        size_t chunk_length = length - offset;
        if (chunk_length > TRANSFER_PAYLOAD_MAX)
            chunk_length = TRANSFER_PAYLOAD_MAX;
        auto& page = transfer_page();
        clear_bytes(&page, sizeof(page));
        memcpy(page.payload, bytes + offset, chunk_length);
        page.length = static_cast<uint32_t>(chunk_length);
        uint64_t chunk_args[] = {offset, chunk_length};
        auto chunk_ok = request(REQUEST_CHUNK, 2, chunk_args, 0);
        clear_bytes(&page, sizeof(page));
        if (!chunk_ok) {
            abort_append();
            return false;
        }
        offset += chunk_length;
    }

    if (!request(REQUEST_COMMIT, 0, nullptr, 1, values) || values[0] > LOG_RECORD_CAPACITY) {
        abort_append();
        return false;
    }
    browser_storage_clear_transfer_page();
    return true;
}
}
