/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/DOM/Document.h>
#include <LibWeb/Fetch/Infrastructure/HTTP/Responses.h>
namespace NativeLinks {
using Completion=GC::Function<void(bool,Web::Fetch::Infrastructure::Response&,ReadonlyBytes)>;
void initialize(Web::DOM::Document&);
void fetch(Web::DOM::Document&,URL::URL,GC::Ref<Completion>,bool script_request=false,bool cors_request=false,bool include_credentials=false);
unsigned pending();
}
