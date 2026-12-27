/* SPDX-License-Identifier: BSD-2-Clause */
#include <AK/Vector.h>
#include <string.h>
#include <LibWeb/StorageAPI/StorageEndpoint.h>
#include <LibHTTP/Cookie/Cookie.h>
#include <LibWebView/StorageSetResult.h>
#include <LibWebView/CookieJar.h>
#include "browser_storage_rpc.h"

namespace NativeWeb {
using LocalStorageItems = OrderedHashMap<String, String>;
static HashMap<String, LocalStorageItems> local_storage_by_origin;
static HashMap<String, LocalStorageItems> session_storage_by_context;
static bool local_storage_load_attempted;
static bool local_storage_load_ok;
static constexpr size_t local_storage_snapshot_limit = 256 * 1024;
static bool commit_browser_profile(HashMap<String, LocalStorageItems> const&);

static void append_u32(Vector<u8>& bytes, u32 value)
{
    for (unsigned i = 0; i < 4; ++i)
        bytes.append(static_cast<u8>(value >> (i * 8)));
}

static void append_u64(Vector<u8>& bytes, u64 value)
{
    for (unsigned i = 0; i < 8; ++i)
        bytes.append(static_cast<u8>(value >> (i * 8)));
}

static bool append_string(Vector<u8>& bytes, String const& value)
{
    auto view = value.bytes();
    if (view.size() > UINT32_MAX || view.size() > local_storage_snapshot_limit - 4
        || bytes.size() > local_storage_snapshot_limit - 4 - view.size())
        return false;
    append_u32(bytes, static_cast<u32>(view.size()));
    for (auto byte : view)
        bytes.append(static_cast<u8>(byte));
    return true;
}

static bool serialize_browser_profile(HashMap<String, LocalStorageItems> const& origins, Vector<u8>& bytes)
{
    static constexpr u8 magic[] = { 'N', 'X', 'B', 'P', '0', '0', '0', '1' };
    bytes.clear();
    for (auto byte : magic)
        bytes.append(byte);
    if (origins.size() > 1024)
        return false;
    append_u32(bytes, static_cast<u32>(origins.size()));
    for (auto const& [origin, items] : origins) {
        if (!append_string(bytes, origin) || items.size() > 8192)
            return false;
        append_u32(bytes, static_cast<u32>(items.size()));
        for (auto const& [key, value] : items) {
            if (!append_string(bytes, key) || !append_string(bytes, value))
                return false;
        }
    }
    auto cookies = session_jar().get_all_cookies();
    auto now = UnixDateTime::now();
    u32 persistent_count = 0;
    for (auto const& cookie : cookies)
        if (cookie.persistent && cookie.expiry_time >= now)
            ++persistent_count;
    if (persistent_count > 64)
        return false;
    append_u32(bytes, persistent_count);
    for (auto const& cookie : cookies) {
        if (!cookie.persistent || cookie.expiry_time < now)
            continue;
        if (cookie.name.byte_count() + cookie.value.byte_count() > 4096
            || cookie.domain.byte_count() > 1024 || cookie.path.byte_count() > 1024
            || !append_string(bytes, cookie.name) || !append_string(bytes, cookie.value)
            || !append_string(bytes, cookie.domain) || !append_string(bytes, cookie.path))
            return false;
        append_u32(bytes, to_underlying(cookie.same_site));
        append_u64(bytes, static_cast<u64>(cookie.creation_time.seconds_since_epoch()));
        append_u64(bytes, static_cast<u64>(cookie.last_access_time.seconds_since_epoch()));
        append_u64(bytes, static_cast<u64>(cookie.expiry_time.seconds_since_epoch()));
        u8 flags = (cookie.secure ? 1 : 0) | (cookie.http_only ? 2 : 0) | (cookie.host_only ? 4 : 0);
        bytes.append(flags);
    }
    return bytes.size() <= local_storage_snapshot_limit;
}

static bool read_u32(u8 const*& cursor, u8 const* end, u32& value)
{
    if (static_cast<size_t>(end - cursor) < 4)
        return false;
    value = static_cast<u32>(cursor[0]) | (static_cast<u32>(cursor[1]) << 8)
        | (static_cast<u32>(cursor[2]) << 16) | (static_cast<u32>(cursor[3]) << 24);
    cursor += 4;
    return true;
}

static bool read_u64(u8 const*& cursor, u8 const* end, u64& value)
{
    if (static_cast<size_t>(end - cursor) < 8)
        return false;
    value = 0;
    for (unsigned i = 0; i < 8; ++i)
        value |= static_cast<u64>(cursor[i]) << (i * 8);
    cursor += 8;
    return true;
}

static bool read_string(u8 const*& cursor, u8 const* end, String& value)
{
    u32 length = 0;
    if (!read_u32(cursor, end, length) || length > static_cast<size_t>(end - cursor))
        return false;
    auto decoded = String::from_utf8({ reinterpret_cast<char const*>(cursor), length });
    if (decoded.is_error())
        return false;
    value = decoded.release_value();
    cursor += length;
    return true;
}

static bool parse_local_storage(u8 const* bytes, size_t length)
{
    static constexpr u8 profile_magic[] = { 'N', 'X', 'B', 'P', '0', '0', '0', '1' };
    static constexpr u8 legacy_magic[] = { 'N', 'X', 'L', 'S', '0', '0', '0', '1' };
    bool has_cookie_section = length >= sizeof(profile_magic) && memcmp(bytes, profile_magic, sizeof(profile_magic)) == 0;
    auto const* magic = has_cookie_section ? profile_magic : legacy_magic;
    if (length < sizeof(profile_magic) + 4 || length > local_storage_snapshot_limit
        || memcmp(bytes, magic, sizeof(profile_magic)) != 0)
        return false;
    auto* cursor = bytes + sizeof(profile_magic);
    auto* end = bytes + length;
    u32 origin_count = 0;
    if (!read_u32(cursor, end, origin_count) || origin_count > 1024)
        return false;
    HashMap<String, LocalStorageItems> parsed;
    for (u32 i = 0; i < origin_count; ++i) {
        String origin;
        u32 item_count = 0;
        if (!read_string(cursor, end, origin) || parsed.contains(origin)
            || !read_u32(cursor, end, item_count) || item_count > 8192)
            return false;
        LocalStorageItems items;
        for (u32 j = 0; j < item_count; ++j) {
            String key, value;
            if (!read_string(cursor, end, key) || items.contains(key) || !read_string(cursor, end, value))
                return false;
            items.set(move(key), move(value));
        }
        parsed.set(move(origin), move(items));
    }
    Vector<HTTP::Cookie::Cookie> parsed_cookies;
    if (has_cookie_section) {
        u32 cookie_count = 0;
        if (!read_u32(cursor, end, cookie_count) || cookie_count > 64)
            return false;
        parsed_cookies.ensure_capacity(cookie_count);
        for (u32 i = 0; i < cookie_count; ++i) {
            HTTP::Cookie::Cookie cookie;
            u32 same_site = 0;
            u64 creation = 0, last_access = 0, expiry = 0;
            if (!read_string(cursor, end, cookie.name) || !read_string(cursor, end, cookie.value)
                || !read_string(cursor, end, cookie.domain) || !read_string(cursor, end, cookie.path)
                || cookie.name.byte_count() + cookie.value.byte_count() > 4096
                || cookie.domain.is_empty() || !cookie.domain.is_ascii() || cookie.domain.byte_count() > 1024
                || cookie.path.is_empty() || cookie.path.byte_count() > 1024 || !cookie.path.starts_with('/')
                || !read_u32(cursor, end, same_site) || same_site > to_underlying(HTTP::Cookie::SameSite::Lax)
                || !read_u64(cursor, end, creation) || !read_u64(cursor, end, last_access)
                || !read_u64(cursor, end, expiry) || cursor == end || (*cursor & ~7u) != 0)
                return false;
            for (auto const& previous : parsed_cookies)
                if (previous.name == cookie.name && previous.domain == cookie.domain && previous.path == cookie.path)
                    return false;
            cookie.same_site = static_cast<HTTP::Cookie::SameSite>(same_site);
            cookie.creation_time = UnixDateTime::from_seconds_since_epoch(static_cast<i64>(creation));
            cookie.last_access_time = UnixDateTime::from_seconds_since_epoch(static_cast<i64>(last_access));
            cookie.expiry_time = UnixDateTime::from_seconds_since_epoch(static_cast<i64>(expiry));
            cookie.secure = (*cursor & 1) != 0;
            cookie.http_only = (*cursor & 2) != 0;
            cookie.host_only = (*cursor & 4) != 0;
            cookie.persistent = true;
            ++cursor;
            parsed_cookies.append(move(cookie));
        }
    }
    if (cursor != end)
        return false;
    local_storage_by_origin = move(parsed);
    for (auto& cookie : parsed_cookies)
        session_jar().update_cookie(move(cookie));
    return true;
}

static bool ensure_local_storage_loaded()
{
    if (local_storage_load_attempted)
        return local_storage_load_ok;
    local_storage_load_attempted = true;
    Vector<u8> bytes;
    bytes.resize(local_storage_snapshot_limit);
    size_t length = 0;
    if (!browser_storage_load_snapshot(bytes.data(), bytes.size(), length)) {
        printf("BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=vault\\n");
        volatile u8* data = bytes.data();
        for (size_t i = 0; i < bytes.size(); ++i)
            data[i] = 0;
        return false;
    }
    if (length == 0) {
        local_storage_load_ok = true;
        return true;
    }
    local_storage_load_ok = parse_local_storage(bytes.data(), length);
    if (!local_storage_load_ok)
        printf("BROWSER_STORAGE|PROFILE-LOAD-FAILED|source=decode\\n");
    browser_storage_clear_transfer_page();
    volatile u8* data = bytes.data();
    for (size_t i = 0; i < bytes.size(); ++i)
        data[i] = 0;
    return local_storage_load_ok;
}

static bool commit_browser_profile(HashMap<String, LocalStorageItems> const& origins)
{
    Vector<u8> bytes;
    if (!serialize_browser_profile(origins, bytes))
        return false;
    bool committed = browser_storage_commit_snapshot(bytes.data(), bytes.size());
    volatile u8* data = bytes.data();
    for (size_t i = 0; i < bytes.size(); ++i)
        data[i] = 0;
    bytes.clear();
    return committed;
}

static bool ensure_browser_profile_loaded()
{
    return ensure_local_storage_loaded();
}

static bool commit_browser_profile()
{
    return ensure_local_storage_loaded() && commit_browser_profile(local_storage_by_origin);
}

static bool persist_cookie_profile(char const* source)
{
    if (!ensure_local_storage_loaded()) {
        printf("BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=%s|reason=profile-load\\n", source);
        return false;
    }
    if (commit_browser_profile(local_storage_by_origin))
        return true;
    printf("BROWSER_STORAGE|COOKIE-COMMIT-FAILED|source=%s|reason=vault-write\\n", source);
    return false;
}

static HashMap<String, LocalStorageItems> copy_with_origin(String const& storage_key, LocalStorageItems const* replacement)
{
    HashMap<String, LocalStorageItems> result;
    for (auto const& [origin, items] : local_storage_by_origin) {
        if (origin == storage_key)
            continue;
        LocalStorageItems copy;
        for (auto const& [key, value] : items)
            copy.set(key, value);
        result.set(origin, move(copy));
    }
    if (replacement) {
        LocalStorageItems copy;
        for (auto const& [key, value] : *replacement)
            copy.set(key, value);
        result.set(storage_key, move(copy));
    }
    return result;
}

static LocalStorageItems& session_storage_items(String const& storage_key)
{
    return session_storage_by_context.ensure(storage_key, [] { return LocalStorageItems {}; });
}

Optional<String> CookiePageClient::page_did_request_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key)
{
    if (endpoint == Web::StorageAPI::StorageEndpointType::SessionStorage) {
        auto const& items = session_storage_items(storage_key);
        if (auto value = items.get(key); value.has_value())
            return String(value.value());
        return {};
    }
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage || !ensure_local_storage_loaded())
        return {};
    auto found = local_storage_by_origin.get(storage_key);
    if (!found.has_value())
        return {};
    if (auto value = found.value().get(key); value.has_value())
        return String(value.value());
    return {};
}

