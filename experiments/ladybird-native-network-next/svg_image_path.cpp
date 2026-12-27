/* SPDX-License-Identifier: BSD-2-Clause */
#include <AK/Assertions.h>
#include <AK/Types.h>
#include <AK/Vector.h>
#include <LibWeb/SVG/AttributeParser.h>
#include <LibWeb/SVG/Path.h>
#include "svg_raster_api.h"
#include <string.h>

extern "C" int native_svg_arc(float, float, float, float, float, float, float, u32, u32, void*);
extern "C" bool native_svg_raster_stroke(SvgRasterCommand const*, size_t, u8*, size_t, u32, u32, u32, float);

namespace {
struct Cubic {
    float x1, y1, x2, y2, x, y;
};

bool finite_bounded(float value)
{
    return __builtin_isfinite(value) && __builtin_fabsf(value) <= 4096.0f;
}

bool push(SvgRasterCommand& command, u32 kind, float x, float y, float c1x = 0, float c1y = 0, float c2x = 0, float c2y = 0)
{
    command = { kind, x, y, c1x, c1y, c2x, c2y };
    return finite_bounded(x) && finite_bounded(y) && finite_bounded(c1x) && finite_bounded(c1y) && finite_bounded(c2x) && finite_bounded(c2y);
}
}

