// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <AK/ByteString.h>
#include <AK/ByteBuffer.h>
#include <LibGC/Function.h>
#include <LibURL/URL.h>
#include <LibURL/Origin.h>
#include <LibHTTP/HeaderList.h>
namespace NativeHTTPS {
// The worker's response page is fixed at 2 MiB. Keep request-specific caps
// below that transport bound, while allowing ordinary documents more than the
// old 64 KiB demo limit.
constexpr size_t MAX_RESPONSE_BYTES=2*1024*1024;
// Reject oversized top-level documents before handing a whole response body to
// the upstream parser. The parser's constructed-content budget is also 512 KiB.
constexpr size_t MAX_DOCUMENT_RESPONSE_BYTES=512*1024;
using Completion=GC::Function<void(bool,URL::URL const&,HTTP::HeaderList const&,ReadonlyBytes,unsigned)>;
// Worker scripts attach their origin and CSP check to each redirect hop.
using WorkerRedirectCheck = GC::Function<bool(URL::URL const&, u8 redirect_count)>;
unsigned fetch_worker_script(URL::URL, size_t, GC::Ref<Completion>,
    GC::Ref<WorkerRedirectCheck>, ByteString headers);
// Hand one HTTP response back to LibWeb, including redirects and HTTP errors.
unsigned fetch_worker_resource(URL::URL, GC::Ref<Completion>, Optional<ByteString> origin,
    StringView method, ByteString headers, ReadonlyBytes body);
bool worker_has_ready_work();
bool allowed(URL::URL const&);
bool same_origin(URL::URL const&,URL::URL const&);
unsigned fetch(URL::URL,size_t,GC::Ref<Completion>,Optional<ByteString> origin = {});
unsigned fetch(URL::URL,size_t,GC::Ref<Completion>,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes body = {});
unsigned fetch_navigation(URL::URL,size_t,GC::Ref<Completion>,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes body);
unsigned fetch(URL::URL,size_t,GC::Ref<Completion>,Optional<ByteString> origin,StringView method,ByteString headers,ReadonlyBytes body,bool first_party_cookies,Optional<URL::Origin> cookie_initiator);
void cancel(unsigned);
void poll();
void cancel_all();
unsigned pending();
Optional<URL::URL> response_url();
}
