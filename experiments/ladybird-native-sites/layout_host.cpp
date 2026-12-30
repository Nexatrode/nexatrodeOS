#include "paint.h"
#include "page_limits.h"
/* SPDX-License-Identifier: BSD-2-Clause */
#include <AK/Time.h>
#include "layout_host.h"
#include "native_css.h"
#include "native_fonts.h"
#include "parser_bridge.h"
#include <AK/TemporaryChange.h>
#include <AK/Array.h>
#include <AK/Vector.h>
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
#include <LibWeb/Layout/FormattingContext.h>
#include <LibWeb/Layout/TreeBuilder.h>
#include <LibWeb/Layout/Viewport.h>
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
#    include <LibWeb/Painting/DisplayList.h>
#    include <LibWeb/Painting/DisplayListResourceStorage.h>
#    include <LibWeb/Painting/DisplayListCommand.h>
#    include <LibWeb/Painting/ViewportPaintable.h>
#    include <LibWeb/Painting/AccumulatedVisualContext.h>
#    include "display_list_surface.h"
#    include "native_display_list.h"
#endif
#include "path_gradient.h"
#include "path_stroke_geometry.h"
#include <LibGfx/TextLayout.h>
#include <LibGfx/FilterImpl.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
namespace NativeLayout {
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
namespace Painting = Web::Painting;
// SVG pattern resources are separate display lists. Materialize the bounded
// primitive profile used by the native raster into one transparent tile; the
// outer path pass then applies coverage and repeats these pixels. Unsupported
// commands fail closed instead of silently painting a misleading solid fill.
static Optional<AK::Vector<u32>> native_pattern_tile_pixels(
    Painting::DisplayListResourceStorage const& resources,
    Painting::DisplayListPaintStyle const& style,
    u32 width, u32 height)
{
    if (!width || !height || width > 256 || height > 256 || static_cast<size_t>(width) * height > 65536)
        return {};
    auto const& resource = resources.display_list_resource(style.pattern_tile_display_list_id);
    auto bytes = resource.display_list->command_bytes();
    if (bytes.is_empty() || bytes.size() > 128 * 1024)
        return {};

    AK::Vector<u32> pixels;
    pixels.resize(static_cast<size_t>(width) * height);
    struct Scope { int tx, ty, left, top, right, bottom; };
    AK::Array<Scope, 16> scopes {};
    size_t depth = 0;
    int tx = 0, ty = 0, left = 0, top = 0, right = static_cast<int>(width), bottom = static_cast<int>(height);
    size_t offset = 0;
    size_t command_count = 0;
    auto blend = [](u32& destination, Gfx::Color color, unsigned coverage) {
        unsigned source_alpha = (static_cast<unsigned>(color.alpha()) * coverage + 127u) / 255u;
        if (!source_alpha)
            return;
        unsigned destination_alpha = destination >> 24;
        unsigned output_alpha = source_alpha + (destination_alpha * (255u - source_alpha) + 127u) / 255u;
        for (unsigned shift : { 16u, 8u, 0u }) {
            unsigned source = (color.value() >> shift) & 255u;
            unsigned old = (destination >> shift) & 255u;
            unsigned premultiplied = source * source_alpha
                + (old * destination_alpha * (255u - source_alpha) + 127u) / 255u;
            unsigned output = output_alpha ? (premultiplied + output_alpha / 2u) / output_alpha : 0;
            destination = (destination & ~(255u << shift)) | (min(255u, output) << shift);
        }
        destination = (destination & 0x00ffffffu) | (min(255u, output_alpha) << 24);
    };
    while (offset < bytes.size()) {
        if (++command_count > 1024 || offset + sizeof(Painting::DisplayListCommandHeader) > bytes.size())
            return {};
        auto header = Painting::read_display_list_object<Painting::DisplayListCommandHeader>(bytes.slice(offset));
        offset += sizeof(header);
        if (header.payload_size > bytes.size() - offset)
            return {};
        auto payload = bytes.slice(offset, header.payload_size);
        offset += header.payload_size;
        switch (header.type) {
        case Painting::DisplayListCommandType::Save:
            if (depth == scopes.size()) return {};
            scopes[depth++] = { tx, ty, left, top, right, bottom };
            break;
        case Painting::DisplayListCommandType::Restore:
            if (!depth) return {};
            --depth; tx = scopes[depth].tx; ty = scopes[depth].ty;
            left = scopes[depth].left; top = scopes[depth].top; right = scopes[depth].right; bottom = scopes[depth].bottom;
            break;
        case Painting::DisplayListCommandType::Translate: {
            auto command = Painting::read_display_list_object<Painting::Translate>(payload);
            tx += command.delta.x(); ty += command.delta.y();
            if (abs(tx) > 4096 || abs(ty) > 4096) return {};
            break;
        }
        case Painting::DisplayListCommandType::AddClipRect: {
            auto command = Painting::read_display_list_object<Painting::AddClipRect>(payload);
            left = max(left, command.rect.left() + tx); top = max(top, command.rect.top() + ty);
            right = min(right, command.rect.right() + tx); bottom = min(bottom, command.rect.bottom() + ty);
            break;
        }
        case Painting::DisplayListCommandType::FillRect: {
            auto command = Painting::read_display_list_object<Painting::FillRect>(payload);
            auto const& rect = command.rect;
            int x0 = max(left, rect.left() + tx), y0 = max(top, rect.top() + ty);
            int x1 = min(right, rect.right() + tx), y1 = min(bottom, rect.bottom() + ty);
            for (int y = y0; y < y1; ++y)
                for (int x = x0; x < x1; ++x)
                    blend(pixels[static_cast<size_t>(y) * width + x], command.color, 255);
            break;
        }
        case Painting::DisplayListCommandType::FillPath: {
            auto command = Painting::read_display_list_object<Painting::FillPath>(payload);
            if (command.paint_kind != Painting::PathPaintKind::Color || command.paint_style.type != Painting::DisplayListPaintStyleType::None
                || !command.opacity || command.opacity > 1 || !command.path_data.size
                || static_cast<size_t>(command.path_data.offset) + command.path_data.size > payload.size())
                return {};
            Gfx::Path path;
            path.impl().deserialize_from_bytes(payload.slice(command.path_data.offset, command.path_data.size));
            auto const& bounds = command.path_bounding_rect;
            int x0 = max(left, bounds.left() + tx), y0 = max(top, bounds.top() + ty);
            int x1 = min(right, bounds.right() + tx), y1 = min(bottom, bounds.bottom() + ty);
            for (int y = y0; y < y1; ++y) {
                for (int x = x0; x < x1; ++x) {
                    unsigned covered = 0;
                    for (float sy : { .25f, .75f }) for (float sx : { .25f, .75f })
                        covered += path.contains({ x - tx + sx, y - ty + sy }, command.winding_rule);
                    auto coverage = static_cast<unsigned>(lrintf(covered * 255.0f / 4.0f * command.opacity));
                    blend(pixels[static_cast<size_t>(y) * width + x], command.color, coverage);
                }
            }
            break;
        }
        default:
            return {};
        }
    }
    if (depth)
        return {};
    return pixels;
}
#endif
static Optional<AK::Array<float, 20>> native_color_filter_matrix(Gfx::Filter const& filter, size_t depth = 0)
{
    if (depth >= 16)
        return {};
    auto const& operation = filter.impl().operation;
    auto compose = [](AK::Array<float, 20> const& outer, AK::Array<float, 20> const& inner) -> Optional<AK::Array<float, 20>> {
        AK::Array<float, 20> combined {};
        for (size_t row = 0; row < 4; ++row) {
            for (size_t column = 0; column < 5; ++column) {
                auto value = column == 4 ? outer[row * 5 + 4] : 0.0f;
                for (size_t k = 0; k < 4; ++k)
                    value += outer[row * 5 + k] * inner[k * 5 + column];
                if (!isfinite(value) || fabsf(value) > 64.0f)
                    return {};
                combined[row * 5 + column] = value;
            }
        }
        return combined;
    };
    if (operation.has<Gfx::FilterImpl::Compose>()) {
        auto const& chain = operation.get<Gfx::FilterImpl::Compose>();
        auto inner = native_color_filter_matrix(chain.inner, depth + 1);
        auto outer = native_color_filter_matrix(chain.outer, depth + 1);
        if (!inner.has_value() || !outer.has_value())
            return {};
        return compose(*outer, *inner);
    }
    AK::Array<float, 20> matrix {};
    Optional<Gfx::Filter const&> input;
    if (operation.has<Gfx::FilterImpl::ColorFilter>()) {
        auto const& color_filter = operation.get<Gfx::FilterImpl::ColorFilter>();
        if (!isfinite(color_filter.amount) || fabsf(color_filter.amount) > 64.0f)
            return {};
        auto amount = color_filter.amount;
        input = color_filter.input;
        switch (color_filter.type) {
        case Gfx::ColorFilterType::Brightness:
            matrix = { amount, 0, 0, 0, 0, 0, amount, 0, 0, 0, 0, 0, amount, 0, 0, 0, 0, 0, 1, 0 };
            break;
        case Gfx::ColorFilterType::Contrast: {
            auto intercept = -(0.5f * amount) + 0.5f;
            matrix = { amount, 0, 0, 0, intercept, 0, amount, 0, 0, intercept, 0, 0, amount, 0, intercept, 0, 0, 0, 1, 0 };
            break;
        }
        case Gfx::ColorFilterType::Grayscale:
            matrix = { 0.2126f + 0.7874f * (1 - amount), 0.7152f - 0.7152f * (1 - amount), 0.0722f - 0.0722f * (1 - amount), 0, 0,
                0.2126f - 0.2126f * (1 - amount), 0.7152f + 0.2848f * (1 - amount), 0.0722f - 0.0722f * (1 - amount), 0, 0,
                0.2126f - 0.2126f * (1 - amount), 0.7152f - 0.7152f * (1 - amount), 0.0722f + 0.9278f * (1 - amount), 0, 0,
                0, 0, 0, 1, 0 };
            break;
        case Gfx::ColorFilterType::Invert:
            matrix = { 1 - 2 * amount, 0, 0, 0, amount, 0, 1 - 2 * amount, 0, 0, amount, 0, 0, 1 - 2 * amount, 0, amount, 0, 0, 0, 1, 0 };
            break;
        case Gfx::ColorFilterType::Opacity:
            matrix = { 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, amount, 0 };
            break;
        case Gfx::ColorFilterType::Sepia:
            matrix = { 0.393f + 0.607f * (1 - amount), 0.769f - 0.769f * (1 - amount), 0.189f - 0.189f * (1 - amount), 0, 0,
                0.349f - 0.349f * (1 - amount), 0.686f + 0.314f * (1 - amount), 0.168f - 0.168f * (1 - amount), 0, 0,
                0.272f - 0.272f * (1 - amount), 0.534f - 0.534f * (1 - amount), 0.131f + 0.869f * (1 - amount), 0, 0,
                0, 0, 0, 1, 0 };
            break;
        case Gfx::ColorFilterType::Saturate:
            matrix = { 0.213f + 0.787f * amount, 0.715f - 0.715f * amount, 0.072f - 0.072f * amount, 0, 0,
                0.213f - 0.213f * amount, 0.715f + 0.285f * amount, 0.072f - 0.072f * amount, 0, 0,
                0.213f - 0.213f * amount, 0.715f - 0.715f * amount, 0.072f + 0.928f * amount, 0, 0,
                0, 0, 0, 1, 0 };
            break;
        }
    } else if (operation.has<Gfx::FilterImpl::ColorMatrix>()) {
        auto const& color_matrix = operation.get<Gfx::FilterImpl::ColorMatrix>();
        matrix = color_matrix.matrix;
        input = color_matrix.input;
    } else {
        return {};
    }
    for (auto value : matrix) {
        if (!isfinite(value) || fabsf(value) > 64.0f)
            return {};
    }
    if (!input.has_value())
        return matrix;
    auto inner = native_color_filter_matrix(*input, depth + 1);
    if (!inner.has_value())
        return {};
    return compose(matrix, *inner);
}
struct NativeFilterStep {
    bool is_blur { false };
    bool is_drop_shadow { false };
    float radius_x { 0 };
    float radius_y { 0 };
    float offset_x { 0 };
    float offset_y { 0 };
    u32 color { 0 };
    AK::Array<float, 20> matrix {};
};
static bool append_native_filter_steps(Gfx::Filter const& filter, AK::Vector<NativeFilterStep>& steps, bool& has_blur, float device_pixels_per_css_pixel, size_t depth = 0)
{
    if (depth >= 16 || steps.size() >= 16 || !isfinite(device_pixels_per_css_pixel) || device_pixels_per_css_pixel <= 0)
        return false;
    auto const& operation = filter.impl().operation;
    if (operation.has<Gfx::FilterImpl::Compose>()) {
        auto const& chain = operation.get<Gfx::FilterImpl::Compose>();
        return append_native_filter_steps(chain.inner, steps, has_blur, device_pixels_per_css_pixel, depth + 1)
            && append_native_filter_steps(chain.outer, steps, has_blur, device_pixels_per_css_pixel, depth + 1);
    }
    if (operation.has<Gfx::FilterImpl::DropShadow>()) {
        auto const& shadow = operation.get<Gfx::FilterImpl::DropShadow>();
        if (shadow.input.has_value() && !append_native_filter_steps(*shadow.input, steps, has_blur, device_pixels_per_css_pixel, depth + 1))
            return false;
        auto radius = shadow.radius / device_pixels_per_css_pixel;
        auto offset_x = shadow.offset_x / device_pixels_per_css_pixel;
        auto offset_y = shadow.offset_y / device_pixels_per_css_pixel;
        if (!isfinite(radius) || !isfinite(offset_x) || !isfinite(offset_y) || radius < 0 || radius > 32 || fabsf(offset_x) > 10000 || fabsf(offset_y) > 10000)
            return false;
        auto const& color = shadow.color;
        auto argb = (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue();
        steps.append(NativeFilterStep { .is_drop_shadow = true, .radius_x = radius, .radius_y = radius, .offset_x = offset_x, .offset_y = offset_y, .color = argb });
        has_blur = true;
        return steps.size() <= 16;
    }
    if (operation.has<Gfx::FilterImpl::Blur>()) {
        auto const& blur = operation.get<Gfx::FilterImpl::Blur>();
        if (blur.input.has_value() && !append_native_filter_steps(*blur.input, steps, has_blur, device_pixels_per_css_pixel, depth + 1))
            return false;
        auto radius_x = blur.radius_x / device_pixels_per_css_pixel;
        auto radius_y = blur.radius_y / device_pixels_per_css_pixel;
        if (!isfinite(radius_x) || !isfinite(radius_y) || radius_x < 0 || radius_y < 0 || radius_x > 32 || radius_y > 32)
            return false;
        steps.append(NativeFilterStep { .is_blur = true, .radius_x = radius_x, .radius_y = radius_y });
        has_blur = true;
        return steps.size() <= 16;
    }
    if (operation.has<Gfx::FilterImpl::ColorFilter>()) {
        auto const& color_filter = operation.get<Gfx::FilterImpl::ColorFilter>();
        if (color_filter.input.has_value() && !append_native_filter_steps(*color_filter.input, steps, has_blur, device_pixels_per_css_pixel, depth + 1))
            return false;
        auto standalone = Gfx::Filter::color(color_filter.type, color_filter.amount);
        auto matrix = native_color_filter_matrix(standalone);
        if (!matrix.has_value())
            return false;
        steps.append(NativeFilterStep { .matrix = *matrix });
        return steps.size() <= 16;
    }
    if (operation.has<Gfx::FilterImpl::ColorMatrix>()) {
        auto const& color_matrix = operation.get<Gfx::FilterImpl::ColorMatrix>();
        if (color_matrix.input.has_value() && !append_native_filter_steps(*color_matrix.input, steps, has_blur, device_pixels_per_css_pixel, depth + 1))
            return false;
        float values[20];
        for (size_t i = 0; i < 20; ++i)
            values[i] = color_matrix.matrix[i];
        auto standalone = Gfx::Filter::color_matrix(values);
        auto matrix = native_color_filter_matrix(standalone);
        if (!matrix.has_value())
            return false;
        steps.append(NativeFilterStep { .matrix = *matrix });
        return steps.size() <= 16;
    }
    return false;
}
static bool native_filter_supported(Gfx::Filter const& filter, float device_pixels_per_css_pixel)
{
    if (native_color_filter_matrix(filter).has_value())
        return true;
    AK::Vector<NativeFilterStep> steps;
    bool has_blur = false;
    return append_native_filter_steps(filter, steps, has_blur, device_pixels_per_css_pixel) && has_blur && !steps.is_empty();
}
static bool native_save_filter_layer(float opacity, u32 blend_mode, Gfx::Filter const& filter, float device_pixels_per_css_pixel)
{
    if (auto matrix = native_color_filter_matrix(filter); matrix.has_value())
        return native_display_list_save_color_filter_layer(opacity, blend_mode, matrix->data());
    AK::Vector<NativeFilterStep> steps;
    bool has_blur = false;
    if (!append_native_filter_steps(filter, steps, has_blur, device_pixels_per_css_pixel) || !has_blur || steps.is_empty()
        || !native_display_list_save_filter_chain_layer(opacity, blend_mode))
        return false;
    for (auto const& step : steps) {
        if (step.is_drop_shadow) {
            if (!native_display_list_add_filter_drop_shadow(step.radius_x, step.radius_y, step.offset_x, step.offset_y, step.color))
                return false;
        } else if (step.is_blur) {
            if (!native_display_list_add_filter_blur(step.radius_x, step.radius_y))
                return false;
        } else if (!native_display_list_add_filter_color_matrix(step.matrix.data())) {
            return false;
        }
    }
    return true;
}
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
    auto started = MonotonicTime::now();
    update_style();
    if(NativePage::failure)return;
    if(layout_is_up_to_date())return;
    auto styled = MonotonicTime::now();
    // Keep the root for geometry-only updates and let TreeBuilder replace
    // marked subtrees for local styles. Structural changes and initial
    // layout still take the full path.
    bool rebuild = !m_layout_root || needs_layout_tree_update() || needs_full_layout_tree_update();
    bool partial = !rebuild && child_needs_layout_tree_update();
    if (m_layout_root)
        m_layout_root->invalidate_text_blocks_cache();
    set_needs_to_record_display_list();
    if (rebuild) {
        for_each_in_inclusive_subtree([](auto& node){
            node.clear_paintable();
            return Web::TraversalDecision::Continue;
        });
        set_needs_full_layout_tree_update(true);
    }
    if (rebuild || partial) {
        Layout::TreeBuilder builder;
        m_layout_root=as<Layout::Viewport>(*builder.build(*this));
        set_needs_full_layout_tree_update(false);
    }
    printf("LAYOUT|TREE|%s\n", rebuild ? "rebuilt" : partial ? "partial" : "reused");
    u32 count=0;
    m_layout_root->for_each_in_inclusive_subtree([&](auto& node){
        if(++count>PageLimits::layout_nodes){NativePage::fail("Layout exceeds the native page limit");return Web::TraversalDecision::Break;}
        if(auto* styled=as_if<Layout::NodeWithStyle>(node))styled->set_layout_index(count-1);
        node.recompute_containing_block({});
        auto* box = as_if<Layout::Box>(node);
        if (!box)
            return Web::TraversalDecision::Continue;
        box->clear_contained_abspos_children();
        if (!box->is_absolutely_positioned())
            return Web::TraversalDecision::Continue;
        if (auto containing_block = box->containing_block()) {
            auto closest_formatting_context = containing_block;
            while (closest_formatting_context) {
                if (closest_formatting_context == m_layout_root)
                    break;
                if (Layout::FormattingContext::formatting_context_type_created_by_box(*closest_formatting_context).has_value())
                    break;
                closest_formatting_context = closest_formatting_context->containing_block();
            }
            VERIFY(closest_formatting_context);
            closest_formatting_context->add_contained_abspos_child(*box);
        }
        return Web::TraversalDecision::Continue;
    });
    if(NativePage::failure)return;
    Layout::LayoutState state;state.ensure_capacity(count);
    auto rect=nav->viewport_rect();auto& viewport_state=state.get_mutable(*m_layout_root);
    viewport_state.set_content_width(rect.width());viewport_state.set_content_height(rect.height());
    if(auto* root=document_element();root && root->unsafe_layout_node())state.get_mutable(as<Layout::NodeWithStyleAndBoxModelMetrics>(*root->unsafe_layout_node())).set_content_width(rect.width());
    {
        Layout::BlockFormattingContext context(state,Layout::LayoutMode::Normal,*m_layout_root,nullptr);
        context.run(Layout::AvailableSpace(Layout::AvailableSize::make_definite(rect.width()),Layout::AvailableSize::make_definite(rect.height())));
    }
    NativeLayout::record(state,*m_layout_root);
    auto laid_out = MonotonicTime::now();
    NativePaint::capture(state,*m_layout_root);
    auto captured = MonotonicTime::now();
    // The full upstream layout pass is complete at this point. Retire its
    // invalidation flags before committing the paint tree: LayoutState::commit
    // reads existing Node paintables, whose accessors require a clean
    // document. Deferring this until after commit trips Node::paintable()'s
    // layout_is_up_to_date() invariant during first-page startup.
    m_layout_root->for_each_in_inclusive_subtree([](auto& node){node.reset_needs_layout_update();return Web::TraversalDecision::Continue;});
    for_each_in_inclusive_subtree([](auto& node){
        node.set_needs_style_update(false);
        node.set_child_needs_style_update(false);
        node.set_entire_subtree_needs_style_update(false);
        node.set_needs_layout_tree_update(false, DOM::SetNeedsLayoutTreeUpdateReason::None);
        node.set_child_needs_layout_tree_update(false);
        return Web::TraversalDecision::Continue;
    });
#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
    state.commit(*m_layout_root);
    if (auto viewport = unsafe_paintable()) {
        // Scroll frames are assigned after the paint tree is committed.
        viewport->assign_scroll_frames();
        viewport->assign_accumulated_visual_contexts();
    }
    NativeLayout::record_page_display_list(*this);
#endif
    auto completed = MonotonicTime::now();
    printf("LAYOUT|TIMING|style_us=%lld|layout_us=%lld|capture_us=%lld|commit_us=%lld\n",
        static_cast<long long>((styled-started).to_microseconds()),
        static_cast<long long>((laid_out-styled).to_microseconds()),
        static_cast<long long>((captured-laid_out).to_microseconds()),
        static_cast<long long>((completed-captured).to_microseconds()));
    printf("LAYOUT|CLEAN|up_to_date=%u\n", layout_is_up_to_date());
    // LayoutState::commit creates paintables. Geometry-only tests stop before
    // that boundary; no fake paint tree or GPU completion is supplied.
}
}

