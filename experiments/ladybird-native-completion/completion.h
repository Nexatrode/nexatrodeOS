// SPDX-License-Identifier: BSD-2-Clause
#pragma once
#include <LibWeb/Forward.h>
namespace NativeCompletion {
void start(Web::DOM::Document&);
void cancel(Web::DOM::Document&);
bool pending(Web::DOM::Document const&);
bool pending();
}