extern "C" bool native_svg_rasterize_path(char const* data, size_t length, u32 width, u32 height, u32 color, float min_x, float min_y, float scale_x, float scale_y, float offset_x, float offset_y, u8* output, size_t output_length, bool stroke, float stroke_width)
{
    if (!data || !length || length > 65536 || !output || width == 0 || height == 0 || width > 128 || height > 128)
        return false;

    auto parsed = Web::SVG::AttributeParser::parse_path_data(AK::StringView { data, length });
    auto instructions = parsed.instructions();
    if (instructions.is_empty() || instructions.size() > 256)
        return false;

    AK::Vector<SvgRasterCommand> commands;
    commands.ensure_capacity(256);
    Gfx::FloatPoint current { 0, 0 };
    Gfx::FloatPoint subpath_start { 0, 0 };
    AK::Optional<Gfx::FloatPoint> previous_control;
    auto previous_type = Web::SVG::PathInstructionType::Invalid;

    auto append = [&](u32 kind, Gfx::FloatPoint end, Gfx::FloatPoint c1 = {}, Gfx::FloatPoint c2 = {}) {
        if (commands.size() == 256)
            return false;
        SvgRasterCommand command {};
        auto transform = [&](Gfx::FloatPoint point) {
            return Gfx::FloatPoint { (point.x() - min_x) * scale_x + offset_x, (point.y() - min_y) * scale_y + offset_y };
        };
        auto transformed_end = transform(end);
        auto transformed_c1 = transform(c1);
        auto transformed_c2 = transform(c2);
        if (!push(command, kind, transformed_end.x(), transformed_end.y(), transformed_c1.x(), transformed_c1.y(), transformed_c2.x(), transformed_c2.y()))
            return false;
        commands.append(command);
        current = end;
        return true;
    };

    for (auto const& instruction : instructions) {
        auto const& values = instruction.data;
        auto relative = !instruction.absolute;
        auto expected = [&](size_t count) { return values.size() == count; };
        for (auto value : values) {
            if (!finite_bounded(value))
                return false;
        }

        switch (instruction.type) {
        case Web::SVG::PathInstructionType::Move: {
            if (!expected(2)) return false;
            Gfx::FloatPoint end { values[0], values[1] };
            if (relative) end += current;
            if (!append(1, end)) return false;
            subpath_start = end;
            previous_control.clear();
            break;
        }
        case Web::SVG::PathInstructionType::Line: {
            if (!expected(2)) return false;
            Gfx::FloatPoint end { values[0], values[1] };
            if (relative) end += current;
            if (!append(2, end)) return false;
            previous_control.clear();
            break;
        }
        case Web::SVG::PathInstructionType::HorizontalLine: {
            if (!expected(1)) return false;
            Gfx::FloatPoint end { relative ? current.x() + values[0] : values[0], current.y() };
            if (!append(2, end)) return false;
            previous_control.clear();
            break;
        }
        case Web::SVG::PathInstructionType::VerticalLine: {
            if (!expected(1)) return false;
            Gfx::FloatPoint end { current.x(), relative ? current.y() + values[0] : values[0] };
            if (!append(2, end)) return false;
            previous_control.clear();
            break;
        }
        case Web::SVG::PathInstructionType::Curve: {
            if (!expected(6)) return false;
            Gfx::FloatPoint c1 { values[0], values[1] }, c2 { values[2], values[3] }, end { values[4], values[5] };
            if (relative) { c1 += current; c2 += current; end += current; }
            if (!append(4, end, c1, c2)) return false;
            previous_control = c2;
            break;
        }
        case Web::SVG::PathInstructionType::SmoothCurve: {
            if (!expected(4)) return false;
            if (!previous_control.has_value() || (previous_type != Web::SVG::PathInstructionType::Curve && previous_type != Web::SVG::PathInstructionType::SmoothCurve))
                previous_control = current;
            Gfx::FloatPoint c1 { 2 * current.x() - previous_control->x(), 2 * current.y() - previous_control->y() };
            Gfx::FloatPoint c2 { values[0], values[1] }, end { values[2], values[3] };
            if (relative) { c2 += current; end += current; }
            if (!append(4, end, c1, c2)) return false;
            previous_control = c2;
            break;
        }
        case Web::SVG::PathInstructionType::QuadraticBezierCurve: {
            if (!expected(4)) return false;
            Gfx::FloatPoint control { values[0], values[1] }, end { values[2], values[3] };
            if (relative) { control += current; end += current; }
            if (!append(3, end, control)) return false;
            previous_control = control;
            break;
        }
        case Web::SVG::PathInstructionType::SmoothQuadraticBezierCurve: {
            if (!expected(2)) return false;
            if (!previous_control.has_value() || (previous_type != Web::SVG::PathInstructionType::QuadraticBezierCurve && previous_type != Web::SVG::PathInstructionType::SmoothQuadraticBezierCurve))
                previous_control = current;
            Gfx::FloatPoint control { 2 * current.x() - previous_control->x(), 2 * current.y() - previous_control->y() };
            Gfx::FloatPoint end { values[0], values[1] };
            if (relative) end += current;
            if (!append(3, end, control)) return false;
            previous_control = control;
            break;
        }
        case Web::SVG::PathInstructionType::EllipticalArc: {
            if (!expected(7) || (values[3] != 0 && values[3] != 1) || (values[4] != 0 && values[4] != 1)) return false;
            Gfx::FloatPoint end { values[5], values[6] };
            if (relative) end += current;
            Cubic segments[4] {};
            auto count = native_svg_arc(current.x(), current.y(), end.x(), end.y(), values[0], values[1], values[2], u32(values[3]), u32(values[4]), segments);
            if (count < 0 || count > 4) return false;
            for (int i = 0; i < count; ++i) {
                auto const& segment = segments[i];
                if (!append(4, { segment.x, segment.y }, { segment.x1, segment.y1 }, { segment.x2, segment.y2 })) return false;
            }
            current = end;
            previous_control.clear();
            break;
        }
        case Web::SVG::PathInstructionType::ClosePath:
            if (!expected(0) || !append(5, subpath_start)) return false;
            previous_control.clear();
            break;
        default:
            return false;
        }

        previous_type = instruction.type;
    }

    auto expected_length = size_t(width) * size_t(height) * 4;
    if (output_length != expected_length || commands.is_empty() || commands[0].kind != 1)
        return false;
    memset(output, 0, output_length);
    memset(output, 0, output_length);
    bool rendered = stroke
        ? native_svg_raster_stroke(commands.data(), commands.size(), output, output_length, width, height, color, stroke_width)
        : native_svg_raster(commands.data(), commands.size(), output, output_length, width, height, color, 0);
    if (!rendered)
        return false;
    printf("IMAGE|PATH-RASTER|paint=%s|stroke-width=%.2f|commands=%zu|width=%u|height=%u\n", stroke ? "stroke" : "fill", stroke ? stroke_width : 0.0f, commands.size(), width, height);
    return true;
}