#ifdef LADYBIRD_SITE_UPSTREAM_DISPLAYLIST_CANDIDATE
namespace NativeLayout {
void record_page_display_list(Web::DOM::Document& document)
{
    if (!document.layout_is_up_to_date() || !document.unsafe_paintable()) {
        printf("LADYBIRD|DISPLAY-LIST|deferred=no-paintable\n");
        return;
    }
    // Overlay phase owns scrollbars and other browser chrome that should be
    // captured with the page, so explicitly request it in this renderer path.
    Painting::DisplayListResourceStorage display_list_resources;
    auto display_list = document.record_display_list(Web::HTML::PaintConfig { .paint_overlay = true }, display_list_resources);
    if (NativePage::failure) {
        native_display_list_reset();
        native_display_list_reject();
        return;
    }
    if (!display_list) {
        printf("LADYBIRD|DISPLAY-LIST|deferred=no-display-list\n");
        return;
    }
    native_display_list_reset();
    u32 display_list_command_count = 0;
    constexpr size_t display_list_command_type_capacity = 64;
    u32 display_list_command_counts[display_list_command_type_capacity] {};
    bool command_types_in_bounds = true;
    bool command_types_supported = true;
    bool has_opacity_visual_context = false;
    bool has_blend_visual_context = false;
    auto const blend_mode_is_supported = [](Gfx::CompositingAndBlendingOperator mode) {
        auto value = static_cast<u32>(mode);
        // raster.c implements the CSS separable blend modes through
        // Exclusion. Non-separable blend modes and Porter-Duff operators are
        // intentionally rejected until their color-space math is implemented.
        return value >= static_cast<u32>(Gfx::CompositingAndBlendingOperator::Normal)
            && value <= static_cast<u32>(Gfx::CompositingAndBlendingOperator::Exclusion);
    };
    bool has_translation_visual_context = false;
    bool has_affine_visual_context = false;
    bool has_unplayed_visual_context = false;
    auto const& visual_context_tree = document.unsafe_paintable()->visual_context_tree();
    auto device_pixels_per_css_pixel = document.page().client().device_pixels_per_css_pixel();
    VERIFY(device_pixels_per_css_pixel > 0 && device_pixels_per_css_pixel <= 8);
    struct NativeAffineTransform { float a, b, c, d, tx, ty, origin_x, origin_y; };
    auto affine_for_context = [&](Painting::TransformData const& transform) -> Optional<NativeAffineTransform> {
        auto const& matrix = transform.matrix;
        constexpr float epsilon = 0.00001f;
        for (size_t row = 0; row < 4; ++row) {
            for (size_t column = 0; column < 4; ++column) {
                auto expected = row == column ? 1.0f : 0.0f;
                if ((row == 0 && (column == 0 || column == 1 || column == 3))
                    || (row == 1 && (column == 0 || column == 1 || column == 3)))
                    continue;
                if (!isfinite(matrix[row, column]) || fabsf(matrix[row, column] - expected) > epsilon)
                    return {};
            }
        }
        auto origin_x = transform.origin.x();
        auto origin_y = transform.origin.y();
        if (!isfinite(matrix[0, 0]) || !isfinite(matrix[0, 1]) || !isfinite(matrix[1, 0]) || !isfinite(matrix[1, 1])
            || !isfinite(matrix[0, 3]) || !isfinite(matrix[1, 3]) || !isfinite(origin_x) || !isfinite(origin_y)
            || fabsf(matrix[0, 3]) > 100000.0f * device_pixels_per_css_pixel
            || fabsf(matrix[1, 3]) > 100000.0f * device_pixels_per_css_pixel
            || fabsf(origin_x) > 100000.0f || fabsf(origin_y) > 100000.0f)
            return {};
        return NativeAffineTransform {
            static_cast<float>(matrix[0, 0]), static_cast<float>(matrix[1, 0]), static_cast<float>(matrix[0, 1]), static_cast<float>(matrix[1, 1]),
            static_cast<float>(matrix[0, 3] / device_pixels_per_css_pixel), static_cast<float>(matrix[1, 3] / device_pixels_per_css_pixel),
            static_cast<float>(origin_x / device_pixels_per_css_pixel), static_cast<float>(origin_y / device_pixels_per_css_pixel),
        };
    };
    display_list->for_each_command_header([&](auto const& header, auto) {
        for (auto context_index = header.context_index; context_index.value(); context_index = visual_context_tree.node_at(context_index).parent_index) {
            auto const& context = visual_context_tree.node_at(context_index).data;
            if (context.template has<Painting::EffectsData>()) {
                auto const& effects = context.template get<Painting::EffectsData>();
                bool filter_supported = true;
                if (effects.gfx_filter.has_value())
                    filter_supported = NativeLayout::native_filter_supported(*effects.gfx_filter, device_pixels_per_css_pixel);
                if (!blend_mode_is_supported(effects.blend_mode) || !filter_supported
                    || !isfinite(effects.opacity) || effects.opacity < 0 || effects.opacity > 1) {
                    has_unplayed_visual_context = true;
                    break;
                }
                has_opacity_visual_context |= effects.opacity < 1.0f;
                has_blend_visual_context |= effects.blend_mode != Gfx::CompositingAndBlendingOperator::Normal;
            } else if (context.template has<Painting::TransformData>()) {
                auto affine = affine_for_context(context.template get<Painting::TransformData>());
                if (!affine.has_value()) {
                    has_unplayed_visual_context = true;
                    break;
                }
                printf("LADYBIRD|DISPLAY-LIST|affine-matrix=%.3f,%.3f,%.3f,%.3f|translate=%.3f,%.3f|origin=%.3f,%.3f\n",
                    affine->a, affine->b, affine->c, affine->d, affine->tx, affine->ty, affine->origin_x, affine->origin_y);
                has_translation_visual_context |= affine->a == 1 && affine->b == 0 && affine->c == 0 && affine->d == 1 && (affine->tx != 0 || affine->ty != 0);
                has_affine_visual_context |= affine->a != 1 || affine->b != 0 || affine->c != 0 || affine->d != 1 || affine->tx != 0 || affine->ty != 0;
            } else if (context.template has<Painting::ClipData>()) {
                // Clipping is applied by the ordered paint loop below; it is a
                // supported bounded visual context, not a reason to fall back.
            } else if (context.template has<Painting::ScrollData>()) {
                // Both ordinary scroll frames and sticky frames publish their
                // resolved per-frame offset in the upstream ScrollStateSnapshot.
                // Replay that offset below; sticky constraints are resolved by
                // Ladybird before the snapshot is captured.
            } else {
                printf("LADYBIRD|DISPLAY-LIST|unplayed-context|command=%u|scroll=%u|clip=%u|perspective=%u|clip-path=%u|scroll-compensation=%u\n",
                    static_cast<unsigned>(header.type), context.template has<Painting::ScrollData>() ? 1u : 0u,
                    context.template has<Painting::ClipData>() ? 1u : 0u,
                    context.template has<Painting::PerspectiveData>() ? 1u : 0u,
                    context.template has<Painting::ClipPathData>() ? 1u : 0u,
                    context.template has<Painting::ScrollCompensation>() ? 1u : 0u);
                has_unplayed_visual_context = true;
                break;
            }
        }
    });
    if (has_unplayed_visual_context) {
        command_types_supported = false;
        printf("LADYBIRD|DISPLAY-LIST|rejected=unplayed-visual-context-type-or-filter\n");
    }
    size_t applied_context_depth = 0;
    bool applied_context_layers[64] {};
    Painting::VisualContextIndex applied_context_index;
    u32 native_display_list_opacity_layers = 0;
    u32 native_display_list_blend_layers = 0;
    u32 native_display_list_effect_commands = 0;
    u32 native_display_list_transform_layers = 0;
    u32 native_display_list_text_shadows = 0;
    u32 native_display_list_filter_layers = 0;
    u32 native_display_list_scroll_contexts = 0;
    auto switch_visual_context = [&](Painting::VisualContextIndex target_index) {
        if (applied_context_index == target_index)
            return true;
        auto common_ancestor_index = visual_context_tree.find_common_ancestor(applied_context_index, target_index);
        size_t const common_ancestor_depth = common_ancestor_index.value() ? visual_context_tree.node_at(common_ancestor_index).depth : 0;
        while (applied_context_depth > common_ancestor_depth) {
            auto had_layer = applied_context_layers[--applied_context_depth];
            if (had_layer && !native_display_list_restore())
                return false;
        }
        Painting::VisualContextIndex reverse_path[64] {};
        size_t path_count = 0;
        for (auto index = target_index; index != common_ancestor_index; index = visual_context_tree.node_at(index).parent_index) {
            if (path_count >= 64 || applied_context_depth >= 64)
                return false;
            reverse_path[path_count++] = index;
        }
        while (path_count) {
            auto const& node = visual_context_tree.node_at(reverse_path[--path_count]);
            bool has_layer = false;
            if (node.data.template has<Painting::EffectsData>()) {
                auto const& effects = node.data.template get<Painting::EffectsData>();
                auto const blend_mode = effects.blend_mode;
                if (effects.gfx_filter.has_value() || effects.opacity < 1.0f || blend_mode != Gfx::CompositingAndBlendingOperator::Normal) {
                    bool saved;
                    if (effects.gfx_filter.has_value()) {
                        saved = NativeLayout::native_save_filter_layer(effects.opacity, static_cast<u32>(blend_mode), *effects.gfx_filter, device_pixels_per_css_pixel);
                    } else {
                        saved = native_display_list_save_effect_layer(effects.opacity, static_cast<u32>(blend_mode));
                    }
                    if (!saved)
                        return false;
                    has_layer = true;
                    if (effects.opacity < 1.0f)
                        ++native_display_list_opacity_layers;
                    if (blend_mode != Gfx::CompositingAndBlendingOperator::Normal)
                        ++native_display_list_blend_layers;
                    if (effects.gfx_filter.has_value())
                        ++native_display_list_filter_layers;
                }
            } else if (node.data.template has<Painting::TransformData>()) {
                auto affine = affine_for_context(node.data.template get<Painting::TransformData>());
                if (!affine.has_value()) {
                    return false;
                }
                bool const pure_translation = affine->a == 1 && affine->b == 0 && affine->c == 0 && affine->d == 1
                    && affine->origin_x == 0 && affine->origin_y == 0;
                bool const identity = pure_translation && affine->tx == 0 && affine->ty == 0;
                if (!identity && pure_translation) {
                    if (!native_display_list_save() || !native_display_list_translate(affine->tx, affine->ty)) {
                        return false;
                    }
                    has_layer = true;
                } else if (!identity) {
                    if (!native_display_list_save_transform(affine->a, affine->b, affine->c, affine->d,
                            affine->tx, affine->ty, affine->origin_x, affine->origin_y)) {
                        return false;
                    }
                    has_layer = true;
                    ++native_display_list_transform_layers;
                }
            } else if (node.data.template has<Painting::ClipData>()) {
                auto const& clip = node.data.template get<Painting::ClipData>();
                auto const& rect = clip.rect;
                auto const& radii = clip.corner_radii;
                auto scale = 1.0f / device_pixels_per_css_pixel;
                if (!native_display_list_save())
                    return false;
                bool clipped;
                if (radii.has_any_radius()) {
                    clipped = native_display_list_add_rounded_clip(
                        rect.x().value() * scale, rect.y().value() * scale,
                        rect.width().value() * scale, rect.height().value() * scale,
                        radii.top_left.horizontal_radius * scale, radii.top_left.vertical_radius * scale,
                        radii.top_right.horizontal_radius * scale, radii.top_right.vertical_radius * scale,
                        radii.bottom_right.horizontal_radius * scale, radii.bottom_right.vertical_radius * scale,
                        radii.bottom_left.horizontal_radius * scale, radii.bottom_left.vertical_radius * scale, 0u);
                } else {
                    clipped = native_display_list_add_clip_rect(
                        rect.x().value() * scale, rect.y().value() * scale,
                        rect.width().value() * scale, rect.height().value() * scale);
                }
                if (!clipped) {
                    native_display_list_restore();
                    return false;
                }
                has_layer = true;
            } else if (node.data.template has<Painting::ScrollData>()) {
                auto const& scroll = node.data.template get<Painting::ScrollData>();
                auto device_offset = document.unsafe_paintable()->scroll_state_snapshot().device_offset_for_index(scroll.scroll_frame_index);
                if (!isfinite(device_offset.x()) || !isfinite(device_offset.y())
                    || fabsf(device_offset.x()) > 100000.0f * device_pixels_per_css_pixel
                    || fabsf(device_offset.y()) > 100000.0f * device_pixels_per_css_pixel)
                    return false;
                auto const x = device_offset.x() / device_pixels_per_css_pixel;
                auto const y = device_offset.y() / device_pixels_per_css_pixel;
                if ((x != 0 || y != 0)
                    && (!native_display_list_save() || !native_display_list_translate(x, y))) {
                    return false;
                }
                has_layer = x != 0 || y != 0;
                ++native_display_list_scroll_contexts;
            } else {
                return false;
            }
            applied_context_layers[applied_context_depth++] = has_layer;
        }
        applied_context_index = target_index;
        return true;
    };
    display_list->for_each_command_header([&](auto const& header, auto) {
        ++display_list_command_count;
        auto type = static_cast<size_t>(header.type);
        if (type >= display_list_command_type_capacity) {
            command_types_in_bounds = false;
            return;
        }
        ++display_list_command_counts[type];
        // SaveLayer/Restore are replayed by the bounded raster layer stack;
        // Sticky areas and wheel hit-test regions are compositor metadata;
        // upstream has already resolved sticky offsets into ScrollStateSnapshot.
        if (header.type != Painting::DisplayListCommandType::FillRect
            && header.type != Painting::DisplayListCommandType::DrawGlyphRun
            && header.type != Painting::DisplayListCommandType::DrawScaledDecodedImageFrame
            && header.type != Painting::DisplayListCommandType::DrawRepeatedDecodedImageFrame
            && header.type != Painting::DisplayListCommandType::PaintLinearGradient
            && header.type != Painting::DisplayListCommandType::FillRectWithRoundedCorners
            && header.type != Painting::DisplayListCommandType::FillEllipse
            && header.type != Painting::DisplayListCommandType::DrawEllipse
            && header.type != Painting::DisplayListCommandType::DrawLine
            && header.type != Painting::DisplayListCommandType::DrawRect
            && header.type != Painting::DisplayListCommandType::FillPath
            && header.type != Painting::DisplayListCommandType::PaintRadialGradient
            && header.type != Painting::DisplayListCommandType::PaintConicGradient
            && header.type != Painting::DisplayListCommandType::Save
            && header.type != Painting::DisplayListCommandType::SaveLayer
            && header.type != Painting::DisplayListCommandType::Restore
            && header.type != Painting::DisplayListCommandType::ApplyEffects
            && header.type != Painting::DisplayListCommandType::Translate
            && header.type != Painting::DisplayListCommandType::AddClipRect
            && header.type != Painting::DisplayListCommandType::AddRoundedRectClip
            && header.type != Painting::DisplayListCommandType::PaintOuterBoxShadow
            && header.type != Painting::DisplayListCommandType::PaintInnerBoxShadow
            && header.type != Painting::DisplayListCommandType::PaintTextShadow
            && header.type != Painting::DisplayListCommandType::StrokePath
            && header.type != Painting::DisplayListCommandType::PaintNestedDisplayList
            && header.type != Painting::DisplayListCommandType::PaintScrollBar
            && header.type != Painting::DisplayListCommandType::ApplyBackdropFilter
            && header.type != Painting::DisplayListCommandType::CompositorScrollNode
            && header.type != Painting::DisplayListCommandType::CompositorStickyArea
            && header.type != Painting::DisplayListCommandType::CompositorWheelHitTestTarget)
            command_types_supported = false;
    });
    VERIFY(command_types_in_bounds);
    VERIFY(display_list_command_count > 0 && display_list_command_count < 32768);
    printf("LADYBIRD|DISPLAY-LIST|recorded|commands=%u\n", display_list_command_count);
    for (size_t type = 0; type < display_list_command_type_capacity; ++type) {
        if (display_list_command_counts[type])
            printf("LADYBIRD|DISPLAY-LIST-TYPE|id=%zu|count=%u\n", type, display_list_command_counts[type]);
    }
    u32 native_display_list_painted_commands = 0;
    u32 native_display_list_path_samples = 0;
    u32 native_display_list_linear_gradient_paths = 0;
    u32 native_display_list_radial_gradient_paths = 0;
    u32 native_display_list_scrollbars = 0;
    u32 native_display_list_nested_count = 0;
    u32 native_display_list_stroke_path_count = 0;
    u32 native_display_list_total_commands = display_list_command_count;
    if (!command_types_supported)
        native_display_list_reject();
    Function<void(ReadonlyBytes, u32, bool)> replay_display_list_commands;
    replay_display_list_commands = [&](ReadonlyBytes command_bytes, u32 nested_depth, bool nested_context) {
      Painting::DisplayList::for_each_command_header(command_bytes, [&](auto const& header, auto payload) {
        if (!command_types_supported)
            return;
        if (++native_display_list_total_commands > 32768
            || (nested_context && header.context_index.value() != 0)) {
            native_display_list_reject();
            command_types_supported = false;
            return;
        }
        if (!nested_context && !switch_visual_context(header.context_index)) {
            native_display_list_reject();
            command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintNestedDisplayList) {
            auto command = Painting::read_display_list_object<Painting::PaintNestedDisplayList>(payload);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (nested_depth >= 4 || command.rect.width() <= 0 || command.rect.height() <= 0
                || command.rect.width() > 2048 || command.rect.height() > 2048
                || fabsf(command.rect.x()) > 100000 || fabsf(command.rect.y()) > 100000
                || static_cast<size_t>(command.command_bytes.offset) + command.command_bytes.size > payload.size()
                || command.command_bytes.size > 128 * 1024) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            ++native_display_list_nested_count;
            // An unloaded or failed image mask has no coverage.
            if (command.command_bytes.size == 0)
                return;
            // Resolve the referenced resource as a structural check. The actual
            // bounded command sequence is inline, which keeps the recursive
            // player independent of IPC/resource-store traversal.
            (void)display_list_resources.display_list_resource(command.display_list_id);
            auto nested_bytes = payload.slice(command.command_bytes.offset, command.command_bytes.size);
            if (!native_display_list_save()
                || !native_display_list_add_clip_rect(command.rect.x() * scale, command.rect.y() * scale,
                    command.rect.width() * scale, command.rect.height() * scale)
                || !native_display_list_translate(command.rect.x() * scale, command.rect.y() * scale)) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            replay_display_list_commands(nested_bytes, nested_depth + 1, true);
            if (!native_display_list_restore()) {
                native_display_list_reject();
                command_types_supported = false;
            }
            return;
        }
        if (header.type == Painting::DisplayListCommandType::Save) {
            if (!native_display_list_save())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::SaveLayer) {
            if (!native_display_list_save_layer(1.0f))
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::ApplyEffects) {
            auto command = Painting::read_display_list_object<Painting::ApplyEffects>(payload);
            if (command.opacity == 1 && !command.has_filter && !command.has_mask_kind
                && (command.compositing_and_blending_operator == Gfx::CompositingAndBlendingOperator::SourceOver
                    || command.compositing_and_blending_operator == Gfx::CompositingAndBlendingOperator::DestinationIn)) {
                auto alpha_mask = command.compositing_and_blending_operator == Gfx::CompositingAndBlendingOperator::DestinationIn;
                if (!native_display_list_save_mask_layer(alpha_mask))
                    command_types_supported = false;
                return;
            }
            auto const blend_mode = static_cast<u32>(command.compositing_and_blending_operator);
            Optional<Gfx::Filter> decoded_filter;
            Optional<AK::Array<float, 20>> color_filter;
            bool filter_chain_supported = false;
            if (command.has_filter) {
                if (command.filter_data.offset > payload.size()
                    || command.filter_data.size > payload.size() - command.filter_data.offset) {
                    native_display_list_reject();
                    command_types_supported = false;
                    return;
                }
                decoded_filter = Gfx::deserialize_filter(payload.slice(command.filter_data.offset, command.filter_data.size), [&](u64 image_id) {
                    return display_list_resources.image_frame(Painting::ImageFrameResourceId { image_id });
                });
                color_filter = NativeLayout::native_color_filter_matrix(*decoded_filter);
                filter_chain_supported = !color_filter.has_value() && NativeLayout::native_filter_supported(*decoded_filter, device_pixels_per_css_pixel);
            }
            if (!isfinite(command.opacity) || command.opacity < 0.0f || command.opacity > 1.0f
                || blend_mode < static_cast<u32>(Gfx::CompositingAndBlendingOperator::Normal)
                || blend_mode > static_cast<u32>(Gfx::CompositingAndBlendingOperator::Exclusion)
                || (command.has_filter && !color_filter.has_value() && !filter_chain_supported) || command.has_mask_kind
                || (filter_chain_supported
                    ? !NativeLayout::native_save_filter_layer(command.opacity, blend_mode, *decoded_filter, device_pixels_per_css_pixel)
                    : color_filter.has_value()
                    ? !native_display_list_save_color_filter_layer(command.opacity, blend_mode, color_filter->data())
                    : !native_display_list_save_effect_layer(command.opacity, blend_mode))) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            ++native_display_list_effect_commands;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::Restore) {
            if (!native_display_list_restore())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::Translate) {
            auto command = Painting::read_display_list_object<Painting::Translate>(payload);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (!native_display_list_translate(command.delta.x() * scale, command.delta.y() * scale))
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::AddClipRect) {
            auto command = Painting::read_display_list_object<Painting::AddClipRect>(payload);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (!native_display_list_add_clip_rect(command.rect.x() * scale, command.rect.y() * scale, command.rect.width() * scale, command.rect.height() * scale))
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::AddRoundedRectClip) {
            auto command = Painting::read_display_list_object<Painting::AddRoundedRectClip>(payload);
            auto const& rect = command.border_rect;
            auto const& radii = command.corner_radii;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (!native_display_list_add_rounded_clip(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    radii.top_left.horizontal_radius * scale, radii.top_left.vertical_radius * scale,
                    radii.top_right.horizontal_radius * scale, radii.top_right.vertical_radius * scale,
                    radii.bottom_right.horizontal_radius * scale, radii.bottom_right.vertical_radius * scale,
                    radii.bottom_left.horizontal_radius * scale, radii.bottom_left.vertical_radius * scale,
                    command.corner_clip == Gfx::CornerClip::Inside ? 1u : 0u))
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintOuterBoxShadow) {
            auto command = Painting::read_display_list_object<Painting::PaintOuterBoxShadow>(payload);
            if (!command.color.alpha())
                return;
            auto const& content = command.device_content_rect;
            auto const& content_radii = command.content_corner_radii;
            auto const& shadow = command.shadow_rect;
            auto const& shadow_radii = command.shadow_corner_radii;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto argb = (static_cast<u32>(command.color.alpha()) << 24)
                | (static_cast<u32>(command.color.red()) << 16)
                | (static_cast<u32>(command.color.green()) << 8)
                | command.color.blue();
            auto saved = native_display_list_save();
            auto clipped = saved && native_display_list_add_rounded_clip(
                content.x() * scale, content.y() * scale, content.width() * scale, content.height() * scale,
                content_radii.top_left.horizontal_radius * scale, content_radii.top_left.vertical_radius * scale,
                content_radii.top_right.horizontal_radius * scale, content_radii.top_right.vertical_radius * scale,
                content_radii.bottom_right.horizontal_radius * scale, content_radii.bottom_right.vertical_radius * scale,
                content_radii.bottom_left.horizontal_radius * scale, content_radii.bottom_left.vertical_radius * scale,
                1u);
            auto queued = clipped && native_display_list_add_blurred_rounded_rect(
                shadow.x() * scale, shadow.y() * scale, shadow.width() * scale, shadow.height() * scale,
                shadow_radii.top_left.horizontal_radius * scale, shadow_radii.top_left.vertical_radius * scale,
                shadow_radii.top_right.horizontal_radius * scale, shadow_radii.top_right.vertical_radius * scale,
                shadow_radii.bottom_right.horizontal_radius * scale, shadow_radii.bottom_right.vertical_radius * scale,
                shadow_radii.bottom_left.horizontal_radius * scale, shadow_radii.bottom_left.vertical_radius * scale,
                command.blur_radius * scale, argb);
            auto restored = saved && native_display_list_restore();
            if (queued && restored && command.color.alpha())
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintInnerBoxShadow) {
            auto command = Painting::read_display_list_object<Painting::PaintInnerBoxShadow>(payload);
            if (!command.color.alpha())
                return;
            auto const& content_rect = command.device_content_rect;
            auto const& content_radii = command.content_corner_radii;
            auto const& outer_rect = command.outer_shadow_rect;
            auto const& inner_rect = command.inner_shadow_rect;
            auto const& inner_radii = command.inner_shadow_corner_radii;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto rounded = [&](auto const& rect, auto const& radii) {
                return native_display_list_rounded_rect {
                    .rect = { static_cast<float>(rect.x() * scale), static_cast<float>(rect.y() * scale), static_cast<float>(rect.width() * scale), static_cast<float>(rect.height() * scale) },
                    .radii = {
                        static_cast<float>(radii.top_left.horizontal_radius * scale), static_cast<float>(radii.top_left.vertical_radius * scale),
                        static_cast<float>(radii.top_right.horizontal_radius * scale), static_cast<float>(radii.top_right.vertical_radius * scale),
                        static_cast<float>(radii.bottom_right.horizontal_radius * scale), static_cast<float>(radii.bottom_right.vertical_radius * scale),
                        static_cast<float>(radii.bottom_left.horizontal_radius * scale), static_cast<float>(radii.bottom_left.vertical_radius * scale),
                    },
                };
            };
            auto content = rounded(content_rect, content_radii);
            auto outer = rounded(outer_rect, content_radii);
            auto inner = rounded(inner_rect, inner_radii);
            auto argb = (static_cast<u32>(command.color.alpha()) << 24)
                | (static_cast<u32>(command.color.red()) << 16)
                | (static_cast<u32>(command.color.green()) << 8)
                | command.color.blue();
            if (native_display_list_add_inner_box_shadow(&content, &outer, &inner, static_cast<float>(command.blur_radius * scale), argb))
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintTextShadow) {
            auto command = Painting::read_display_list_object<Painting::PaintTextShadow>(payload);
            VERIFY(static_cast<size_t>(command.glyphs.offset) + command.glyphs.size <= payload.size());
            VERIFY(command.glyphs.size % sizeof(Gfx::DrawGlyph) == 0);
            if (!command.color.alpha())
                return;
            auto const& font = display_list_resources.font(command.font_id);
            size_t font_data_size = 0;
            auto* font_data = NativeDocument::font_data_for_typeface(font.typeface(), font_data_size);
            auto glyph_bytes = payload.slice(command.glyphs.offset, command.glyphs.size);
            auto const* glyphs = reinterpret_cast<Gfx::DrawGlyph const*>(glyph_bytes.data());
            auto glyph_count = glyph_bytes.size() / sizeof(Gfx::DrawGlyph);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto blur_radius = command.blur_radius * scale;
            auto const& shadow_bounds = command.shadow_bounding_rect;
            auto saved = native_display_list_save_blur_layer(command.draw_location.x() * scale, command.draw_location.y() * scale,
                shadow_bounds.width() * scale, shadow_bounds.height() * scale, blur_radius);
            auto translation = command.draw_location + command.text_rect.location().template to_type<float>();
            bool queued = saved;
            for (size_t index = 0; queued && index < glyph_count; ++index) {
                auto const& glyph = glyphs[index];
                auto x = (translation.x() + glyph.position.x() * command.scale) / device_pixels_per_css_pixel;
                auto baseline = (translation.y() + (glyph.position.y() + font.pixel_metrics().ascent) * command.scale) / device_pixels_per_css_pixel;
                auto color = (static_cast<u32>(command.color.alpha()) << 24)
                    | (static_cast<u32>(command.color.red()) << 16)
                    | (static_cast<u32>(command.color.green()) << 8) | command.color.blue();
                queued = native_display_list_add_glyph(x, baseline,
                    font.pixel_size() * command.scale / device_pixels_per_css_pixel, glyph.glyph_id, color,
                    NativeDocument::raster_font_id(font.typeface()), font_data, static_cast<u32>(font_data_size));
            }
            auto restored = saved && native_display_list_restore();
            if (queued && restored) {
                ++native_display_list_text_shadows;
                native_display_list_painted_commands += glyph_count;
            } else {
                command_types_supported = false;
            }
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintScrollBar) {
            auto command = Painting::read_display_list_object<Painting::PaintScrollBar>(payload);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto add_color_rect = [&](Gfx::IntRect const& rect, Gfx::Color const& color) {
                if (rect.is_empty() || !color.alpha())
                    return true;
                return native_display_list_add_rect(rect.x() * scale, rect.y() * scale,
                    rect.width() * scale, rect.height() * scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16)
                        | (static_cast<u32>(color.green()) << 8) | color.blue()) != 0;
            };
            if (!add_color_rect(command.gutter_rect, command.track_color)
                || !add_color_rect(command.thumb_rect, command.thumb_color)) {
                command_types_supported = false;
                return;
            }
            ++native_display_list_scrollbars;
            native_display_list_painted_commands += 2;
            printf("LADYBIRD|DISPLAY-LIST|scrollbar=accepted|vertical=%u|gutter=%d,%d,%d,%d|thumb=%d,%d,%d,%d\n",
                command.vertical ? 1u : 0u, command.gutter_rect.x(), command.gutter_rect.y(),
                command.gutter_rect.width(), command.gutter_rect.height(), command.thumb_rect.x(),
                command.thumb_rect.y(), command.thumb_rect.width(), command.thumb_rect.height());
            return;
        }
        if (header.type == Painting::DisplayListCommandType::ApplyBackdropFilter) {
            auto command = Painting::read_display_list_object<Painting::ApplyBackdropFilter>(payload);
            if (!command.has_backdrop_filter)
                return;
            auto filter_end = static_cast<size_t>(command.backdrop_filter_data.offset) + command.backdrop_filter_data.size;
            if (!command.backdrop_filter_data.size || filter_end > payload.size()) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto filter = Gfx::deserialize_filter(payload.slice(command.backdrop_filter_data.offset, command.backdrop_filter_data.size), [&](u64 image_id) {
                return display_list_resources.image_frame(Painting::ImageFrameResourceId { image_id });
            });
            AK::Vector<NativeLayout::NativeFilterStep> steps;
            bool has_blur = false;
            if (!NativeLayout::append_native_filter_steps(filter, steps, has_blur, device_pixels_per_css_pixel)
                || steps.is_empty() || steps.size() > 16) {
                printf("LADYBIRD|DISPLAY-LIST-BACKDROP|rejected=filter-profile\n");
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (!native_display_list_begin_backdrop_filter(command.backdrop_region.x() * scale,
                    command.backdrop_region.y() * scale, command.backdrop_region.width() * scale,
                    command.backdrop_region.height() * scale)) {
                printf("LADYBIRD|DISPLAY-LIST-BACKDROP|rejected=raster-limit\n");
                command_types_supported = false;
                return;
            }
            for (auto const& step : steps) {
                bool added = step.is_blur
                    ? native_display_list_add_filter_blur(step.radius_x, step.radius_y)
                    : step.is_drop_shadow
                    ? native_display_list_add_filter_drop_shadow(step.radius_x, step.radius_y,
                        step.offset_x, step.offset_y, step.color)
                    : native_display_list_add_filter_color_matrix(step.matrix.data());
                if (!added) {
                    printf("LADYBIRD|DISPLAY-LIST-BACKDROP|rejected=filter-limit\n");
                    command_types_supported = false;
                    return;
                }
            }
            ++native_display_list_painted_commands;
            printf("LADYBIRD|DISPLAY-LIST-BACKDROP|accepted=filter-chain|steps=%zu|blur=%d\n", steps.size(), has_blur);
            return;
        }
        if (header.type == Painting::DisplayListCommandType::FillRect) {
            auto command = Painting::read_display_list_object<Painting::FillRect>(payload);
            auto color = command.color;
            if (color.alpha() && native_display_list_add_rect(command.rect.x() / device_pixels_per_css_pixel, command.rect.y() / device_pixels_per_css_pixel, command.rect.width() / device_pixels_per_css_pixel, command.rect.height() / device_pixels_per_css_pixel, (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue()))
                ++native_display_list_painted_commands;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::FillRectWithRoundedCorners) {
            auto command = Painting::read_display_list_object<Painting::FillRectWithRoundedCorners>(payload);
            auto const& rect = command.rect;
            auto const& radii = command.corner_radii;
            printf("LADYBIRD|DISPLAY-LIST-ROUNDED|rect=%d,%d,%d,%d|radii=%d,%d,%d,%d,%d,%d,%d,%d\n",
                rect.x(), rect.y(), rect.width(), rect.height(),
                radii.top_left.horizontal_radius, radii.top_left.vertical_radius,
                radii.top_right.horizontal_radius, radii.top_right.vertical_radius,
                radii.bottom_right.horizontal_radius, radii.bottom_right.vertical_radius,
                radii.bottom_left.horizontal_radius, radii.bottom_left.vertical_radius);
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto color = command.color;
            if (color.alpha() && native_display_list_add_rounded_rect(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    radii.top_left.horizontal_radius * scale, radii.top_left.vertical_radius * scale,
                    radii.top_right.horizontal_radius * scale, radii.top_right.vertical_radius * scale,
                    radii.bottom_right.horizontal_radius * scale, radii.bottom_right.vertical_radius * scale,
                    radii.bottom_left.horizontal_radius * scale, radii.bottom_left.vertical_radius * scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue()))
                ++native_display_list_painted_commands;
            else if (color.alpha())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::FillEllipse) {
            auto command = Painting::read_display_list_object<Painting::FillEllipse>(payload);
            auto const& rect = command.rect;
            auto color = command.color;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (color.alpha() && native_display_list_add_ellipse(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue()))
                ++native_display_list_painted_commands;
            else if (color.alpha())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::DrawEllipse) {
            auto command = Painting::read_display_list_object<Painting::DrawEllipse>(payload);
            auto const& rect = command.rect;
            auto color = command.color;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (color.alpha() && native_display_list_add_stroked_ellipse(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    command.thickness * scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue()))
                ++native_display_list_painted_commands;
            else if (color.alpha())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::DrawLine) {
            auto command = Painting::read_display_list_object<Painting::DrawLine>(payload);
            if (command.thickness <= 0) {
                command_types_supported = false;
                return;
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto color = command.color;
            if (color.alpha() && native_display_list_add_line(
                    command.from.x() * scale, command.from.y() * scale,
                    command.to.x() * scale, command.to.y() * scale,
                    command.thickness * scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue(),
                    static_cast<u32>(command.style)))
                ++native_display_list_painted_commands;
            else if (color.alpha())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::DrawRect) {
            auto command = Painting::read_display_list_object<Painting::DrawRect>(payload);
            auto const& rect = command.rect;
            auto color = command.color;
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (color.alpha() && native_display_list_add_outline_rect(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    scale,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue()))
                ++native_display_list_painted_commands;
            else if (color.alpha())
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::DrawScaledDecodedImageFrame) {
            auto command = Painting::read_display_list_object<Painting::DrawScaledDecodedImageFrame>(payload);
            auto const& bitmap = display_list_resources.image_frame(command.frame_id).bitmap();
            auto image_width = bitmap.width();
            auto image_height = bitmap.height();
            if (image_width <= 0 || image_height <= 0 || image_width > 512 || image_height > 512
                || static_cast<size_t>(image_width) * static_cast<size_t>(image_height) > 65536) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u32> argb_pixels;
            argb_pixels.ensure_capacity(static_cast<size_t>(image_width) * static_cast<size_t>(image_height));
            for (int y = 0; y < image_height; ++y) {
                for (int x = 0; x < image_width; ++x) {
                    auto color = bitmap.get_pixel(x, y);
                    auto red = color.red();
                    auto green = color.green();
                    auto blue = color.blue();
                    auto alpha = color.alpha();
                    if (bitmap.alpha_type() == Gfx::AlphaType::Premultiplied && alpha != 0 && alpha != 255) {
                        red = min(255u, (static_cast<u32>(red) * 255u + alpha / 2u) / alpha);
                        green = min(255u, (static_cast<u32>(green) * 255u + alpha / 2u) / alpha);
                        blue = min(255u, (static_cast<u32>(blue) * 255u + alpha / 2u) / alpha);
                    }
                    if (alpha == 0)
                        red = green = blue = 0;
                    argb_pixels.append((static_cast<u32>(color.alpha()) << 24)
                        | (static_cast<u32>(red) << 16)
                        | (static_cast<u32>(green) << 8)
                        | blue);
                }
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (native_display_list_add_image(
                    command.dst_rect.x() * scale, command.dst_rect.y() * scale,
                    command.dst_rect.width() * scale, command.dst_rect.height() * scale,
                    command.clip_rect.x() * scale, command.clip_rect.y() * scale,
                    command.clip_rect.width() * scale, command.clip_rect.height() * scale,
                    argb_pixels.data(), image_width, image_height))
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::DrawRepeatedDecodedImageFrame) {
            auto command = Painting::read_display_list_object<Painting::DrawRepeatedDecodedImageFrame>(payload);
            auto const& bitmap = display_list_resources.image_frame(command.frame_id).bitmap();
            auto image_width = bitmap.width();
            auto image_height = bitmap.height();
            if (image_width <= 0 || image_height <= 0 || image_width > 512 || image_height > 512
                || static_cast<size_t>(image_width) * static_cast<size_t>(image_height) > 65536
                || command.dst_rect.width() <= 0 || command.dst_rect.height() <= 0) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u32> argb_pixels;
            argb_pixels.ensure_capacity(static_cast<size_t>(image_width) * static_cast<size_t>(image_height));
            for (int y = 0; y < image_height; ++y) {
                for (int x = 0; x < image_width; ++x) {
                    auto color = bitmap.get_pixel(x, y);
                    auto red = color.red();
                    auto green = color.green();
                    auto blue = color.blue();
                    auto alpha = color.alpha();
                    if (bitmap.alpha_type() == Gfx::AlphaType::Premultiplied && alpha != 0 && alpha != 255) {
                        red = min(255u, (static_cast<u32>(red) * 255u + alpha / 2u) / alpha);
                        green = min(255u, (static_cast<u32>(green) * 255u + alpha / 2u) / alpha);
                        blue = min(255u, (static_cast<u32>(blue) * 255u + alpha / 2u) / alpha);
                    }
                    if (alpha == 0)
                        red = green = blue = 0;
                    argb_pixels.append((static_cast<u32>(alpha) << 24)
                        | (static_cast<u32>(red) << 16)
                        | (static_cast<u32>(green) << 8)
                        | blue);
                }
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto repeat_flags = (command.repeat.x ? 1u : 0u) | (command.repeat.y ? 2u : 0u);
            if (native_display_list_add_repeated_image(
                    command.dst_rect.x() * scale, command.dst_rect.y() * scale,
                    command.dst_rect.width() * scale, command.dst_rect.height() * scale,
                    command.clip_rect.x() * scale, command.clip_rect.y() * scale,
                    command.clip_rect.width() * scale, command.clip_rect.height() * scale,
                    argb_pixels.data(), image_width, image_height, repeat_flags))
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintLinearGradient) {
            auto command = Painting::read_display_list_object<Painting::PaintLinearGradient>(payload);
            auto const& stops = command.color_stops;
            auto rect = command.gradient_rect;
            if (command.interpolation_method.type != Gfx::GradientInterpolationMethod::Type::Rectangular
                || command.interpolation_method.rectangular_color_space != Gfx::RectangularColorSpace::Srgb
                || !isfinite(command.gradient_angle) || !isfinite(command.first_stop_position) || !isfinite(command.repeat_length)
                || rect.width() <= 0 || rect.height() <= 0
                || stops.colors.size == 0 || stops.positions.size == 0
                || stops.colors.size % sizeof(Gfx::Color) != 0 || stops.positions.size % sizeof(float) != 0
                || static_cast<size_t>(stops.colors.offset) + stops.colors.size > payload.size()
                || static_cast<size_t>(stops.positions.offset) + stops.positions.size > payload.size()) {
                printf("LADYBIRD|DISPLAY-LIST-LINEAR-REJECT|reason=profile-or-payload|rect=%.1f,%.1f,%.1f,%.1f|interpolation=%u|color-space=%u|angle=%.2f|first=%.3f|repeat=%.3f|colors=%u,%u|positions=%u,%u|payload=%zu\n",
                    rect.x(), rect.y(), rect.width(), rect.height(), static_cast<unsigned>(command.interpolation_method.type),
                    static_cast<unsigned>(command.interpolation_method.rectangular_color_space), command.gradient_angle,
                    command.first_stop_position, command.repeat_length, stops.colors.offset, stops.colors.size,
                    stops.positions.offset, stops.positions.size, payload.size());
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto color_bytes = payload.slice(stops.colors.offset, stops.colors.size);
            auto position_bytes = payload.slice(stops.positions.offset, stops.positions.size);
            auto color_count = color_bytes.size() / sizeof(Gfx::Color);
            auto position_count = position_bytes.size() / sizeof(float);
            if (color_count != position_count || color_count < 2 || color_count > 32) {
                printf("LADYBIRD|DISPLAY-LIST-LINEAR-REJECT|reason=stop-count|colors=%zu|positions=%zu\n", color_count, position_count);
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u32> colors;
            Vector<float> positions;
            colors.ensure_capacity(color_count);
            positions.ensure_capacity(position_count);
            for (size_t i = 0; i < color_count; ++i) {
                Gfx::Color color;
                float position;
                memcpy(&color, color_bytes.data() + i * sizeof(color), sizeof(color));
                memcpy(&position, position_bytes.data() + i * sizeof(position), sizeof(position));
                if (!isfinite(position) || position < 0 || position > 1 || (i && position < positions.last())) {
                    printf("LADYBIRD|DISPLAY-LIST-LINEAR-REJECT|reason=stop-position|index=%zu|position=%.3f|previous=%.3f\n",
                        i, position, i ? positions.last() : -1.0f);
                    native_display_list_reject();
                    command_types_supported = false;
                    return;
                }
                colors.append((static_cast<u32>(color.alpha()) << 24)
                    | (static_cast<u32>(color.red()) << 16)
                    | (static_cast<u32>(color.green()) << 8)
                    | color.blue());
                positions.append(position);
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto accepted = native_display_list_add_linear_gradient(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    command.gradient_angle, command.first_stop_position, command.repeat_length,
                    colors.data(), positions.data(), static_cast<u32>(color_count), stops.repeating);
            printf("LADYBIRD|DISPLAY-LIST-LINEAR|accepted=%u|rect=%.1f,%.1f,%.1f,%.1f|angle=%.1f|count=%zu|first=%08x|last=%08x\n",
                accepted, rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                command.gradient_angle, color_count, colors.first(), colors.last());
            if (accepted)
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintRadialGradient) {
            auto command = Painting::read_display_list_object<Painting::PaintRadialGradient>(payload);
            auto const& stops = command.color_stops;
            auto rect = command.rect;
            auto size = command.size.template to_type<float>();
            if (command.interpolation_method.type != Gfx::GradientInterpolationMethod::Type::Rectangular
                || command.interpolation_method.rectangular_color_space != Gfx::RectangularColorSpace::Srgb
                || rect.width() <= 0 || rect.height() <= 0 || size.width() <= 0 || size.height() <= 0
                || stops.colors.size == 0 || stops.positions.size == 0
                || stops.colors.size % sizeof(Gfx::Color) != 0 || stops.positions.size % sizeof(float) != 0
                || static_cast<size_t>(stops.colors.offset) + stops.colors.size > payload.size()
                || static_cast<size_t>(stops.positions.offset) + stops.positions.size > payload.size()) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto color_bytes = payload.slice(stops.colors.offset, stops.colors.size);
            auto position_bytes = payload.slice(stops.positions.offset, stops.positions.size);
            auto color_count = color_bytes.size() / sizeof(Gfx::Color);
            auto position_count = position_bytes.size() / sizeof(float);
            if (color_count != position_count || color_count < 2 || color_count > 32) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u32> colors;
            Vector<float> positions;
            colors.ensure_capacity(color_count);
            positions.ensure_capacity(position_count);
            for (size_t i = 0; i < color_count; ++i) {
                Gfx::Color color;
                float position;
                memcpy(&color, color_bytes.data() + i * sizeof(color), sizeof(color));
                memcpy(&position, position_bytes.data() + i * sizeof(position), sizeof(position));
                if (!isfinite(position) || position < 0 || position > 1 || (i && position < positions.last())) {
                    native_display_list_reject();
                    command_types_supported = false;
                    return;
                }
                colors.append((static_cast<u32>(color.alpha()) << 24)
                    | (static_cast<u32>(color.red()) << 16)
                    | (static_cast<u32>(color.green()) << 8)
                    | color.blue());
                positions.append(position);
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (native_display_list_add_radial_gradient(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    (rect.x() + command.center.x()) * scale, (rect.y() + command.center.y()) * scale,
                    size.width() * scale, size.height() * scale,
                    colors.data(), positions.data(), static_cast<u32>(color_count), stops.repeating))
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::PaintConicGradient) {
            auto command = Painting::read_display_list_object<Painting::PaintConicGradient>(payload);
            auto const& stops = command.color_stops;
            auto rect = command.rect;
            if (command.interpolation_method.type != Gfx::GradientInterpolationMethod::Type::Rectangular
                || command.interpolation_method.rectangular_color_space != Gfx::RectangularColorSpace::Srgb
                || !isfinite(command.start_angle) || rect.width() <= 0 || rect.height() <= 0
                || stops.colors.size == 0 || stops.positions.size == 0
                || stops.colors.size % sizeof(Gfx::Color) != 0 || stops.positions.size % sizeof(float) != 0
                || static_cast<size_t>(stops.colors.offset) + stops.colors.size > payload.size()
                || static_cast<size_t>(stops.positions.offset) + stops.positions.size > payload.size()) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto color_bytes = payload.slice(stops.colors.offset, stops.colors.size);
            auto position_bytes = payload.slice(stops.positions.offset, stops.positions.size);
            auto color_count = color_bytes.size() / sizeof(Gfx::Color);
            auto position_count = position_bytes.size() / sizeof(float);
            if (color_count != position_count || color_count < 2 || color_count > 32) {
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u32> colors;
            Vector<float> positions;
            colors.ensure_capacity(color_count);
            positions.ensure_capacity(position_count);
            for (size_t i = 0; i < color_count; ++i) {
                Gfx::Color color;
                float position;
                memcpy(&color, color_bytes.data() + i * sizeof(color), sizeof(color));
                memcpy(&position, position_bytes.data() + i * sizeof(position), sizeof(position));
                if (!isfinite(position) || position < 0 || position > 1 || (i && position < positions.last())) {
                    native_display_list_reject();
                    command_types_supported = false;
                    return;
                }
                colors.append((static_cast<u32>(color.alpha()) << 24)
                    | (static_cast<u32>(color.red()) << 16)
                    | (static_cast<u32>(color.green()) << 8)
                    | color.blue());
                positions.append(position);
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            if (native_display_list_add_conic_gradient(
                    rect.x() * scale, rect.y() * scale, rect.width() * scale, rect.height() * scale,
                    (rect.x() + command.position.x()) * scale, (rect.y() + command.position.y()) * scale,
                    command.start_angle, colors.data(), positions.data(), static_cast<u32>(color_count)))
                ++native_display_list_painted_commands;
            else
                command_types_supported = false;
            return;
        }
        if (header.type == Painting::DisplayListCommandType::FillPath) {
            auto command = Painting::read_display_list_object<Painting::FillPath>(payload);
            auto const& bounds = command.path_bounding_rect;
            auto width = bounds.width();
            auto height = bounds.height();
            auto sample_count = static_cast<size_t>(max(0, width)) * static_cast<size_t>(max(0, height));
            auto const& style = command.paint_style;
            bool solid_fill = command.paint_kind == Painting::PathPaintKind::Color
                && style.type == Painting::DisplayListPaintStyleType::None;
            bool linear_gradient_fill = command.paint_kind == Painting::PathPaintKind::PaintStyle
                && style.type == Painting::DisplayListPaintStyleType::LinearGradient;
            bool radial_gradient_fill = command.paint_kind == Painting::PathPaintKind::PaintStyle
                && style.type == Painting::DisplayListPaintStyleType::RadialGradient;
            bool gradient_fill = linear_gradient_fill || radial_gradient_fill;
            bool pattern_fill = command.paint_kind == Painting::PathPaintKind::PaintStyle
                && style.type == Painting::DisplayListPaintStyleType::Pattern;
            auto const& tile_rect = style.pattern_tile_rect;
            u32 tile_width = pattern_fill && isfinite(tile_rect.width()) && tile_rect.width() > 0 && tile_rect.width() <= 256
                ? static_cast<u32>(ceilf(tile_rect.width())) : 0;
            u32 tile_height = pattern_fill && isfinite(tile_rect.height()) && tile_rect.height() > 0 && tile_rect.height() <= 256
                ? static_cast<u32>(ceilf(tile_rect.height())) : 0;
            Optional<AK::Vector<u32>> pattern_tile;
            bool pattern_profile_valid = pattern_fill && !style.pattern_transform.has_value()
                && isfinite(tile_rect.x()) && isfinite(tile_rect.y())
                && tile_rect.width() > 0 && tile_rect.height() > 0
                && tile_width <= 256 && tile_height <= 256
                && static_cast<size_t>(tile_width) * tile_height <= 65536;
            if (pattern_profile_valid) {
                pattern_tile = NativeLayout::native_pattern_tile_pixels(display_list_resources, style, tile_width, tile_height);
                pattern_profile_valid = pattern_tile.has_value();
            }
            auto const& stops = style.gradient.color_stops;
            auto color_count = stops.colors.size / sizeof(Gfx::Color);
            auto position_count = stops.positions.size / sizeof(float);
            Optional<Gfx::AffineTransform> inverse_gradient_transform;
            bool gradient_profile_valid = gradient_fill
                && style.gradient.color_space == Gfx::InterpolationColorSpace::SRGB
                && style.gradient.spread_method <= Painting::DisplayListGradientSpreadMethod::Reflect
                && stops.colors.size > 0 && stops.positions.size > 0
                && stops.colors.size % sizeof(Gfx::Color) == 0 && stops.positions.size % sizeof(float) == 0
                && color_count == position_count && color_count >= 2 && color_count <= 32
                && static_cast<size_t>(stops.colors.offset) + stops.colors.size <= payload.size()
                && static_cast<size_t>(stops.positions.offset) + stops.positions.size <= payload.size();
            if (linear_gradient_fill) {
                auto const& from = style.linear_gradient_start_point;
                auto const& to = style.linear_gradient_end_point;
                gradient_profile_valid = gradient_profile_valid
                    && isfinite(from.x()) && isfinite(from.y()) && isfinite(to.x()) && isfinite(to.y())
                    && fabsf(from.x()) <= 100000 && fabsf(from.y()) <= 100000
                    && fabsf(to.x()) <= 100000 && fabsf(to.y()) <= 100000
                    && (from.x() != to.x() || from.y() != to.y());
            }
            if (radial_gradient_fill) {
                auto const& from = style.radial_gradient_start_center;
                auto const& to = style.radial_gradient_end_center;
                auto from_radius = style.radial_gradient_start_radius;
                auto to_radius = style.radial_gradient_end_radius;
                gradient_profile_valid = gradient_profile_valid
                    && isfinite(from.x()) && isfinite(from.y()) && isfinite(to.x()) && isfinite(to.y())
                    && isfinite(from_radius) && isfinite(to_radius)
                    && fabsf(from.x()) <= 100000 && fabsf(from.y()) <= 100000
                    && fabsf(to.x()) <= 100000 && fabsf(to.y()) <= 100000
                    && from_radius >= 0 && to_radius >= 0 && from_radius <= 100000 && to_radius <= 100000
                    && (from.x() != to.x() || from.y() != to.y() || from_radius != to_radius);
            }
            if (gradient_profile_valid && style.gradient.gradient_transform.has_value()) {
                inverse_gradient_transform = style.gradient.gradient_transform->inverse();
                gradient_profile_valid = inverse_gradient_transform.has_value();
            }
            if ((!solid_fill && !gradient_profile_valid && !pattern_profile_valid)
                || !isfinite(command.opacity) || command.opacity < 0 || command.opacity > 1
                || width <= 0 || height <= 0 || width > 1024 || height > 1024
                || (gradient_fill && (width > 512 || height > 512))
                || sample_count > 65536 || native_display_list_path_samples > 524288 - sample_count
                || command.path_data.size == 0 || command.path_data.size > 16384
                || static_cast<size_t>(command.path_data.offset) + command.path_data.size > payload.size()) {
                printf("LADYBIRD|DISPLAY-LIST-PATH|rejected=profile-limit|box=%d,%d,%d,%d|bytes=%u|opacity=%.3f|paint=%u|style=%u\n", bounds.x(), bounds.y(), width, height, command.path_data.size, command.opacity, static_cast<unsigned>(command.paint_kind), static_cast<unsigned>(command.paint_style.type));
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            auto path_bytes = payload.slice(command.path_data.offset, command.path_data.size);
            Gfx::Path path;
            path.impl().deserialize_from_bytes(path_bytes);
            if (path.is_empty()) {
                printf("LADYBIRD|DISPLAY-LIST-PATH|rejected=invalid-path|bytes=%u\n", command.path_data.size);
                native_display_list_reject();
                command_types_supported = false;
                return;
            }
            Vector<u8> coverage;
            coverage.ensure_capacity(sample_count);
            auto samples_before = native_display_list_path_samples;
            native_display_list_path_samples += static_cast<u32>(sample_count);
            Vector<u32> gradient_colors;
            Vector<float> gradient_positions;
            Vector<u32> paint_image_pixels;
            bool image_fill = gradient_fill || pattern_fill;
            if (image_fill) {
                auto color_bytes = payload.slice(stops.colors.offset, stops.colors.size);
                auto position_bytes = payload.slice(stops.positions.offset, stops.positions.size);
                if (gradient_fill) {
                    gradient_colors.ensure_capacity(color_count);
                    gradient_positions.ensure_capacity(position_count);
                    for (size_t i = 0; i < color_count; ++i) {
                        Gfx::Color color;
                        float position;
                        memcpy(&color, color_bytes.data() + i * sizeof(color), sizeof(color));
                        memcpy(&position, position_bytes.data() + i * sizeof(position), sizeof(position));
                        if (!isfinite(position) || position < 0 || position > 1 || (i && position < gradient_positions.last())) {
                            native_display_list_reject();
                            command_types_supported = false;
                            native_display_list_path_samples = samples_before;
                            return;
                        }
                        gradient_colors.append((static_cast<u32>(color.alpha()) << 24)
                            | (static_cast<u32>(color.red()) << 16)
                            | (static_cast<u32>(color.green()) << 8) | color.blue());
                        gradient_positions.append(position);
                    }
                }
                paint_image_pixels.ensure_capacity(sample_count);
            }
            auto gradient_color_at = [&](float sample_x, float sample_y) {
                bool parameter_valid = true;
                // DisplayListPlayerSkia composes T(path bounds origin) with
                // the gradient transform. Work in that same path-local space
                // before applying the inverse gradient transform.
                sample_x -= bounds.x();
                sample_y -= bounds.y();
                if (inverse_gradient_transform.has_value()) {
                    auto mapped = inverse_gradient_transform->map(Gfx::FloatPoint { sample_x, sample_y });
                    sample_x = mapped.x();
                    sample_y = mapped.y();
                    parameter_valid = isfinite(sample_x) && isfinite(sample_y);
                }
                float t = 0;
                if (linear_gradient_fill) {
                    auto const& from = style.linear_gradient_start_point;
                    auto const& to = style.linear_gradient_end_point;
                    float dx = to.x() - from.x(), dy = to.y() - from.y();
                    float denominator = dx * dx + dy * dy;
                    parameter_valid = parameter_valid && isfinite(denominator) && denominator > 0;
                    if (parameter_valid)
                        t = ((sample_x - from.x()) * dx + (sample_y - from.y()) * dy) / denominator;
                } else {
                    auto const& from = style.radial_gradient_start_center;
                    auto const& to = style.radial_gradient_end_center;
                    float r0 = style.radial_gradient_start_radius;
                    float dr = style.radial_gradient_end_radius - r0;
                    float dx = to.x() - from.x(), dy = to.y() - from.y();
                    float qx = sample_x - from.x(), qy = sample_y - from.y();
                    float radial_t = 0;
                    parameter_valid = parameter_valid && native_radial_gradient_parameter(
                        sample_x, sample_y, from.x(), from.y(), r0, to.x(), to.y(), style.radial_gradient_end_radius, &radial_t);
                    if (parameter_valid)
                        t = radial_t;
                }
                parameter_valid = parameter_valid && isfinite(t);
                auto spread = style.gradient.spread_method;
                if (!parameter_valid) {
                    return 0u;
                } else if (spread == Painting::DisplayListGradientSpreadMethod::Repeat || stops.repeating) {
                    t = fmodf(t, 1.0f);
                    if (t < 0)
                        t += 1.0f;
                } else if (spread == Painting::DisplayListGradientSpreadMethod::Reflect) {
                    t = fmodf(t, 2.0f);
                    if (t < 0)
                        t += 2.0f;
                    if (t > 1)
                        t = 2.0f - t;
                } else {
                    t = min(1.0f, max(0.0f, t));
                }
                size_t upper = 0;
                while (upper < gradient_positions.size() && gradient_positions[upper] < t)
                    ++upper;
                if (!upper)
                    return gradient_colors[0];
                if (upper >= gradient_positions.size())
                    return gradient_colors.last();
                size_t lower = upper - 1;
                float span = gradient_positions[upper] - gradient_positions[lower];
                float mix = span > 0 ? (t - gradient_positions[lower]) / span : 1.0f;
                float first_alpha = static_cast<float>(gradient_colors[lower] >> 24) / 255.0f;
                float second_alpha = static_cast<float>(gradient_colors[upper] >> 24) / 255.0f;
                float alpha = first_alpha + (second_alpha - first_alpha) * mix;
                u32 result = static_cast<u32>(lrintf(alpha * 255.0f)) << 24;
                for (unsigned shift : { 16u, 8u, 0u }) {
                    float first = static_cast<float>((gradient_colors[lower] >> shift) & 255u) * first_alpha;
                    float second = static_cast<float>((gradient_colors[upper] >> shift) & 255u) * second_alpha;
                    float premultiplied = first + (second - first) * mix;
                    float channel = alpha > 0 ? premultiplied / alpha : 0;
                    result |= static_cast<u32>(min(255.0f, max(0.0f, roundf(channel)))) << shift;
                }
                return result;
            };
            for (int y = 0; y < height; ++y) {
                for (int x = 0; x < width; ++x) {
                    unsigned covered = 0;
                    float center_x = bounds.x() + x + 0.5f;
                    float center_y = bounds.y() + y + 0.5f;
                    for (float dy : { 0.25f, 0.75f }) {
                        for (float dx : { 0.25f, 0.75f }) {
                            if (path.contains({ bounds.x() + x + dx, bounds.y() + y + dy }, command.winding_rule))
                                ++covered;
                        }
                    }
                    coverage.append(static_cast<u8>(covered * 255 / 4));
                    if (image_fill) {
                        u32 color = 0;
                        if (gradient_fill) {
                            color = gradient_color_at(center_x, center_y);
                        } else if (pattern_profile_valid) {
                            float tile_x = (center_x - tile_rect.x()) * tile_width / tile_rect.width();
                            float tile_y = (center_y - tile_rect.y()) * tile_height / tile_rect.height();
                            int sample_x = static_cast<int>(floorf(tile_x)) % static_cast<int>(tile_width);
                            int sample_y = static_cast<int>(floorf(tile_y)) % static_cast<int>(tile_height);
                            if (sample_x < 0) sample_x += tile_width;
                            if (sample_y < 0) sample_y += tile_height;
                            color = (*pattern_tile)[static_cast<size_t>(sample_y) * tile_width + sample_x];
                        }
                        auto alpha = static_cast<u32>(color >> 24);
                        alpha = static_cast<u32>(lrintf(static_cast<float>(alpha) * (covered / 4.0f) * command.opacity));
                        paint_image_pixels.append((color & 0x00ffffffu) | (alpha << 24));
                    }
                }
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            bool painted = false;
            if (image_fill) {
                painted = native_display_list_add_image(
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    paint_image_pixels.data(), static_cast<u32>(width), static_cast<u32>(height));
            } else {
                painted = native_display_list_add_mask(
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    coverage.data(), width, height,
                    (static_cast<u32>(lrintf(command.color.alpha() * command.opacity)) << 24) | (static_cast<u32>(command.color.red()) << 16) | (static_cast<u32>(command.color.green()) << 8) | command.color.blue());
            }
            if (painted) {
                ++native_display_list_painted_commands;
                native_display_list_linear_gradient_paths += linear_gradient_fill;
                native_display_list_radial_gradient_paths += radial_gradient_fill;
                if (pattern_fill)
                    printf("LADYBIRD|DISPLAY-LIST-PATTERN|accepted=bounded-tile|size=%u,%u|commands-profile=rect-path\n", tile_width, tile_height);
            } else {
                printf("LADYBIRD|DISPLAY-LIST-PATH|rejected=mask-budget|box=%d,%d,%d,%d|bytes=%u\n", bounds.x(), bounds.y(), width, height, command.path_data.size);
                native_display_list_path_samples = samples_before;
                command_types_supported = false;
            }
            return;
        }
        if (header.type == Painting::DisplayListCommandType::StrokePath) {
            auto command = Painting::read_display_list_object<Painting::StrokePath>(payload);
            auto const& bounds = command.path_bounding_rect;
            auto width = bounds.width();
            auto height = bounds.height();
            auto sample_count = static_cast<size_t>(max(0, width)) * static_cast<size_t>(max(0, height));
            constexpr u32 path_magic = 0x4854504e; // NPTH, native bounded path backend.
            constexpr u32 path_version = 1;
            constexpr size_t max_stroke_points = 2048;
            constexpr size_t max_stroke_segments = 2048;
            constexpr size_t max_dash_values = 16;
            auto path_bytes = command.path_data.size > 0
                && static_cast<size_t>(command.path_data.offset) + command.path_data.size <= payload.size()
                ? payload.slice(command.path_data.offset, command.path_data.size)
                : ReadonlyBytes {};
            auto const& style = command.paint_style;
            bool solid_stroke = command.paint_kind == Painting::PathPaintKind::Color
                && style.type == Painting::DisplayListPaintStyleType::None;
            bool linear_gradient_stroke = command.paint_kind == Painting::PathPaintKind::PaintStyle
                && style.type == Painting::DisplayListPaintStyleType::LinearGradient;
            bool radial_gradient_stroke = command.paint_kind == Painting::PathPaintKind::PaintStyle
                && style.type == Painting::DisplayListPaintStyleType::RadialGradient;
            bool gradient_stroke = linear_gradient_stroke || radial_gradient_stroke;
            auto const& stops = style.gradient.color_stops;
            auto color_count = stops.colors.size / sizeof(Gfx::Color);
            auto position_count = stops.positions.size / sizeof(float);
            Optional<Gfx::AffineTransform> inverse_gradient_transform;
            bool gradient_profile_valid = gradient_stroke
                && style.gradient.color_space == Gfx::InterpolationColorSpace::SRGB
                && style.gradient.spread_method <= Painting::DisplayListGradientSpreadMethod::Reflect
                && stops.colors.size > 0 && stops.positions.size > 0
                && stops.colors.size % sizeof(Gfx::Color) == 0
                && stops.positions.size % sizeof(float) == 0
                && color_count == position_count && color_count >= 2 && color_count <= 32
                && static_cast<size_t>(stops.colors.offset) + stops.colors.size <= payload.size()
                && static_cast<size_t>(stops.positions.offset) + stops.positions.size <= payload.size();
            if (linear_gradient_stroke) {
                auto const& from = style.linear_gradient_start_point;
                auto const& to = style.linear_gradient_end_point;
                gradient_profile_valid = gradient_profile_valid
                    && isfinite(from.x()) && isfinite(from.y()) && isfinite(to.x()) && isfinite(to.y())
                    && fabsf(from.x()) <= 100000 && fabsf(from.y()) <= 100000
                    && fabsf(to.x()) <= 100000 && fabsf(to.y()) <= 100000
                    && (from.x() != to.x() || from.y() != to.y());
            }
            if (radial_gradient_stroke) {
                auto const& from = style.radial_gradient_start_center;
                auto const& to = style.radial_gradient_end_center;
                auto from_radius = style.radial_gradient_start_radius;
                auto to_radius = style.radial_gradient_end_radius;
                gradient_profile_valid = gradient_profile_valid
                    && isfinite(from.x()) && isfinite(from.y()) && isfinite(to.x()) && isfinite(to.y())
                    && isfinite(from_radius) && isfinite(to_radius)
                    && fabsf(from.x()) <= 100000 && fabsf(from.y()) <= 100000
                    && fabsf(to.x()) <= 100000 && fabsf(to.y()) <= 100000
                    && from_radius >= 0 && to_radius >= 0
                    && from_radius <= 100000 && to_radius <= 100000
                    && (from.x() != to.x() || from.y() != to.y() || from_radius != to_radius);
            }
            if (gradient_profile_valid && style.gradient.gradient_transform.has_value()) {
                inverse_gradient_transform = style.gradient.gradient_transform->inverse();
                gradient_profile_valid = inverse_gradient_transform.has_value();
            }
            bool valid = (solid_stroke || gradient_profile_valid)
                && isfinite(command.opacity) && command.opacity >= 0 && command.opacity <= 1
                && isfinite(command.dash_offset) && isfinite(command.miter_limit) && command.miter_limit > 0 && command.miter_limit <= 1024
                && command.thickness > 0 && isfinite(command.thickness) && command.thickness <= 256
                && width > 0 && height > 0 && width <= 1024 && height <= 1024
                && sample_count <= 65536 && native_display_list_path_samples <= 524288 - sample_count
                && !path_bytes.is_empty() && path_bytes.size() <= 16384
                && command.dash_array.size % sizeof(float) == 0
                && command.dash_array.size / sizeof(float) <= max_dash_values
                && static_cast<size_t>(command.dash_array.offset) + command.dash_array.size <= payload.size();
            Vector<float> dash_values;
            if (valid && command.dash_array.size) {
                auto dash_bytes = payload.slice(command.dash_array.offset, command.dash_array.size);
                for (size_t dash_offset = 0; dash_offset < dash_bytes.size(); dash_offset += sizeof(float)) {
                    u32 bits = 0;
                    for (size_t byte_index = 0; byte_index < sizeof(float); ++byte_index)
                        bits |= static_cast<u32>(dash_bytes[dash_offset + byte_index]) << (byte_index * 8);
                    dash_values.append(bit_cast<float>(bits));
                }
            }
            float dash_period = 0;
            for (auto dash : dash_values) {
                if (!isfinite(dash) || dash <= 0 || dash_period > 4096 - dash)
                    valid = false;
                dash_period += dash;
            }
            if (!dash_values.is_empty() && (dash_values.size() % 2 || dash_period <= 0))
                valid = false;
            if (command.cap_style != Gfx::Path::CapStyle::Butt
                && command.cap_style != Gfx::Path::CapStyle::Round
                && command.cap_style != Gfx::Path::CapStyle::Square)
                valid = false;
            if (command.join_style != Gfx::Path::JoinStyle::Miter
                && command.join_style != Gfx::Path::JoinStyle::Round
                && command.join_style != Gfx::Path::JoinStyle::Bevel)
                valid = false;

            Vector<Vector<Gfx::FloatPoint>> subpaths;
            Vector<u8> closed_subpaths;
            size_t path_offset = 0;
            auto read_u32 = [&](u32& value) {
                if (path_offset > path_bytes.size() || path_bytes.size() - path_offset < 4)
                    return false;
                value = static_cast<u32>(path_bytes[path_offset])
                    | (static_cast<u32>(path_bytes[path_offset + 1]) << 8)
                    | (static_cast<u32>(path_bytes[path_offset + 2]) << 16)
                    | (static_cast<u32>(path_bytes[path_offset + 3]) << 24);
                path_offset += 4;
                return true;
            };
            u32 magic = 0, version = 0, winding = 0, subpath_count = 0;
            if (!read_u32(magic) || !read_u32(version) || !read_u32(winding) || !read_u32(subpath_count)
                || magic != path_magic || version != path_version || winding > 1 || subpath_count > 256)
                valid = false;
            size_t total_points = 0;
            size_t total_segments = 0;
            for (u32 subpath_index = 0; valid && subpath_index < subpath_count; ++subpath_index) {
                u32 is_closed = 0, point_count = 0;
                if (!read_u32(is_closed) || !read_u32(point_count) || is_closed > 1
                    || point_count > max_stroke_points - total_points) {
                    valid = false;
                    break;
                }
                Vector<Gfx::FloatPoint> points;
                points.ensure_capacity(point_count);
                for (u32 point_index = 0; valid && point_index < point_count; ++point_index) {
                    u32 x_bits = 0, y_bits = 0;
                    if (!read_u32(x_bits) || !read_u32(y_bits)) {
                        valid = false;
                        break;
                    }
                    float x = bit_cast<float>(x_bits);
                    float y = bit_cast<float>(y_bits);
                    if (!isfinite(x) || !isfinite(y) || fabsf(x) > 100000 || fabsf(y) > 100000) {
                        valid = false;
                        break;
                    }
                    points.append({ x, y });
                }
                if (!valid)
                    break;
                total_points += point_count;
                auto segment_count = point_count > 1 ? point_count - 1 + (is_closed ? 1 : 0) : 0;
                if (segment_count > max_stroke_segments - total_segments) {
                    valid = false;
                    break;
                }
                total_segments += segment_count;
                subpaths.append(move(points));
                closed_subpaths.append(is_closed);
            }
            if (path_offset != path_bytes.size() || total_segments == 0 || total_segments > max_stroke_segments
                || (total_segments && sample_count > 2000000 / total_segments))
                valid = false;

            Vector<u32> gradient_colors;
            Vector<float> gradient_positions;
            Vector<u32> gradient_image_pixels;
            if (valid && gradient_stroke) {
                auto color_bytes = payload.slice(stops.colors.offset, stops.colors.size);
                auto position_bytes = payload.slice(stops.positions.offset, stops.positions.size);
                gradient_colors.ensure_capacity(color_count);
                gradient_positions.ensure_capacity(position_count);
                gradient_image_pixels.ensure_capacity(sample_count);
                for (size_t i = 0; i < color_count; ++i) {
                    Gfx::Color color;
                    float position;
                    memcpy(&color, color_bytes.data() + i * sizeof(color), sizeof(color));
                    memcpy(&position, position_bytes.data() + i * sizeof(position), sizeof(position));
                    if (!isfinite(position) || position < 0 || position > 1
                        || (i && position < gradient_positions.last())) {
                        valid = false;
                        break;
                    }
                    gradient_colors.append((static_cast<u32>(color.alpha()) << 24)
                        | (static_cast<u32>(color.red()) << 16)
                        | (static_cast<u32>(color.green()) << 8) | color.blue());
                    gradient_positions.append(position);
                }
            }
            auto gradient_color_at = [&](float sample_x, float sample_y) {
                bool parameter_valid = true;
                if (inverse_gradient_transform.has_value()) {
                    auto mapped = inverse_gradient_transform->map(Gfx::FloatPoint { sample_x, sample_y });
                    sample_x = mapped.x();
                    sample_y = mapped.y();
                    parameter_valid = isfinite(sample_x) && isfinite(sample_y);
                }
                float t = 0;
                if (linear_gradient_stroke) {
                    auto const& from = style.linear_gradient_start_point;
                    auto const& to = style.linear_gradient_end_point;
                    float dx = to.x() - from.x(), dy = to.y() - from.y();
                    float denominator = dx * dx + dy * dy;
                    parameter_valid = parameter_valid && isfinite(denominator) && denominator > 0;
                    if (parameter_valid)
                        t = ((sample_x - from.x()) * dx + (sample_y - from.y()) * dy) / denominator;
                } else {
                    auto const& from = style.radial_gradient_start_center;
                    auto const& to = style.radial_gradient_end_center;
                    float r0 = style.radial_gradient_start_radius;
                    float dx = to.x() - from.x(), dy = to.y() - from.y();
                    float radial_t = 0;
                    parameter_valid = parameter_valid && native_radial_gradient_parameter(
                        sample_x, sample_y, from.x(), from.y(), r0, to.x(), to.y(),
                        style.radial_gradient_end_radius, &radial_t);
                    if (parameter_valid)
                        t = radial_t;
                }
                parameter_valid = parameter_valid && isfinite(t);
                auto spread = style.gradient.spread_method;
                if (!parameter_valid)
                    return 0u;
                if (spread == Painting::DisplayListGradientSpreadMethod::Repeat || stops.repeating) {
                    t = fmodf(t, 1.0f);
                    if (t < 0)
                        t += 1.0f;
                } else if (spread == Painting::DisplayListGradientSpreadMethod::Reflect) {
                    t = fmodf(t, 2.0f);
                    if (t < 0)
                        t += 2.0f;
                    if (t > 1)
                        t = 2.0f - t;
                } else {
                    t = min(1.0f, max(0.0f, t));
                }
                size_t upper = 0;
                while (upper < gradient_positions.size() && gradient_positions[upper] < t)
                    ++upper;
                if (!upper)
                    return gradient_colors[0];
                if (upper >= gradient_positions.size())
                    return gradient_colors.last();
                size_t lower = upper - 1;
                float span = gradient_positions[upper] - gradient_positions[lower];
                float mix = span > 0 ? (t - gradient_positions[lower]) / span : 1.0f;
                float first_alpha = static_cast<float>(gradient_colors[lower] >> 24) / 255.0f;
                float second_alpha = static_cast<float>(gradient_colors[upper] >> 24) / 255.0f;
                float alpha = first_alpha + (second_alpha - first_alpha) * mix;
                u32 result = static_cast<u32>(lrintf(alpha * 255.0f)) << 24;
                for (unsigned shift : { 16u, 8u, 0u }) {
                    float first = static_cast<float>((gradient_colors[lower] >> shift) & 255u) * first_alpha;
                    float second = static_cast<float>((gradient_colors[upper] >> shift) & 255u) * second_alpha;
                    float premultiplied = first + (second - first) * mix;
                    float channel = alpha > 0 ? premultiplied / alpha : 0;
                    result |= static_cast<u32>(min(255.0f, max(0.0f, roundf(channel)))) << shift;
                }
                return result;
            };

            if (!valid) {
                printf("LADYBIRD|DISPLAY-LIST-STROKE-PATH|rejected=profile-limit|box=%d,%d,%d,%d|bytes=%u|points=%zu|segments=%zu\n",
                    bounds.x(), bounds.y(), width, height, command.path_data.size, total_points, total_segments);
                native_display_list_reject();
                command_types_supported = false;
                return;
            }

            auto cap_style = command.cap_style == Gfx::Path::CapStyle::Butt
                ? NativePathStroke::CapStyle::Butt
                : command.cap_style == Gfx::Path::CapStyle::Round
                    ? NativePathStroke::CapStyle::Round
                    : NativePathStroke::CapStyle::Square;
            auto join_style = command.join_style == Gfx::Path::JoinStyle::Miter
                ? NativePathStroke::JoinStyle::Miter
                : command.join_style == Gfx::Path::JoinStyle::Round
                    ? NativePathStroke::JoinStyle::Round
                    : NativePathStroke::JoinStyle::Bevel;
            auto point_is_stroked = [&](float x, float y) {
                for (size_t subpath_index = 0; subpath_index < subpaths.size(); ++subpath_index) {
                    auto const& points = subpaths[subpath_index];
                    auto segment_count = points.size() > 1 ? points.size() - 1 + (closed_subpaths[subpath_index] ? 1 : 0) : 0;
                    float subpath_length = 0;
                    for (size_t segment_index = 0; segment_index < segment_count; ++segment_index) {
                        auto const& a = points[segment_index];
                        auto const& b = points[(segment_index + 1) % points.size()];
                        float dx = b.x() - a.x();
                        float dy = b.y() - a.y();
                        float length_squared = dx * dx + dy * dy;
                        if (length_squared <= 0)
                            continue;
                        float length = sqrtf(length_squared);
                        float t = ((x - a.x()) * dx + (y - a.y()) * dy) / length_squared;
                        auto open_path = !closed_subpaths[subpath_index];
                        auto has_start_cap = open_path && segment_index == 0;
                        auto has_end_cap = open_path && segment_index + 1 == segment_count;
                        auto has_previous = closed_subpaths[subpath_index] || segment_index > 0;
                        auto has_next = closed_subpaths[subpath_index] || segment_index + 1 < segment_count;
                        auto inside_segment = NativePathStroke::segment_contains(
                            { a.x(), a.y() }, { b.x(), b.y() }, x, y, command.thickness, cap_style, has_start_cap, has_end_cap);
                        auto inside_join = has_previous && NativePathStroke::join_contains(
                            { points[(segment_index + points.size() - 1) % points.size()].x(), points[(segment_index + points.size() - 1) % points.size()].y() },
                            { a.x(), a.y() }, { b.x(), b.y() }, x, y, command.thickness, command.miter_limit, join_style);
                        inside_join = inside_join || (has_next && NativePathStroke::join_contains(
                            { a.x(), a.y() }, { b.x(), b.y() },
                            { points[(segment_index + 2) % points.size()].x(), points[(segment_index + 2) % points.size()].y() },
                            x, y, command.thickness, command.miter_limit, join_style));
                        if (inside_segment || inside_join) {
                            auto along = subpath_length + clamp(t, 0.0f, 1.0f) * length + command.dash_offset;
                            bool dash_on = true;
                            if (!dash_values.is_empty()) {
                                auto phase = fmodf(along, dash_period);
                                if (phase < 0)
                                    phase += dash_period;
                                for (size_t dash_index = 0; dash_index < dash_values.size(); ++dash_index) {
                                    if (phase < dash_values[dash_index]) {
                                        dash_on = dash_index % 2 == 0;
                                        break;
                                    }
                                    phase -= dash_values[dash_index];
                                }
                            }
                            if (dash_on)
                                return true;
                        }
                        subpath_length += length;
                    }
                }
                return false;
            };
            Vector<u8> coverage;
            coverage.ensure_capacity(sample_count);
            auto samples_before = native_display_list_path_samples;
            native_display_list_path_samples += static_cast<u32>(sample_count);
            for (int y = 0; y < height; ++y) {
                for (int x = 0; x < width; ++x) {
                    unsigned covered = 0;
                    for (float dy : { 0.25f, 0.75f }) {
                        for (float dx : { 0.25f, 0.75f }) {
                            if (point_is_stroked(bounds.x() + x + dx, bounds.y() + y + dy))
                                ++covered;
                        }
                    }
                    auto coverage_alpha = static_cast<u8>(covered * 255 / 4);
                    coverage.append(coverage_alpha);
                    if (gradient_stroke) {
                        auto color = gradient_color_at(bounds.x() + x + 0.5f, bounds.y() + y + 0.5f);
                        auto alpha = static_cast<u32>(color >> 24);
                        alpha = static_cast<u32>(lrintf(static_cast<float>(alpha) * (covered / 4.0f) * command.opacity));
                        gradient_image_pixels.append((color & 0x00ffffffu) | (alpha << 24));
                    }
                }
            }
            auto scale = 1.0f / device_pixels_per_css_pixel;
            auto color = command.color;
            auto painted = gradient_stroke
                ? native_display_list_add_image(
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    gradient_image_pixels.data(), static_cast<u32>(width), static_cast<u32>(height))
                : native_display_list_add_mask(
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    bounds.x() * scale, bounds.y() * scale, width * scale, height * scale,
                    coverage.data(), width, height,
                    (static_cast<u32>(color.alpha() * command.opacity) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue());
            if (painted) {
                ++native_display_list_painted_commands;
                ++native_display_list_stroke_path_count;
                native_display_list_linear_gradient_paths += linear_gradient_stroke;
                native_display_list_radial_gradient_paths += radial_gradient_stroke;
                if (linear_gradient_stroke)
                    printf("LADYBIRD|DISPLAY-LIST-STROKE-PATH|accepted=gradient|kind=linear\n");
                else if (radial_gradient_stroke)
                    printf("LADYBIRD|DISPLAY-LIST-STROKE-PATH|accepted=gradient|kind=radial\n");
            } else {
                native_display_list_path_samples = samples_before;
                command_types_supported = false;
                native_display_list_reject();
            }
            return;
        }
        if (header.type == Painting::DisplayListCommandType::SaveLayer
            || header.type == Painting::DisplayListCommandType::Restore
            || header.type == Painting::DisplayListCommandType::CompositorScrollNode
            || header.type == Painting::DisplayListCommandType::CompositorStickyArea
            || header.type == Painting::DisplayListCommandType::CompositorWheelHitTestTarget)
            return;
        VERIFY(header.type == Painting::DisplayListCommandType::DrawGlyphRun);
        auto command = Painting::read_display_list_object<Painting::DrawGlyphRun>(payload);
        VERIFY(static_cast<size_t>(command.glyphs.offset) + command.glyphs.size <= payload.size());
        VERIFY(command.glyphs.size % sizeof(Gfx::DrawGlyph) == 0);
        auto const& font = display_list_resources.font(command.font_id);
        size_t font_data_size = 0;
        auto* font_data = NativeDocument::font_data_for_typeface(font.typeface(), font_data_size);
        auto glyph_bytes = payload.slice(command.glyphs.offset, command.glyphs.size);
        auto const* glyphs = reinterpret_cast<Gfx::DrawGlyph const*>(glyph_bytes.data());
        auto glyph_count = glyph_bytes.size() / sizeof(Gfx::DrawGlyph);
        for (size_t index = 0; index < glyph_count; ++index) {
            auto const& glyph = glyphs[index];
            auto color = command.color;
            // GlyphRun positions are in the run's unscaled text coordinates;
            // DisplayListPlayerSkia multiplies them by command.scale before
            // adding the device-pixel translation. Preserve that transform
            // here so high-DPI runs do not collapse glyph advances or line
            // spacing in the native raster bridge.
            auto x = (command.translation.x() + glyph.position.x() * command.scale) / device_pixels_per_css_pixel;
            auto baseline = (command.translation.y() + (glyph.position.y() + font.pixel_metrics().ascent) * command.scale) / device_pixels_per_css_pixel;
            if (color.alpha() && native_display_list_add_glyph(x, baseline, font.pixel_size() * command.scale / device_pixels_per_css_pixel, glyph.glyph_id,
                    (static_cast<u32>(color.alpha()) << 24) | (static_cast<u32>(color.red()) << 16) | (static_cast<u32>(color.green()) << 8) | color.blue(),
                    NativeDocument::raster_font_id(font.typeface()), font_data, static_cast<u32>(font_data_size)))
                ++native_display_list_painted_commands;
        }
      });
    };
    if (command_types_supported)
        replay_display_list_commands(display_list->command_bytes(), 0, false);
    if (command_types_supported) {
        while (applied_context_depth) {
            auto had_layer = applied_context_layers[--applied_context_depth];
            if (had_layer) {
                if (!native_display_list_restore()) {
                    command_types_supported = false;
                    break;
                }
            }
        }
    }
    if (has_opacity_visual_context)
        printf("LADYBIRD|DISPLAY-LIST|opacity-contexts=accepted|layers=%u\n", native_display_list_opacity_layers);
    if (has_blend_visual_context)
        printf("LADYBIRD|DISPLAY-LIST|blend-contexts=%s|layers=%u\n", command_types_supported ? "accepted" : "fallback", native_display_list_blend_layers);
    if (native_display_list_filter_layers)
        printf("LADYBIRD|DISPLAY-LIST|filter-contexts=%s|layers=%u\n", command_types_supported ? "accepted" : "fallback", native_display_list_filter_layers);
    if (has_translation_visual_context)
        printf("LADYBIRD|DISPLAY-LIST|translation-contexts=accepted\n");
    if (has_affine_visual_context)
        printf("LADYBIRD|DISPLAY-LIST|affine-transform-contexts=accepted|layers=%u\n", native_display_list_transform_layers);
    if (native_display_list_scroll_contexts)
        printf("LADYBIRD|DISPLAY-LIST|scroll-contexts=accepted|count=%u\n", native_display_list_scroll_contexts);
    if (native_display_list_text_shadows)
        printf("LADYBIRD|DISPLAY-LIST|text-shadows=accepted|layers=%u\n", native_display_list_text_shadows);
    if (native_display_list_nested_count)
        printf("LADYBIRD|DISPLAY-LIST|nested-lists=accepted|count=%u\n", native_display_list_nested_count);
    if (native_display_list_effect_commands)
        printf("LADYBIRD|DISPLAY-LIST|apply-effects=accepted|count=%u\n", native_display_list_effect_commands);
    if (native_display_list_stroke_path_count)
        printf("LADYBIRD|DISPLAY-LIST|stroke-paths=accepted|count=%u\n", native_display_list_stroke_path_count);
    if (native_display_list_linear_gradient_paths)
        printf("LADYBIRD|DISPLAY-LIST-PATH|paint=linear-gradient|count=%u\n", native_display_list_linear_gradient_paths);
    if (native_display_list_radial_gradient_paths)
        printf("LADYBIRD|DISPLAY-LIST-PATH|paint=radial-gradient|count=%u\n", native_display_list_radial_gradient_paths);
    if (native_display_list_scrollbars)
        printf("LADYBIRD|DISPLAY-LIST|scrollbars=accepted|count=%u\n", native_display_list_scrollbars);
    printf("LADYBIRD|DISPLAY-LIST-PLAYER|%s|commands=%u|capacity=32768|rejected=%u\n", command_types_supported ? "queued" : "legacy-fallback", native_display_list_painted_commands, native_display_list_overflowed());
}
}
#endif
