/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <LibWeb/DOM/Document.h>
#include <LibWeb/HTML/HTMLDialogElement.h>

namespace NativeDialogs {

inline Web::HTML::HTMLDialogElement const* active_modal(Web::DOM::Document const& document)
{
    for (auto const& element : document.top_layer_elements().in_reverse()) {
        auto* dialog = as_if<Web::HTML::HTMLDialogElement>(*element);
        if (dialog && dialog->is_modal() && dialog->has_attribute(Web::HTML::AttributeNames::open))
            return dialog;
    }
    return nullptr;
}

}
