/* SPDX-License-Identifier: BSD-2-Clause */
#include "shaping.h"
#include "native_fonts.h"
#include <AK/Utf16View.h>
#include <LibGfx/TextLayout.h>
#include <stdio.h>
namespace Gfx {
NonnullRefPtr<GlyphRun> shape_text(FloatPoint baseline,float spacing,Utf16View const& text,Font const& font,GlyphRun::TextType type) {
    // Page admission reports oversized text to the browser before presentation,
    // but layout may still ask for a fallback run while that error page is
    // being installed. Keep shaping bounded instead of asserting on input that
    // has already been rejected by the page profile.
    auto input_length=min<size_t>(text.length_in_code_units(),4096);
    auto units=NativeDocument::font_metrics_for_typeface(font.typeface()).units;
    VERIFY(units);
    Vector<u16> input;for(size_t i=0;i<input_length;++i)input.append(text.code_unit_at(i));
    if(input.is_empty())return adopt_ref(*new GlyphRun({},font,type,0));
    Vector<NativeShapedGlyph> shaped;shaped.resize(min<size_t>(16384,input.size()*4+16));
    size_t font_size=0;auto* font_data=NativeDocument::font_data_for_typeface(font.typeface(),font_size);
    auto count=native_shape_utf16(font_data,font_size,input.data(),input.size(),type==GlyphRun::TextType::Rtl,shaped.data(),shaped.size());
    VERIFY(count>=0 && count<=16384);
    Vector<DrawGlyph> glyphs;glyphs.ensure_capacity(count);
    Vector<size_t> next_cluster,last_glyph;next_cluster.resize(input.size()+1);last_glyph.resize(input.size()+1);
    for(size_t i=0;i<last_glyph.size();++i)last_glyph[i]=size_t(count);
    for(int i=0;i<count;++i){VERIFY(shaped[i].cluster<input.size());last_glyph[shaped[i].cluster]=i;}
    size_t next=input.size();
    for(size_t i=input.size();i-->0;){next_cluster[i]=next;if(last_glyph[i]!=size_t(count))next=i;}
    float scale=font.pixel_size()/units;auto point=baseline;
    for(int i=0;i<count;++i) {
        auto const& g=shaped[i];VERIFY(g.cluster<input.size());
        // Assign text length once for a cluster that expands into several glyphs.
        bool last=last_glyph[g.cluster]==size_t(i);
        auto width=g.x_advance*scale+spacing;
        glyphs.append({.position=point-FloatPoint{0,font.pixel_metrics().ascent}+FloatPoint{g.x_offset*scale,g.y_offset*scale},.length_in_code_units=last ? next_cluster[g.cluster]-g.cluster : 0,.glyph_width=width,.glyph_id=g.id});
        point.translate_by(width,g.y_advance*scale);
    }
    return adopt_ref(*new GlyphRun(move(glyphs),font,type,point.x()-baseline.x()));
}
float measure_text_width(Utf16View const& text,Font const& font,float spacing){return shape_text({},spacing,text,font,GlyphRun::TextType::Common)->width();}
}
