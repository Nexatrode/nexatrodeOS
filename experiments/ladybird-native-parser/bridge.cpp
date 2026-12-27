// SPDX-License-Identifier: BSD-2-Clause
// Admission and existing frontend entry points only. Tree construction,
// tokenizer state, script handoffs and GC edges belong to upstream HTMLParser.
#include "parser_host.h"
#include "parser_bridge.h"
#include "page_limits.h"
#include "scripts.h"
#include <AK/TemporaryChange.h>
#include <LibGC/Root.h>
#include <LibJS/Script.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/Infra/CharacterTypes.h>
#include <LibWeb/MimeSniff/MimeType.h>
#include <stdio.h>
namespace {
struct State {Web::HTML::HTMLParser* parser=nullptr;size_t nodes=1,bytes=0;unsigned scripts=0;};
State* current;
unsigned last_scripts;
State& state(){VERIFY(current);return *current;}
}
namespace NativeParser {
bool live(Web::HTML::HTMLParser& parser){return !parser.document().window()||NativeScripts::active(parser.document());}
void created(){VERIFY(state().nodes<512);++state().nodes;}
void prepared(){++state().scripts;}
AK::String string(u8 const* p,size_t n){
 if((n&&!p)||!PageLimits::admit_text(state().bytes,n)){NativePage::fail("HTML text exceeds the native page limit");return {};}
 state().bytes+=n;return MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));
}
AK::FlyString identifier(u8 const* p,size_t n){
 auto value=string(p,n);
 // Finish an admitted token with a valid name, then reject its successor.
 if(n&&value.is_empty())value=MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));
 return AK::FlyString(value);
}
void headless(Web::DOM::Document& document,Web::DOM::Element& script){
 using namespace Web;
 auto type=script.attribute("type"_fly_string).value_or("text/javascript"_string);
 type=MUST(type.trim(Infra::ASCII_WHITESPACE));if(type.is_empty())type="text/javascript"_string;
 if(!MimeSniff::is_javascript_mime_type_essence_match(type)||script.has_attribute("src"_fly_string))return;
 ++state().scripts;auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);
 if(parsed.is_error()){printf("SITE|SCRIPT-ERROR|syntax\n");return;}
 auto record=parsed.release_value();AK::TemporaryChange active{document.vm().running_execution_context().script_or_module,JS::ScriptOrModule{record}};
 if(document.vm().run(*record).is_error())printf("SITE|SCRIPT-ERROR|exception\n");
}
}
extern "C" bool ladybird_html_parser_admit_token(void* parser,size_t depth,size_t formatting,unsigned unsupported,size_t attrs){
 VERIFY(state().parser==parser);
 if(!NativePage::failure&&!PageLimits::admit(state().nodes,state().bytes,depth,formatting,unsupported,attrs))NativePage::fail(unsupported?"This HTML feature is not supported yet":"HTML exceeds the native page limit");
 return !NativePage::failure;
}
namespace NativeHTML {
unsigned script_count(){return current?current->scripts:last_scripts;}
char const* try_parse(Web::DOM::Document& document,StringView html,bool scripting){
 using namespace Web;
 NativePage::clear();if(html.length()>PageLimits::bytes){NativePage::fail("HTML exceeds the native page limit");return NativePage::failure;}
 VERIFY(!document.has_children());document.set_document_type(DOM::Document::Type::HTML);document.set_content_type("text/html"_string);
 State local;AK::TemporaryChange active{current,&local};
 // The frontend's legacy Boolean described the direct tokenizer host. An
 // active native Window executes JavaScript, so its parser must agree.
 auto mode=NativeScripts::active(document)||scripting?HTML::ParserScriptingMode::Normal:HTML::ParserScriptingMode::Disabled;
 auto parser=GC::Root<HTML::HTMLParser>{HTML::HTMLParser::create_for_decoded_string(document,html,mode,"UTF-8"sv)};
 state().parser=parser.ptr();VERIFY(document.parser().ptr()==parser.ptr());
 printf("PARSER|UPSTREAM|attached\n");parser->run();
 bool retired=!NativeParser::live(*parser);
 if(!retired&&!parser->stopped()&&!NativePage::failure)NativePage::fail("HTML parsing did not finish");
 parser->pop_all_open_elements();document.detach_parser();
 VERIFY(!document.parser());if(!retired)last_scripts=state().scripts;
 printf("PARSER|UPSTREAM|detached|retired=%u\n",retired);
 return retired?nullptr:NativePage::failure;
}
void parse(Web::DOM::Document& document,StringView html,bool scripting){VERIFY(!try_parse(document,html,scripting));}
}
