# SPDX-License-Identifier: BSD-2-Clause
"""Owned source overlays; predecessor sources and object layouts stay intact."""
import re
def replace(text,old,new):
 assert text.count(old)==1,old[:100]
 return text.replace(old,new)
def emit(root,base,stage,here):
 parser=(base/'ParserBridge.cpp').read_text()
 parser=replace(parser,'} state;','};\nstatic State* active_state=nullptr;\nstatic unsigned last_script_count;')
 parser=parser.replace('state.','state().')
 parser=re.sub(r'&state\b(?!\()', '&state()',parser)
 parser=replace(parser,'static unsigned last_script_count;','static unsigned last_script_count;\nState& state(){VERIFY(active_state);return *active_state;}')
 parser=replace(parser,'unsigned script_count(){return state().scripts;}','unsigned script_count(){return active_state?state().scripts:last_script_count;}')
 parser=replace(parser,'char const* try_parse(DOM::Document& document,StringView html,bool scripting){','char const* try_parse(DOM::Document& document,StringView html,bool scripting){\n    State local_state;TemporaryChange current{active_state,&local_state};bool retired=false;')
 parser=replace(parser,'if(turn>=16){NativePage::fail("Too many parser-blocking scripts");break;}','')
 parser=replace(parser,'auto id=rust_html_parser_take_pending_script(parser);','if(turn>=max_nodes){NativePage::fail("Too many parser script handoffs");break;}\n        auto id=rust_html_parser_take_pending_script(parser);')
 parser=replace(parser,'if(!native->native_parser_prepare())continue;','''if(native->native_parser_prepare())++state().scripts;
            if(document.window()&&!NativeScripts::active(document)){retired=true;printf("INLINE|PARSE|retired-before-next-token\\n");break;}
            continue;''')
 parser=replace(parser,'if(!state().stopped&&!NativePage::failure)','if(!retired&&!state().stopped&&!NativePage::failure)')
 parser=replace(parser,'state().document=nullptr;return NativePage::failure;','state().document=nullptr;if(!retired)last_script_count=state().scripts;return retired?nullptr:NativePage::failure;')
 (stage/'ParserBridge.cpp').write_text(parser)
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
 script=replace(script,'if(!has_attribute(AttributeNames::src)){if(!is_parser_inserted())printf("SCRIPT|UNSUPPORTED|dynamic-inline\\n");return;}', '''if(!has_attribute(AttributeNames::src)){
        if(!NativeScripts::admit_inline(*this))return;
        if(prepare_script_text().is_exception()||NativePage::failure)return;
        auto source_text_utf8=m_script_text.to_utf8_but_should_be_ported_to_utf16();
        if(source_text_utf8.bytes_as_string_view().length()>16384){NativePage::fail("Inline script exceeds the native source limit");return;}
        auto classic=ClassicScript::create(document().url().to_byte_string(),source_text_utf8,document().relevant_settings_object(),document().base_url(),m_source_line_number);
        mark_as_ready(Result{move(classic)});
        execute_script();
        return;
    }''')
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
