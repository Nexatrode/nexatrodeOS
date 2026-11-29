/* SPDX-License-Identifier: BSD-2-Clause */
// Real upstream LibWeb HTML tree builder -> bounded experimental tree host ->
// real LibJS. This host is NOT Web::DOM, WebIDL bindings, layout or a browser.
#include "HTMLTokenizerRustFFI.h"
#include <AK/CharacterTypes.h>
#include <AK/String.h>
#include <AK/StringBuilder.h>
#include <AK/Vector.h>
#include <LibJS/Runtime/VM.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/Intrinsics.h>
#include <LibJS/Runtime/Error.h>
#include <LibJS/Runtime/PrimitiveString.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibJS/Script.h>
#include <LibGC/Root.h>
#include <LibCore/Timer.h>
#include <unicode/uclean.h>
#include <unicode/udata.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
extern "C" uint64_t native_us();
extern "C" unsigned char const icudt78_dat[];
[[noreturn]] static void deny(char const* reason){printf("LIBWEB|DENY|%s\n",reason);abort();}
static constexpr size_t max_nodes=512,max_bytes=65536;
enum class Kind {Document,Element,Text,Comment,Doctype,Fragment};
struct Attribute {String name,value;};
struct Node {
    Kind kind=Kind::Text;String name,text,public_id,system_id;Vector<Attribute> attributes;Vector<size_t> children;
    size_t parent=0,content=0,line=0;bool script_started=false,popped=false;
};
struct Tree {
    Node nodes[max_nodes];GC::Root<JS::Object> wrappers[max_nodes];
    size_t used=0,bytes=0,generation=0,errors=0,scripts=0;
    bool stopped=false;RustFfiHtmlQuirksMode quirks=RustFfiHtmlQuirksMode::No;
} tree;
static Node& node(size_t id){if(!id||id>tree.used)deny("invalid-node-handle");return tree.nodes[id-1];}
static void account(size_t n){if(n>max_bytes-tree.bytes)deny("text-quota");tree.bytes+=n;}
static String string(uint8_t const* p,size_t n){if(n&&!p)deny("invalid-string");account(n);return MUST(String::from_utf8({reinterpret_cast<char const*>(p),n}));}
static String string(StringView v){return string(reinterpret_cast<uint8_t const*>(v.characters_without_null_termination()),v.length());}
static size_t make(Kind kind,String name={},String text={}){
    if(tree.used==max_nodes)deny("node-quota");auto id=++tree.used;
    auto& n=node(id);n=Node{};n.kind=kind;n.name=move(name);n.text=move(text);return id;
}
static void reset(){for(size_t i=0;i<tree.used;++i){tree.wrappers[i]=nullptr;tree.nodes[i]=Node{};}tree.used=tree.bytes=tree.errors=tree.scripts=0;tree.stopped=false;++tree.generation;make(Kind::Document);}
static void detach(size_t id){auto& n=node(id);if(n.parent){bool removed=node(n.parent).children.remove_first_matching([id](auto c){return c==id;});VERIFY(removed);n.parent=0;}}
static bool cycle(size_t parent,size_t child){for(auto p=parent;p;p=node(p).parent)if(p==child)return true;return false;}
static void insert(size_t parent,size_t before,size_t child){
    auto& p=node(parent);node(child);if(cycle(parent,child))deny("tree-cycle");
    if(before==child)return;if(before&&node(before).parent!=parent)deny("invalid-insertion-point");
    detach(child);size_t index=p.children.size();
    if(before){index=0;while(index<p.children.size()&&p.children[index]!=before)++index;VERIFY(index<p.children.size());}
    p.children.insert(index,child);node(child).parent=parent;
}
static Optional<String> attribute(size_t id,StringView name){for(auto const& a:node(id).attributes)if(a.name==name)return a.value;return {};}
static void set_attribute(size_t id,String name,String value,bool only_missing=false){
    auto& n=node(id);for(auto& a:n.attributes)if(a.name==name){if(!only_missing)a.value=move(value);return;}
    if(n.attributes.size()==64)deny("attribute-quota");n.attributes.append({move(name),move(value)});
}
static size_t find_tag(size_t id,StringView tag){auto& n=node(id);if(n.kind==Kind::Element&&n.name==tag)return id;for(auto c:n.children)if(auto r=find_tag(c,tag))return r;return 0;}
static size_t find_id(size_t id,StringView wanted){if(auto a=attribute(id,"id"sv);a.has_value()&&*a==wanted)return id;for(auto c:node(id).children)if(auto r=find_id(c,wanted))return r;return 0;}
static void append_text(size_t id,StringBuilder& out){auto& n=node(id);if(n.kind==Kind::Text)out.append(n.text);else for(auto c:n.children)append_text(c,out);}
static String text_content(size_t id){StringBuilder b;append_text(id,b);return MUST(b.to_string());}
static void insert_text(size_t parent,size_t before,String text){
    auto& p=node(parent);size_t index=p.children.size();if(before){index=0;while(index<p.children.size()&&p.children[index]!=before)++index;VERIFY(index<p.children.size());}
    if(index&&node(p.children[index-1]).kind==Kind::Text){auto& previous=node(p.children[index-1]);StringBuilder b;b.append(previous.text);b.append(text);previous.text=MUST(b.to_string());return;}
    insert(parent,before,make(Kind::Text,{},move(text)));
}
static void owner(void* p){if(p!=&tree)deny("invalid-parser-owner");}
extern "C" size_t ladybird_html_parser_document_node(void* p){owner(p);return 1;}
extern "C" size_t ladybird_html_parser_document_html_element(void* p){owner(p);return find_tag(1,"html"sv);}
extern "C" void ladybird_html_parser_set_document_quirks_mode(void* p,RustFfiHtmlQuirksMode q){owner(p);tree.quirks=q;}
extern "C" bool ladybird_html_parser_parse_errors_enabled(){return true;}
extern "C" void ladybird_html_parser_log_parse_error(void* p,uint8_t const*,size_t){owner(p);++tree.errors;}
extern "C" void ladybird_html_parser_stop_parsing(void* p){owner(p);tree.stopped=true;}
extern "C" void ladybird_html_parser_visit_node(void*,size_t){deny("unexpected-parser-GC-visitor");}
extern "C" size_t ladybird_html_parser_create_document_type(void* p,uint8_t const* name,size_t len,uint8_t const* pub,size_t plen,uint8_t const* sys,size_t slen){owner(p);auto id=make(Kind::Doctype,string(name,len));node(id).public_id=string(pub,plen);node(id).system_id=string(sys,slen);return id;}
extern "C" size_t ladybird_html_parser_create_comment(void* p,uint8_t const* data,size_t len){owner(p);return make(Kind::Comment,{},string(data,len));}
extern "C" void ladybird_html_parser_insert_text(size_t parent,size_t before,uint8_t const* data,size_t len){insert_text(parent,before,string(data,len));}
extern "C" void ladybird_html_parser_add_missing_attribute(size_t id,uint8_t const* name,size_t n,uint8_t const* value,size_t v){set_attribute(id,string(name,n),string(value,v),true);}
extern "C" void ladybird_html_parser_remove_node(size_t id){detach(id);}
extern "C" void ladybird_html_parser_handle_element_popped(size_t id){node(id).popped=true;}
extern "C" void ladybird_html_parser_prepare_svg_script(void*,size_t,size_t){deny("SVG-script");}
extern "C" void ladybird_html_parser_set_script_source_line(void* p,size_t id,size_t line){owner(p);node(id).line=line;}
extern "C" void ladybird_html_parser_mark_script_already_started(void* p,size_t id){owner(p);node(id).script_started=true;}
extern "C" size_t ladybird_html_parser_parent_node(size_t id){return node(id).parent;}
extern "C" size_t ladybird_html_parser_create_element(void* p,size_t,RustFfiHtmlNamespace ns,uint8_t const*,size_t,uint8_t const* name,size_t len,RustFfiHtmlParserAttribute const* attrs,size_t count,bool,size_t,bool){
    owner(p);if(ns!=RustFfiHtmlNamespace::Html)deny("non-HTML-namespace");if(count>64)deny("attribute-quota");
    auto tag=string(name,len);if(tag.contains("-"sv))deny("custom-element");auto id=make(Kind::Element,move(tag));
    for(size_t i=0;i<count;++i){auto const& a=attrs[i];if(a.namespace_!=RustFfiHtmlAttributeNamespace::None)deny("attribute-namespace");set_attribute(id,string(a.local_name_ptr,a.local_name_len),string(a.value_ptr,a.value_len));}
    return id;
}
extern "C" void ladybird_html_parser_append_child(size_t parent,size_t child){insert(parent,0,child);}
extern "C" void ladybird_html_parser_insert_node(size_t parent,size_t before,size_t child,bool){insert(parent,before,child);}
extern "C" void ladybird_html_parser_move_all_children(size_t from,size_t to){while(!node(from).children.is_empty())insert(to,0,node(from).children[0]);}
extern "C" size_t ladybird_html_parser_template_content(size_t id){auto& n=node(id);if(n.name!="template"sv)deny("not-a-template");if(!n.content)n.content=make(Kind::Fragment);return n.content;}
extern "C" size_t ladybird_html_parser_attach_declarative_shadow_root(size_t,RustFfiHtmlShadowRootMode,RustFfiHtmlSlotAssignmentMode,bool,bool,bool,bool){deny("declarative-shadow-root");}
extern "C" void ladybird_html_parser_set_template_content(size_t id,size_t content){node(content);node(id).content=content;}
extern "C" bool ladybird_html_parser_allows_declarative_shadow_roots(size_t id){node(id);return false;}

