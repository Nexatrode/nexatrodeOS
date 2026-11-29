/* SPDX-License-Identifier: BSD-2-Clause */
#include "native_fonts.h"
#include "parser_bridge.h"
#include "native_realm.h"
#include "headless_page.h"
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
