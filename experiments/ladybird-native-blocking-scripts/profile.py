# SPDX-License-Identifier: BSD-2-Clause
"""Retain the real parser and script algorithms; adapt asynchronous ownership."""
import sys
def emit(root,base,stage,here):
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 text=(base/'HTMLParser.cpp').read_text()
 def change(old,new):
  nonlocal text
  assert text.count(old)==1,old[:100];text=text.replace(old,new)
 change('''void HTMLParser::run(HTMLTokenizer::StopAtInsertionPoint stop_at_insertion_point)
{
    m_stop_parsing = false;''','''void HTMLParser::run(HTMLTokenizer::StopAtInsertionPoint stop_at_insertion_point)
{
    if(m_aborted)return;
    if(!m_parsing_fragment&&!NativeParser::live(*this)){NativeParser::retire_stale(*this);return;}
    NativeParser::Scope native_scope{*this};
    if(!NativeParser::live(*this)){NativeParser::retire_stale(*this);return;}
    m_stop_parsing = false;''')
 change('''    if (m_aborted || m_stop_parsing)
        return;

    auto pending = document().pending_parsing_blocking_script();''','''    if (m_aborted || m_stop_parsing)
        return;
    if(!NativeParser::live(*this)){printf("BLOCK|STALE-RESUME-SUPPRESSED\\n");NativeParser::retire_stale(*this);return;}
    NativeParser::Scope native_scope{*this};

    auto pending = document().pending_parsing_blocking_script();''')
 text=patch(text,'static void perform_pre_progress_microtask_checkpoint()', 'NativeParser::checkpoint();')
 body=function(text,'bool HTMLParser::process_script_end_tag_from_rust_parser(')
 updated=body.replace('''    auto& vm = main_thread_event_loop().vm();
    if (!vm.has_running_execution_context())
        perform_a_microtask_checkpoint();''','''    NativeParser::checkpoint();
    if(!NativeParser::live(*this)||NativePage::failure){m_stop_parsing=true;return true;}''')
 assert updated!=body
 marker='    m_tokenizer.restore_old_insertion_point();'
 assert updated.count(marker)==1
 updated=updated.replace(marker,marker+'''
    if(!NativePage::failure)NativeParser::checkpoint();
    if(!NativeParser::live(*this)||NativePage::failure){m_stop_parsing=true;return true;}''')
 text=text.replace(body,updated)
 body=function(text,'void HTMLParser::resume_after_parser_blocking_script()')
 marker='    m_tokenizer.undefine_insertion_point();';assert body.count(marker)==1
 updated=body.replace(marker,marker+'''
    if(!NativePage::failure)NativeParser::checkpoint();
    if(!NativeParser::live(*this)){m_stop_parsing=true;return;}
    if(NativePage::failure){m_stop_parsing=true;invoke_post_parse_action();return;}''')
 text=text.replace(body,updated)
 text=patch(text,'void HTMLParser::abort()', '''// Native readiness is owned by NativeScripts. Cancellation must not fire
// old readiness handlers or leave a resumable parser/script root behind.
m_aborted=true;m_stop_parsing=true;m_parser_pause_flag=false;
m_post_parse_action=nullptr;
m_tokenizer.abort();stop_the_speculative_html_parser();
if(m_document->pending_parsing_blocking_script())m_document->take_pending_parsing_blocking_script({})->native_retire();
VERIFY(!m_document->pending_parsing_blocking_svg_script());
pop_all_open_elements();''')
 (stage/'HTMLParser.cpp').write_text(text)
 script=(root/'build/ladybird-native-inline-scripts/HTMLScriptElement.cpp').read_text()
 guard='    if(parser_document && !has_attribute(AttributeNames::async) && !has_attribute(AttributeNames::defer)){printf("SCRIPT|UNSUPPORTED|parser-blocking\\n");NativeScripts::error(*this);return;}\n'
 assert script.count(guard)==1;script=script.replace(guard,'')
 old='''        mark_as_ready(Result{move(classic)});
        execute_script();'''
 assert script.count(old)==1
 script=script.replace(old,'''        mark_as_ready(Result{move(classic)});
        if(parser_document&&parser_document->has_a_style_sheet_that_is_blocking_scripts()){
            parser_document->set_pending_parsing_blocking_script(this);
            m_ready_to_be_parser_executed=true;
        }else execute_script();''')
 (stage/'HTMLScriptElement.cpp').write_text(script)
 scripts=(root/'build/ladybird-native-inline-scripts/Scripts.cpp').read_text()
 old='unsigned admitted=0,inline_admitted=0,loads=0;'
 assert scripts.count(old)==1;scripts=scripts.replace(old,'unsigned admitted=0,inline_admitted=0,loads=0,epoch=0;')
 old='VERIFY(active(el.document()));auto session=GC::Ref{*current};'
 assert scripts.count(old)==1;scripts=scripts.replace(old,old+'auto epoch=session->epoch;')
 old='[session,done,self=GC::Ref{el}]';assert scripts.count(old)==1
 scripts=scripts.replace(old,'[session,epoch,done,self=GC::Ref{el}]')
 old='if(session->retired || !active(self->document()))';assert scripts.count(old)==1
 scripts=scripts.replace(old,'if(session->retired || session->epoch!=epoch || !active(self->document()))')
 marker=' VERIFY(active(doc)); // Preparation happens exactly once'
 assert scripts.count(marker)==1
 scripts=scripts.replace(marker,' VERIFY(active(doc));if(NativeHTML::pending(doc)){printf("BLOCK|WAITING-FOR-EOF\\n");return;} // Preparation happens exactly once')
 marker='s->retired=true;';assert scripts.count(marker)==1
 scripts=scripts.replace(marker,marker+'NativeHTML::cancel(*s->document);')
 marker='void retire(){';assert scripts.count(marker)==1
 scripts=scripts.replace(marker,'''void stop_parser(){
 if(!current)return;++current->epoch;auto doc=GC::Root<DOM::Document>{current->document};
 NativeHTML::cancel(*doc);
 for(auto const& el:current->elements)if(el)el->native_retire();
 doc->scripts_to_execute_when_parsing_has_finished().clear();
 doc->scripts_to_execute_as_soon_as_possible().clear();
 doc->scripts_to_execute_in_order_as_soon_as_possible().clear();
 current->parsed=false;
}
'''+marker)
 (stage/'Scripts.cpp').write_text('#include "parser_bridge.h"\n'+scripts)
 header=(root/'build/ladybird-native-inline-scripts/scripts.h').read_text()
 assert header.count('void retire();')==1
 (stage/'scripts.h').write_text(header.replace('void retire();','void retire();\nvoid stop_parser();'))
 # The inherited loop rooted every weakly registered document before filtering
 # retired settings. Async parser tasks can then trigger GC while all discarded
 # pages are artificially rooted. Bound the actual live working set instead.
 loop=(root/'build/ladybird-native-resources/profile/HTMLLoop.cpp').read_text()
 old='for(auto const& weak:m_documents)if(auto document=weak.ptr()){VERIFY(documents.size()<32);documents.append(*document);}'
 assert loop.count(old)==2
 new='''size_t discarded=0;
    for(auto const& weak:m_documents)if(auto document=weak.ptr()){
        if(relevant_settings_object(*document).discarded()){++discarded;continue;}
        VERIFY(documents.size()<32);documents.append(*document);
    }
    static size_t discarded_high_water;
    if(discarded>discarded_high_water){discarded_high_water=discarded;printf("BLOCK|EVENT-DOCUMENTS|active=%zu|discarded=%zu\\n",documents.size(),discarded);}'''
 (stage/'HTMLLoop.cpp').write_text(loop.replace(old,new))
 from frontend_profile import emit as frontend
 frontend(root,stage)
