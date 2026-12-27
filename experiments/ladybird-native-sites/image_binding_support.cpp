/* SPDX-License-Identifier: BSD-2-Clause */
#include <LibWeb/DOM/ElementFactory.h>
#include <LibWeb/HTML/TagNames.h>

namespace Web::DOM {

ErrorOr<FixedArray<FlyString>> valid_local_names_for_given_html_element_interface(StringView name)
{
    if (name == "HTMLPictureElement"sv)
        return FixedArray<FlyString>::create({ HTML::TagNames::picture });
    if (name == "HTMLSourceElement"sv)
        return FixedArray<FlyString>::create({ HTML::TagNames::source });
    return Error::from_string_literal("HTML interface unavailable in the native image profile");
}

}