WebView::StorageSetResult CookiePageClient::page_did_set_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key, String const& value)
{
    if (endpoint == Web::StorageAPI::StorageEndpointType::SessionStorage) {
        auto& items = session_storage_items(storage_key);
        Optional<String> old_value;
        if (auto existing = items.get(key); existing.has_value())
            old_value = String(existing.value());
        items.set(key, value);
        return old_value;
    }
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage || !ensure_local_storage_loaded())
        return WebView::StorageOperationError::QuotaExceededError;
    LocalStorageItems staged;
    if (auto found = local_storage_by_origin.get(storage_key); found.has_value())
        for (auto const& [old_key, old_value] : found.value())
            staged.set(old_key, old_value);
    Optional<String> old_value;
    if (auto existing = staged.get(key); existing.has_value())
        old_value = String(existing.value());
    size_t current_bytes = 0;
    for (auto const& [existing_key, existing_value] : staged) {
        if (existing_key == key)
            continue;
        current_bytes += existing_key.bytes().size() + existing_value.bytes().size();
    }
    if (current_bytes + key.bytes().size() + value.bytes().size() > Web::StorageAPI::StorageEndpoint::LOCAL_STORAGE_QUOTA)
        return WebView::StorageOperationError::QuotaExceededError;
    staged.set(key, value);
    auto candidate = copy_with_origin(storage_key, &staged);
    if (!commit_browser_profile(candidate))
        return WebView::StorageOperationError::QuotaExceededError;
    local_storage_by_origin = move(candidate);
    return old_value;
}

