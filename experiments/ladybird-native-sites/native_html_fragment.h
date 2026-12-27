// SPDX-License-Identifier: BSD-2-Clause
#pragma once

#include <LibWeb/DOM/DocumentFragment.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/WebIDL/ExceptionOr.h>

namespace NativeHTML {
Web::WebIDL::ExceptionOr<GC::Ref<Web::DOM::DocumentFragment>> parse_fragment(Web::DOM::Element&, AK::StringView);
}
