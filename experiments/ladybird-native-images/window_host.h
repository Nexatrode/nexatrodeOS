/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibGC/Ptr.h>
#include <LibWeb/Forward.h>
#include <LibWeb/ContentSecurityPolicy/PolicyList.h>
namespace NativeWindow {
GC::Ref<Web::DOM::Document> replace(Web::DOM::Document&, char const* url);
void expect_response_policy(char const* url, GC::Ref<Web::ContentSecurityPolicy::PolicyList>);
void apply_pending_response_policy(Web::DOM::Document&);
void install_jobs(JS::VM&);
void audit_retired(JS::VM&);
bool consume_frame_request();
}
