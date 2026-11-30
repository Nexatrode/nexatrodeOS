# SPDX-License-Identifier: BSD-2-Clause
"""Keep the real ordered-classic executor safe across native Stop/navigation."""
def emit(base,stage):
 text=(base/'HTMLScriptElement.cpp').read_text()
 old='''                auto& scripts = m_preparation_time_document->scripts_to_execute_in_order_as_soon_as_possible();
                // 1. If scripts[0] is not el, then abort these steps.
                if (scripts[0] != this)'''
 new='''                auto document=GC::Root<DOM::Document>{m_preparation_time_document};
                auto& scripts = document->scripts_to_execute_in_order_as_soon_as_possible();
                // Stop can clear the list without retiring this document.
                if (scripts.is_empty() || scripts.first().ptr() != this)'''
 assert text.count(old)==1;text=text.replace(old,new)
 old='''                    scripts[0]->execute_script();
                    if(!NativeScripts::active(*m_preparation_time_document))return;

                    // 2. Remove scripts[0].
                    scripts.take_first();'''
 new='''                    auto executing=GC::Root<HTMLScriptElement>{scripts.first()};
                    executing->execute_script();
                    if(!NativeScripts::active(*document))return;
                    // Body/load/error callbacks may clear or replace the list.
                    // Never pop a successor that did not execute in this turn.
                    if(scripts.is_empty() || scripts.first().ptr()!=executing.ptr())return;
                    scripts.take_first();'''
 assert text.count(old)==1;text=text.replace(old,new)
 (stage/'HTMLScriptElement.cpp').write_text('#include <LibGC/Root.h>\n'+text)
