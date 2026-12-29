# SPDX-License-Identifier: BSD-2-Clause
"""Select the upstream scrolling bindings and viewport implementation."""

import re


def add_declarations(interfaces, web, interface, names):
    upstream = (web / (interface + ".idl")).read_text()
    declarations = []
    for name in names:
        matches = re.findall(r"^\s*(.*\b" + name + r"(?:\([^\n]*\))?;)$", upstream, re.M)
        assert len(matches) == (2 if name in ("scroll", "scrollTo", "scrollBy") else 1), name
        declarations.extend(matches)
    current = interfaces[interface]
    interfaces[interface] = " ".join([current, *(item for item in declarations if item not in current)])


def add_element_bindings(interfaces, web):
    add_declarations(interfaces, web, "DOM/Element", (
        "scroll", "scrollTo", "scrollBy", "scrollLeft", "scrollTop",
        "scrollWidth", "scrollHeight", "clientWidth", "clientHeight",
    ))
    add_declarations(interfaces, web, "DOM/Document", ("scrollingElement",))


def add_window_bindings(interfaces, web):
    add_declarations(interfaces, web, "HTML/Window", (
        "scroll", "scrollTo", "scrollBy", "scrollX", "scrollY", "pageXOffset", "pageYOffset",
    ))


def adapt_window(profile, upstream, extract):
    for signature in (
        "double Window::scroll_x() const",
        "double Window::scroll_y() const",
        "GC::Ref<WebIDL::Promise> Window::scroll(Bindings::ScrollToOptions const& options)",
        "GC::Ref<WebIDL::Promise> Window::scroll(double x, double y)",
        "GC::Ref<WebIDL::Promise> Window::scroll_by(Bindings::ScrollToOptions options)",
        "GC::Ref<WebIDL::Promise> Window::scroll_by(double x, double y)",
    ):
        method = extract(upstream, signature)
        if "Window::scroll(Bindings::" in signature:
            anchor = "    VERIFY(document);"
            assert method.count(anchor) == 1
            method = method.replace(anchor, """    if (&associated_document() != document.ptr())
        return WebIDL::create_resolved_promise(realm(), JS::js_undefined());""")
            anchor = """        VERIFY(document->paintable_box());
        auto scrolling_area = document->paintable_box()->scrollable_overflow_rect()->to_type<float>();"""
            assert method.count(anchor) == 1
            method = method.replace(anchor, """        auto viewport = document->unsafe_paintable();
        auto overflow = viewport ? viewport->scrollable_overflow_rect() : Optional<CSSPixelRect> {};
        if (!document->layout_is_up_to_date() || !overflow.has_value())
            return WebIDL::create_resolved_promise(realm(), JS::js_undefined());
        auto scrolling_area = overflow->to_type<float>();""")
        profile = profile.replace(extract(profile, signature), method, 1)
    return """#include <LibWeb/HTML/Numbers.h>
#include <LibWeb/Painting/ViewportPaintable.h>
#include <LibWeb/WebIDL/Promise.h>
""" + profile


def adapt_viewport_scroll(method):
    anchor = """    if (!doc->paintable_box()->could_be_scrolled_by_wheel_event() && visual_dx == 0.0 && visual_dy == 0.0)
        return WebIDL::create_resolved_promise(doc->realm(), JS::js_undefined());

    auto scrolling_area = doc->paintable_box()->scrollable_overflow_rect()->to_type<float>();"""
    assert method.count(anchor) == 1
    return method.replace(anchor, """    if (!doc->layout_is_up_to_date())
        return WebIDL::create_resolved_promise(doc->realm(), JS::js_undefined());
    auto paintable = doc->paintable_box();
    if (!paintable || !paintable->scrollable_overflow_rect().has_value())
        return WebIDL::create_resolved_promise(doc->realm(), JS::js_undefined());
    auto scrolling_area = paintable->scrollable_overflow_rect()->to_type<float>();""")
