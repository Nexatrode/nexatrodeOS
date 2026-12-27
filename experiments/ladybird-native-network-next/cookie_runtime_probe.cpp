// SPDX-License-Identifier: BSD-2-Clause
// Disposable, non-network cookie-jar tests. Not connected to browser pages.
#include <AK/NonnullOwnPtr.h>
#include <LibHTTP/Cookie/ParsedCookie.h>
#include <LibURL/Parser.h>
#include <LibURL/PublicSuffixData.h>
#include <LibWebView/CookieJar.h>
#include <stdio.h>
#include "psl_cases.inc"

extern "C" bool native_cookie_runtime_probe()
{
    auto origin = URL::Parser::basic_parse("https://a.example.test/app/start"sv);
    auto other = URL::Parser::basic_parse("https://b.example.test/app/start"sv);
    auto parent = URL::Parser::basic_parse("https://a.example.test/other"sv);
    auto insecure = URL::Parser::basic_parse("http://a.example.test/app/start"sv);
    if (!origin.has_value() || !other.has_value() || !parent.has_value() || !insecure.has_value())
        return false;
    auto jar = WebView::CookieJar::create();
    auto put = [&](StringView value, HTTP::Cookie::Source source) {
        auto parsed = HTTP::Cookie::parse_cookie(*origin, value);
        if (!parsed.has_value())
            return false;
        jar->set_cookie(*origin, *parsed, source);
        return true;
    };
    auto check = [](char const* name, bool ok) {
        printf("COOKIE-PROBE|%s|ok=%u\n", name, ok);
        return ok;
    };
    auto contains = [&](HTTP::Cookie::Source source, StringView value) {
        auto cookies = jar->get_cookie(*origin, source);
        return cookies.bytes_as_string_view().contains(value);
    };
    bool ok = true;
    ok &= check("set", put("local=one; Path=/app; Secure"sv, HTTP::Cookie::Source::NonHttp));
    ok &= check("read", jar->get_cookie(*origin, HTTP::Cookie::Source::NonHttp) == "local=one"sv);
    ok &= check("cross-host", jar->get_cookie(*other, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("path", jar->get_cookie(*parent, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("secure", jar->get_cookie(*insecure, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("http-only-set", put("secret=two; Path=/app; Secure; HttpOnly"sv, HTTP::Cookie::Source::Http));
    ok &= check("http-only-hidden", jar->get_cookie(*origin, HTTP::Cookie::Source::NonHttp) == "local=one"sv);
    ok &= check("http-only-sent", contains(HTTP::Cookie::Source::Http, "secret=two"sv));
    ok &= check("script-http-only-rejected", put("bad=three; Path=/app; HttpOnly"sv, HTTP::Cookie::Source::NonHttp)
        && !contains(HTTP::Cookie::Source::Http, "bad=three"sv));
    ok &= check("foreign-domain-rejected", put("foreign=bad; Domain=evil.test; Path=/"sv, HTTP::Cookie::Source::Http)
        && !contains(HTTP::Cookie::Source::Http, "foreign=bad"sv));
    auto suffix_origin = URL::Parser::basic_parse("https://shop.example.co.uk/cart"sv);
    auto suffix_sibling = URL::Parser::basic_parse("https://other.example.co.uk/cart"sv);
    auto suffix_unrelated = URL::Parser::basic_parse("https://other.co.uk/cart"sv);
    auto private_origin = URL::Parser::basic_parse("https://a.github.io/"sv);
    auto wildcard_origin = URL::Parser::basic_parse("https://x.a.ck/"sv);
    auto exception_origin = URL::Parser::basic_parse("https://a.www.ck/"sv);
    auto idn_origin = URL::Parser::basic_parse("https://x.xn--55qx5d.cn/"sv);
    if (!suffix_origin.has_value() || !suffix_sibling.has_value() || !suffix_unrelated.has_value() || !private_origin.has_value() || !wildcard_origin.has_value() || !exception_origin.has_value() || !idn_origin.has_value())
        return false;
    auto scope_jar = WebView::CookieJar::create();
    printf("COOKIE-PROBE|suffix-data|co-uk=%u|github-io=%u\n", URL::is_public_suffix("co.uk"sv), URL::is_public_suffix("github.io"sv));
    ok &= check("suffix-wildcard", URL::is_public_suffix("a.ck"sv));
    ok &= check("suffix-exception", !URL::is_public_suffix("www.ck"sv));
    ok &= check("suffix-ordinary-domain", !URL::is_public_suffix("example.co.uk"sv));
    ok &= check("suffix-idn", URL::is_public_suffix("xn--55qx5d.cn"sv));
    auto* suffix_data = URL::PublicSuffixData::the();
    ok &= check("lookup-exact", suffix_data->get_public_suffix("a.example.co.uk"sv) == "co.uk"sv);
    ok &= check("lookup-wildcard", suffix_data->get_public_suffix("x.a.ck"sv) == "a.ck"sv);
    ok &= check("lookup-exception", suffix_data->get_public_suffix("x.www.ck"sv) == "ck"sv);
    ok &= check("lookup-idn", suffix_data->get_public_suffix("x.xn--55qx5d.cn"sv) == "xn--55qx5d.cn"sv);
    ok &= check("lookup-invalid", !suffix_data->get_public_suffix("/"sv).has_value()
        && !suffix_data->get_public_suffix(" "sv).has_value()
        && !suffix_data->get_public_suffix(".."sv).has_value()
        && !suffix_data->get_public_suffix("a..com"sv).has_value());
    ok &= check("lookup-trailing-dot", suffix_data->get_public_suffix("example.com."sv) == "com"sv);
    ok &= check("registrable-wildcard", URL::get_registrable_domain("x.a.ck"sv) == "x.a.ck"sv);
    ok &= check("registrable-exception", URL::get_registrable_domain("x.www.ck"sv) == "www.ck"sv);
    size_t suffix_failures = 0;
    for (auto const& test : suffix_cases) {
        if (URL::is_public_suffix(StringView { test.host, __builtin_strlen(test.host) }) != test.suffix) {
            if (suffix_failures < 5) printf("COOKIE-PROBE|suffix-mismatch|%s\n", test.host);
            ++suffix_failures;
        }
    }
    printf("COOKIE-PROBE|suffix-list|total=%zu|failures=%zu\n", sizeof(suffix_cases)/sizeof(suffix_cases[0]), suffix_failures);
    ok &= check("suffix-list-all", suffix_failures == 0);
    auto scope_put = [&](URL::URL const& url, StringView value) {
        auto parsed = HTTP::Cookie::parse_cookie(url, value);
        if (!parsed.has_value()) return false;
        scope_jar->set_cookie(url, *parsed, HTTP::Cookie::Source::Http);
        return true;
    };
    ok &= check("public-suffix-rejected", scope_put(*suffix_origin, "wide=bad; Domain=co.uk; Path=/; Secure"sv)
        && scope_jar->get_cookie(*suffix_origin, HTTP::Cookie::Source::Http).is_empty());
    printf("COOKIE-PROBE|scope-size|after-public=%zu\n", scope_jar->get_all_cookies().size());
    ok &= check("private-suffix-rejected", scope_put(*private_origin, "privatewide=bad; Domain=github.io; Path=/; Secure"sv)
        && scope_jar->get_cookie(*private_origin, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("wildcard-domain-rejected", scope_put(*wildcard_origin, "wild=bad; Domain=a.ck; Path=/; Secure"sv)
        && scope_jar->get_cookie(*wildcard_origin, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("idn-suffix-rejected", scope_put(*idn_origin, "idnwide=bad; Domain=xn--55qx5d.cn; Path=/; Secure"sv)
        && scope_jar->get_cookie(*idn_origin, HTTP::Cookie::Source::Http).is_empty());
    ok &= check("exception-domain-accepted", scope_put(*exception_origin, "exception=ok; Domain=www.ck; Path=/; Secure"sv)
        && scope_jar->get_cookie(*exception_origin, HTTP::Cookie::Source::Http) == "exception=ok"sv);
    printf("COOKIE-PROBE|scope-size|after-private=%zu\n", scope_jar->get_all_cookies().size());
    ok &= check("domain-cookie-scope", scope_put(*suffix_origin, "shared=ok; Domain=example.co.uk; Path=/; Secure"sv)
        && scope_jar->get_cookie(*suffix_sibling, HTTP::Cookie::Source::Http) == "shared=ok"sv
        && scope_jar->get_cookie(*suffix_unrelated, HTTP::Cookie::Source::Http).is_empty());
    printf("COOKIE-PROBE|scope-size|after-domain=%zu\n", scope_jar->get_all_cookies().size());
    ok &= check("clock-plausible", UnixDateTime::now().seconds_since_epoch() >= 1735689600);
    ok &= check("expired-date-rejected", scope_put(*suffix_origin, "old=bad; Expires=Wed, 21 Oct 2015 07:28:00 GMT; Path=/"sv)
        && scope_jar->get_cookie(*suffix_origin, HTTP::Cookie::Source::Http) == "shared=ok"sv);
    auto fresh_set = scope_put(*suffix_origin, "fresh=ok; Max-Age=3600; Path=/"sv);
    auto fresh_cookies = scope_jar->get_cookie(*suffix_origin, HTTP::Cookie::Source::Http);
    ok &= check("max-age-positive", fresh_set && fresh_cookies.bytes_as_string_view().contains("fresh=ok"sv));
    ok &= check("delete", put("local=gone; Path=/app; Max-Age=0"sv, HTTP::Cookie::Source::NonHttp)
        && !contains(HTTP::Cookie::Source::NonHttp, "local="sv));
    printf("COOKIE-PROBE|complete|ok=%u\n", ok);
    return ok;
}
