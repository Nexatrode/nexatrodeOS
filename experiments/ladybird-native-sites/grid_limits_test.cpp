#include "grid_limits.h"

#include <cassert>
#include <limits>
#include <string_view>

int main()
{
    assert(NativeGrid::admit(1));
    assert(NativeGrid::admit(NativeGrid::max_depth));
    assert(!NativeGrid::admit(0));
    assert(!NativeGrid::admit(NativeGrid::max_depth + 1));
    assert(NativeGrid::admit_track_count(1));
    assert(NativeGrid::admit_track_count(NativeGrid::max_tracks_per_axis));
    assert(!NativeGrid::admit_track_count(NativeGrid::max_tracks_per_axis + 1));
    assert(NativeGrid::admit_placement(64, 64));
    assert(!NativeGrid::admit_placement(65, 64));
    assert(!NativeGrid::admit_placement(1, 0));
    assert(!NativeGrid::admit_placement(std::numeric_limits<size_t>::max(), 2));
    assert(NativeGrid::admit_grid_extent(0, 0, 0, 0, 0, 0, 2, 3));
    assert(NativeGrid::admit_grid_extent(0, 0, 0, 0, -2, -3, 2, 3));
    assert(!NativeGrid::admit_grid_extent(0, 0, 0, 0, 256, 0, 1, 1));
    assert(!NativeGrid::admit_grid_extent(0, 0, 0, 0, -257, 0, 1, 1));
    assert(!NativeGrid::admit_grid_extent(0, 0, 0, 0, 0, 0, 257, 1));
    assert(!NativeGrid::admit_grid_extent(0, 0, 0, 0, 0, 0, 256, 257));
    assert(!NativeGrid::admit_grid_extent(0, 0, 0, 0, std::numeric_limits<int>::max(), 0, 2, 1));
    assert(!NativeGrid::admit_grid_extent(-200, 0, 0, 0, 200, 0, 1, 1));
    auto oversized = std::string_view("display:grid;grid-template-columns:repeat(1000000,1px)");
    assert(NativeGrid::contains_oversized_repeat(oversized.data(), oversized.size()));
    auto accepted = std::string_view("display:grid;grid-template-columns:repeat(256,1px)");
    assert(!NativeGrid::contains_oversized_repeat(accepted.data(), accepted.size()));
    auto harmless = std::string_view("content:'repeat(999999, x)';/* repeat(999999,1px) */");
    assert(!NativeGrid::contains_oversized_repeat(harmless.data(), harmless.size()));
}
