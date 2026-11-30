/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once
#include <LibWeb/HTML/HTMLElement.h>
namespace NativeSelection {
void value_changed(Web::HTML::HTMLElement&);
// The bounded native painter is driven by style/layout capture rather than
// upstream shadow Paintables. Reuse the real node invalidation path; retain no
// element pointers, text, or selection state in this adapter.
inline void changed(Web::HTML::HTMLElement& element){element.set_needs_style_update(true);}
}