void CookiePageClient::page_did_remove_storage_item(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key, String const& key)
{
    if (endpoint == Web::StorageAPI::StorageEndpointType::SessionStorage) {
        session_storage_items(storage_key).remove(key);
        return;
    }
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage || !ensure_local_storage_loaded())
        return;
    auto found = local_storage_by_origin.get(storage_key);
    if (!found.has_value())
        return;
    LocalStorageItems staged;
    for (auto const& [old_key, old_value] : found.value())
        staged.set(old_key, old_value);
    staged.remove(key);
    auto candidate = copy_with_origin(storage_key, staged.is_empty() ? nullptr : &staged);
    if (commit_browser_profile(candidate))
        local_storage_by_origin = move(candidate);
}

Vector<String> CookiePageClient::page_did_request_storage_keys(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key)
{
    Vector<String> keys;
    if (endpoint == Web::StorageAPI::StorageEndpointType::SessionStorage) {
        for (auto const& [key, value] : session_storage_items(storage_key)) { (void)value; keys.append(key); }
        return keys;
    }
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage || !ensure_local_storage_loaded())
        return keys;
    auto found = local_storage_by_origin.get(storage_key);
    if (!found.has_value())
        return keys;
    for (auto const& [key, value] : found.value()) { (void)value; keys.append(key); }
    return keys;
}

void CookiePageClient::page_did_clear_storage(Web::StorageAPI::StorageEndpointType endpoint, String const& storage_key)
{
    if (endpoint == Web::StorageAPI::StorageEndpointType::SessionStorage) {
        session_storage_items(storage_key).clear();
        return;
    }
    if (endpoint != Web::StorageAPI::StorageEndpointType::LocalStorage || !ensure_local_storage_loaded())
        return;
    auto candidate = copy_with_origin(storage_key, nullptr);
    if (commit_browser_profile(candidate))
        local_storage_by_origin = move(candidate);
}
}
