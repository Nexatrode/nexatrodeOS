/* SPDX-License-Identifier: BSD-2-Clause */
// A real, memory-only TrueType provider for metrics and scalar glyph lookup.
// Rendering/shaping, variable axes, host font discovery and IPC are unavailable.
#include "native_fonts.h"
#include <LibGfx/Font/Font.h>
#include <LibGfx/Font/Typeface.h>
#include <LibWeb/Platform/FontPlugin.h>
#include <core/SkFont.h>
#include <stdio.h>

[[noreturn]] static void font_unavailable(char const* what) {printf("LIBWEB|DENY|native-font-%s\n",what);VERIFY_NOT_REACHED();}
namespace NativeDocument {
static NativeFontMetrics metrics;
static FlyString family;
class MemoryTypeface final : public Gfx::Typeface {
public:
    virtual u32 glyph_count() const override {return metrics.glyphs;}
    virtual u16 units_per_em() const override {return metrics.units;}
    virtual u32 glyph_id_for_code_point(u32 cp) const override {u32 advance=0;return native_font_glyph(native_roboto_start,native_roboto_end-native_roboto_start,cp,&advance);}
    virtual FlyString const& family() const override {return NativeDocument::family;}
    virtual u16 weight() const override {return metrics.weight;}
    virtual u16 width() const override {return metrics.width;}
    virtual u8 slope() const override {return metrics.italic ? 1 : 0;}
protected:
    virtual ReadonlyBytes buffer() const override {return {native_roboto_start,size_t(native_roboto_end-native_roboto_start)};}
    virtual u32 ttc_index() const override {return 0;}
};
static RefPtr<MemoryTypeface> face;
void install_fonts() {
    VERIFY(!face);
    VERIFY(native_font_metrics(native_roboto_start,native_roboto_end-native_roboto_start,&metrics));
    u8 name[128];auto len=native_font_family(native_roboto_start,native_roboto_end-native_roboto_start,name,sizeof(name));VERIFY(len);
    family=MUST(FlyString::from_utf8({reinterpret_cast<char const*>(name),len}));
    VERIFY(family=="Roboto"sv && metrics.units && metrics.x_height>0 && metrics.zero_advance>0);
    face=adopt_ref(*new MemoryTypeface);
    static Web::Platform::FontPlugin plugin(false);Web::Platform::FontPlugin::install(plugin);
}
NativeFontMetrics const& font_metrics(){return metrics;}
}

namespace Gfx {
Typeface::Typeface()=default;
Typeface::~Typeface(){VERIFY(!m_harfbuzz_face && !m_harfbuzz_blob);}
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
    VERIFY(m_typeface.ptr()==NativeDocument::face.ptr());
    m_pixel_size=height*(DEFAULT_DPI/POINTS_PER_INCH);
    auto const& metrics=NativeDocument::metrics;float scale=m_pixel_size/metrics.units;
    m_pixel_metrics={metrics.x_height*scale,metrics.zero_advance*scale,metrics.ascent*scale,-metrics.descent*scale};
}
Font::~Font(){VERIFY(!m_harfbuzz_font);}
void Font::ShapingCache::clear(){VERIFY(map.is_empty());for(auto* p:single_ascii_character_map)VERIFY(!p);}
Font::ShapingCache::~ShapingCache(){clear();}
float Font::point_size() const{return m_point_height;}
float Font::pixel_size() const{return m_pixel_size;}
float Font::glyph_width(u32 cp) const {u32 advance=0;native_font_glyph(native_roboto_start,native_roboto_end-native_roboto_start,cp,&advance);return advance*m_pixel_size/NativeDocument::metrics.units;}
NonnullRefPtr<Font> Font::with_size(float size) const{return m_typeface->font(size);}
float Font::width(Utf16View const&) const{font_unavailable("text-shaping");}
SkFont Font::skia_font(float) const{font_unavailable("skia-rendering");}
Font const& Font::bold_variant() const{font_unavailable("bold-face");}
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
    VERIFY(NativeDocument::face);return NativeDocument::face->font(size,variations.value_or(Gfx::FontVariationSettings{}),features.value_or(Gfx::ShapeFeatures{}));
}
Gfx::Font& FontPlugin::default_fixed_width_font(){font_unavailable("monospace-face");}
FlyString FontPlugin::generic_font_name(GenericFont font,int weight,int slope){
    if((font!=GenericFont::SansSerif && font!=GenericFont::UiSansSerif) || weight!=400 || slope!=0)font_unavailable("generic-family");
    return NativeDocument::family;
}
Vector<FlyString> FontPlugin::symbol_font_names(){return {};}
void FontPlugin::update_generic_fonts(){m_generic_font_cache.clear();}
}
