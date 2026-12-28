/* SPDX-License-Identifier: BSD-2-Clause */
#include "cookie_page.h"
#include "cookie_policy.h"

#include <AK/NonnullOwnPtr.h>
#include <AK/QuickSort.h>
#include <AK/Vector.h>
#include <LibCore/AnonymousBuffer.h>
#include <LibGfx/Palette.h>
#include <LibGfx/SystemTheme.h>
#include <LibHTTP/HeaderList.h>
#include <LibHTTP/Cookie/Cookie.h>
#include <LibWebView/CookieJar.h>
#include <stdio.h>

namespace NativeWeb {

GC_DEFINE_ALLOCATOR(CookiePageClient);

[[noreturn]] void CookiePageClient::deny(char const* reason)
{
    printf("LIBWEB|DENY|%s\n", reason);
    VERIFY_NOT_REACHED();
}

Gfx::Palette CookiePageClient::palette() const
{
    // Rendering-only blank system palette for the disposable browser profile.
    // The browser does not expose host theme data to websites.
    static Gfx::Palette palette = [] {
        auto buffer_or_error = Core::AnonymousBuffer::create_with_size(sizeof(Gfx::SystemTheme));
        VERIFY(!buffer_or_error.is_error());
        auto buffer = buffer_or_error.release_value();
        *buffer.data<Gfx::SystemTheme>() = {};
        return Gfx::Palette(Gfx::PaletteImpl::create_with_anonymous_buffer(move(buffer)));
    }();
    return palette;
}

Web::Compositor::CompositorContextId CookiePageClient::allocate_compositor_context_id(Web::Compositor::PagePresentationRegistration)
{
    deny("cookie-page-client-compositor-context");
}

Web::DisplayListPlayerType CookiePageClient::display_list_player_type() const
{
    deny("cookie-page-client-display-list");
}

void CookiePageClient::request_file(Web::FileRequest request)
{
    request.on_file_request_finish(Error::from_errno(ENOTSUP));
}

extern "C" void native_worker_browser_navigation_started() __attribute__((weak));

void CookiePageClient::page_did_start_loading(URL::URL const& url, bool is_redirect)
{
    if (native_worker_browser_navigation_started)
        native_worker_browser_navigation_started();
    printf("PAGE|START-LOADING|redirect=%u|url=%s\n", is_redirect ? 1u : 0u, url.serialize().to_byte_string().characters());
}

static WebView::CookieJar& session_cookie_jar()
{
    static auto jar = WebView::CookieJar::create();
    return *jar;
}

static bool cookie_has_existing_storage_key(WebView::CookieJar& jar, URL::URL const& url, HTTP::Cookie::ParsedCookie const& parsed_cookie)
{
    auto request_host = HTTP::Cookie::canonicalize_domain(url);
    if (!request_host.has_value())
        return false;

    String domain;
    if (parsed_cookie.domain.has_value() && parsed_cookie.domain->byte_count() <= 1024)
        domain = parsed_cookie.domain.value();
    auto host_only = domain.is_empty();
    if (host_only) {
        domain = *request_host;
    } else if (URL::is_public_suffix(domain)) {
        if (domain != *request_host)
            return false;
        domain = *request_host;
    } else if (!HTTP::Cookie::domain_matches(*request_host, domain)) {
        return false;
    }

    auto path = parsed_cookie.path.has_value() && parsed_cookie.path->byte_count() <= 1024
        ? parsed_cookie.path.value()
        : HTTP::Cookie::default_path(url);
    for (auto const& cookie : jar.get_all_cookies()) {
        if (NativeWeb::cookie_has_same_storage_key(cookie.name, parsed_cookie.name, cookie.domain, domain, cookie.path, path))
            return true;
    }
    return false;
}

static void set_session_cookie_if_below_limit(URL::URL const& url, HTTP::Cookie::ParsedCookie const& cookie, HTTP::Cookie::Source source)
{
    auto& jar = session_cookie_jar();
    (void)jar.get_cookie(url, source); // Purge expired cookies before enforcing the entry cap.
    auto removes_existing_cookie = (cookie.expiry_time_from_max_age_attribute.has_value()
            && cookie.expiry_time_from_max_age_attribute.value() <= UnixDateTime::now())
        || (cookie.expiry_time_from_expires_attribute.has_value()
            && cookie.expiry_time_from_expires_attribute.value() <= UnixDateTime::now());
    auto replaces_existing_cookie = cookie_has_existing_storage_key(jar, url, cookie);
    if (!NativeWeb::cookie_store_has_capacity(jar.get_all_cookies().size(), 64, removes_existing_cookie || replaces_existing_cookie)) {
        printf("COOKIE|STORE-OMITTED|entry-limit\n");
        return;
    }
    jar.set_cookie(url, cookie, source);
    if (removes_existing_cookie)
        (void)jar.get_cookie(url, source);
}

HTTP::Cookie::VersionedCookie CookiePageClient::page_did_request_cookie(URL::URL const& url, HTTP::Cookie::Source source)
{
    return { {}, session_cookie_jar().get_cookie(url, source) };
}

void CookiePageClient::page_did_set_cookie(URL::URL const& url, HTTP::Cookie::ParsedCookie const& cookie, HTTP::Cookie::Source source)
{
    if (cookie.name.byte_count() + cookie.value.byte_count() > 4096)
        return;
    set_session_cookie_if_below_limit(url, cookie, source);
}

void cookie_store_response(URL::URL const& url, HTTP::HeaderList const& headers)
{
    headers.for_each_header_value("Set-Cookie"sv, [&](StringView value) {
        auto decoded = String::from_utf8(value);
        if (!decoded.is_error()) {
            if (auto cookie = HTTP::Cookie::parse_cookie(url, decoded.value()); cookie.has_value())
                    set_session_cookie_if_below_limit(url, *cookie, HTTP::Cookie::Source::Http);
        }
        return IterationDecision::Continue;
    });
}

String cookie_request_value(URL::URL const& url, Optional<URL::Origin> const& initiator, StringView method, bool top_level_navigation)
{
    auto& jar = session_cookie_jar();
    // Upstream retrieval performs expiration and last-access bookkeeping. We
    // then apply the top-level navigation context, which CookieJar's current
    // public API does not accept yet.
    (void)jar.get_cookie(url, HTTP::Cookie::Source::Http);
    auto host = HTTP::Cookie::canonicalize_domain(url);
    if (!host.has_value())
        return {};

    auto same_site = !initiator.has_value() || initiator->is_same_site(url.origin());
    auto safe_method = method.equals_ignoring_ascii_case("GET"sv)
        || method.equals_ignoring_ascii_case("HEAD"sv)
        || method.equals_ignoring_ascii_case("OPTIONS"sv)
        || method.equals_ignoring_ascii_case("TRACE"sv);
    Vector<HTTP::Cookie::Cookie> matching_cookies;
    for (auto const& cookie : jar.get_all_cookies()) {
        if (!HTTP::Cookie::cookie_matches_url(cookie, url, *host, HTTP::Cookie::Source::Http))
            continue;

        auto policy = static_cast<NativeWeb::NavigationCookieSameSite>(cookie.same_site);
        if (!NativeWeb::cookie_is_allowed_for_request(policy, same_site, top_level_navigation, safe_method))
            continue;
        matching_cookies.append(cookie);
    }

    quick_sort(matching_cookies, [](auto const& left, auto const& right) {
        if (left.path.byte_count() != right.path.byte_count())
            return left.path.byte_count() > right.path.byte_count();
        return left.creation_time < right.creation_time;
    });

    StringBuilder builder;
    for (auto const& cookie : matching_cookies) {
        if (!builder.is_empty())
            builder.append("; "sv);
        if (!cookie.name.is_empty())
            builder.appendff("{}=", cookie.name);
        builder.append(cookie.value);
    }
    auto value = MUST(builder.to_string());
    if (value.byte_count() > 999)
        return {};
    for (auto byte : value.bytes()) {
        if (byte < 0x20 || byte > 0x7e)
            return {};
    }
    return value;
}

}
