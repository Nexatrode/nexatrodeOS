// SPDX-License-Identifier: BSD-2-Clause
// The upstream parser owns tokenization and script scheduling. Native sessions
// retain admission counters and completion ownership across asynchronous waits.
#include "parser_host.h"
#include "parser_bridge.h"
#include "css_limits.h"
#include "page_limits.h"
#include "scripts.h"
#include <AK/HashMap.h>
#include <AK/Vector.h>
#include <AK/TemporaryChange.h>
#include <LibJS/Script.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/Parser/HTMLParser.h>
#include <LibWeb/HTML/Window.h>
#include <LibWeb/Infra/CharacterTypes.h>
#include <LibWeb/MimeSniff/MimeType.h>
#include <stdio.h>
namespace {
using namespace Web;
class State final:public JS::Cell {
 GC_CELL(State,JS::Cell);GC_DECLARE_ALLOCATOR(State);
public:
 explicit State(DOM::Document& d):document(&d){}
 GC::Ptr<DOM::Document> document;
 GC::Ptr<HTML::HTMLParser> parser;
 size_t nodes=1,bytes=0,inline_css_bytes=0;
 size_t inline_script_bytes = 0;
 HashMap<GC::Ref<HTML::HTMLScriptElement>, size_t> script_bytes_by_element;
 unsigned scripts=0;
 bool terminal=false;
 Function<void(char const*)> completion;
private:
 void visit_edges(Visitor& v)override{
  Base::visit_edges(v);v.visit(document);v.visit(parser);
  for (auto const& entry : script_bytes_by_element)
   v.visit(entry.key);
 }
};
GC_DEFINE_ALLOCATOR(State);
Vector<GC::Root<State>> sessions;
State* current;
unsigned last_scripts;
State& state(){VERIFY(current);return *current;}
GC::Root<State> find(DOM::Document const& doc){for(auto const& s:sessions)if(s->document.ptr()==&doc)return s;return {};}
void remove(State& value){sessions.remove_all_matching([&](auto const& s){return s.ptr()==&value;});}
}
namespace NativeParser {
using namespace Web;
Scope::Scope(Web::HTML::HTMLParser& parser):m_previous(current){
 if(parser.is_parsing_fragment()){
  auto fragment=parser.heap().allocate<State>(parser.document());fragment->parser=&parser;
  m_owner=GC::Root<JS::Cell>{*fragment};current=fragment.ptr();return;
 }
 auto owner=find(parser.document());VERIFY(owner&&!owner->terminal&&owner->parser.ptr()==&parser);
 m_owner=GC::Root<JS::Cell>{*owner};current=owner.ptr();
}
Scope::~Scope(){current=static_cast<State*>(m_previous);}
bool live(Web::HTML::HTMLParser& parser){
 auto& document=parser.document();auto owner=find(document);
 auto script_session_active=!document.window()||NativeScripts::active(document);
 auto is_live=owner&&!owner->terminal&&owner->parser.ptr()==&parser&&script_session_active;
 if(!is_live)printf("PARSER|LIVE-REJECT|owner=%u|terminal=%u|same-parser=%u|window=%u|script-session=%u|url=%s\n",owner?1u:0u,owner&&owner->terminal?1u:0u,owner&&owner->parser.ptr()==&parser?1u:0u,document.window()?1u:0u,script_session_active?1u:0u,document.url().serialize().to_byte_string().characters());
 return is_live;
}
void retire_stale(Web::HTML::HTMLParser& parser){
 auto document=GC::Root<Web::DOM::Document>{parser.document()};
 auto owner=find(*document);
 if(owner&&owner->parser.ptr()==&parser&&!owner->terminal){NativeHTML::cancel(*document);return;}
 parser.abort();
 if(document->parser().ptr()==&parser)document->detach_parser();
}
void created(){VERIFY(state().nodes<PageLimits::nodes);++state().nodes;}
void prepared(){++state().scripts;}
AK::String string(u8 const* p,size_t n){
 if((n&&!p)||!PageLimits::admit_text(state().bytes,n)){
  NativePage::fail("HTML text exceeds the native page limit");
  // Do not abort from this Rust-to-C++ callback. The next token-admission
  // boundary observes NativePage::failure and stops the upstream parser safely.
  return {};
 }
 state().bytes+=n;return MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));
}
AK::String attribute_value(AK::FlyString const& name, u8 const* source, size_t size)
{
 // Keep the existing bound for inline declarations and other attributes
 // that can directly supply rendered content. Custom element properties
 // and data attributes can carry structured data instead of text runs.
 if (name != "props"_fly_string && !name.bytes_as_string_view().starts_with("data-"sv))
  return string(source, size);
 auto& parser = state();
 if ((size && !source) || !PageLimits::admits_attribute_value(parser.bytes, size)) {
  NativePage::fail("HTML attribute value exceeds the native page limit");
  return {};
 }
 parser.bytes += size;
 return MUST(AK::String::from_utf8({ reinterpret_cast<char const*>(source), size }));
}
AK::String stylesheet_text(u8 const* p,size_t n){
 auto& parser=state();
 if(!NativeCSSLimits::admits_inline_stylesheet_text(parser.inline_css_bytes,n)){
  NativePage::fail("Inline CSS exceeds the native page limit");
  return {};
 }
 if((n&&!p)||parser.bytes>PageLimits::bytes||n>PageLimits::bytes-parser.bytes){
  NativePage::fail("HTML text exceeds the native page limit");
  return {};
 }
 parser.inline_css_bytes+=n;
 parser.bytes+=n;
 return MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));
}
AK::String inline_script_text(Web::HTML::HTMLScriptElement& element, u8 const* source, size_t size)
{
 auto& parser = state();
 auto key = GC::Ref { element };
 auto element_bytes = parser.script_bytes_by_element.get(key).value_or(0);
 if (!PageLimits::admits_inline_script_text(element_bytes, parser.inline_script_bytes, size)) {
  NativePage::fail("Inline script exceeds the native page limit");
  return {};
 }
 if ((size && !source) || parser.bytes > PageLimits::bytes || size > PageLimits::bytes - parser.bytes) {
  NativePage::fail("HTML text exceeds the native page limit");
  return {};
 }
 parser.script_bytes_by_element.set(key, element_bytes + size);
 parser.inline_script_bytes += size;
 parser.bytes += size;
 return MUST(AK::String::from_utf8({ reinterpret_cast<char const*>(source), size }));
}
AK::FlyString identifier(u8 const* p,size_t n){
 auto value=string(p,n);if(n&&value.is_empty())value=MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));return AK::FlyString(value);
}
void checkpoint(){
 auto& loop=Web::HTML::main_thread_event_loop();if(loop.microtask_queue_empty())return;
 auto& vm=loop.vm();bool executing=false;
 // The bootstrap realm has a host context, but no executing JS function or
 // ScriptOrModule. Genuine nested page execution must not be interrupted.
 vm.for_each_execution_context_top_to_bottom([&](auto const& context){
  if(context.function||!context.script_or_module.template has<Empty>())executing=true;
  return !executing;
 });
 if(executing)return;
 vm.save_execution_context_stack();vm.clear_execution_context_stack();
 loop.perform_a_microtask_checkpoint();vm.restore_execution_context_stack();
}
void headless(Web::DOM::Document& document,Web::DOM::Element& script){
 auto type=script.attribute("type"_fly_string).value_or("text/javascript"_string);
 type=MUST(type.trim(Infra::ASCII_WHITESPACE));if(type.is_empty())type="text/javascript"_string;
 if(!MimeSniff::is_javascript_mime_type_essence_match(type)||script.has_attribute("src"_fly_string))return;
 ++state().scripts;auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
 auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);
 if(parsed.is_error()){printf("SITE|SCRIPT-ERROR|syntax\n");return;}
 auto record=parsed.release_value();AK::TemporaryChange active{document.vm().running_execution_context().script_or_module,JS::ScriptOrModule{record}};
 if(document.vm().run(*record).is_error())printf("SITE|SCRIPT-ERROR|exception\n");
}
void finish(Web::HTML::HTMLParser& parser){
 auto s=find(parser.document());if(!s||s->terminal)return;
 if(!live(parser)){NativeHTML::cancel(parser.document());return;}
 auto doc=GC::Root<DOM::Document>{s->document};auto error=NativePage::failure;last_scripts=s->scripts;
 parser.set_post_parse_action({});
 if(error){
  s->terminal=true;parser.abort();parser.pop_all_open_elements();
  if(doc->parser().ptr()==&parser)doc->detach_parser();
 }else{
  // The native host installs a bounded parse callback, so it must explicitly
  // hand EOF to Ladybird's end algorithm. This creates HTMLParserEndState;
  // keep the parser attached until that state finishes loading.
  Scope native_scope{parser};
  printf("PARSER|THE-END|enter\n");
  HTML::HTMLParser::the_end(*doc,&parser);
  printf("PARSER|THE-END|returned\n");
  if(!live(parser)){NativeHTML::cancel(*doc);return;}
  s->terminal=true;
 }
 auto done=move(s->completion);remove(*s);
 if(error)printf("PARSER|UPSTREAM|error|detached\n");else printf("PARSER|UPSTREAM|eof|retained-until-load\n");
 printf("BLOCK|EOF|nodes=%zu|bytes=%zu|scripts=%u|sessions=%zu\n",s->nodes,s->bytes,s->scripts,sessions.size());
 if (s->inline_script_bytes)
  printf("PARSER|INLINE-SCRIPTS|elements=%zu|bytes=%zu\n", s->script_bytes_by_element.size(), s->inline_script_bytes);
 auto scripts_active=NativeScripts::active(*doc);
 printf("PARSER|FINISH-CALLBACK|registered=%u|active=%u|error=%u\n",done?1u:0u,scripts_active?1u:0u,error?1u:0u);
 if(!error&&done&&scripts_active){printf("PARSER|SCRIPTS-FINISHED|enter\n");NativeScripts::parser_finished(*doc);printf("PARSER|SCRIPTS-FINISHED|return\n");}
 if(done)done(error);
 printf("PARSER|FINISH|returned\n");
}
}
extern "C" bool ladybird_html_parser_admit_token(void* parser,size_t depth,size_t formatting,unsigned unsupported,size_t attrs){
 VERIFY(state().parser.ptr()==parser);
 if(!NativePage::failure&&!PageLimits::admit(state().nodes,state().bytes,depth,formatting,unsupported,attrs)){
  printf("PARSER|LIMIT|nodes=%zu|bytes=%zu|depth=%zu|formatting=%zu|unsupported=%u|attributes=%zu\n",state().nodes,state().bytes,depth,formatting,unsupported,attrs);
  NativePage::fail(unsupported?"This HTML feature is not supported yet":"HTML exceeds the native page limit");
 }
 return !NativePage::failure;
}
namespace NativeHTML {
unsigned script_count(){return current?current->scripts:last_scripts;}
bool pending(Web::DOM::Document const& doc){auto s=find(doc);return s&&!s->terminal;}
bool pending(){return !sessions.is_empty();}
void after_parse(Web::DOM::Document& doc,Function<void(char const*)> done){
 auto s=find(doc);if(!s){printf("PARSER|AFTER-PARSE|owner=0\n");auto root=GC::Root<Web::DOM::Document>{doc};done(nullptr);return;}
 printf("PARSER|AFTER-PARSE|owner=1|terminal=%u\n",s->terminal?1u:0u);
 VERIFY(!s->terminal&&!s->completion);s->completion=move(done);
}
void cancel(Web::DOM::Document& doc){
 auto s=find(doc);if(!s||s->terminal)return;
 s->terminal=true;s->completion=nullptr;
 // A synchronous ready-state listener can replace a document while the end
 // algorithm is being attached. Drop its progress owner with the parser.
 doc.set_html_parser_end_state(nullptr);
 if(s->parser){s->parser->set_post_parse_action({});s->parser->abort();}
 if(doc.parser().ptr()==s->parser.ptr())doc.detach_parser();remove(*s);
 printf("PARSER|UPSTREAM|detached|retired=1\n");printf("BLOCK|CANCELED|sessions=%zu\n",sessions.size());
}
void attach_streaming(Web::DOM::Document& document,Web::HTML::HTMLParser& parser){
 auto existing=find(document);
 if(existing){VERIFY(!existing->terminal&&!existing->parser);existing->parser=&parser;return;}
 if(sessions.size()>=8){NativePage::fail("Too many active native parsers");parser.abort();return;}
 auto session=GC::Root<State>{document.heap().allocate<State>(document)};
 session->parser=&parser;
 sessions.append(session);
 printf("PARSER|UPSTREAM|stream-attached|sessions=%zu\n",sessions.size());
}
char const* try_parse(Web::DOM::Document& document,StringView html,bool scripting){
 NativePage::clear();if(html.length()>PageLimits::bytes){NativePage::fail("HTML exceeds the native page limit");return NativePage::failure;}
 if(sessions.size()>=8){NativePage::fail("Too many active native parsers");return NativePage::failure;}
 VERIFY(!document.has_children());document.set_document_type(Web::DOM::Document::Type::HTML);document.set_content_type("text/html"_string);
 auto s=GC::Root<State>{document.heap().allocate<State>(document)};sessions.append(s);
 auto mode=NativeScripts::active(document)||scripting?Web::HTML::ParserScriptingMode::Normal:Web::HTML::ParserScriptingMode::Disabled;
 auto parser=GC::Root<Web::HTML::HTMLParser>{Web::HTML::HTMLParser::create_for_decoded_string(document,html,mode,"UTF-8"sv)};
 s->parser=parser.ptr();VERIFY(document.parser().ptr()==parser.ptr());
 parser->set_post_parse_action([p=parser.ptr()]{NativeParser::finish(*p);});
 printf("PARSER|UPSTREAM|attached\n");printf("PARSER|RUN|enter\n");parser->run();printf("PARSER|RUN|returned|terminal=%u\n",s->terminal?1u:0u);
 if(s->terminal)return nullptr;
 if(!NativeParser::live(*parser)){cancel(document);return nullptr;}
 if(parser->is_paused()&&!NativePage::failure){
  printf("BLOCK|PAUSED|nodes=%zu|bytes=%zu|scripts=%u\n",s->nodes,s->bytes,s->scripts);return nullptr;
 }
 if(!parser->stopped()&&!NativePage::failure)NativePage::fail("HTML parsing did not finish");
 auto error=NativePage::failure;NativeParser::finish(*parser);printf("PARSER|TRY-PARSE|finish-returned\n");return error;
}
void parse(Web::DOM::Document& document,StringView html,bool scripting){VERIFY(!try_parse(document,html,scripting));}
}
