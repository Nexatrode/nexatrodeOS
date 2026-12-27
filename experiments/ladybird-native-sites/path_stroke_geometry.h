/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <cmath>

namespace NativePathStroke {

struct Point {
    float x;
    float y;
};

enum class CapStyle {
    Butt,
    Round,
    Square,
};

enum class JoinStyle {
    Miter,
    Round,
    Bevel,
};

inline bool point_in_triangle(float x, float y, Point const& a, Point const& b, Point const& c)
{
    auto edge = [](Point const& first, Point const& second, float px, float py) {
        return (second.x - first.x) * (py - first.y) - (second.y - first.y) * (px - first.x);
    };
    auto first = edge(a, b, x, y);
    auto second = edge(b, c, x, y);
    auto third = edge(c, a, x, y);
    return (first >= 0 && second >= 0 && third >= 0) || (first <= 0 && second <= 0 && third <= 0);
}

inline bool segment_contains(Point const& start, Point const& end, float x, float y, float thickness,
    CapStyle cap, bool has_start_cap, bool has_end_cap)
{
    auto dx = end.x - start.x;
    auto dy = end.y - start.y;
    auto length_squared = dx * dx + dy * dy;
    if (!std::isfinite(length_squared) || length_squared <= 0)
        return false;
    auto length = std::sqrt(length_squared);
    auto half = thickness * 0.5f;
    auto projection = ((x - start.x) * dx + (y - start.y) * dy) / length;
    auto perpendicular = std::fabs((x - start.x) * dy - (y - start.y) * dx) / length;
    if (projection >= 0 && projection <= length && perpendicular <= half)
        return true;
    if (cap == CapStyle::Square && perpendicular <= half
        && ((has_start_cap && projection >= -half && projection < 0)
            || (has_end_cap && projection > length && projection <= length + half)))
        return true;
    if (cap != CapStyle::Round)
        return false;
    auto within_disc = [&](Point const& point) {
        auto from_x = x - point.x;
        auto from_y = y - point.y;
        return from_x * from_x + from_y * from_y <= half * half;
    };
    return (has_start_cap && projection < 0 && within_disc(start))
        || (has_end_cap && projection > length && within_disc(end));
}

inline bool join_contains(Point const& before, Point const& vertex, Point const& after,
    float x, float y, float thickness, float miter_limit, JoinStyle join)
{
    auto first_dx = vertex.x - before.x;
    auto first_dy = vertex.y - before.y;
    auto second_dx = after.x - vertex.x;
    auto second_dy = after.y - vertex.y;
    auto first_length = std::sqrt(first_dx * first_dx + first_dy * first_dy);
    auto second_length = std::sqrt(second_dx * second_dx + second_dy * second_dy);
    if (!std::isfinite(first_length) || !std::isfinite(second_length) || first_length <= 0 || second_length <= 0)
        return false;
    auto first_ux = first_dx / first_length;
    auto first_uy = first_dy / first_length;
    auto second_ux = second_dx / second_length;
    auto second_uy = second_dy / second_length;
    auto turn = first_ux * second_uy - first_uy * second_ux;
    if (std::fabs(turn) < 0.00001f)
        return false;
    auto half = thickness * 0.5f;
    if (join == JoinStyle::Round) {
        auto from_x = x - vertex.x;
        auto from_y = y - vertex.y;
        return from_x * from_x + from_y * from_y <= half * half;
    }
    auto side = turn > 0 ? -1.0f : 1.0f;
    Point first_outer { vertex.x - side * first_uy * half, vertex.y + side * first_ux * half };
    Point second_outer { vertex.x - side * second_uy * half, vertex.y + side * second_ux * half };
    if (join == JoinStyle::Bevel)
        return point_in_triangle(x, y, vertex, first_outer, second_outer);
    auto offset_x = second_outer.x - first_outer.x;
    auto offset_y = second_outer.y - first_outer.y;
    if (std::fabs(turn) < 0.00001f)
        return point_in_triangle(x, y, vertex, first_outer, second_outer);
    auto along_first = (offset_x * second_uy - offset_y * second_ux) / turn;
    Point miter { first_outer.x + first_ux * along_first, first_outer.y + first_uy * along_first };
    auto miter_x = miter.x - vertex.x;
    auto miter_y = miter.y - vertex.y;
    auto miter_ratio = std::sqrt(miter_x * miter_x + miter_y * miter_y) / half;
    if (!std::isfinite(miter_ratio) || miter_ratio > miter_limit)
        return point_in_triangle(x, y, vertex, first_outer, second_outer);
    return point_in_triangle(x, y, first_outer, miter, second_outer);
}

}
