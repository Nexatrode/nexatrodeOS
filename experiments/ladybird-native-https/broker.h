// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <AK/ByteBuffer.h>
#include <LibGC/Function.h>
#include <LibURL/URL.h>
#include <LibHTTP/HeaderList.h>
namespace NativeHTTPS {
using Completion=GC::Function<void(bool,URL::URL const&,HTTP::HeaderList const&,ReadonlyBytes,unsigned)>;
bool allowed(URL::URL const&);
bool same_origin(URL::URL const&,URL::URL const&);
unsigned fetch(URL::URL,size_t,GC::Ref<Completion>);
void cancel(unsigned);
void poll();
void cancel_all();
unsigned pending();
Optional<URL::URL> response_url();
}
