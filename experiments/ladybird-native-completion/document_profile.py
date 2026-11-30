# SPDX-License-Identifier: BSD-2-Clause
def emit(root,stage):
 import sys
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from adapt import function
 from extend import patch
 upstream=root/'build/ladybird-native-sites/source/Libraries/LibWeb/DOM/Document.cpp'
 original=upstream.read_text();text=(root/'build/ladybird-native-parser/Document.cpp').read_text()
 body=function(original,'void Document::update_readiness(')
 body=body.replace('dispatch_event(Event::create(realm(), HTML::EventNames::readystatechange));','dispatch_event(Event::create(realm(), HTML::EventNames::readystatechange));\n    if(window()&&!NativeScripts::active(*this))return;')
 body=body.replace('HTML::HTMLLinkElement::load_fallback_favicon_if_needed(*this);','// No favicon surface in the native chrome; do not issue an ambient request.')
 old=function(text,'void Document::update_readiness(');text=text.replace(old,body)
 text=patch(text,'void Document::schedule_html_parser_end_check()', '''if(m_html_parser_end_state)m_html_parser_end_state->schedule_progress_check();
if(m_parser)m_parser->schedule_resume_check();''')
 # Preserve actual loaded time/observer work. Native contexts have no container.
 body=function(original,'void Document::completely_finish_loading()')
 start=body.index('    auto container = GC::make_root(navigable->container());')
 body=body[:start]+'''    VERIFY(!navigable->container()); // Nested contexts are not admitted by this native profile.
}'''
 old=function(text,'void Document::completely_finish_loading()');text=text.replace(old,body)
 (stage/'Document.cpp').write_text('#include "scripts.h"\n'+text)
 header=(root/'build/ladybird-native-sites/source/Libraries/LibWeb/DOM/Document.h').read_text()
 marker='    void set_html_parser_end_state(GC::Ptr<HTML::HTMLParserEndState>);';assert header.count(marker)==1
 header=header.replace(marker,marker+'\n    GC::Ptr<HTML::HTMLParserEndState> native_html_parser_end_state() const { return m_html_parser_end_state; }')
 dest=stage/'LibWeb/DOM';dest.mkdir(parents=True,exist_ok=True);(dest/'Document.h').write_text(header)
