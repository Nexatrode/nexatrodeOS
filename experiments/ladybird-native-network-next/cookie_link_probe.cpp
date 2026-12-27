// SPDX-License-Identifier: BSD-2-Clause
// Link-only probe. Never exposed to web content or included in the browser.
#include <AK/NonnullOwnPtr.h>
#include <LibHTTP/Cookie/ParsedCookie.h>
#include <LibURL/URL.h>
#include <LibWebView/CookieJar.h>

extern "C" bool native_cookie_link_probe(URL::URL const& url)
{
    auto jar = WebView::CookieJar::create();
    auto parsed = HTTP::Cookie::parse_cookie(url, "native=fixture; Path=/; Secure"sv);
    if (!parsed.has_value())
        return false;
    jar->set_cookie(url, *parsed, HTTP::Cookie::Source::NonHttp);
    return jar->get_cookie(url, HTTP::Cookie::Source::NonHttp) == "native=fixture"sv;
}
