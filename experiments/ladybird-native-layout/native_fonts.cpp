/* SPDX-License-Identifier: BSD-2-Clause */
// Memory-only embedded fallback faces plus bounded TTF faces loaded by upstream CSS FontFace.
#include "native_fonts.h"
#include <LibGfx/Font/Font.h>
#include <LibGfx/Font/FontDatabase.h>
#include <LibGfx/Font/Typeface.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <core/SkFont.h>
#include <stdio.h>
#include <string.h>

[[noreturn]] static void font_unavailable(char const* what) {printf("LIBWEB|DENY|native-font-%s\n",what);VERIFY_NOT_REACHED();}

namespace NativeDocument {
static NativeFontMetrics regular_metrics, bold_metrics, italic_metrics, bold_italic_metrics;
static NativeFontMetrics mono_regular_metrics, mono_bold_metrics, mono_italic_metrics, mono_bold_italic_metrics;
static FlyString family, monospace_family;
static RefPtr<class MemoryTypeface> regular_face, bold_face, italic_face, bold_italic_face;
static RefPtr<class MemoryTypeface> mono_regular_face, mono_bold_face, mono_italic_face, mono_bold_italic_face;
static constexpr size_t max_loaded_web_fonts = 8;
static Vector<NonnullRefPtr<class MemoryTypeface>> loaded_web_fonts;
static bool is_supported_family(FlyString const& requested_family)
{
    auto name = requested_family.bytes_as_string_view();
    return name.equals_ignoring_ascii_case("Roboto"sv)
        || name.equals_ignoring_ascii_case("Arial"sv)
        || name.equals_ignoring_ascii_case("Helvetica"sv)
        || name.equals_ignoring_ascii_case("Helvetica Neue"sv)
        || name.equals_ignoring_ascii_case("Segoe UI"sv)
        || name.equals_ignoring_ascii_case("Source Code Pro"sv)
        || name.equals_ignoring_ascii_case("monospace"sv);
}

static u8 const* face_data(u16 weight, u8 slope, size_t& size)
{
    if (slope == 1 && weight >= 600) {
        size = native_roboto_bold_italic_end - native_roboto_bold_italic_start;
        return native_roboto_bold_italic_start;
    }
    if (slope == 1) {
        size = native_roboto_italic_end - native_roboto_italic_start;
        return native_roboto_italic_start;
    }
    if (weight >= 600) {
        size = native_roboto_bold_end - native_roboto_bold_start;
        return native_roboto_bold_start;
    }
    size = native_roboto_end - native_roboto_start;
    return native_roboto_start;
}

static u8 const* monospace_face_data(u16 weight, u8 slope, size_t& size)
{
    if (slope == 1 && weight >= 600) {
        size = native_source_code_pro_bold_italic_end - native_source_code_pro_bold_italic_start;
        return native_source_code_pro_bold_italic_start;
    }
    if (slope == 1) {
        size = native_source_code_pro_italic_end - native_source_code_pro_italic_start;
        return native_source_code_pro_italic_start;
    }
    if (weight >= 600) {
        size = native_source_code_pro_bold_end - native_source_code_pro_bold_start;
        return native_source_code_pro_bold_start;
    }
    size = native_source_code_pro_end - native_source_code_pro_start;
    return native_source_code_pro_start;
}

static NativeFontMetrics const& monospace_metrics_for_style(u16 weight, u8 slope)
{
    if (slope == 1 && weight >= 600)
        return mono_bold_italic_metrics;
    if (slope == 1)
        return mono_italic_metrics;
    return weight >= 600 ? mono_bold_metrics : mono_regular_metrics;
}

static bool font_has_fixed_ascii_advance(u8 const* data, size_t size)
{
    u32 advances[5] {};
    for (u32 index = 0; index < 5; ++index) {
        static constexpr u32 code_points[] = { 'i', 'W', '0', 'm', ' ' };
        if (!native_font_glyph(data, size, code_points[index], &advances[index]) || !advances[index])
            return false;
    }
    for (u32 advance : advances)
        if (advance != advances[0])
            return false;
    return true;
}

NativeFontMetrics const& font_metrics_for_style(u16 weight, u8 slope)
{
    if (slope == 1 && weight >= 600)
        return bold_italic_metrics;
    if (slope == 1)
        return italic_metrics;
    return weight >= 600 ? bold_metrics : regular_metrics;
}
NativeFontMetrics const& font_metrics() { return regular_metrics; }
u8 const* font_data_for_style(u16 weight, u8 slope, size_t& size) { return face_data(weight, slope, size); }

class MemoryTypeface final : public Gfx::Typeface {
public:
    MemoryTypeface(u8 const* data, size_t size, NativeFontMetrics const& metrics)
        : m_data(data), m_size(size), m_metrics(metrics), m_family(NativeDocument::family) { }
    MemoryTypeface(u8 const* data, size_t size, NativeFontMetrics const& metrics, FlyString family_name)
        : m_data(data), m_size(size), m_metrics(metrics), m_family(move(family_name)) { }
    MemoryTypeface(ByteBuffer owned_data, NativeFontMetrics const& metrics, FlyString family_name)
        : m_owned_data(move(owned_data)), m_data(m_owned_data.data()), m_size(m_owned_data.size()), m_metrics(metrics), m_family(move(family_name)) { }
    virtual u32 glyph_count() const override { return m_metrics.glyphs; }
    virtual u16 units_per_em() const override { return m_metrics.units; }
    virtual u32 glyph_id_for_code_point(u32 cp) const override { u32 advance=0; return native_font_glyph(m_data,m_size,cp,&advance); }
    virtual FlyString const& family() const override { return m_family; }
    virtual u16 weight() const override { return m_metrics.weight; }
    virtual u16 width() const override { return m_metrics.width; }
    virtual u8 slope() const override { return m_metrics.italic ? 1 : 0; }
    u8 const* data() const { return m_data; }
    size_t data_size() const { return m_size; }
    NativeFontMetrics const& metrics() const { return m_metrics; }
protected:
    virtual ReadonlyBytes buffer() const override { return {m_data,m_size}; }
    virtual u32 ttc_index() const override { return 0; }
private:
    ByteBuffer m_owned_data;
    u8 const* m_data;
    size_t m_size;
    NativeFontMetrics m_metrics;
    FlyString m_family;
};

static MemoryTypeface const* memory_typeface(Gfx::Typeface const& typeface)
{
    for (auto const& face : loaded_web_fonts)
        if (face.ptr() == &typeface)
            return face.ptr();
    for (auto const& face : { regular_face, bold_face, italic_face, bold_italic_face,
             mono_regular_face, mono_bold_face, mono_italic_face, mono_bold_italic_face })
        if (face.ptr() == &typeface)
            return face.ptr();
    return nullptr;
}

ErrorOr<NonnullRefPtr<Gfx::Typeface>> load_web_typeface(ReadonlyBytes bytes, u32 ttc_index)
{
    if (ttc_index != 0 || bytes.is_empty() || bytes.size() > 1024 * 1024)
        return Error::from_string_literal("Native web font is outside the supported profile");

    NativeFontMetrics metrics {};
    if (!native_font_metrics(bytes.data(), bytes.size(), &metrics) || metrics.weight < 100 || metrics.weight > 900 || metrics.width < 50 || metrics.width > 200)
        return Error::from_string_literal("Native web font is not a supported TrueType face");

    u8 family_bytes[128] {};
    auto family_length = native_font_family(bytes.data(), bytes.size(), family_bytes, sizeof(family_bytes));
    if (!family_length)
        return Error::from_string_literal("Native web font has no bounded family name");
    auto family_name = TRY(FlyString::from_utf8({ reinterpret_cast<char const*>(family_bytes), family_length }));

    for (auto const& face : loaded_web_fonts) {
        if (face->family() == family_name && face->weight() == metrics.weight && face->slope() == metrics.italic
            && face->data_size() == bytes.size() && memcmp(face->data(), bytes.data(), bytes.size()) == 0)
            return NonnullRefPtr<Gfx::Typeface> { *face };
    }
    if (loaded_web_fonts.size() >= max_loaded_web_fonts)
        return Error::from_string_literal("Native web font cache is full");

    auto owned_bytes = TRY(ByteBuffer::copy(bytes));
    auto face = adopt_ref(*new MemoryTypeface(move(owned_bytes), metrics, move(family_name)));
    loaded_web_fonts.append(face);
    return NonnullRefPtr<Gfx::Typeface> { *face };
}

NativeFontMetrics const& font_metrics_for_typeface(Gfx::Typeface const& typeface)
{
    if (auto* face = memory_typeface(typeface))
        return face->metrics();
    if (typeface.family() == monospace_family)
        return monospace_metrics_for_style(typeface.weight(), typeface.slope());
    return font_metrics_for_style(typeface.weight(), typeface.slope());
}

u8 const* font_data_for_typeface(Gfx::Typeface const& typeface, size_t& size)
{
    if (auto* face = memory_typeface(typeface)) {
        size = face->data_size();
        return face->data();
    }
    if (typeface.family() == monospace_family)
        return monospace_face_data(typeface.weight(), typeface.slope(), size);
    return font_data_for_style(typeface.weight(), typeface.slope(), size);
}

u32 raster_font_id(Gfx::Typeface const& typeface)
{
    for (u32 index = 0; index < loaded_web_fonts.size(); ++index)
        if (loaded_web_fonts[index].ptr() == &typeface)
            return 8 + index;
    Gfx::Typeface const* mono_faces[] = { mono_regular_face.ptr(), mono_bold_face.ptr(), mono_italic_face.ptr(), mono_bold_italic_face.ptr() };
    for (u32 index = 0; index < 4; ++index)
        if (mono_faces[index] == &typeface)
            return 4 + index;
    return (typeface.weight() >= 600 ? 1u : 0u) | (typeface.slope() == 1 ? 2u : 0u);
}

class EmbeddedFontProvider final : public Gfx::SystemFontProvider {
public:
    virtual StringView name() const LIFETIME_BOUND override { return "Nexatrode embedded fonts"sv; }
    virtual RefPtr<Gfx::Font> get_font(FlyString const& requested_family, float size, unsigned weight, unsigned width, unsigned slope,
        Optional<Gfx::FontVariationSettings> const& variations, Optional<Gfx::ShapeFeatures> const& features) override
    {
        if (!is_supported_family(requested_family) || size < 1 || size > 256 || weight < 100 || weight > 900 || width != Gfx::FontWidth::Normal || slope > 1)
            return {};
        if (!variations.value_or(Gfx::FontVariationSettings {}).is_empty() || !features.value_or(Gfx::ShapeFeatures {}).is_empty())
            return {};
        auto name = requested_family.bytes_as_string_view();
        if (name.equals_ignoring_ascii_case("Source Code Pro"sv) || name.equals_ignoring_ascii_case("monospace"sv)) {
            if (slope == 1)
                return (weight >= 600 ? mono_bold_italic_face : mono_italic_face)->font(size);
            return (weight >= 600 ? mono_bold_face : mono_regular_face)->font(size);
        }
        if (slope == 1)
            return (weight >= 600 ? bold_italic_face : italic_face)->font(size);
        return (weight >= 600 ? bold_face : regular_face)->font(size);
    }
    virtual void for_each_typeface_with_family_name(FlyString const& requested_family, Function<void(Gfx::Typeface const&)> callback) override
    {
        if (!is_supported_family(requested_family))
            return;
        auto name = requested_family.bytes_as_string_view();
        if (name.equals_ignoring_ascii_case("Source Code Pro"sv) || name.equals_ignoring_ascii_case("monospace"sv)) {
            callback(*mono_regular_face);
            callback(*mono_bold_face);
            callback(*mono_italic_face);
            callback(*mono_bold_italic_face);
            return;
        }
        callback(*regular_face);
        callback(*bold_face);
        callback(*italic_face);
        callback(*bold_italic_face);
    }
};

void install_fonts()
{
    VERIFY(!regular_face && !bold_face && !italic_face && !bold_italic_face);
    auto regular_size = size_t(native_roboto_end - native_roboto_start);
    auto bold_size = size_t(native_roboto_bold_end - native_roboto_bold_start);
    auto italic_size = size_t(native_roboto_italic_end - native_roboto_italic_start);
    auto bold_italic_size = size_t(native_roboto_bold_italic_end - native_roboto_bold_italic_start);
    VERIFY(native_font_metrics(native_roboto_start,regular_size,&regular_metrics));
    VERIFY(native_font_metrics(native_roboto_bold_start,bold_size,&bold_metrics));
    VERIFY(native_font_metrics(native_roboto_italic_start,italic_size,&italic_metrics));
    VERIFY(native_font_metrics(native_roboto_bold_italic_start,bold_italic_size,&bold_italic_metrics));
    auto mono_regular_size = size_t(native_source_code_pro_end - native_source_code_pro_start);
    auto mono_bold_size = size_t(native_source_code_pro_bold_end - native_source_code_pro_bold_start);
    auto mono_italic_size = size_t(native_source_code_pro_italic_end - native_source_code_pro_italic_start);
    auto mono_bold_italic_size = size_t(native_source_code_pro_bold_italic_end - native_source_code_pro_bold_italic_start);
    VERIFY(native_font_metrics(native_source_code_pro_start,mono_regular_size,&mono_regular_metrics));
    VERIFY(native_font_metrics(native_source_code_pro_bold_start,mono_bold_size,&mono_bold_metrics));
    VERIFY(native_font_metrics(native_source_code_pro_italic_start,mono_italic_size,&mono_italic_metrics));
    VERIFY(native_font_metrics(native_source_code_pro_bold_italic_start,mono_bold_italic_size,&mono_bold_italic_metrics));
    u8 name[128];
    auto len=native_font_family(native_roboto_start,regular_size,name,sizeof(name));
    VERIFY(len);
    family=MUST(FlyString::from_utf8({reinterpret_cast<char const*>(name),len}));
    VERIFY(family=="Roboto"sv && regular_metrics.weight==400 && bold_metrics.weight==700);
    len=native_font_family(native_source_code_pro_start,mono_regular_size,name,sizeof(name));
    VERIFY(len);
    monospace_family=MUST(FlyString::from_utf8({reinterpret_cast<char const*>(name),len}));
    VERIFY(monospace_family=="Source Code Pro"sv && mono_regular_metrics.weight==400 && mono_bold_metrics.weight==700);
    // Font faces are independent OpenType files. In particular, the italic
    // files may have different coverage and vertical metrics from regular.
    // Validate each face's own data instead of requiring identical glyph maps.
    for (auto const* metrics : { &regular_metrics, &bold_metrics, &italic_metrics, &bold_italic_metrics }) {
        VERIFY(metrics->units && metrics->glyphs && metrics->x_height>0 && metrics->zero_advance>0);
        VERIFY(metrics->width==regular_metrics.width);
    }
    for (auto const* metrics : { &mono_regular_metrics, &mono_bold_metrics, &mono_italic_metrics, &mono_bold_italic_metrics }) {
        VERIFY(metrics->units && metrics->glyphs && metrics->x_height>0 && metrics->zero_advance>0);
        VERIFY(metrics->width==mono_regular_metrics.width);
    }
    VERIFY(font_has_fixed_ascii_advance(native_source_code_pro_start, mono_regular_size));
    VERIFY(font_has_fixed_ascii_advance(native_source_code_pro_bold_start, mono_bold_size));
    VERIFY(font_has_fixed_ascii_advance(native_source_code_pro_italic_start, mono_italic_size));
    VERIFY(font_has_fixed_ascii_advance(native_source_code_pro_bold_italic_start, mono_bold_italic_size));
    regular_face=adopt_ref(*new MemoryTypeface(native_roboto_start,regular_size,regular_metrics));
    bold_face=adopt_ref(*new MemoryTypeface(native_roboto_bold_start,bold_size,bold_metrics));
    italic_face=adopt_ref(*new MemoryTypeface(native_roboto_italic_start,italic_size,italic_metrics));
    bold_italic_face=adopt_ref(*new MemoryTypeface(native_roboto_bold_italic_start,bold_italic_size,bold_italic_metrics));
    mono_regular_face=adopt_ref(*new MemoryTypeface(native_source_code_pro_start,mono_regular_size,mono_regular_metrics,monospace_family));
    mono_bold_face=adopt_ref(*new MemoryTypeface(native_source_code_pro_bold_start,mono_bold_size,mono_bold_metrics,monospace_family));
    mono_italic_face=adopt_ref(*new MemoryTypeface(native_source_code_pro_italic_start,mono_italic_size,mono_italic_metrics,monospace_family));
    mono_bold_italic_face=adopt_ref(*new MemoryTypeface(native_source_code_pro_bold_italic_start,mono_bold_italic_size,mono_bold_italic_metrics,monospace_family));
    (void)Gfx::FontDatabase::the().install_system_font_provider(make<EmbeddedFontProvider>());
    static Web::Platform::FontPlugin plugin(false);
    Web::Platform::FontPlugin::install(plugin);
}
}

