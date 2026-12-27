# SPDX-License-Identifier: BSD-2-Clause
"""Owned source overlays; predecessor sources and object layouts stay intact."""
import re
def replace(text,old,new):
 assert text.count(old)==1,old[:100]
 return text.replace(old,new)
def require_parser_provider(base):
 parser_path=base/'ParserBoundary.cpp'
 assert parser_path.is_file(),'current upstream ParserBoundary source is required'
 parser=parser_path.read_text()
 for contract in ('struct ParserState','StateScope state_scope(local);','parser->run();','NativeParser::live(*parser)','Optional<Web::HTML::TemporaryExecutionContext> context;'):
  assert contract in parser,contract
 return parser
def emit(root,base,stage,here):
 # The current upstream HTMLParser already owns reentrant parser state,
 # script handoffs and navigation retirement. Keep the globals-stage boundary
 # intact instead of reviving the obsolete standalone ParserBridge adapter.
 require_parser_provider(base)
 script=(root/'build/ladybird-native-sites/profile/HTMLScriptElement.cpp').read_text()
 script=replace(script,'m_script_text=child_text_content();return {};','''m_script_text={};Vector<char16_t> units;
for(auto* child=first_child();child;child=child->next_sibling()){
 auto* text=as_if<DOM::Text>(child);if(!text)continue;auto const& value=text->data();
 if(value.length_in_code_units()>16384-units.size()){
  printf("INLINE|PREPARATION-REJECTED|copied=%zu|incoming=%zu\\n",units.size(),value.length_in_code_units());
  NativePage::fail("Inline script exceeds the native source limit");return {};
 }
 for(size_t i=0;i<value.length_in_code_units();++i)units.append(value.code_unit_at(i));
}
m_script_text=Utf16String::from_utf16({units.data(),units.size()});
printf("INLINE|PREPARATION|units=%zu\\n",m_script_text.length_in_code_units());return {};''')
 script=replace(script,'''    if (prepare_script_text().is_exception())
        return;''','''    // Test source presence without concatenation; connected/type/admission
    // checks run before the bounded preparation copy below.
    bool has_source_text=false;
    for(auto* child=first_child();child;child=child->next_sibling())
        if(auto* text=as_if<DOM::Text>(child);text&&!text->data().is_empty()){has_source_text=true;break;}''')
 script=replace(script,'''    auto source_text = m_script_text;
    auto source_text_utf8 = source_text.to_utf8_but_should_be_ported_to_utf16();''','')
 script=replace(script,'source_text.is_empty()','!has_source_text')
 old_inline='''    if (!has_attribute(AttributeNames::src)) {
        // Let upstream prepare_script_text, CSP, currentScript, and inline
        // ClassicScript execution handle parser-inserted classic scripts.
        // Dynamic inline execution remains outside this profile.
        if (!is_parser_inserted()) {
            printf("SCRIPT|UNSUPPORTED|dynamic-inline\\n");
            return;
        }
        if (!NativeScripts::admit(*this)) {
            NativeScripts::error(*this);
            return;
        }
    }
'''
 new_inline='''    if (!has_attribute(AttributeNames::src)) {
        if (!NativeScripts::admit_inline(*this))
            return;
        if (prepare_script_text().is_exception() || NativePage::failure)
            return;
        auto inline_source = m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if (inline_source.bytes_as_string_view().length() > 16384) {
            NativePage::fail("Inline script exceeds the native source limit");
            return;
        }
        auto classic = ClassicScript::create(document().url().to_byte_string(), inline_source, document().relevant_settings_object(), document().base_url(), m_source_line_number);
        mark_as_ready(Result { move(classic) });
        if (!is_parser_inserted()) {
            execute_script();
            return;
        }
    }
'''
 script=replace(script,old_inline,new_inline)
 script=replace(script,'if(!NativeScripts::admit(*this)){NativeScripts::error(*this);return;}','if(has_attribute(AttributeNames::src)&&!NativeScripts::admit(*this)){NativeScripts::error(*this);return;}')
 old_inline_result='''    // Restore upstream inline classic-script preparation in the bounded native profile.
    if (!has_attribute(HTML::AttributeNames::src) && m_script_type == ScriptType::Classic) {
        auto base_url = document().base_url();
        auto script = ClassicScript::create(m_document->url().to_byte_string(), source_text_utf8, settings_object, base_url, m_source_line_number);
        mark_as_ready(Result(move(script)));
    }
'''
 script=replace(script,old_inline_result,'')
 # Native parser disposition remains backed by the actual preparation fields.
 # No separate JS evaluator remains for real HTMLScriptElement instances.
 (stage/'HTMLScriptElement.cpp').write_text('#include "page_limits.h"\n#include <AK/Vector.h>\n#include <LibWeb/DOM/Text.h>\n'+script)
 scripts=(root/'experiments/ladybird-native-images/scripts.cpp').read_text()
 scripts=replace(scripts,'unsigned admitted=0,loads=0;','unsigned admitted=0,inline_admitted=0,loads=0;')
 marker='bool admit(HTML::HTMLScriptElement& el){'
 scripts=replace(scripts,marker,'''bool admit_inline(HTML::HTMLScriptElement& el){
 if(!active(el.document()) || NativePage::failure)return false;
 if(current->inline_admitted==16){NativePage::fail("Too many inline scripts in this document");return false;}
 ++current->inline_admitted;current->elements.append(GC::Weak<HTML::HTMLScriptElement>(el));return true;
}
'''+marker)
 (stage/'Scripts.cpp').write_text('#include "page_limits.h"\n'+scripts)
 header=(root/'experiments/ladybird-native-scripts/scripts.h').read_text()
 header=replace(header,'bool admit(Web::HTML::HTMLScriptElement&);','bool admit(Web::HTML::HTMLScriptElement&);\nbool admit_inline(Web::HTML::HTMLScriptElement&);')
 (stage/'scripts.h').write_text(header)
 classic=(root/'build/ladybird-native-sites/profile/ClassicScript.cpp').read_text()
 classic=replace(classic,'if (evaluation_status.is_abrupt()) {','if (evaluation_status.is_abrupt()) {\n        printf("SITE|SCRIPT-ERROR|%s\\n",error_to_rethrow().is_null()?"exception":"syntax");')
 # The pinned VM creates global function declarations before its Script frame
 # is pushed. Supply the real record while it does so, then restore the host.
 classic=replace(classic,'evaluation_status = vm().run(*m_script_record, lexical_environment_override);','''TemporaryChange active_script{settings.realm_execution_context().script_or_module,JS::ScriptOrModule{GC::Ref{*m_script_record}}};
        evaluation_status = vm().run(*m_script_record, lexical_environment_override);''')
 (stage/'ClassicScript.cpp').write_text('#include <AK/TemporaryChange.h>\n#include <stdio.h>\n'+classic)
 painter=(root/'experiments/ladybird-native-selection/painter.cpp').read_text()
 painter=replace(painter,'static void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);','static void install_inline_parser_navigation_probe(Web::DOM::Document&);\nstatic void load_page(unsigned,bool,NavKind=NavKind::Replace,int=-1);')
 painter=replace(painter,'NativeScripts::begin(doc);if(auto error=NativeHTML::try_parse(doc,html,false)){show_page_error(url,error);return;}','''NativeScripts::begin(doc);install_inline_parser_navigation_probe(doc);auto parse_error=NativeHTML::try_parse(doc,html,false);
 if(!NativeScripts::active(doc))return;
 if(parse_error){show_page_error(url,parse_error);return;}''')
 painter=replace(painter,'NativeHTML::parse(doc,StringView{html,__builtin_strlen(html)},false);','NativeHTML::parse(doc,StringView{html,__builtin_strlen(html)},false);if(!NativeScripts::active(doc))return;')
 painter=replace(painter,'auto leaving=scroll_y;install_https(html.release_value(),final);','auto leaving=scroll_y;install_https(html.release_value(),final);if(request!=navigation_request)return;')
 painter=replace(painter,'#include "editing_callback_probe.inc"','#include "editing_callback_probe.inc"\n#include "navigation_probe.inc"')
 painter=replace(painter,'if(b && a==60 && (flags&4)){arm_editing_callback_probe();return;}','if(b && a==62 && (flags&4)){inline_parser_navigation_armed=true;printf("INLINE|PARSE-NAVIGATION-PROBE|armed\\n");return;}\n if(b && a==61 && (flags&4)){arm_inline_navigation_probe();return;}\n if(b && a==60 && (flags&4)){arm_editing_callback_probe();return;}')
 painter=replace(painter,'NativePaint::check_editing_callback_probe();native_browser_pump();','NativePaint::check_editing_callback_probe();NativePaint::check_inline_navigation_probe();native_browser_pump();')
 painter=replace(painter,'if(NativePaint::rendered_capture_count!=NativePaint::capture_count)NativePaint::render(101,NativePaint::scroll_y);','if(NativePaint::rendered_capture_count!=NativePaint::capture_count)NativePaint::render(101,NativePaint::scroll_y);\n NativePaint::check_inline_navigation_probe();')
 painter=replace(painter,'doc.realm().global_object().define_direct_property("__httpsCheck"_utf16_fly_string,check,0);','doc.realm().global_object().define_direct_property("__httpsCheck"_utf16_fly_string,check,0);\n NativeInlineTests::install(doc);')
 (stage/'painter.cpp').write_text('#include "script_probe.h"\n'+painter)
