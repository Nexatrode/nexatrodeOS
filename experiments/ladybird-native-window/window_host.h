/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibGC/Ptr.h>
#include <LibWeb/Forward.h>
namespace NativeWindow {
GC::Ref<Web::DOM::Document> replace(Web::DOM::Document&, char const* url);
void install_jobs(JS::VM&);
void audit_retired(JS::VM&);
}
