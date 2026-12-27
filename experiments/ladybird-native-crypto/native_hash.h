#pragma once

#include <cstddef>
#include <cstdint>

extern "C" {

struct NativeByteSpan {
    uint8_t const* data;
    size_t length;
};

size_t nexatrode_ladybird_hash_segments(
    uint32_t algorithm,
    NativeByteSpan const* segments,
    size_t segment_count,
    uint8_t* output,
    size_t output_capacity);

}

