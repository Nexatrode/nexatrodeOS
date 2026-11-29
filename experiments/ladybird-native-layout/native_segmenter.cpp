/* SPDX-License-Identifier: BSD-2-Clause */
// Native memory-only Unicode adapter; included after upstream ASCII fast paths.
#include "shaping.h"
#include <AK/Utf16String.h>

namespace Unicode {
class NativeSegmenter final : public Segmenter {
public:
    explicit NativeSegmenter(SegmenterGranularity kind):Segmenter(kind) {
        VERIFY(kind==SegmenterGranularity::Line || kind==SegmenterGranularity::Grapheme);
    }
    NonnullOwnPtr<Segmenter> clone() const override { return make<NativeSegmenter>(m_segmenter_granularity); }
    void set_segmented_text(String text) override {
        auto string=Utf16String::from_utf8(text);set_segmented_text(string.utf16_view());
    }
    void set_segmented_text(Utf16View const& text) override {
        VERIFY(text.length_in_code_units()<=4096);
        Vector<u16> units;units.ensure_capacity(text.length_in_code_units());
        for(size_t i=0;i<text.length_in_code_units();++i)units.append(text.code_unit_at(i));
        // A nonnull input pointer is required even for the empty string.
        if(units.is_empty())units.append(0);
        m_boundaries.resize(text.length_in_code_units()+1);
        auto count=native_segment_utf16(units.data(),text.length_in_code_units(),m_segmenter_granularity==SegmenterGranularity::Line,m_boundaries.data(),m_boundaries.size());
        VERIFY(count>0);m_boundaries.resize(count);m_current=0;
    }
    size_t current_boundary() override { return m_current; }
    Optional<size_t> previous_boundary(size_t index,Inclusive inclusive) override {
        for(size_t i=m_boundaries.size();i>0;--i) {
            auto b=m_boundaries[i-1];if(b<index || (inclusive==Inclusive::Yes && b==index))return b;
        }return {};
    }
    Optional<size_t> next_boundary(size_t index,Inclusive inclusive) override {
        for(auto b:m_boundaries)if(b>index || (inclusive==Inclusive::Yes && b==index))return b;
        return {};
    }
    void for_each_boundary(String text,SegmentationCallback callback) override {set_segmented_text(move(text));iterate(callback);}
    void for_each_boundary(Utf16View const& text,SegmentationCallback callback) override {set_segmented_text(text);iterate(callback);}
    void for_each_boundary(Utf32View const&,SegmentationCallback) override { VERIFY_NOT_REACHED(); }
    bool is_current_boundary_word_like() const override { return false; } // Only line/grapheme granularities admitted.
private:
    void iterate(SegmentationCallback& callback) {
        for(auto b:m_boundaries){m_current=b;if(callback(b)==IterationDecision::Break)return;}
    }
    Vector<u32> m_boundaries;
    size_t m_current{0};
};
NonnullOwnPtr<Segmenter> Segmenter::create(SegmenterGranularity kind) { return make<NativeSegmenter>(kind); }
}