namespace Gfx {
SystemFontProvider::~SystemFontProvider()=default;
FontDatabase::FontDatabase()=default;
FontDatabase& FontDatabase::the(){static FontDatabase database;return database;}
SystemFontProvider& FontDatabase::install_system_font_provider(NonnullOwnPtr<SystemFontProvider> provider){VERIFY(!m_system_font_provider);m_system_font_provider=move(provider);return *m_system_font_provider;}
RefPtr<Font> FontDatabase::get(FlyString const& family,float size,unsigned weight,unsigned width,unsigned slope,Optional<FontVariationSettings> const& variations,Optional<ShapeFeatures> const& features){VERIFY(m_system_font_provider);return m_system_font_provider->get_font(family,size,weight,width,slope,variations,features);}
Typeface::Typeface()=default;
Typeface::~Typeface(){VERIFY(!m_harfbuzz_face && !m_harfbuzz_blob);}
ErrorOr<NonnullRefPtr<Typeface>> Typeface::try_load_from_resource(Core::Resource const& resource,u32 ttc_index){return NativeDocument::load_web_typeface(resource.data(),ttc_index);}
ErrorOr<NonnullRefPtr<Typeface>> Typeface::try_load_from_anonymous_buffer(Core::AnonymousBuffer buffer,u32 ttc_index){return NativeDocument::load_web_typeface(buffer.bytes(),ttc_index);}
ErrorOr<NonnullRefPtr<Typeface>> Typeface::try_load_from_temporary_memory(ReadonlyBytes bytes,u32 ttc_index){return NativeDocument::load_web_typeface(bytes,ttc_index);}
ErrorOr<NonnullRefPtr<Typeface>> Typeface::try_load_from_externally_owned_memory(ReadonlyBytes bytes,u32 ttc_index){return NativeDocument::load_web_typeface(bytes,ttc_index);}
void Typeface::encode_font_data_for_ipc(IPC::Encoder&) const {font_unavailable("ipc");}
hb_face_t* Typeface::create_harfbuzz_face() const {font_unavailable("harfbuzz");}
hb_face_t* Typeface::harfbuzz_typeface() const {font_unavailable("harfbuzz");}
NonnullRefPtr<Font> Typeface::font(float size,FontVariationSettings const& variations,ShapeFeatures const& features) const {
    VERIFY(size>0 && size<=256);
    if(!variations.is_empty() || !features.is_empty())font_unavailable("variations-or-shaping-features");
    FontCacheKey key{size,{},features};
    if(auto it=m_fonts.find(key);it!=m_fonts.end())return *it->value;
    if(m_fonts.size()>=32)m_fonts.remove(m_fonts.begin());
    auto font=adopt_ref(*new Font(*this,size,size,variations,features));m_fonts.set(key,font);return font;
}
Font::Font(NonnullRefPtr<Typeface const> face,float width,float height,FontVariationSettings variations,ShapeFeatures const& features)
    :m_typeface(move(face)),m_point_width(width),m_point_height(height),m_font_variation_settings(move(variations)),m_shape_features(features) {
    static u64 next=1;m_id=next++;
    VERIFY(m_typeface->weight()>=100 && m_typeface->weight()<=900);
    m_pixel_size=height*(DEFAULT_DPI/POINTS_PER_INCH);
    auto const& metrics=NativeDocument::font_metrics_for_typeface(*m_typeface);float scale=m_pixel_size/metrics.units;
    m_pixel_metrics={metrics.x_height*scale,metrics.zero_advance*scale,metrics.ascent*scale,-metrics.descent*scale};
}
Font::~Font(){VERIFY(!m_harfbuzz_font);}
void Font::ShapingCache::clear(){VERIFY(map.is_empty());for(auto* p:single_ascii_character_map)VERIFY(!p);}
Font::ShapingCache::~ShapingCache(){clear();}
float Font::point_size() const{return m_point_height;}
float Font::pixel_size() const{return m_pixel_size;}
float Font::glyph_width(u32 cp) const {size_t size=0;auto* data=NativeDocument::font_data_for_typeface(typeface(),size);u32 advance=0;native_font_glyph(data,size,cp,&advance);return advance*m_pixel_size/NativeDocument::font_metrics_for_typeface(typeface()).units;}
NonnullRefPtr<Font> Font::with_size(float size) const{return m_typeface->font(size);}
float Font::width(Utf16View const&) const{font_unavailable("text-shaping");}
SkFont Font::skia_font(float) const{font_unavailable("skia-rendering");}
Font const& Font::bold_variant() const {if(!m_bold_variant)m_bold_variant=FontDatabase::the().get(typeface().family(),point_size(),700,FontWidth::Normal,typeface().slope());VERIFY(m_bold_variant);return *m_bold_variant;}
hb_font_t* Font::harfbuzz_font() const{font_unavailable("harfbuzz");}
bool Font::is_emoji_font() const{return false;}
}

