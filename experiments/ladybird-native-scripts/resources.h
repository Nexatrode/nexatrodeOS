/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/Forward.h>
#include <AK/Types.h>
namespace NativeResources {
void start(Web::DOM::Document&);
void pump();
unsigned pending();
bool style_ready();
void retire();
void retirement_probe();
void audit();
int image_index(Web::DOM::Element const&);
void paint_image(unsigned,float,float,float,float);
}
