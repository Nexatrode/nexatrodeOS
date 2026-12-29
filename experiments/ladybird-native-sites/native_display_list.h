/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

namespace Web::DOM {
class Document;
}

namespace NativeLayout {
void record_page_display_list(Web::DOM::Document&);
}
