# SPDX-License-Identifier: BSD-2-Clause
"""Only native Window entry gains the required upstream execution context."""
def emit(source,target):
 text=source.read_text()
 anchor='document.vm().heap().collect_garbage();auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);'
 assert text.count(anchor)==1
 text='#include <AK/TemporaryChange.h>\n#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>\n'+text
 text=text.replace(anchor,'''document.vm().heap().collect_garbage();
        // VM::run instantiates declarations before pushing the Script context.
        // Enter this Window's settings first, so declared functions get its realm.
        Optional<HTML::TemporaryExecutionContext> context;
        if(document.window())context.emplace(document.realm(),HTML::TemporaryExecutionContext::CallbacksEnabled::Yes);
        auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);''')
 old='auto inline_result=document.vm().run(*parsed.release_value());'
 assert text.count(old)==1
 text=text.replace(old,'''auto record=parsed.release_value();
        TemporaryChange active_script{document.vm().running_execution_context().script_or_module,JS::ScriptOrModule{record}};
        auto inline_result=document.vm().run(*record);''')
 target.write_text(text)
