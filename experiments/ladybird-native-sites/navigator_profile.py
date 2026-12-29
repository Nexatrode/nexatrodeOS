# SPDX-License-Identifier: BSD-2-Clause
"""Select the upstream Navigator operations supported by the native browser."""

import re


def window_with_navigator(profile, upstream, extract):
    signature = 'GC::Ref<Navigator> Window::navigator()'
    profile = profile.replace(extract(profile, signature), extract(upstream, signature), 1)
    include = '#include <LibWeb/Bindings/Window.h>'
    installer = 'Bindings::WindowGlobalMixin::initialize(realm,*this);'
    if profile.count(include) != 1 or profile.count(installer) != 1:
        raise RuntimeError('native Window initialization changed')
    profile = profile.replace(include, include + '\n#include <LibWeb/Bindings/Navigator.h>', 1)
    return profile.replace(installer, installer + '''
define_intrinsic_accessor("Navigator"_utf16_fly_string, JS::Attribute::Configurable, [](auto& realm) -> JS::Value {
    return &Bindings::ensure_web_constructor<Bindings::NavigatorPrototype>(realm, "Navigator"_fly_string);
});''', 1)


def prepare(stage, extract):
    source = stage / 'source/Libraries/LibWeb/HTML'
    navigator = (source / 'Navigator.cpp').read_text()
    methods = [extract(navigator, signature) for signature in (
        'GC::Ref<Navigator> Navigator::create(',
        'Navigator::Navigator(',
        'void Navigator::initialize(',
        'void Navigator::visit_edges(',
    )]
    for index, statement in ((2, 'NavigatorGamepadPartial::check_for_connected_gamepads();'),
                             (3, 'NavigatorGamepadPartial::visit_edges(visitor);')):
        line = f'    {statement}\n'
        if methods[index].count(line) != 1:
            raise RuntimeError('upstream Navigator lifecycle changed')
        methods[index] = methods[index].replace(line, '')

    output = stage / 'profile/NativeNavigator.cpp'
    headers = navigator[:navigator.index('namespace Web::HTML {')]
    output.write_text(headers + 'namespace Web::HTML {\n\nGC_DEFINE_ALLOCATOR(Navigator);\n\n'
                      + '\n\n'.join(methods) + '\n\nNavigator::~Navigator() = default;\n\n}\n')

    identity = stage / 'profile/NativeNavigatorID.cpp'
    identity.write_text((source / 'NavigatorID.cpp').read_text().replace(
        '<LibWeb/Loader/UserAgent.h>', '<LibWeb/Loader/NavigatorCompatibilityMode.h>', 1))
    return output, identity


def intrinsic(stage):
    generated = (stage / 'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
    factory, = re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor'
                          r'<NavigatorPrototype>\(JS::Realm& realm\)\n\{.*?^\}', generated, re.M | re.S)
    output = stage / 'profile/NativeNavigatorIntrinsic.cpp'
    output.write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'
                      '#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/Navigator.h>\n'
                      'namespace Web::Bindings {\n' + factory + '\n}\n')
    return output
