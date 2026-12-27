# SPDX-License-Identifier: BSD-2-Clause
"""Explicit native boundary adaptations around the pinned upstream controller."""
import sys
def emit(root,base,stage,here):
 sys.path.append(str(root/'experiments/ladybird-native-layout'))
 from extend import patch
 from adapt import function
 upstream=root/'build/ladybird-native-sites/source'
 text=(upstream/'Libraries/LibWeb/HTML/Parser/HTMLParser.cpp').read_text()
 def change(old,new):
  nonlocal text
  assert text.count(old)==1,old[:100]
  text=text.replace(old,new)
 change('''        if (result == RustFfiHtmlParserRunResult::Ok)
            break;''','''        if (result == RustFfiHtmlParserRunResult::Ok)
            break;
        // The native Rust admission profile adds a recoverable result.
        if(result==RustFfiHtmlParserRunResult::Unsupported){
            if(!NativePage::failure)NativePage::fail("This HTML feature is not supported yet");
            m_stop_parsing=true;
            break;
        }''')
 change('auto is_value = token.attribute(AttributeNames::is);','''auto is_value = token.attribute(AttributeNames::is);
    if(is_value.has_value()){
        NativePage::fail("Customized built-in elements are not supported yet");
        // Finish only this admitted token. Admission denies its successor,
        // and the partial DOM is retired before executing or presenting it.
        is_value.clear();
    }''')
 change('if (local_name == HTML::TagNames::link && namespace_ == Namespace::HTML) {','if (local_name == HTML::TagNames::link && namespace_ == Namespace::HTML && is<HTMLLinkElement>(*element)) {')
 # The Rust parser/tokenizer, actual controller fields/GC edges and ordinary
 # script processing remain upstream. The native pre-token hook retains the
 # existing admission profile; creation/text calls account actual allocations.
 text=text.replace('ffi_string(', 'NativeParser::string(').replace('ffi_fly_string(', 'NativeParser::identifier(')
 change('auto document_type = html_parser.document().realm().create<DOM::DocumentType>(html_parser.document());','NativeParser::created();\n    auto document_type = html_parser.document().realm().create<DOM::DocumentType>(html_parser.document());')
 change('return reinterpret_cast<size_t>(comment.ptr());','NativeParser::created();\n    return reinterpret_cast<size_t>(comment.ptr());')
 change('return reinterpret_cast<size_t>(element.ptr());','NativeParser::created();\n    return reinterpret_cast<size_t>(element.ptr());')
 text=text.replace('auto text = parent_node.document().realm().create<DOM::Text>(parent_node.document(), data);','NativeParser::created();\n        auto text = parent_node.document().realm().create<DOM::Text>(parent_node.document(), data);')
 # The port currently represents forms as generic HTMLElements. Do not cast
 # those cells to an unprovided upstream HTMLFormElement implementation.
 change('form_element_ptr = as<HTMLFormElement>(node_from_html_parser_ffi(form_element));','form_element_ptr = as_if<HTMLFormElement>(node_from_html_parser_ffi(form_element));')
 change('void HTMLParser::configure_element_created_by_rust_parser(DOM::Element& element)\n{','void HTMLParser::configure_element_created_by_rust_parser(DOM::Element& element)\n{\n    if(!document().window()&&!m_parsing_fragment)return;')
 change('process_script_end_tag_from_rust_parser(as<HTMLScriptElement>(node_from_html_parser_ffi(script)));','''if(!document().window()&&!m_parsing_fragment)NativeParser::headless(document(),as<DOM::Element>(node_from_html_parser_ffi(script)));
            else process_script_end_tag_from_rust_parser(as<HTMLScriptElement>(node_from_html_parser_ffi(script)));
            if(!NativeParser::live(*this)){m_stop_parsing=true;printf("INLINE|PARSE|retired-before-next-token\\n");break;}
            if(NativePage::failure){m_stop_parsing=true;break;}''')
 # HTMLScriptElement's existing bounded collector owns this copy. The upstream
 # child_text_content assignment would concatenate before its admission check.
 change('script.set_string_text(script.child_text_content());','// Native bounded preparation collects the source after admission.')
 change('script.prepare_script(Badge<HTMLParser> {});','script.prepare_script(Badge<HTMLParser> {});\n    NativeParser::prepared();')
 # Speculative prefetch is optional; the native loader only performs admitted
 # resource requests. No successful substitute for a speculative parser.
 text=patch(text,'void HTMLParser::start_the_speculative_html_parser()', '// Optional speculative prefetch is disabled in the native transport profile.\n    VERIFY(!m_active_speculative_html_parser);')
 text=patch(text,'void HTMLParser::stop_the_speculative_html_parser()', 'VERIFY(!m_active_speculative_html_parser);')
 # SVG/media/templates/shadow trees are rejected by the Rust admission hook,
 # before tree construction. Keep explicit fail-closed boundaries for them.
 text=patch(text,'bool HTMLParser::process_svg_script_end_tag_from_rust_parser(', 'NativePage::fail("SVG scripts are not supported by the native profile");return true;')
 change('document().take_pending_parsing_blocking_svg_script({})->execute_pending_parser_blocking_script({});','NativePage::fail("SVG scripts are not supported by the native profile");')
 change('media_element.set_muted(true);','NativePage::fail("Media elements are not supported by the native profile");')
 text=patch(text,'extern "C" void ladybird_html_parser_handle_element_popped(', '// Real option/selectedcontent cells are not provided by this profile.\n    VERIFY(!is<HTML::HTMLOptionElement>(node_from_html_parser_ffi(element)));')
 text=patch(text,'extern "C" size_t ladybird_html_parser_template_content(', 'VERIFY_NOT_REACHED();')
 text=patch(text,'extern "C" void ladybird_html_parser_set_template_content(', 'VERIFY_NOT_REACHED();')
 text=patch(text,'extern "C" size_t ladybird_html_parser_attach_declarative_shadow_root(', 'VERIFY_NOT_REACHED();')
 (stage/'HTMLParser.cpp').write_text('#include "parser_host.h"\n#include "page_limits.h"\n#include "scripts.h"\n#include <stdio.h>\n'+text)
 (stage/'HTMLTokenizer.cpp').write_text((upstream/'Libraries/LibWeb/HTML/Parser/HTMLTokenizer.cpp').read_text())
 (stage/'FFIHelpers.cpp').write_text((upstream/'AK/FFIHelpers.cpp').read_text())
 event=(upstream/'Libraries/LibWeb/HTML/EventLoop/EventLoop.cpp').read_text()
 (stage/'Microtask.cpp').write_text('#include <LibWeb/HTML/EventLoop/EventLoop.h>\nnamespace Web::HTML {\n'+function(event,'void perform_a_microtask_checkpoint()')+'\n}\n')
 document=(root/'build/ladybird-native-sites/profile/Document.cpp').read_text()
 document=patch(document,'void Document::schedule_html_parser_end_check()', '''// NativeScripts still owns parse/load completion; real upstream parser
// pause/resume scheduling is now available while that parser is attached.
VERIFY(!m_html_parser_end_state);
if(m_parser)m_parser->schedule_resume_check();''')
 (stage/'Document.cpp').write_text(document)
 probe=(root/'build/ladybird-native-window/profile/Probe.cpp').read_text()
 marker='    printf("LIBWEB|CHECK|generated-Document-and-Node-properties\\n");'
 assert probe.count(marker)==1
 probe=probe.replace(marker,marker+'''
    {
        VERIFY(!NativeLayout::real_elements_enabled());
        auto inert=GC::make_root(Web::DOM::Document::create(realm));
        printf("PARSER|TEST|headless-inert-link-begin\\n");
        VERIFY(!NativeHTML::try_parse(*inert,"<!doctype html><html><head><link id='headless-link' rel='stylesheet' href='ignored.css'></head><body></body></html>"sv,false));
        auto link=inert->get_element_by_id("headless-link"_fly_string);
        VERIFY(link && link->local_name()=="link"_fly_string && !is<Web::HTML::HTMLLinkElement>(*link));
        VERIFY(!inert->parser());
        printf("PARSER|CHECK|headless-inert-link\\n");
    }''')
 (stage/'ParserProbe.cpp').write_text('#include <LibWeb/HTML/HTMLLinkElement.h>\n'+probe)
