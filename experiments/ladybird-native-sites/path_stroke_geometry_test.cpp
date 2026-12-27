/* SPDX-License-Identifier: BSD-2-Clause */
#include "path_stroke_geometry.h"

#include <cassert>

using NativePathStroke::CapStyle;
using NativePathStroke::JoinStyle;
using NativePathStroke::Point;

int main()
{
    Point start { 0, 0 };
    Point end { 10, 0 };
    assert(!NativePathStroke::segment_contains(start, end, -0.1f, 0, 2, CapStyle::Butt, true, true));
    assert(NativePathStroke::segment_contains(start, end, -0.9f, 0, 2, CapStyle::Round, true, true));
    assert(NativePathStroke::segment_contains(start, end, -0.9f, 0.9f, 2, CapStyle::Square, true, false));
    assert(!NativePathStroke::segment_contains(start, end, -0.9f, 1.1f, 2, CapStyle::Square, true, false));
    assert(!NativePathStroke::segment_contains(start, { 5, 0 }, 5.5f, 0, 2, CapStyle::Square, true, false));

    Point before { 0, 0 };
    Point vertex { 10, 0 };
    Point after { 10, 10 };
    assert(NativePathStroke::join_contains(before, vertex, after, 10.2f, -0.2f, 2, 4, JoinStyle::Bevel));
    assert(NativePathStroke::join_contains(before, vertex, after, 10.8f, -0.8f, 2, 4, JoinStyle::Miter));
    assert(!NativePathStroke::join_contains(before, vertex, after, 10.8f, -0.8f, 2, 1, JoinStyle::Miter));
    assert(!NativePathStroke::join_contains(before, vertex, after, 10.8f, -0.8f, 2, 4, JoinStyle::Bevel));
}
