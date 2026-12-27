/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/Forward.h>
#include <LibURL/URL.h>
namespace NativeImages {
bool active(Web::DOM::Document const&);
bool admit(Web::HTML::HTMLImageElement&);
void initialize(Web::DOM::Document&);
void fetch(Web::HTML::ImageRequest&,JS::Realm&);
void pump();
void cancel_request(Web::HTML::SharedResourceRequest&);
unsigned pending();
void retire(Web::DOM::Document&);
void audit(JS::VM&);
size_t decoded_bytes();
GC::Ptr<Web::HTML::DecodedImageData> decode(JS::Realm&,StringView,ReadonlyBytes);
void dispatch(Web::HTML::HTMLImageElement&,GC::Ref<Web::DOM::Event>);
int index(Web::DOM::Element const&);
void paint(unsigned,float,float,float,float);
}
