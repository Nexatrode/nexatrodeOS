/* SPDX-License-Identifier: BSD-2-Clause */
#include "native_fonts.h"
#include "parser_bridge.h"
#include "native_realm.h"
#include "headless_page.h"
#include "native_css.h"
#include "layout_host.h"
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/DOM/Element.h>
#include <LibCore/EventLoop.h>
#include <LibGC/Root.h>
#include <LibGC/Weak.h>
#include <LibJS/Runtime/Intrinsics.h>
#include <LibJS/Runtime/Realm.h>
#include <LibJS/Runtime/VM.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibJS/Script.h>
#include <LibWeb/Bindings/HostDefined.h>
#include <LibWeb/Bindings/Intrinsics.h>
#include <LibWeb/Bindings/PrincipalHostDefined.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/CSS/FontFaceSet.h>
#include <LibWeb/CSS/CSSStyleSheet.h>
#include <LibWeb/CSS/CSSRuleList.h>
#include <LibWeb/CSS/Parser/Parser.h>
#include <LibWeb/CSS/StyleComputer.h>
#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <LibGfx/Font/Font.h>
#include <unicode/uclean.h>
#include <unicode/udata.h>
#include <stdio.h>
extern "C" unsigned char const icudt78_dat[];
static void collect(JS::VM& vm) {vm.heap().collect_garbage();}
static void check(JS::VM& vm,JS::Realm& realm,StringView text) {
    auto script=JS::Script::parse(text,realm,"native-document"sv);
    VERIFY(!script.is_error());
    auto result=vm.run(*script.release_value());
    if(result.is_error()){printf("LIBWEB|ERROR|script-exception\n");VERIFY_NOT_REACHED();}
    VERIFY(result.release_value().to_boolean());
}
static void property(Web::DOM::Document& document,StringView id,Web::CSS::PropertyID key,StringView expected) {
    auto node=document.get_element_by_id(MUST(FlyString::from_utf8(id)));
    VERIFY(node && node->computed_properties());
    auto actual=node->computed_properties()->property(key).to_string(Web::CSS::SerializationMode::Normal);
    if(actual!=expected)printf("LIBWEB|CSS-MISMATCH|%.*s|got=%.*s|wanted=%.*s\n",int(id.length()),id.characters_without_null_termination(),int(actual.bytes_as_string_view().length()),actual.bytes_as_string_view().characters_without_null_termination(),int(expected.length()),expected.characters_without_null_termination());
    VERIFY(actual==expected);
}
static void css_checks(JS::VM& vm,JS::Realm& realm,Web::DOM::Document& document) {
    using Web::CSS::PropertyID;
    document.remove_all_children();
    NativeHTML::parse(document,R"HTML(<!doctype html><html id="root"><head></head><body><section id="parent"><p id="target" class="item" data-mode="on">hello</p><p id="peer">peer</p><span id="inherited">child</span><span id="empty"></span></section></body></html>)HTML"sv,false);
    NativeCSS::install(document,R"CSS(
      /* Real selectors, specificity, source order and !important. */
      :root { font-size: 18px; }
      body { color: #123456; font-family: sans-serif; font-size: 20px; }
      section { color: #008000; background-color: #334455; }
      p { color: #ff0000; width: 10px; }
      .item { color: #0000ff; }
      #target { color: #663399; width: 120px; margin-left: 2em; height: 2rem; }
      #target { width: 144px; }
      section > p[data-mode="on"] { background-color: #aabbcc; }
      .item + p { color: #ff8800; }
      #target { color: #010203 !important; }
      .item.changed { color: #abcdef !important; }
      #parent.changed { color: #112233; font-size: 24px; }
      section.changed > .item { width: 200px !important; }
      #peer { background-color: inherit; }
      #inherited { width: initial; }
      #empty:empty { width: 88px; }
    )CSS"sv);
    document.update_style();
    property(document,"target"sv,PropertyID::Color,"rgb(1, 2, 3)"sv);
    property(document,"target"sv,PropertyID::Width,"144px"sv);
    property(document,"target"sv,PropertyID::MarginLeft,"40px"sv);
    property(document,"root"sv,PropertyID::FontSize,"18px"sv);
    property(document,"target"sv,PropertyID::Height,"36px"sv);
    property(document,"target"sv,PropertyID::BackgroundColor,"rgb(170, 187, 204)"sv);
    property(document,"peer"sv,PropertyID::Color,"rgb(255, 136, 0)"sv);
    printf("LIBWEB|CHECK|CSS-selectors-specificity-source-order-important\n");
    property(document,"inherited"sv,PropertyID::Color,"rgb(0, 128, 0)"sv);
    property(document,"inherited"sv,PropertyID::FontSize,"20px"sv);
    property(document,"inherited"sv,PropertyID::Width,"auto"sv);
    property(document,"peer"sv,PropertyID::BackgroundColor,"rgb(51, 68, 85)"sv);
    property(document,"empty"sv,PropertyID::Width,"88px"sv);
    printf("LIBWEB|CHECK|CSS-inheritance-and-initial-values\n");
    auto& loop=Web::HTML::main_thread_event_loop();
    loop.task_queue().add(Web::HTML::Task::create(vm,Web::HTML::Task::Source::DOMManipulation,nullptr,GC::create_function(vm.heap(),[&]{
        check(vm,realm,"(()=>{document.getElementById('parent').className='changed';document.getElementById('target').setAttribute('data-mode','off');return true})()"sv);
        // Force the conservative document-version recovery path: these
        // mutations bump dom_tree_version(), but do not leave a dirty flag
        // for the event-loop style flush to observe.
        document.set_needs_style_update(false);
        document.set_child_needs_style_update(false);
        document.for_each_in_inclusive_subtree([](Web::DOM::Node& node){
            node.set_needs_style_update(false);
            node.set_child_needs_style_update(false);
            return Web::TraversalDecision::Continue;
        });
    })));
    loop.process(); // The native task boundary must flush dirty styles itself.
    VERIFY(!document.needs_style_update() && !document.child_needs_style_update());
    property(document,"inherited"sv,PropertyID::Color,"rgb(17, 34, 51)"sv);
    property(document,"inherited"sv,PropertyID::FontSize,"24px"sv);
    property(document,"target"sv,PropertyID::Width,"200px"sv);
    property(document,"target"sv,PropertyID::MarginLeft,"48px"sv);
    property(document,"target"sv,PropertyID::BackgroundColor,"transparent"sv);
    printf("LIBWEB|CHECK|JS-class-and-attribute-style-updates\n");
    printf("LIBWEB|CHECK|CSS-dom-version-recovery-after-dirty-flags-cleared\n");
    check(vm,realm,"(()=>{let p=document.getElementById('peer');document.getElementById('parent').removeChild(p);document.getElementById('target').appendChild(p);p.textContent='moved';return true})()"sv);
    document.update_style();collect(vm);
    property(document,"peer"sv,PropertyID::Color,"rgb(255, 0, 0)"sv);
    property(document,"peer"sv,PropertyID::FontSize,"24px"sv);
    printf("LIBWEB|CHECK|JS-reparent-text-and-style-GC\n");
    for(unsigned i=0;i<8;++i) {
        check(vm,realm,i%2 ? "(document.getElementById('parent').className='changed',document.getElementById('empty').textContent='x',true)"sv : "(document.getElementById('parent').className='',document.getElementById('empty').textContent='',true)"sv);
        document.update_style();collect(vm);
        property(document,"inherited"sv,PropertyID::FontSize,i%2 ? "24px"sv : "20px"sv);
        property(document,"empty"sv,PropertyID::Width,i%2 ? "auto"sv : "88px"sv);
    }
    // Exercise the same text node twice without another mutation masking a
    // stale text dirty flag. Both updates must flush at the task boundary.
    for(unsigned i=0;i<2;++i) {
        auto source=i ? "(document.getElementById('empty').firstChild.data='again',true)"sv : "(document.getElementById('empty').firstChild.data='',true)"sv;
        loop.task_queue().add(Web::HTML::Task::create(vm,Web::HTML::Task::Source::DOMManipulation,nullptr,GC::create_function(vm.heap(),[&,source]{check(vm,realm,source);})));
        loop.process();
        VERIFY(!document.needs_style_update() && !document.child_needs_style_update());
        property(document,"empty"sv,PropertyID::Width,i ? "auto"sv : "88px"sv);
    }
    printf("LIBWEB|CHECK|eight-JS-style-recompute-and-GC-rounds\n");
    NativeCSS::install(document,R"CSS(
      @import url(https://example.invalid/never.css);
      #target { color: not-a-color; width: nonsense; }
      #target { color: #102030; width: 77px; }
    )CSS"sv);
    document.update_style();collect(vm);
    property(document,"target"sv,PropertyID::Color,"rgb(16, 32, 48)"sv);
    property(document,"target"sv,PropertyID::Width,"77px"sv);
    printf("LIBWEB|CHECK|CSS-invalid-declaration-recovery-and-no-import-fetch\n");
}
extern "C" void init() {
    Core::EventLoop native_loop;
    printf("LIBWEB|BOOT|native-upstream-Document\n");
    UErrorCode status=U_ZERO_ERROR;udata_setCommonData(icudt78_dat,&status);VERIFY(U_SUCCESS(status));udata_setFileAccess(UDATA_NO_FILES,&status);u_init(&status);VERIFY(U_SUCCESS(status));
    NativeDocument::install_fonts();
    auto const& fm=NativeDocument::font_metrics();
    printf("LIBWEB|FONT|units=%u|glyphs=%u|ascent=%d|descent=%d|x=%d|zero=%u\n",fm.units,fm.glyphs,fm.ascent,fm.descent,fm.x_height,fm.zero_advance);
    auto font=Web::Platform::FontPlugin::the().default_font(16);VERIFY(font && font->pixel_metrics().x_height>0 && font->glyph_width('0')>0);
    printf("LIBWEB|CHECK|real-embedded-TrueType-metrics\n");
    auto vm=JS::VM::create();NativeDocument::set_vm(*vm);
    vm->set_agent(Web::HTML::SimilarOriginWindowAgent::create(vm->heap()));
    auto context=JS::Realm::initialize_host_defined_realm(*vm,{},{});VERIFY(!context.is_error());auto execution=context.release_value();auto& realm=*execution->realm;
    auto client=realm.heap().allocate<NativeWeb::HeadlessPageClient>();auto page=Web::Page::create(*vm,client);client->attach(*page);
    auto settings=realm.create<NativeDocument::Settings>(execution->copy());
    auto intrinsics=realm.create<Web::Bindings::Intrinsics>(realm);
    realm.set_host_defined(make<Web::Bindings::PrincipalHostDefined>(settings,intrinsics,page));
    printf("LIBWEB|CHECK|native-principal-realm-and-page\n");
    printf("LIBWEB|STEP|create-document\n");
    auto document=GC::make_root(Web::DOM::Document::create(realm));settings->document=*document;
    VERIFY(document->node_type()==9 && !document->has_children());
    VERIFY(client->documents_created==1);
    printf("LIBWEB|CHECK|upstream-Document-constructed-and-initialized\n");
    vm->get_global_object().define_direct_property(JS::PropertyKey(Utf16String::from_utf8("document"sv)),document.ptr(),JS::Attribute::Configurable);
    check(*vm,realm,"document.nodeType===9 && document.nodeName==='#document' && document.URL==='about:blank' && document.readyState==='complete' && !document.hasChildNodes()"sv);
    printf("LIBWEB|CHECK|generated-Document-and-Node-properties\n");
    collect(*vm);check(*vm,realm,"document.URL==='about:blank' && typeof fetch==='undefined' && typeof readFile==='undefined' && typeof document.createElement==='function'"sv);
    printf("LIBWEB|CHECK|Document-GC-and-limited-authority\n");
    unsigned task_count=0;auto& loop=Web::HTML::main_thread_event_loop();
    loop.task_queue().add(Web::HTML::Task::create(*vm,Web::HTML::Task::Source::DOMManipulation,nullptr,GC::create_function(vm->heap(),[&]{++task_count;})));
    loop.process();VERIFY(task_count==1);
    printf("LIBWEB|CHECK|native-HTML-task-loop\n");
    auto sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(realm),""sv,{});
    VERIFY(sheet->rules().length()==0 && !sheet->disabled());
    sheet->set_disabled(true);VERIFY(sheet->disabled());sheet->set_disabled(false);VERIFY(!sheet->disabled());
    collect(*vm);VERIFY(document->fonts()->status()==Web::Bindings::FontFaceSetLoadStatus::Loaded);
    VERIFY(sheet->rules().length()==0);
    printf("LIBWEB|CHECK|real-empty-stylesheet-and-font-set-after-GC\n");
#ifdef NATIVE_DOCUMENT_DENY_CSS
    printf("LIBWEB|CHECK|testing-nonempty-stylesheet-denial\n");
    (void)Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(realm),"body { color: red }"sv,{});
    VERIFY_NOT_REACHED();
#endif
    NativeHTML::parse(*document,R"HTML(<!doctype html><html><head><title>Native</title></head><body><h1 id="greeting">Hello &amp; κόσμε</h1><script>
    const h=document.getElementById('greeting');if(h.textContent!=='Hello & κόσμε')throw new Error('text mismatch');
    h.textContent='Updated é';globalThis.savedNode=h;
    const p=document.createElement('p');p.id='added';p.textContent='real DOM';h.parentNode.appendChild(p);
    </script></body></html>)HTML"sv,true);
    VERIFY(NativeHTML::script_count()==1);
    check(*vm,realm,"savedNode===document.getElementById('greeting') && savedNode.textContent==='Updated é' && document.getElementById('added').textContent==='real DOM'"sv);
    printf("LIBWEB|CHECK|HTML-parser-and-JavaScript-mutate-real-DOM\n");
    collect(*vm);check(*vm,realm,"savedNode.parentNode===document.getElementById('added').parentNode"sv);
    printf("LIBWEB|CHECK|mutated-upstream-DOM-survives-GC\n");
    check(*vm,realm,R"JS((()=>{
        const p=document.getElementById('added');const parent=p.parentNode;
        const list=parent.childNodes;const count=list.length;
        parent.removeChild(p);
        if(p.parentNode!==null || document.getElementById('added')!==null || list.length!==count-1)return false;
        parent.insertBefore(p,parent.firstChild);
        p.id='renamed';
        if(parent.firstChild!==p || document.getElementById('added')!==null || document.getElementById('renamed')!==p || list.length!==count)return false;
        p.firstChild.data='edited';
        return p.textContent==='edited' && p.firstChild.nodeType===3;
    })())JS"sv);
    printf("LIBWEB|CHECK|real-removal-reinsertion-ID-cache-and-live-NodeList\n");
    check(*vm,realm,R"JS((()=>{
        let denied=0;const p=document.getElementById('renamed');
        try{p.appendChild(p.parentNode);}catch(e){if(e.name==='HierarchyRequestError')denied++;}
        try{p.appendChild({});}catch(e){if(e instanceof TypeError)denied++;}
        try{document.createElement('bad name');}catch(e){if(e.name==='InvalidCharacterError')denied++;}
        try{document.createElement('custom-widget');}catch(e){if(e.name==='NotSupportedError')denied++;}
        return denied===4 && typeof fetch==='undefined' && typeof readFile==='undefined' && typeof p.requestFullscreen==='undefined' && typeof p.computedStyleMap==='undefined';
    })())JS"sv);
    printf("LIBWEB|CHECK|upstream-mutation-errors-and-unprovided-APIs\n");
    document->remove_all_children();
    NativeHTML::parse(*document,"<!doctype html><table id=t>outside<tr><td id=c>cell</table>"sv,false);
    check(*vm,realm,"document.getElementById('t').firstChild.tagName==='TBODY' && document.getElementById('c').textContent==='cell' && savedNode.textContent==='Updated é' && !savedNode.isConnected"sv);
    printf("LIBWEB|CHECK|table-repair-and-detached-node-lifetime\n");
    for(unsigned i=0;i<8;++i){
        document->remove_all_children();NativeHTML::parse(*document,"<!doctype html><title>Recover</title><p id=x>one<b>two</p>three</b>"sv,false);
        check(*vm,realm,"document.getElementById('x').textContent==='onetwo'"sv);collect(*vm);
    }
    printf("LIBWEB|CHECK|eight-real-parser-reloads-and-GC\n");
    css_checks(*vm,realm,*document);
    NativeLayout::checks(*document,*page);
#ifdef NATIVE_CSS_DENY_STATE
    printf("LIBWEB|CHECK|testing-unprovided-CSS-state\n");
    NativeCSS::install(*document,"body:hover { color: red; }"sv);
    document->update_style();VERIFY_NOT_REACHED();
#endif
#ifdef NATIVE_HTML_DENY_NAMESPACE
    document->remove_all_children();printf("LIBWEB|CHECK|testing-unprovided-namespace-denial\n");
    NativeHTML::parse(*document,"<!doctype html><svg><circle/></svg>"sv,false);VERIFY_NOT_REACHED();
#endif
    printf("LIBWEB|PASS|native-upstream-Document\n");
    // VM/realm intentionally retain process lifetime, matching the earlier native
    // VM fixture; no VM teardown or rendered page is claimed by this milestone.
    (void)vm.leak_ref();(void)execution.leak_ptr();
}
extern "C" void notified(unsigned) { VERIFY_NOT_REACHED(); }
