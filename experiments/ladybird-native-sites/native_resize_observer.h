/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <AK/Optional.h>
#include <LibWeb/Forward.h>

namespace NativeLayout {
struct BoxSize {
    double content_width;
    double content_height;
    double border_width;
    double border_height;
};

Optional<BoxSize> box_size(Web::DOM::Element const&);
}
