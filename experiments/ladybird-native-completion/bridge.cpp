// SPDX-License-Identifier: BSD-2-Clause
// The upstream parser owns tokenization and script scheduling. Native sessions
// retain admission counters and completion ownership across asynchronous waits.
#include "parser_host.h"
#include "parser_bridge.h"
#include "page_limits.h"
#include "scripts.h"
#include <AK/Vector.h>
#include <AK/TemporaryChange.h>
#include <LibJS/Script.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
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
 size_t nodes=1,bytes=0;
 unsigned scripts=0;
 bool terminal=false;
 Function<void(char const*)> completion;
private:
 void visit_edges(Visitor& v)override{Base::visit_edges(v);v.visit(document);v.visit(parser);}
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
 auto owner=find(parser.document());
 if(!owner&&parser.is_parsing_fragment()){
  // Fragment parsers are synchronous helpers created by upstream DOM APIs,
  // not the active page navigation. Give each one bounded parser counters
  // for its callback scope, then discard the temporary owner on return.
  auto temporary=GC::Root<State>{parser.document().heap().allocate<State>(parser.document())};
  temporary->parser=&parser;sessions.append(temporary);
  m_owner=GC::Root<JS::Cell>{*temporary};m_temporary_owner=true;current=temporary.ptr();
  return;
 }
 if(!owner)printf("PARSER|SCOPE-OWNER|missing|parser=%p|document=%p\n",&parser,&parser.document());
 else if(owner->terminal)printf("PARSER|SCOPE-OWNER|terminal|parser=%p|owner-parser=%p|document=%p\n",&parser,owner->parser.ptr(),&parser.document());
 else if(owner->parser.ptr()!=&parser)printf("PARSER|SCOPE-OWNER|replaced|parser=%p|owner-parser=%p|document=%p\n",&parser,owner->parser.ptr(),&parser.document());
 VERIFY(owner&&!owner->terminal&&owner->parser.ptr()==&parser);
 m_owner=GC::Root<JS::Cell>{*owner};current=owner.ptr();
}
Scope::~Scope(){
 if(m_temporary_owner&&current){current->terminal=true;remove(*static_cast<State*>(current));}
 current=static_cast<State*>(m_previous);
}
bool live(Web::HTML::HTMLParser& parser){
 auto& document=parser.document();auto owner=find(document);
 // Upstream fragment parsers own a temporary Document and are driven
 // synchronously by DOM APIs. Their bounded temporary session is installed
 // by Scope immediately after this admission check, so there is deliberately
 // no session to find yet on the first run() call.
 if(parser.is_parsing_fragment()&&!owner)return true;
 return owner&&!owner->terminal&&owner->parser.ptr()==&parser&&(parser.is_parsing_fragment()||!document.window()||NativeScripts::active(document));
}
void retire_stale(Web::HTML::HTMLParser& parser){
 auto document=GC::Root<Web::DOM::Document>{parser.document()};
 auto owner=find(*document);
 if(owner&&owner->parser.ptr()==&parser&&!owner->terminal){NativeHTML::cancel(*document);return;}
 parser.abort();
 if(document->parser().ptr()==&parser)document->detach_parser();
}
void created(){VERIFY(state().nodes<512);++state().nodes;}
void prepared(){++state().scripts;}
AK::String string(u8 const* p,size_t n){
 if((n&&!p)||state().bytes>PageLimits::bytes||n>PageLimits::bytes-state().bytes){NativePage::fail("HTML text exceeds the native page limit");return {};}
 state().bytes+=n;return MUST(AK::String::from_utf8({reinterpret_cast<char const*>(p),n}));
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
 s->terminal=true;auto error=NativePage::failure;last_scripts=s->scripts;
 parser.set_post_parse_action({});parser.pop_all_open_elements();
 bool headless=!s->document->window();
 if(headless&&s->document->parser().ptr()==&parser)s->document->detach_parser();
 auto done=move(s->completion);remove(*s);
 if(headless)printf("PARSER|UPSTREAM|detached|retired=0\n");else printf("COMPLETE|PARSER-EOF|attached=1\n");
 printf("BLOCK|EOF|nodes=%zu|bytes=%zu|scripts=%u|sessions=%zu\n",s->nodes,s->bytes,s->scripts,sessions.size());
 if(done)done(error);
}
}
extern "C" bool ladybird_html_parser_admit_token(void* parser,size_t depth,size_t formatting,unsigned unsupported,size_t attrs){
 VERIFY(state().parser.ptr()==parser);
 if(!NativePage::failure&&!PageLimits::admit(state().nodes,state().bytes,depth,formatting,unsupported,attrs))NativePage::fail(unsupported?"This HTML feature is not supported yet":"HTML exceeds the native page limit");
 return !NativePage::failure;
}
namespace NativeHTML {
unsigned script_count(){return current?current->scripts:last_scripts;}
bool pending(Web::DOM::Document const& doc){auto s=find(doc);return s&&!s->terminal;}
bool pending(){return !sessions.is_empty();}
void after_parse(Web::DOM::Document& doc,Function<void(char const*)> done){
 auto s=find(doc);if(!s){auto root=GC::Root<Web::DOM::Document>{doc};done(nullptr);return;}
 VERIFY(!s->terminal&&!s->completion);s->completion=move(done);
}
void cancel(Web::DOM::Document& doc){
 auto s=find(doc);if(!s||s->terminal)return;
 s->terminal=true;s->completion=nullptr;
 if(s->parser){s->parser->set_post_parse_action({});s->parser->abort();}
 if(doc.parser().ptr()==s->parser.ptr())doc.detach_parser();remove(*s);
 printf("PARSER|UPSTREAM|detached|retired=1\n");printf("BLOCK|CANCELED|sessions=%zu\n",sessions.size());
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
 printf("PARSER|UPSTREAM|attached\n");parser->run();
 if(s->terminal)return nullptr;
 if(!NativeParser::live(*parser)){cancel(document);return nullptr;}
 if(parser->is_paused()&&!NativePage::failure){
  printf("BLOCK|PAUSED|nodes=%zu|bytes=%zu|scripts=%u\n",s->nodes,s->bytes,s->scripts);return nullptr;
 }
 if(!parser->stopped()&&!NativePage::failure)NativePage::fail("HTML parsing did not finish");
 auto error=NativePage::failure;NativeParser::finish(*parser);return error;
}
void parse(Web::DOM::Document& document,StringView html,bool scripting){VERIFY(!try_parse(document,html,scripting));}
}
