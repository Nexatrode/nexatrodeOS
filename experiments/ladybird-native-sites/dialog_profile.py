# SPDX-License-Identifier: BSD-2-Clause
"""Connect the pinned dialog implementation to the native Window and DOM."""


def adapt_window(profile, upstream, extract):
    signature = 'GC::Ref<CloseWatcherManager> Window::close_watcher_manager()'
    profile = profile.replace(extract(profile, signature), extract(upstream, signature), 1)
    include = '#include <LibWeb/Bindings/Window.h>'
    installer = 'Bindings::WindowGlobalMixin::initialize(realm,*this);'
    assert profile.count(include) == profile.count(installer) == 1
    profile = profile.replace(include, include + '\n#include <LibWeb/Bindings/HTMLDialogElement.h>', 1)
    return profile.replace(installer, installer + '''
define_intrinsic_accessor("HTMLDialogElement"_utf16_fly_string, JS::Attribute::Configurable, [](auto& realm) -> JS::Value {
    return &Bindings::ensure_web_constructor<Bindings::HTMLDialogElementPrototype>(realm, "HTMLDialogElement"_fly_string);
});''', 1)


def adapt_node(profile):
    anchor = 'bool Node::is_inert() const\n{\n'
    assert profile.count(anchor) == 1
    return '#include "modal_dialog.h"\n' + profile.replace(anchor, anchor + '''    if (!is_document()) {
        if (auto* modal = NativeDialogs::active_modal(document());
            modal && !is_shadow_including_inclusive_descendant_of(*modal))
            return true;
    }

''', 1)


def adapt_focus(source, extract):
    signature = 'static bool is_inert_for_focus(DOM::Node const& node)'
    original = extract(source, signature)
    return '#include "modal_dialog.h"\n' + source.replace(original, signature + '''
{
    auto* modal = NativeDialogs::active_modal(node.document());
    bool inside_modal = modal && node.is_shadow_including_inclusive_descendant_of(*modal);
    return node.find_in_shadow_including_ancestry([&](auto const& ancestor) {
        return (!inside_modal || ancestor.is_shadow_including_inclusive_descendant_of(*modal))
            && ancestor.is_inert();
    });
}''', 1)


def adapt_dialog(source):
    focus = "    // FIXME: 16. Set subject's previously focused element to the focused element."
    watcher = '''        // FIXME: dialog's computed closed-by state is not None
        return false;'''
    assert source.count(focus) == source.count(watcher) == 1
    return source.replace(focus, '''    // 16. Remember the opening focus for the upstream close algorithm.
    subject.m_previously_focused_element = subject.document().focused_area();''', 1).replace(watcher, '''        auto closed_by = dialog->attribute("closedby"_fly_string);
        if (closed_by.has_value()) {
            auto value = closed_by->bytes_as_string_view();
            if (value.equals_ignoring_ascii_case("none"sv))
                return false;
            if (value.equals_ignoring_ascii_case("closerequest"sv) || value.equals_ignoring_ascii_case("any"sv))
                return true;
        }
        return dialog->is_modal();''', 1)


def modal_selector(source):
    start = source.index('    case CSS::PseudoClass::Modal:')
    end = source.index('    case CSS::PseudoClass::PopoverOpen:', start)
    return source[start:end]
