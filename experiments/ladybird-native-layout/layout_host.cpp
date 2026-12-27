/* SPDX-License-Identifier: BSD-2-Clause */
#include "layout_host.h"
#include "native_css.h"
#include "parser_bridge.h"
#include <AK/TemporaryChange.h>
#include <LibGC/Root.h>
#include <LibJS/Script.h>
#include <LibJS/Runtime/ValueInlines.h>
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/CSS/StyleComputer.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/HTML/BrowsingContext.h>
#include <LibWeb/HTML/TraversableNavigable.h>
#include <LibWeb/HTML/HTMLDivElement.h>
#include <LibWeb/HTML/HTMLParagraphElement.h>
#include <LibWeb/HTML/HTMLSpanElement.h>
#include <LibWeb/HTML/HTMLHeadingElement.h>
#include <LibWeb/HTML/EventLoop/EventLoop.h>
#include <LibWeb/Layout/BlockFormattingContext.h>
#include <LibWeb/Layout/TreeBuilder.h>
#include <LibWeb/Layout/Viewport.h>
#include <LibGfx/TextLayout.h>
#include <LibWeb/Platform/FontPlugin.h>
#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE
#    include <LibWeb/Painting/ViewportPaintable.h>
#    include <LibWeb/Painting/DisplayList.h>
#    include <LibWeb/Painting/DisplayListResourceStorage.h>
#endif
#include <stdio.h>
namespace NativeLayout {
static bool real_elements=false;
bool real_elements_enabled(){return real_elements;}
void enable_real_elements(){real_elements=true;}
struct Geometry {String id;double x,y,width,height;size_t lines;};
static Vector<Geometry> geometry;
static unsigned passes=0;
void layout(Web::DOM::Document& document){if(document.navigable())document.run_native_layout();}
static Geometry get(StringView id) {
    for(auto const& g:geometry)if(g.id==id)return g;
    printf("LIBWEB|LAYOUT-MISSING|%.*s\n",int(id.length()),id.characters_without_null_termination());VERIFY_NOT_REACHED();
}
static void record(Web::Layout::LayoutState const& state,Web::Layout::Viewport const& viewport) {
    geometry.clear();
    viewport.for_each_in_inclusive_subtree_of_type<Web::Layout::Box>([&](auto const& box){
        auto* node=box.dom_node();auto* element=node ? as_if<Web::DOM::Element>(*node) : nullptr;
        if(!element || !element->id().has_value())return Web::TraversalDecision::Continue;
        auto const& used=state.get(box);
        geometry.append({element->id()->to_string(),used.offset.x().to_double(),used.offset.y().to_double(),used.content_width().to_double(),used.content_height().to_double(),used.line_boxes.size()});
        return Web::TraversalDecision::Continue;
    });
    ++passes;
}
static void script(Web::DOM::Document& document,StringView text) {
    auto parsed=JS::Script::parse(text,document.realm(),"native-layout"sv);VERIFY(!parsed.is_error());
    auto completion=document.vm().run(*parsed.release_value());VERIFY(!completion.is_error());VERIFY(completion.release_value().to_boolean());
}
void checks(Web::DOM::Document& document,Web::Page& page) {
    using namespace Web;
    auto font=Platform::FontPlugin::the().default_font(12);VERIFY(font);
    auto text="ffi"_utf16;auto glyphs=Gfx::shape_text({},0,text.utf16_view(),*font,Gfx::GlyphRun::TextType::Ltr);
    VERIFY(glyphs->glyphs().size()<3 && glyphs->width()>0);
    size_t length=0;for(auto const& glyph:glyphs->glyphs())length+=glyph.length_in_code_units;
    VERIFY(length==3);
    printf("LIBWEB|CHECK|native-OpenType-glyph-run-and-UTF16-clusters\n");
    document.remove_all_children();enable_real_elements();
    NativeHTML::parse(document,R"HTML(<!doctype html><html><head><title>Layout</title></head><body><div id="one"></div><div id="two"></div><h1 id="heading">Native Ladybird</h1><p id="text">This paragraph uses real glyph shaping and upstream line layout. It wraps at different viewport widths. <span id="inline">Office ffi café.</span></p></body></html>)HTML"sv,false);
    VERIFY(is<HTML::HTMLDivElement>(*document.get_element_by_id("one"_fly_string)));
    VERIFY(is<HTML::HTMLParagraphElement>(*document.get_element_by_id("text"_fly_string)));
    VERIFY(is<HTML::HTMLSpanElement>(*document.get_element_by_id("inline"_fly_string)));
    VERIFY(is<HTML::HTMLHeadingElement>(*document.get_element_by_id("heading"_fly_string)));
    printf("LIBWEB|CHECK|upstream-basic-HTML-element-cells\n");
    NativeCSS::install_ua(document,"html,body,div,p,h1,h2,h3,h4,h5,h6 {display:block;} head,title,script,style {display:none;} span {display:inline;}"sv);
    NativeCSS::install(document,"body {font-size:16px; font-family:sans-serif;} #one {height:40px;} #two {height:30px;} #heading {font-size:24px;} .changed {width:180px;}"sv);
    auto bc=GC::make_root(HTML::BrowsingContext::create_native_layout_context(page,document));
    auto nav=GC::make_root(HTML::TraversableNavigable::create_native_layout_viewport(page,document));
    VERIFY(document.browsing_context()==bc.ptr() && document.navigable()==nav.ptr() && nav->active_document()==&document && document.is_fully_active());
    nav->set_viewport_size({320,600});
    printf("LIBWEB|CHECK|real-local-browsing-context-and-viewport\n");
    document.update_layout(DOM::UpdateLayoutReason::Debugging);
    auto one=get("one"sv);auto two=get("two"sv);auto narrow=get("text"sv);
    printf("LIBWEB|GEOMETRY|one=%.2f,%.2f,%.2f,%.2f|two-y=%.2f|text-lines=%zu|text-h=%.2f\n",one.x,one.y,one.width,one.height,two.y,narrow.lines,narrow.height);
    VERIFY(one.width==320 && one.height==40 && two.y==40 && two.height==30 && narrow.lines>=2);
    printf("LIBWEB|CHECK|upstream-block-positions-and-inline-wrapping\n");
    nav->set_viewport_size({800,600});document.update_layout(DOM::UpdateLayoutReason::Debugging);
    auto wide=get("text"sv);VERIFY(get("one"sv).width==800 && wide.lines<narrow.lines && wide.height<narrow.height);
    printf("LIBWEB|CHECK|viewport-resize-reflows-real-layout\n");
    auto before=passes;auto& loop=HTML::main_thread_event_loop();
    loop.task_queue().add(HTML::Task::create(document.vm(),HTML::Task::Source::DOMManipulation,nullptr,GC::create_function(document.heap(),[&]{script(document,"(document.getElementById('text').className='changed',true)"sv);})));
    loop.process();VERIFY(passes>before && get("text"sv).width==180 && get("text"sv).lines>wide.lines);
    printf("LIBWEB|CHECK|JS-class-change-event-turn-relayout\n");
    for(unsigned i=0;i<6;++i) {
        script(document,i%2 ? "(document.getElementById('text').textContent='Longer text with ffi ligatures and words that need to wrap across several lines in this narrow paragraph.',true)"sv : "(document.getElementById('text').textContent='short',true)"sv);
        document.update_layout(DOM::UpdateLayoutReason::Debugging);document.heap().collect_garbage();
        VERIFY(get("text"sv).width==180 && get("text"sv).height>0);
    }
    printf("LIBWEB|CHECK|six-text-relayout-and-GC-rounds\n");
#ifdef NATIVE_LAYOUT_DENY_DISPLAY
    printf("LIBWEB|CHECK|testing-unprovided-layout-display\n");
    NativeCSS::install(document,"#text {display:flex;}"sv);
    document.update_layout(DOM::UpdateLayoutReason::Debugging);
    VERIFY_NOT_REACHED();
#endif
}
}
namespace Web::DOM {
void Document::run_native_layout() {
    auto nav=navigable();if(!nav || nav->active_document()!=this)return;
    VERIFY(!m_is_running_update_layout);
    TemporaryChange guard(m_is_running_update_layout,true);
    update_style();
    if(layout_is_up_to_date())return;
    // Full-tree construction is deliberately conservative for the first
    // headless layout host. Geometry is produced by the upstream algorithms.
    set_needs_full_layout_tree_update(true);
    Layout::TreeBuilder builder;m_layout_root=as<Layout::Viewport>(*builder.build(*this));
    set_needs_full_layout_tree_update(false);
    u32 count=0;
    m_layout_root->for_each_in_inclusive_subtree([&](auto& node){
        VERIFY(++count<=2048);
        if(auto* styled=as_if<Layout::NodeWithStyle>(node))styled->set_layout_index(count-1);
        node.recompute_containing_block({});
        return Web::TraversalDecision::Continue;
    });
    Layout::LayoutState state;state.ensure_capacity(count);
    auto rect=nav->viewport_rect();auto& viewport_state=state.get_mutable(*m_layout_root);
    viewport_state.set_content_width(rect.width());viewport_state.set_content_height(rect.height());
    if(auto* root=document_element();root && root->unsafe_layout_node())state.get_mutable(as<Layout::NodeWithStyleAndBoxModelMetrics>(*root->unsafe_layout_node())).set_content_width(rect.width());
    {
        Layout::BlockFormattingContext context(state,Layout::LayoutMode::Normal,*m_layout_root,nullptr);
        context.run(Layout::AvailableSpace(Layout::AvailableSize::make_definite(rect.width()),Layout::AvailableSize::make_definite(rect.height())));
    }
    NativeLayout::record(state,*m_layout_root);
#ifdef NATIVE_LAYOUT_PAINTABLE_CANDIDATE
    state.commit(*m_layout_root);
    VERIFY(unsafe_paintable());
    // LayoutState::commit builds the upstream paintable tree, but scroll
    // frames are assigned by the viewport paintable in a separate pass.
    // Without this pass overflowing elements have no frame index, so wheel
    // hit targets cannot route scrolling and PaintScrollBar has no geometry.
    unsafe_paintable()->assign_scroll_frames();
    unsafe_paintable()->assign_accumulated_visual_contexts();
    printf("LIBWEB|PAINTABLE-TREE|committed\n");
    printf("LIBWEB|CHECK|upstream-paintable-tree-committed\n");
    Painting::DisplayListResourceStorage resources;
    auto display_list = record_display_list(HTML::PaintConfig {}, resources);
    VERIFY(display_list);
    u32 display_list_commands = 0;
    display_list->for_each_command_header([&](auto const&, auto) { ++display_list_commands; });
    VERIFY(display_list_commands > 0 && display_list_commands < 32768);
    printf("LIBWEB|CHECK|upstream-display-list-recorded|commands=%u\n", display_list_commands);
#endif
    m_layout_root->for_each_in_inclusive_subtree([](auto& node){node.reset_needs_layout_update();return Web::TraversalDecision::Continue;});
    // LayoutState::commit creates paintables. Geometry-only tests stop before
    // that boundary; no fake paint tree or GPU completion is supplied.
}
}
