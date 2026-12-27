/* SPDX-License-Identifier: BSD-2-Clause */
#include "cookie_policy.h"

#include <assert.h>
#include <string_view>

int main()
{
    using NativeWeb::NavigationCookieSameSite;
    using NativeWeb::cookie_store_has_capacity;
    using NativeWeb::cookie_is_allowed_for_request;

    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::Strict, true, true, false));
    assert(!cookie_is_allowed_for_request(NavigationCookieSameSite::Strict, false, true, true));
    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::Lax, false, true, true));
    assert(!cookie_is_allowed_for_request(NavigationCookieSameSite::Lax, false, true, false));
    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::Default, false, true, true));
    assert(!cookie_is_allowed_for_request(NavigationCookieSameSite::Default, false, true, false));
    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::None, false, true, false));
    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::Strict, true, false, false));
    assert(!cookie_is_allowed_for_request(NavigationCookieSameSite::Lax, false, false, true));
    assert(!cookie_is_allowed_for_request(NavigationCookieSameSite::Default, false, false, true));
    assert(cookie_is_allowed_for_request(NavigationCookieSameSite::None, false, false, false));
    assert(cookie_store_has_capacity(63, 64, false));
    assert(!cookie_store_has_capacity(64, 64, false));
    assert(cookie_store_has_capacity(64, 64, true));
    assert(NativeWeb::cookie_has_same_storage_key(std::string_view("sid"), std::string_view("sid"), std::string_view("example.test"), std::string_view("example.test"), std::string_view("/"), std::string_view("/")));
    assert(!NativeWeb::cookie_has_same_storage_key(std::string_view("sid"), std::string_view("other"), std::string_view("example.test"), std::string_view("example.test"), std::string_view("/"), std::string_view("/")));
    assert(!NativeWeb::cookie_has_same_storage_key(std::string_view("sid"), std::string_view("sid"), std::string_view("example.test"), std::string_view("example.test"), std::string_view("/"), std::string_view("/account")));
    auto same_key_update = NativeWeb::cookie_has_same_storage_key(std::string_view("sid"), std::string_view("sid"), std::string_view("example.test"), std::string_view("example.test"), std::string_view("/"), std::string_view("/"));
    auto new_key = NativeWeb::cookie_has_same_storage_key(std::string_view("sid"), std::string_view("csrf"), std::string_view("example.test"), std::string_view("example.test"), std::string_view("/"), std::string_view("/"));
    assert(cookie_store_has_capacity(64, 64, same_key_update));
    assert(!cookie_store_has_capacity(64, 64, new_key));
}