static JS::Value run(JS::VM& vm,JS::Realm& realm,StringView source){
    auto parsed=JS::Script::parse(source,realm,"libweb-fixture.js"sv);VERIFY(!parsed.is_error());
    auto script=parsed.release_value();auto result=vm.run(*script);VERIFY(!result.is_error());return result.release_value();
}
static void check(JS::VM& vm,JS::Realm& realm,StringView source){auto v=run(vm,realm,source);VERIFY(v.is_boolean()&&v.as_bool());}
static JS::PropertyKey key(StringView name){return AK::Utf16FlyString(AK::Utf16String::from_utf8(name));}
static JS::Completion invalid(JS::VM& vm){return vm.throw_completion<JS::TypeError>("Invalid, stale or unsupported test-tree operation"sv);}
static JS::Value wrap(JS::Realm&,size_t);
static size_t unwrap(JS::Value value){if(!value.is_object())return 0;for(size_t i=0;i<tree.used;++i)if(tree.wrappers[i]&&tree.wrappers[i].ptr()==&value.as_object())return i+1;return 0;}
static JS::Value wrap(JS::Realm& realm,size_t id){
    if(!id)return JS::js_null();node(id);if(tree.wrappers[id-1])return tree.wrappers[id-1].ptr();
    auto object=JS::Object::create(realm,realm.intrinsics().object_prototype());tree.wrappers[id-1]=object;
    auto epoch=tree.generation;auto* r=&realm;auto attrs=JS::Attribute::Enumerable|JS::Attribute::Configurable;
    object->define_native_accessor(realm,key("textContent"sv),[id,epoch](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
        if(epoch!=tree.generation)return invalid(vm);return JS::PrimitiveString::create(vm,text_content(id));
    },[id,epoch](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
        if(epoch!=tree.generation)return invalid(vm);auto s=TRY(vm.argument(0).to_string(vm));
        if(s.bytes().size()>max_bytes-tree.bytes)return invalid(vm);account(s.bytes().size());
        while(!node(id).children.is_empty())detach(node(id).children[0]);
        if(node(id).kind==Kind::Text)node(id).text=move(s);else if(!s.is_empty())insert_text(id,0,move(s));return JS::js_undefined();
    },attrs);
    object->define_native_accessor(realm,key("id"sv),[id,epoch](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
        if(epoch!=tree.generation)return invalid(vm);return JS::PrimitiveString::create(vm,attribute(id,"id"sv).value_or(String{}));
    },[id,epoch](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
        if(epoch!=tree.generation)return invalid(vm);auto s=TRY(vm.argument(0).to_string(vm));if(s.bytes().size()>1024)return invalid(vm);set_attribute(id,string("id"sv),string(s.bytes_as_string_view()));return JS::js_undefined();
    },attrs);
    object->define_native_function(realm,key("appendChild"sv),[id,epoch,r](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
        if(epoch!=tree.generation)return invalid(vm);auto child=unwrap(vm.argument(0));if(!child||cycle(id,child))return invalid(vm);insert(id,0,child);return wrap(*r,child);
    },1,attrs);
    if(id==1){
        object->define_native_function(realm,key("getElementById"sv),[epoch,r](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
            if(epoch!=tree.generation)return invalid(vm);auto wanted=TRY(vm.argument(0).to_string(vm));return wrap(*r,find_id(1,wanted.bytes_as_string_view()));
        },1,attrs);
        object->define_native_function(realm,key("createElement"sv),[epoch,r](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{
            if(epoch!=tree.generation)return invalid(vm);auto name=TRY(vm.argument(0).to_string(vm));if(name.is_empty()||name.bytes().size()>64||!name.is_ascii())return invalid(vm);
            for(auto c:name.bytes())if(!is_ascii_alpha(c))return invalid(vm);
            auto lower=name.to_ascii_lowercase();auto id=make(Kind::Element,string(lower.bytes_as_string_view()));return wrap(*r,id);
        },1,attrs);
        object->define_native_accessor(realm,key("body"sv),[epoch,r](JS::VM& vm)->JS::ThrowCompletionOr<JS::Value>{if(epoch!=tree.generation)return invalid(vm);return wrap(*r,find_tag(1,"body"sv));},{},attrs);
    }
    return object;
}
static void collect(JS::VM& vm){vm.heap().collect_garbage();auto end=native_us()+5000000;while(vm.heap().is_incremental_sweep_active()){VERIFY(native_us()<end);Core::Timer::pump();}}
static void parse(JS::VM& vm,JS::Realm& realm,StringView html,bool scripting=true){
    VERIFY(html.length()<=max_bytes);VERIFY(!String::from_utf8(html).is_error());reset();
    vm.get_global_object().define_direct_property(key("document"sv),wrap(realm,1),JS::Attribute::Writable|JS::Attribute::Configurable);
    auto* tokenizer=rust_html_tokenizer_create_from_utf8(reinterpret_cast<uint8_t const*>(html.characters_without_null_termination()),html.length());VERIFY(tokenizer);
    rust_html_tokenizer_set_input_stream_closed(tokenizer,true);auto* parser=rust_html_parser_create();VERIFY(parser);
    for(unsigned turn=0;;++turn){
        VERIFY(turn<16);auto result=rust_html_parser_run_document(parser,tokenizer,&tree,scripting,false);
        if(result==RustFfiHtmlParserRunResult::Ok)break;
        VERIFY(result==RustFfiHtmlParserRunResult::ExecuteScript);auto id=rust_html_parser_take_pending_script(parser);VERIFY(id);
        if(attribute(id,"src"sv).has_value())deny("external-script");
        if(!node(id).script_started){node(id).script_started=true;++tree.scripts;auto source=text_content(id);collect(vm);run(vm,realm,source.bytes_as_string_view());}
    }
    VERIFY(tree.stopped);rust_html_parser_pop_all_open_elements(parser);rust_html_parser_destroy(parser);rust_html_tokenizer_destroy(tokenizer);
}
extern "C" void init(){
    printf("LIBWEB|BOOT|upstream-Rust-tree-builder|experimental-tree-host\n");
    UErrorCode status=U_ZERO_ERROR;udata_setCommonData(icudt78_dat,&status);VERIFY(U_SUCCESS(status));udata_setFileAccess(UDATA_NO_FILES,&status);u_init(&status);VERIFY(U_SUCCESS(status));
    auto vm=JS::VM::create();auto context=JS::Realm::initialize_host_defined_realm(*vm,{},{});VERIFY(!context.is_error());auto execution=context.release_value();auto& realm=*execution->realm;
    parse(*vm,realm,R"HTML(<!doctype html><html><head><title>Fixture</title></head><body><h1 id="greeting">Hello &amp; κόσμε</h1><script>
    const h=document.getElementById('greeting');if(h.textContent!=='Hello & κόσμε')throw new Error('parser text mismatch');
    h.textContent='Updated é';const p=document.createElement('p');p.id='added';p.textContent='LibWeb + LibJS';document.body.appendChild(p);globalThis.savedNode=h;
    </script></body></html>)HTML"sv);
    VERIFY(tree.scripts==1&&text_content(find_id(1,"greeting"sv))=="Updated é"sv&&text_content(find_id(1,"added"sv))=="LibWeb + LibJS"sv);
    printf("LIBWEB|CHECK|HTML-entities-and-inline-JavaScript-mutation\n");
    collect(*vm);check(*vm,realm,"savedNode===document.getElementById('greeting') && savedNode.textContent==='Updated é'"sv);
    printf("LIBWEB|CHECK|wrapper-identity-and-GC-survival\n");
    check(*vm,realm,"(()=>{try{document.body.appendChild({id:1});return false;}catch(e){return e instanceof TypeError;}})() && typeof fetch==='undefined' && typeof readFile==='undefined'"sv);
    printf("LIBWEB|CHECK|forged-node-and-unprovided-IO-denied\n");
    parse(*vm,realm,"<!doctype html><title>Recovery</title><p id=p>one<b>two</p>three</b>"sv,false);
    VERIFY(find_tag(1,"html"sv)&&find_tag(1,"head"sv)&&text_content(find_id(1,"p"sv))=="onetwo"sv&&tree.errors>0);
    check(*vm,realm,"(()=>{try{savedNode.textContent;return false;}catch(e){return e instanceof TypeError;}})()"sv);
    printf("LIBWEB|CHECK|implied-elements-malformed-repair-and-stale-handle-denial\n");
    parse(*vm,realm,"<!doctype html><table id=t>outside<tr><td id=c>cell</table>"sv,false);
    auto table=find_id(1,"t"sv);VERIFY(table&&node(node(table).children[0]).name=="tbody"sv);VERIFY(text_content(find_tag(1,"body"sv))=="outsidecell"sv);
    printf("LIBWEB|CHECK|table-foster-parenting-and-implied-tbody\n");
    parse(*vm,realm,"<!doctype html><template id=t><p id=hidden>inside</p></template><p id=visible>outside</p>"sv,false);
    auto temp=find_id(1,"t"sv);VERIFY(temp&&node(temp).content&&text_content(node(temp).content)=="inside"sv&&!find_id(1,"hidden"sv)&&find_id(1,"visible"sv));
    printf("LIBWEB|CHECK|template-content-isolation\n");
    for(unsigned round=0;round<8;++round){parse(*vm,realm,"<!doctype html><p id=x>again &amp; é</p>"sv,false);check(*vm,realm,"document.getElementById('x').textContent==='again & é'"sv);collect(*vm);}
    printf("LIBWEB|CHECK|eight-parser-reset-and-GC-rounds\n");
#ifdef NATIVE_WEB_TEST_DENIAL
    printf("LIBWEB|CHECK|testing-unported-SVG-denial\n");parse(*vm,realm,"<!doctype html><svg><circle/></svg>"sv,false);VERIFY_NOT_REACHED();
#endif
    printf("LIBWEB|PASS|HTML-tree-and-LibJS-mutation\n");
    (void)vm.leak_ref();(void)execution.leak_ptr();
}
extern "C" void notified(unsigned){VERIFY_NOT_REACHED();}