namespace Web::Platform {
static FontPlugin* native_plugin=nullptr;
FontPlugin::FontPlugin(bool tests,Gfx::SystemFontProvider* provider):m_is_layout_test_mode(tests){VERIFY(!provider);}
FontPlugin::~FontPlugin()=default;
FontPlugin& FontPlugin::the(){VERIFY(native_plugin);return *native_plugin;}
void FontPlugin::install(FontPlugin& plugin){VERIFY(!native_plugin);native_plugin=&plugin;}
RefPtr<Gfx::Font> FontPlugin::default_font(float size,Optional<Gfx::FontVariationSettings> const& variations,Optional<Gfx::ShapeFeatures> const& features){
    auto family=generic_font_name(GenericFont::UiSansSerif,400,0);
    return Gfx::FontDatabase::the().get(family,size,400,Gfx::FontWidth::Normal,0,variations,features);
}
Gfx::Font& FontPlugin::default_fixed_width_font(){VERIFY(NativeDocument::mono_regular_face);return *NativeDocument::mono_regular_face->font(13);}
FlyString FontPlugin::generic_font_name(GenericFont font,int weight,int slope){
    if ((font==GenericFont::Monospace || font==GenericFont::UiMonospace) && weight>=100 && weight<=900 && slope>=0 && slope<=1)
        return NativeDocument::monospace_family;
    if((font!=GenericFont::SansSerif && font!=GenericFont::UiSansSerif) || weight<100 || weight>900 || slope<0 || slope>1)font_unavailable("generic-family");
    return NativeDocument::family;
}
Vector<FlyString> FontPlugin::symbol_font_names(){return {};}
void FontPlugin::update_generic_fonts(){m_generic_font_cache.clear();}
}
