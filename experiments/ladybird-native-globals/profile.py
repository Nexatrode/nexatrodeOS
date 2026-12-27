# SPDX-License-Identifier: BSD-2-Clause
"""Enter the active Window realm before executing the upstream parser's inline script."""
def emit(source,target):
 text=source.read_text()
 anchor='    auto parsed = JS::Script::parse(source, document.realm(), "native-inline.js"sv);'
 assert text.count(anchor)==1
 text='#include <AK/Optional.h>\n'+text
 text=text.replace(anchor,'''    // VM::run instantiates function declarations before the Script context is
    // pushed. Enter this Window's settings first so declarations capture its
    // document global environment rather than the bootstrap realm.
    Optional<Web::HTML::TemporaryExecutionContext> context;
    if (document.window())
        context.emplace(document.realm(), Web::HTML::TemporaryExecutionContext::CallbacksEnabled::Yes);
'''+anchor)
 target.write_text(text)
