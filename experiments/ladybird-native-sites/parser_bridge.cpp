#include <LibWeb/Infra/CharacterTypes.h>
#include <LibWeb/MimeSniff/MimeType.h>
#include <LibWeb/Infra/Strings.h>
#include "scripts.h"
#include <LibWeb/HTML/HTMLScriptElement.h>
/* SPDX-License-Identifier: BSD-2-Clause */
// Parser handles identify rooted upstream DOM cells. There is no record-tree
// backend, JavaScript wrapper cache, or duplicate attribute/text storage here.
#include "parser_bridge.h"
#include "page_limits.h"
#include "native_html_fragment.h"
#include "HTMLTokenizerRustFFI.h"
#include <LibGC/Root.h>
#include <LibJS/Runtime/VM.h>
#include <LibJS/Script.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/ElementFactory.h>
#include <LibWeb/DOM/CharacterData.h>
#include <LibWeb/DOM/Text.h>
#include <LibWeb/DOM/Comment.h>
#include <LibWeb/DOM/DocumentType.h>
#include <LibWeb/DOM/DocumentFragment.h>
#include <LibWeb/DOM/ShadowRoot.h>
#include <LibWeb/DOM/Attr.h>
#include <LibWeb/DOM/NamedNodeMap.h>
#include <LibWeb/HTML/Parser/HTMLTokenizer.h>
#include <LibWeb/HTML/HTMLTemplateElement.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#ifdef NATIVE_INNER_HTML_CANDIDATE
#include <LibWeb/ContentSecurityPolicy/BlockingAlgorithms.h>
#endif
#include <LibWeb/Namespace.h>
#include <LibWeb/HTML/TagNames.h>
#include <stdio.h>
#include <stdlib.h>
using namespace Web;
namespace {
constexpr size_t max_nodes=PageLimits::nodes,max_bytes=PageLimits::bytes;
struct State {
    GC::Root<DOM::Node> nodes[max_nodes];size_t count=0,bytes=0;DOM::Document* document=nullptr;
    bool stopped=false;unsigned scripts=0;bool started[max_nodes]{};
};
State root_state;
State* active_state=&root_state;
State& state(){VERIFY(active_state);return *active_state;}
struct StateScope { State* previous; explicit StateScope(State& next):previous(active_state){active_state=&next;} ~StateScope(){active_state=previous;} };
struct PageFailureScope { char const* previous; PageFailureScope():previous(NativePage::failure){NativePage::clear();} ~PageFailureScope(){NativePage::failure=previous;} };
[[noreturn]] void deny(char const* reason){printf("LIBWEB|DENY|%s\n",reason);abort();}
void owner(void* value){if(value!=&state())deny("invalid-parser-owner");}
DOM::Node& node(size_t id){if(!id || id>state().count || !state().nodes[id-1])deny("invalid-parser-node");return *state().nodes[id-1];}
size_t keep(GC::Ref<DOM::Node> node){if(state().count==max_nodes)deny("parser-node-quota");state().nodes[state().count]=node;return ++state().count;}
String string(uint8_t const* p,size_t n){if((n&&!p)||n>max_bytes-state().bytes){NativePage::fail("HTML text exceeds the native page limit");return {};}state().bytes+=n;return MUST(String::from_utf8({reinterpret_cast<char const*>(p),n}));}
String identifier(uint8_t const* p,size_t n){
 auto value=string(p,n);
 // Complete an admitted token with valid names even after its value/text
 // budget was exhausted. The next token is denied and the partial DOM retired.
 if(n && value.is_empty())return MUST(String::from_utf8({reinterpret_cast<char const*>(p),n}));
 return value;
}
DOM::Element& element(size_t id){auto& n=node(id);if(!n.is_element())deny("not-parser-element");return static_cast<DOM::Element&>(n);}
void insert(size_t parent,size_t before,size_t child){
    auto result=node(parent).pre_insert(node(child),before?&node(before):nullptr);
    if(result.is_exception())deny("invalid-parser-insertion");
}
}
extern "C" size_t ladybird_html_parser_document_node(void* p){owner(p);return 1;}
extern "C" size_t ladybird_html_parser_document_html_element(void* p){owner(p);auto e=state().document->document_element();if(!e)return 0;for(size_t i=0;i<state().count;++i)if(state().nodes[i].ptr()==e)return i+1;deny("unregistered-parser-element");}
extern "C" void ladybird_html_parser_set_document_quirks_mode(void* p,RustFfiHtmlQuirksMode q){owner(p);state().document->set_quirks_mode(q==RustFfiHtmlQuirksMode::No?DOM::QuirksMode::No:q==RustFfiHtmlQuirksMode::Limited?DOM::QuirksMode::Limited:DOM::QuirksMode::Yes);}
extern "C" bool ladybird_html_parser_parse_errors_enabled(){return true;}
extern "C" void ladybird_html_parser_log_parse_error(void* p,uint8_t const*,size_t){owner(p);}
extern "C" void ladybird_html_parser_stop_parsing(void* p){owner(p);state().stopped=true;}
extern "C" void ladybird_html_parser_visit_node(void* visitor,size_t id){VERIFY(visitor);static_cast<GC::Cell::Visitor*>(visitor)->visit(node(id));}
extern "C" size_t ladybird_html_parser_create_document_type(void* p,uint8_t const* name,size_t n,uint8_t const* pub,size_t pn,uint8_t const* sys,size_t sn){owner(p);auto result=DOM::DocumentType::create(*state().document);result->set_name(string(name,n));result->set_public_id(string(pub,pn));result->set_system_id(string(sys,sn));return keep(result);}
extern "C" size_t ladybird_html_parser_create_comment(void* p,uint8_t const* data,size_t n){owner(p);return keep(state().document->realm().create<DOM::Comment>(*state().document,Utf16String::from_utf8(string(data,n))));}
extern "C" void ladybird_html_parser_insert_text(size_t parent,size_t before,uint8_t const* data,size_t n){
    auto text=Utf16String::from_utf8(string(data,n));auto* previous=before?node(before).previous_sibling():node(parent).last_child();
    if(previous && previous->is_text()){auto r=static_cast<DOM::Text*>(previous)->append_data(text);if(r.is_exception())deny("invalid-parser-text");return;}
    auto child=state().document->create_text_node(move(text));auto id=keep(child);insert(parent,before,id);
}
extern "C" void ladybird_html_parser_add_missing_attribute(size_t id,uint8_t const* name,size_t n,uint8_t const* data,size_t len){auto key=FlyString(identifier(name,n));auto value=string(data,len);if(!element(id).has_attribute(key))element(id).set_attribute_value(key,value);}
extern "C" void ladybird_html_parser_remove_node(size_t id){if(node(id).parent())node(id).remove();}
extern "C" void ladybird_html_parser_handle_element_popped(size_t){}
extern "C" void ladybird_html_parser_prepare_svg_script(void*,size_t,size_t){deny("unprovided-SVG-script");}
extern "C" void ladybird_html_parser_set_script_source_line(void* p,size_t id,size_t){owner(p);(void)node(id);}
extern "C" void ladybird_html_parser_mark_script_already_started(void* p,size_t id){owner(p);if(auto* script=as_if<HTML::HTMLScriptElement>(node(id)))script->native_mark_parser_started();state().started[id-1]=true;}
extern "C" size_t ladybird_html_parser_parent_node(size_t id){auto* parent=node(id).parent();if(!parent)return 0;for(size_t i=0;i<state().count;++i)if(state().nodes[i].ptr()==parent)return i+1;deny("unregistered-parser-parent");}
extern "C" size_t ladybird_html_parser_create_element(void* p,size_t,RustFfiHtmlNamespace ns,uint8_t const*,size_t,uint8_t const* name,size_t len,RustFfiHtmlParserAttribute const* attrs,size_t count,bool,size_t,bool){
    owner(p);if(ns!=RustFfiHtmlNamespace::Html)deny("non-HTML-namespace");if(count>64)deny("parser-attribute-quota");
    auto tag=FlyString(identifier(name,len));
    auto result=DOM::create_element(*state().document,tag,Namespace::HTML);if(result.is_exception())deny("unprovided-element-kind");auto e=result.release_value();auto id=keep(e);if(auto* s=as_if<HTML::HTMLScriptElement>(e.ptr()))NativeScripts::parser_created(*s);
    for(size_t i=0;i<count;++i){auto const& a=attrs[i];if(a.namespace_!=RustFfiHtmlAttributeNamespace::None)deny("parser-attribute-namespace");e->set_attribute_value(FlyString(identifier(a.local_name_ptr,a.local_name_len)),string(a.value_ptr,a.value_len));}
    return id;
}
extern "C" void ladybird_html_parser_append_child(size_t parent,size_t child){insert(parent,0,child);}
extern "C" void ladybird_html_parser_insert_node(size_t parent,size_t before,size_t child,bool){insert(parent,before,child);}
extern "C" void ladybird_html_parser_move_all_children(size_t from,size_t to){while(node(from).first_child()){auto* child=node(from).first_child();size_t id=0;for(size_t i=0;i<state().count;++i)if(state().nodes[i].ptr()==child)id=i+1;VERIFY(id);insert(to,0,id);}}
extern "C" size_t ladybird_html_parser_template_content(size_t id){auto* template_element=as_if<HTML::HTMLTemplateElement>(&node(id));if(!template_element)deny("template-content-on-non-template");return keep(template_element->content());}
extern "C" size_t ladybird_html_parser_attach_declarative_shadow_root(size_t host_id,RustFfiHtmlShadowRootMode mode,RustFfiHtmlSlotAssignmentMode slot_assignment,bool clonable,bool serializable,bool delegates_focus,bool keep_registry_null){
 auto* host=as_if<DOM::Element>(&node(host_id));if(!host)return 0;
 auto native_mode=mode==RustFfiHtmlShadowRootMode::Closed?Bindings::ShadowRootMode::Closed:Bindings::ShadowRootMode::Open;
 auto native_slot_assignment=slot_assignment==RustFfiHtmlSlotAssignmentMode::Manual?Bindings::SlotAssignmentMode::Manual:Bindings::SlotAssignmentMode::Named;
 auto registry=keep_registry_null?GC::Ptr<HTML::CustomElementRegistry>{}:host->document().custom_element_registry();
 auto attached=host->attach_a_shadow_root(native_mode,clonable,serializable,delegates_focus,native_slot_assignment,registry);
 if(attached.is_exception())return 0;
 auto root=host->shadow_root();if(!root)return 0;return keep(*root);
}
extern "C" void ladybird_html_parser_set_template_content(size_t template_id,size_t content_id){
 auto* template_element=as_if<HTML::HTMLTemplateElement>(&node(template_id));auto* shadow_root=as_if<DOM::ShadowRoot>(&node(content_id));
 if(!template_element||!shadow_root)deny("invalid-declarative-shadow-template-content");
 template_element->set_template_contents(*shadow_root);
}
extern "C" bool ladybird_html_parser_allows_declarative_shadow_roots(size_t id){auto& candidate=node(id);return candidate.is_element();}
extern "C" bool ladybird_html_parser_admit_token(void* p,size_t depth,size_t formatting,unsigned unsupported,size_t attrs){
 owner(p);
 if(!NativePage::failure && !PageLimits::admit(state().count,state().bytes,depth,formatting,unsupported,attrs))NativePage::fail(unsupported?"This HTML feature is not supported yet":"HTML exceeds the native page limit");
 return !NativePage::failure;
}
namespace NativeHTML {
unsigned script_count(){return state().scripts;}
WebIDL::ExceptionOr<GC::Ref<DOM::DocumentFragment>> parse_fragment(DOM::Element& context,StringView markup){
    if(NativePage::failure)return WebIDL::NotSupportedError::create(context.realm(),"A previous native page limit was exceeded"_utf16);
    if(markup.length()>max_bytes)return WebIDL::NotSupportedError::create(context.realm(),"HTML fragment exceeds the native profile limit"_utf16);

    PageFailureScope failure_scope;
    State fragment_state;
    StateScope state_scope(fragment_state);
    auto temporary_document=GC::Root<DOM::Document>{DOM::Document::create_for_fragment_parsing(context.realm())};
    temporary_document->set_document_type(DOM::Document::Type::HTML);
    temporary_document->set_about_base_url(context.document().about_base_url());
    if(context.document().in_quirks_mode())temporary_document->set_quirks_mode(DOM::QuirksMode::Yes);
    else if(context.document().in_limited_quirks_mode())temporary_document->set_quirks_mode(DOM::QuirksMode::Limited);

    auto root=TRY(DOM::create_element(*temporary_document,HTML::TagNames::html,Namespace::HTML,{}, {},false,context.custom_element_registry()));
    TRY(temporary_document->append_child(root));
    fragment_state.document=temporary_document.ptr();
    auto root_handle=keep(root);
    auto context_handle=keep(context);

    HTML::HTMLFormElement* form_element=nullptr;
    if(auto* form=as_if<HTML::HTMLFormElement>(&context))form_element=form;
    else if(auto* ancestor=context.first_ancestor_of_type<HTML::HTMLFormElement>())form_element=ancestor;
    auto form_handle=form_element?keep(*form_element):0;

    auto context_namespace=context.namespace_uri();
    auto namespace_for_parser=RustFfiHtmlNamespace::Other;
    if(context_namespace==Namespace::HTML)namespace_for_parser=RustFfiHtmlNamespace::Html;
    else if(context_namespace==Namespace::MathML)namespace_for_parser=RustFfiHtmlNamespace::MathMl;
    else if(context_namespace==Namespace::SVG)namespace_for_parser=RustFfiHtmlNamespace::Svg;
    StringView namespace_uri;
    if(namespace_for_parser==RustFfiHtmlNamespace::Other&&context_namespace.has_value())namespace_uri=context_namespace->bytes_as_string_view();
    Vector<RustFfiHtmlParserAttribute> context_attributes;
    auto attributes=context.attributes();
    if(attributes){
        context_attributes.ensure_capacity(attributes->length());
        for(size_t i=0;i<attributes->length();++i){
            auto* attribute=attributes->item(i);
            auto local_name=attribute->local_name().bytes_as_string_view();
            auto value=attribute->value().bytes_as_string_view();
            auto prefix=attribute->prefix().map([](auto const& name){return name.bytes_as_string_view();});
            auto attribute_namespace=attribute->namespace_uri();
            auto ffi_namespace=attribute_namespace==Namespace::XLink?RustFfiHtmlAttributeNamespace::XLink:
                attribute_namespace==Namespace::XML?RustFfiHtmlAttributeNamespace::Xml:
                attribute_namespace==Namespace::XMLNS?RustFfiHtmlAttributeNamespace::Xmlns:
                attribute_namespace.has_value()?RustFfiHtmlAttributeNamespace::Other:RustFfiHtmlAttributeNamespace::None;
            context_attributes.unchecked_append({
                reinterpret_cast<uint8_t const*>(local_name.characters_without_null_termination()),local_name.length(),
                prefix.has_value()?reinterpret_cast<uint8_t const*>(prefix->characters_without_null_termination()):nullptr,
                prefix.has_value()?prefix->length():0,ffi_namespace,
                reinterpret_cast<uint8_t const*>(value.characters_without_null_termination()),value.length()});
        }
    }

    auto tokenizer=rust_html_tokenizer_create_from_utf8(reinterpret_cast<uint8_t const*>(markup.characters_without_null_termination()),markup.length());
    VERIFY(tokenizer);
    rust_html_tokenizer_set_input_stream_closed(tokenizer,true);
    auto tokenizer_state=HTML::HTMLTokenizer::State::Data;
    if(namespace_for_parser==RustFfiHtmlNamespace::Html){
        auto const& name=context.local_name();
        if(name.is_one_of(HTML::TagNames::title,HTML::TagNames::textarea))tokenizer_state=HTML::HTMLTokenizer::State::RCDATA;
        else if(name.is_one_of(HTML::TagNames::style,HTML::TagNames::xmp,HTML::TagNames::iframe,HTML::TagNames::noembed,HTML::TagNames::noframes))tokenizer_state=HTML::HTMLTokenizer::State::RAWTEXT;
        else if(name==HTML::TagNames::script)tokenizer_state=HTML::HTMLTokenizer::State::ScriptData;
        else if(name==HTML::TagNames::noscript&&!context.document().is_scripting_disabled())tokenizer_state=HTML::HTMLTokenizer::State::RAWTEXT;
        else if(name==HTML::TagNames::plaintext)tokenizer_state=HTML::HTMLTokenizer::State::PLAINTEXT;
    }
    rust_html_tokenizer_switch_state(tokenizer,static_cast<uint8_t>(tokenizer_state));
    auto parser=rust_html_parser_create();
    VERIFY(parser);
    auto quirks=context.document().in_quirks_mode()?RustFfiHtmlQuirksMode::Yes:
        context.document().in_limited_quirks_mode()?RustFfiHtmlQuirksMode::Limited:RustFfiHtmlQuirksMode::No;
    rust_html_parser_begin_fragment(parser,root_handle,context_handle,namespace_for_parser,
        reinterpret_cast<uint8_t const*>(namespace_uri.characters_without_null_termination()),namespace_uri.length(),
        reinterpret_cast<uint8_t const*>(context.local_name().bytes_as_string_view().characters_without_null_termination()),context.local_name().bytes_as_string_view().length(),
        context_attributes.data(),context_attributes.size(),quirks,form_handle);
    auto result=rust_html_parser_run_document(parser,tokenizer,&state(),false,false);
    if(result!=RustFfiHtmlParserRunResult::Ok&&!NativePage::failure)NativePage::fail("HTML fragment parser rejected unsupported markup");
    rust_html_parser_pop_all_open_elements(parser);
    rust_html_parser_destroy(parser);
    rust_html_tokenizer_destroy(tokenizer);
    if(NativePage::failure)return WebIDL::NotSupportedError::create(context.realm(),"HTML fragment exceeds the native profile limits or uses an unsupported feature"_utf16);

    auto fragment=GC::Root<DOM::DocumentFragment>{context.realm().create<DOM::DocumentFragment>(context.document())};
    while(auto child=root->first_child()){
        TRY(root->remove_child(*child));
        context.document().adopt_node(*child);
        TRY(fragment->append_child(*child));
    }
    return GC::Ref<DOM::DocumentFragment> { *fragment };
}
char const* try_parse(DOM::Document& document,StringView html,bool scripting){
    NativePage::clear();if(html.length()>max_bytes){NativePage::fail("HTML exceeds the native page limit");return NativePage::failure;}VERIFY(!document.has_children());
    for(auto& n:state().nodes)n=nullptr;state().count=state().bytes=state().scripts=0;state().document=&document;state().stopped=false;for(auto& s:state().started)s=false;keep(document);
    document.set_document_type(DOM::Document::Type::HTML);document.set_content_type("text/html"_string);
    auto* tokenizer=rust_html_tokenizer_create_from_utf8(reinterpret_cast<uint8_t const*>(html.characters_without_null_termination()),html.length());VERIFY(tokenizer);rust_html_tokenizer_set_input_stream_closed(tokenizer,true);
    auto* parser=rust_html_parser_create();VERIFY(parser);
    for(unsigned turn=0;;++turn){
        if(turn>=16){NativePage::fail("Too many parser-blocking scripts");break;}auto result=rust_html_parser_run_document(parser,tokenizer,&state(),scripting,false);
        if(result==RustFfiHtmlParserRunResult::Ok)break;if(result!=RustFfiHtmlParserRunResult::ExecuteScript){NativePage::fail("This HTML feature is not supported yet");break;}
        auto id=rust_html_parser_take_pending_script(parser);auto& script=element(id);if(state().started[id-1])continue;state().started[id-1]=true;
        if(auto* native=as_if<HTML::HTMLScriptElement>(script)){
            if(!native->native_parser_prepare())continue;
        }else{
            // The unchanged headless baseline has generic Elements; keep its
            // ordinary inline driver but apply the same JavaScript MIME filter.
            auto type=script.attribute("type"_fly_string).value_or("text/javascript"_string);
            type=MUST(type.trim(Infra::ASCII_WHITESPACE));
            if(type.is_empty())type="text/javascript"_string;
            if(!MimeSniff::is_javascript_mime_type_essence_match(type)){if(type.is_one_of("module"sv,"importmap"sv))printf("SCRIPT|UNSUPPORTED|headless-parser-script-type\n");continue;}
            if(script.has_attribute("src"_fly_string))continue;
        }
#ifdef NATIVE_INNER_HTML_CANDIDATE
        if(!script.has_attribute("src"_fly_string)){
            auto inline_source=script.text_content().value_or({});
            auto inline_source_utf8=inline_source.to_utf8_but_should_be_ported_to_utf16();
            auto inline_policy_result=ContentSecurityPolicy::should_elements_inline_type_behavior_be_blocked_by_content_security_policy(
                document.realm(),GC::Ref{script},ContentSecurityPolicy::Directives::Directive::InlineType::Script,inline_source_utf8);
            printf("CSP|INLINE-CHECK|source-bytes=%zu|blocked=%u\n",inline_source_utf8.bytes().size(),inline_policy_result==ContentSecurityPolicy::Directives::Directive::Result::Blocked);
            if(inline_policy_result==ContentSecurityPolicy::Directives::Directive::Result::Blocked){
                printf("CSP|BLOCK|inline-script\n");
                continue;
            }
        }
#endif
        ++state().scripts;auto source=script.text_content().value_or({}).to_utf8_but_should_be_ported_to_utf16();
        document.vm().heap().collect_garbage();auto parsed=JS::Script::parse(source,document.realm(),"native-inline.js"sv);if(parsed.is_error()){printf("SITE|SCRIPT-ERROR|syntax\n");continue;}auto inline_result=document.vm().run(*parsed.release_value());if(inline_result.is_error())printf("SITE|SCRIPT-ERROR|exception\n");
    }
    if(!state().stopped&&!NativePage::failure)NativePage::fail("HTML parsing did not finish");rust_html_parser_pop_all_open_elements(parser);rust_html_parser_destroy(parser);rust_html_tokenizer_destroy(tokenizer);
    for(auto& n:state().nodes)n=nullptr;state().document=nullptr;return NativePage::failure;
}
void parse(DOM::Document& document,StringView html,bool scripting){VERIFY(!try_parse(document,html,scripting));}
}
