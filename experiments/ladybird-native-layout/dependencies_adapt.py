#!/usr/bin/env python3
"""Portable lifetime support and explicit unsupported geometry services."""
from prepare import STAGE,HERE
from adapt import function
from extend import patch
from viewport_adapt import extract

def main():
    web=STAGE/'source/Libraries/LibWeb';p=STAGE/'profile'
    bc=p/'BrowsingContext.cpp'
    if 'HTML::WindowProxy* BrowsingContext::window_proxy()' not in bc.read_text():
        bc.write_text(bc.read_text()+extract('HTML/BrowsingContext.cpp','Web::HTML',['HTML::WindowProxy* BrowsingContext::window_proxy()']))
    history=(web/'HTML/SessionHistoryEntry.cpp').read_text()
    original=function(history,'SessionHistoryEntry::SessionHistoryEntry()')
    history=history.replace(original,'''SessionHistoryEntry::SessionHistoryEntry()
    : m_navigation_api_key(Crypto::generate_random_uuid())
    , m_navigation_api_id(Crypto::generate_random_uuid())
{
    // Local geometry context has no History/Navigation API. Serialized API
    // state remains absent, never returned as a counterfeit serialization.
}''')
    (p/'SessionHistoryEntry.cpp').write_text(history)
    resources=extract('Crypto/Crypto.cpp','Web::Crypto',['String generate_random_uuid()'])
    resources+=extract('Painting/DisplayListResourceStorage.cpp','Web::Painting',['DisplayListResourceStorage::~DisplayListResourceStorage() = default;'])
    resources+=extract('Page/AutoScrollHandler.cpp','Web',['void AutoScrollHandler::visit_edges('])
    middle=extract('Page/MiddleButtonScrollHandler.cpp','Web',['MiddleButtonScrollHandler::~MiddleButtonScrollHandler()', 'void MiddleButtonScrollHandler::visit_edges('])
    middle=patch(middle,'MiddleButtonScrollHandler::~MiddleButtonScrollHandler()', 'VERIFY(!m_container_element->document().unsafe_paintable()); // No presentation in this input-free context.')
    resources+=middle
    resources+=extract('Page/DragAndDropEventHandler.cpp','Web',['void DragAndDropEventHandler::visit_edges('])
    resources+=extract('Layout/FieldSetBox.cpp','Web::Layout',['GC::Ptr<LegendBox const> FieldSetBox::rendered_legend() const'])
    resources+=extract('Layout/ListItemMarkerBox.cpp','Web::Layout',['bool ListItemMarkerBox::counter_style_is_rendered_with_custom_image(', 'Optional<String> ListItemMarkerBox::text() const', 'CSSPixels ListItemMarkerBox::relative_size() const'])
    resources+=extract('Compositor/CompositorHost.cpp','Web::Compositor',['CompositorContextHandle::~CompositorContextHandle()'])
    (p/'NativeViewportResources.cpp').write_text(resources)
    gfx=STAGE/'source/Libraries/LibGfx'
    color=(gfx/'ColorSpace.cpp').read_text();a=color.index('namespace Gfx {');b=color.index('ColorSpace::ColorSpace()')
    color=color[:b]+'''ColorSpace::~ColorSpace() {
// ColorSpace is movable. A moved-from instance has no implementation object;
// the native profile must tolerate that state just like the upstream owner.
auto* implementation = m_color_space.leak_ptr();
if (!implementation)
    return;
VERIFY(!implementation->color_space);
(void)implementation->color_space.release();
delete implementation;
}
}\n'''
    # Preserve the actual upstream opaque implementation definitions, never
    # invent Skia objects. No rendering backend may populate the color cache.
    yuv=(gfx/'YUVData.cpp').read_text();a=yuv.index('namespace Gfx {');b=yuv.index('static ErrorOr<size_t> checked_plane_size')
    color+='\n'+yuv[:b].replace('#include <RustFFI.h>\n','')+'YUVData::~YUVData() = default;\n}\n'
    color+='\n#include <LibMedia/VideoFrame.h>\nnamespace Media { VideoFrame::~VideoFrame() = default; }\n'
    filter_=(gfx/'Filter.cpp').read_text();prefix=filter_[:filter_.index('namespace Gfx {')]
    color+=prefix+'namespace Gfx { Filter::~Filter() = default; }\n'
    (p/'NativeGfxLifetimes.cpp').write_text(color)
    document=p/'Document.cpp'
    document.write_text(patch(document.read_text(),'void Document::schedule_html_parser_end_check()', 'VERIFY(!m_parser && !m_html_parser_end_state); // Parsing is driven by the native Rust parser host.'))
    element=p/'Element.cpp';text=element.read_text()
    text=patch(text,'static void invalidate_content_blocker_style_if_needed(', '// No content-blocker service or stylesheet is exposed by the native host.')
    text=patch(text,'void Element::maybe_invalidate_ordinals_for_list_owner(', 'if(auto layout=unsafe_layout_node())VERIFY(!layout->is_list_item_box());')
    text=patch(text,'Optional<SyntheticPseudoElement&> Element::get_synthetic_pseudo_element(', 'VERIFY(!m_pseudo_element_data);return {};')
    text=patch(text,'void Element::clear_synthetic_pseudo_element_layout_nodes()', 'VERIFY(!m_pseudo_element_data);')
    text=patch(text,'i32 Element::ordinal_value()', 'printf("LIBWEB|DENY|list-layout-unprovided\\n");VERIFY_NOT_REACHED();')
    element.write_text(text)
    form=(web/'HTML/FormAssociatedElement.cpp').read_text()
    form=patch(form,'bool FormAssociatedElement::enabled() const','printf("LIBWEB|DENY|form-controls-unprovided\\n");VERIFY_NOT_REACHED();')
    (p/'FormAssociatedElement.cpp').write_text(form)
    scope=(web/'CSS/StyleScope.cpp').read_text()
    scope=patch(scope,'void StyleScope::for_each_stylesheet(', 'VERIFY(node().is_document());NativeCSS::for_each_sheet(document(),cascade_origin,callback);')
    scope=patch(scope,'void StyleScope::build_counter_style_cache()', '''VERIFY(node().is_document());
// Native UA policy provides genuine upstream builtins directly. The bounded
// native parser does not admit author @counter-style rules or generated content.
m_registered_counter_styles.clear();
m_registered_counter_styles.set("decimal"_fly_string,CounterStyle::decimal());
m_registered_counter_styles.set("disc"_fly_string,CounterStyle::disc());
m_needs_counter_style_cache_update=false;''')
    declaration='namespace NativeCSS { void for_each_sheet(Web::DOM::Document const&,Web::CSS::CascadeOrigin,Function<void(Web::CSS::CSSStyleSheet&)> const&); }\n'
    scope=scope.replace('namespace Web::CSS {',declaration+'namespace Web::CSS {',1)
    (p/'StyleScope.cpp').write_text(scope)
    dump=(web/'Dump.cpp').read_text()
    dump=patch(dump,'void dump_tree(StringBuilder& builder, Layout::Node const& layout_node,', 'builder.append("(native headless layout tree; painting details unavailable)"sv);')
    (p/'Dump.cpp').write_text(dump)
    abstract=p/'AbstractElement.cpp';text=abstract.read_text()
    text=patch(text,'Optional<CSS::CountersSet const&> AbstractElement::counters_set()', 'VERIFY(!m_pseudo_element.has_value());return m_element->counters_set();')
    text=patch(text,'void AbstractElement::set_counters_set(', 'VERIFY(!m_pseudo_element.has_value());m_element->set_counters_set(move(counters_set));')
    abstract.write_text(text)
    formatting=p/'FormattingContext.cpp'
    formatting.write_text(patch(formatting.read_text(),'static Optional<CSS::SizeWithAspectRatio> appearance_none_text_input_auto_content_box_size(', 'VERIFY(!as_if<HTML::HTMLInputElement>(box.dom_node()));return {};'))
    # Preserve the upstream ASCII UAX #14 and grapheme fast paths verbatim.
    # The general ICU segmenter is not exposed in this first geometry fixture.
    segment=(STAGE/'source/Libraries/LibUnicode/Segmenter.cpp').read_text()
    prefix=segment[:segment.index('class SegmenterImpl')]
    prefix='\n'.join(line for line in prefix.splitlines() if not ('#include <unicode/' in line or '#include <LibUnicode/ICU.h>' in line or '#include <LibUnicode/Locale.h>' in line))+'\n'
    segment=prefix+'\n'.join(function(segment,s) for s in ['NonnullOwnPtr<Segmenter> Segmenter::create_for_ascii_grapheme(', 'OwnPtr<Segmenter> Segmenter::try_create_for_ascii_line('])
    segment+='\n}\n#include "native_segmenter.cpp"\n'
    (p/'Segmenter.cpp').write_text(segment)
    text=p/'Layout-TextNode.cpp'
    text.write_text(patch(text.read_text(),'static Utf16String apply_text_transform(','''VERIFY(text_transform==CSS::TextTransform::None);return string;
// Other text-transform values are not admitted by the native CSS profile.'''))
    # Keep upstream image-observer rebuilding intact. CSS background images
    # can now enter the bounded native resource profile, and replacing this
    # method with an empty-layer assertion turns a normal style update into a
    # fatal abort.
    node=p/'Layout-Node.cpp';text=node.read_text()
    text=patch(text,'void Node::prepare_for_detach_from_layout_tree()', '''if(auto* node_with_style=as_if<NodeWithStyle>(*this))node_with_style->clear_image_observers();''')
    node.write_text(text)

if __name__=='__main__':main()
