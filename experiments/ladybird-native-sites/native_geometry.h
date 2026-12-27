/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <stddef.h>
namespace Web::DOM { class Element; }
namespace NativePaint {
using ClientRectCallback = void (*)(float x, float y, float width, float height, void* context);
bool client_rect(Web::DOM::Element const&, float& x, float& y, float& width, float& height);
size_t for_each_client_rect(Web::DOM::Element const&, ClientRectCallback, void* context);
}
