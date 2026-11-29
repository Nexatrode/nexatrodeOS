/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <AK/Forward.h>
#include <LibWeb/Forward.h>
namespace NativeLayout {
bool real_elements_enabled();
void enable_real_elements();
void layout(Web::DOM::Document&);
void checks(Web::DOM::Document&,Web::Page&);
}
