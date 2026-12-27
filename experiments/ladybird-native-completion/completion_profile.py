# SPDX-License-Identifier: BSD-2-Clause
"""Restore real EndState with native cancellation and callback lifetime guards."""
def emit(root,base,stage):
 text=(base/'HTMLParser.cpp').read_text()
 def change(old,new,count=1):
  nonlocal text
  assert text.count(old)==count,old[:100];text=text.replace(old,new)
 live='!m_native_cancelled&&NativeScripts::active(*m_document)&&m_document->is_fully_active()'
 change('document->update_readiness(HTML::DocumentReadyState::Interactive);','''document->update_readiness(HTML::DocumentReadyState::Interactive);
    if(document->window()){
        if(!NativeScripts::active(*document))return;
        // A readiness callback can synchronously Stop and start completion for
        // the partial document. Do not overwrite that state or use its retired parser.
        if(document->native_html_parser_end_state()||document->is_completely_loaded())return;
        if(parser&&(parser->aborted()||document->parser().ptr()!=parser.ptr()))return;
    }''')
 change('''    if (!m_document->is_fully_active()) {
        complete();
        return;
    }''',f'''    if(!({live})){{native_cancel();return;}}''')
 change('''            auto& first_script = *m_document->scripts_to_execute_when_parsing_has_finished().first();''','''            auto first_script=GC::Root<HTMLScriptElement>{m_document->scripts_to_execute_when_parsing_has_finished().first()};''')
 change('first_script.is_ready_to_be_parser_executed()','first_script->is_ready_to_be_parser_executed()')
 change('first_script.execute_script();',f'''first_script->execute_script();
            // The native bootstrap host context is not executing JavaScript.
            // Drain jobs at this real script boundary before starting DCL or
            // another deferred classic, while preserving genuine nested JS.
            perform_pre_progress_microtask_checkpoint();
            if(!({live})){{native_cancel();return;}}''')
 change('''            (void)m_document->scripts_to_execute_when_parsing_has_finished().take_first();''','''            auto& queue=m_document->scripts_to_execute_when_parsing_has_finished();
            if(!queue.is_empty()&&queue.first().ptr()==first_script.ptr())(void)queue.take_first();''')
 # A canceled state can still have one traced deferred check queued.
 change('''    if (m_phase == Phase::Completed)
        return;''','''    if (m_native_cancelled || m_phase == Phase::Completed)
        return;''')
 change('''    auto indicated_part = m_document->determine_the_indicated_part();
    if (indicated_part.has<DOM::Element*>() && indicated_part.get<DOM::Element*>() != nullptr) {
        m_document->scroll_to_the_fragment();
    }''',f'''    if(!({live})){{native_cancel();return;}}
    // The native viewport has no upstream paintable scroll tree yet.
    // Reject fragment navigation explicitly instead of pretending to scroll.
    if(m_document->url().fragment().has_value()&&!m_document->url().fragment()->is_empty()){{
        NativePage::fail("Fragment navigation is not supported by the native profile");native_cancel();return;
    }}''')
 change('''[document = m_document] {
        // 1. Set the Document's load timing info's DOM content loaded event start time''','''[document = m_document, state=GC::Ref{*this}] {
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;
        // 1. Set the Document's load timing info's DOM content loaded event start time''')
 change('''        document->dispatch_event(content_loaded_event);''','''        document->dispatch_event(content_loaded_event);
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;''')
 change('''void HTMLParserEndState::complete()
{
    m_phase''',f'''void HTMLParserEndState::complete()
{{
    if(!({live})){{native_cancel();return;}}
    m_phase''')
 change('''    m_document->set_html_parser_end_state(nullptr);''','''    // Keep the cancellation handle until the queued final task has finished.''')
 change('''    m_phase = Phase::Completed;
    m_timeout->stop();''','''    m_phase = Phase::Completed;
    // Keep the timeout alive until the queued load task has rechecked delayers.''')
 change('''[document = m_document, parser = m_parser] {
        // 1. Update''','''[document = m_document, parser = m_parser, state=GC::Ref{*this}] {
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;
        // DOMContentLoaded and its Promise jobs may have created more work
        // since this task was queued. Re-enter the existing upstream phases;
        // DOMContentLoaded is already queued/fired and must not be repeated.
        if(!document->scripts_to_execute_as_soon_as_possible().is_empty()
            ||!document->scripts_to_execute_in_order_as_soon_as_possible().is_empty()
            ||document->anything_is_delaying_the_load_event()){
            state->m_phase=Phase::WaitingForASAPScripts;state->schedule_progress_check();return;
        }
        state->m_timeout->stop();
        // 1. Update''')
 change('''        // 1. Update the current document readiness to "complete".
        document->update_readiness(HTML::DocumentReadyState::Complete);''','''        // 1. Update the current document readiness to "complete".
        document->update_readiness(HTML::DocumentReadyState::Complete);
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;''')
 change('''        if (parser)
            document->detach_parser();''','''        if(parser){document->detach_parser();printf("PARSER|UPSTREAM|detached|retired=0\\n");}''')
 change('''        window.dispatch_event(DOM::Event::create(document->realm(), HTML::EventNames::load));''','''        window.dispatch_event(DOM::Event::create(document->realm(), HTML::EventNames::load));
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;''')
 change('''        window.fire_a_page_transition_event(HTML::EventNames::pageshow, false);''','''        window.fire_a_page_transition_event(HTML::EventNames::pageshow, false);
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;''')
 change('''        document->completely_finish_loading();''','''        document->completely_finish_loading();
        if(state->m_native_cancelled||!NativeScripts::active(*document))return;
        if(document->native_html_parser_end_state().ptr()==state.ptr())document->set_html_parser_end_state(nullptr);
        printf("COMPLETE|DONE|showing=%u|loaded=%u\\n",document->page_showing(),document->is_completely_loaded());''')
 marker='void HTMLParserEndState::schedule_progress_check()'
 assert text.count(marker)==1
 text=text.replace(marker,'''void HTMLParserEndState::native_cancel(){
 if(m_native_cancelled)return;m_native_cancelled=true;m_phase=Phase::Completed;m_timeout->stop();
 if(m_document->native_html_parser_end_state().ptr()==this)m_document->set_html_parser_end_state(nullptr);
 if(m_parser&&m_document->parser().ptr()==m_parser.ptr()){
  if(!m_parser->aborted())m_parser->abort();m_document->detach_parser();
 }
 printf("COMPLETE|CANCELED|timer-stopped\\n");
}
'''+marker)
 (stage/'HTMLParser.cpp').write_text(text)
 header=(root/'build/ladybird-native-sites/source/Libraries/LibWeb/HTML/Parser/HTMLParser.h').read_text()
 accessor='    bool is_parsing_fragment() const { return m_parsing_fragment; }\n'
 if accessor not in header:
  marker='    bool is_script_created() const { return m_script_created; }\n'
  assert header.count(marker)==1
  header=header.replace(marker,marker+accessor)
 old='''    void schedule_progress_check();

private:''';assert header.count(old)==1
 header=header.replace(old,'''    void schedule_progress_check();
    void native_cancel();

private:''')
 old='    bool m_check_pending { false };';assert header.count(old)==1
 header=header.replace(old,old+'\n    bool m_native_cancelled { false };')
 dest=stage/'LibWeb/HTML/Parser';dest.mkdir(parents=True,exist_ok=True);(dest/'HTMLParser.h').write_text(header)
