// Bounded CPU geometry backend for the native LibGfx path contract.
// Curves are adaptively approximated to a small fixed error budget. This gives
// SVG/basic-shape bounds, hit testing and display-list round trips without
// bringing Skia's platform-specific path backend into the Microkit image.
#include <AK/NonnullOwnPtr.h>
#include <AK/StringBuilder.h>
#include <AK/Vector.h>
#include <LibGfx/AffineTransform.h>
#include <LibGfx/Font/Font.h>
#include <LibGfx/Path.h>
#include <LibGfx/Point.h>
#include <LibGfx/Rect.h>
#include <math.h>
#include <stdint.h>
#include <string.h>

namespace Gfx {

class NativePathImpl final : public PathImpl {
    struct Subpath {
        u32 first_point { 0 };
        u32 point_count { 0 };
        bool closed { false };
    };

    static constexpr u32 serialization_magic = 0x4854504e; // "NPTH" little-endian
    static constexpr u32 serialization_version = 1;
    static constexpr size_t max_points = 8192;
    static constexpr size_t max_subpaths = 256;
    static constexpr size_t max_serialized_bytes = 128 * 1024;
    static constexpr float pi = 3.14159265358979323846f;

public:
    void clear() override
    {
        m_points.clear();
        m_subpaths.clear();
        m_current_point = {};
        m_has_current_point = false;
    }

    void move_to(FloatPoint const& point) override
    {
        if (!finite(point) || m_points.size() >= max_points || m_subpaths.size() >= max_subpaths)
            return;
        m_subpaths.append({ static_cast<u32>(m_points.size()), 1, false });
        m_points.append(point);
        m_current_point = point;
        m_has_current_point = true;
    }

    void line_to(FloatPoint const& point) override
    {
        if (!finite(point))
            return;
        if (!m_has_current_point) {
            move_to(point);
            return;
        }
        append_to_current(point);
    }

    void close() override
    {
        if (m_subpaths.is_empty() || !m_has_current_point)
            return;
        auto& path = m_subpaths.last();
        if (path.point_count < 2)
            return;

        auto start = m_points[path.first_point];
        path.closed = true;
        m_current_point = start;

        // Like the upstream Skia backend, subsequent drawing continues from
        // the closed contour's start point as a fresh contour.
        if (m_subpaths.size() < max_subpaths && m_points.size() < max_points) {
            m_points.append(start);
            m_subpaths.append({ static_cast<u32>(m_points.size() - 1), 1, false });
        }
    }

    void elliptical_arc_to(FloatPoint point, FloatSize radii, float rotation, bool large_arc, bool sweep) override
    {
        if (!finite(point) || !__builtin_isfinite(rotation))
            return;
        if (!m_has_current_point) {
            move_to(point);
            return;
        }

        auto start = m_current_point;
        float rx = fabsf(radii.width());
        float ry = fabsf(radii.height());
        if (!__builtin_isfinite(rx) || !__builtin_isfinite(ry) || rx == 0 || ry == 0 || same_point(start, point)) {
            line_to(point);
            return;
        }

        float cos_phi = cosf(rotation);
        float sin_phi = sinf(rotation);
        float dx = (start.x() - point.x()) * 0.5f;
        float dy = (start.y() - point.y()) * 0.5f;
        float x_prime = cos_phi * dx + sin_phi * dy;
        float y_prime = -sin_phi * dx + cos_phi * dy;

        float lambda = (x_prime * x_prime) / (rx * rx) + (y_prime * y_prime) / (ry * ry);
        if (!__builtin_isfinite(lambda)) {
            line_to(point);
            return;
        }
        if (lambda > 1) {
            float scale = sqrtf(lambda);
            rx *= scale;
            ry *= scale;
        }
        if (!__builtin_isfinite(rx) || !__builtin_isfinite(ry)) {
            line_to(point);
            return;
        }

        float rx2 = rx * rx;
        float ry2 = ry * ry;
        float xp2 = x_prime * x_prime;
        float yp2 = y_prime * y_prime;
        float denominator = rx2 * yp2 + ry2 * xp2;
        float numerator = max(0.0f, rx2 * ry2 - denominator);
        float coefficient = denominator == 0 ? 0 : sqrtf(numerator / denominator);
        if (large_arc == sweep)
            coefficient = -coefficient;

        float cx_prime = coefficient * (rx * y_prime / ry);
        float cy_prime = coefficient * (-ry * x_prime / rx);
        float cx = cos_phi * cx_prime - sin_phi * cy_prime + (start.x() + point.x()) * 0.5f;
        float cy = sin_phi * cx_prime + cos_phi * cy_prime + (start.y() + point.y()) * 0.5f;
        float ux = (x_prime - cx_prime) / rx;
        float uy = (y_prime - cy_prime) / ry;
        float vx = (-x_prime - cx_prime) / rx;
        float vy = (-y_prime - cy_prime) / ry;
        float theta = atan2f(uy, ux);
        float delta = atan2f(ux * vy - uy * vx, ux * vx + uy * vy);
        if (sweep && delta < 0)
            delta += 2 * pi;
        else if (!sweep && delta > 0)
            delta -= 2 * pi;

        if (!__builtin_isfinite(theta) || !__builtin_isfinite(delta)) {
            line_to(point);
            return;
        }
        auto segments = static_cast<size_t>(ceilf(fabsf(delta) / (pi / 16)));
        segments = min(max(segments, size_t { 1 }), size_t { 32 });
        for (size_t i = 1; i <= segments && m_points.size() < max_points; ++i) {
            float angle = theta + delta * static_cast<float>(i) / static_cast<float>(segments);
            float x = rx * cosf(angle);
            float y = ry * sinf(angle);
            FloatPoint sample {
                cx + cos_phi * x - sin_phi * y,
                cy + sin_phi * x + cos_phi * y,
            };
            if (i == segments)
                sample = point;
            append_to_current(sample);
        }
    }

    void arc_to(FloatPoint point, float radius, bool large_arc, bool sweep) override
    {
        elliptical_arc_to(point, { radius, radius }, 0, large_arc, sweep);
    }

    void quadratic_bezier_curve_to(FloatPoint control, FloatPoint point) override
    {
        if (!m_has_current_point || !finite(control) || !finite(point)) {
            line_to(point);
            return;
        }
        auto start = m_current_point;
        auto steps = curve_steps(start, control, point);
        for (size_t i = 1; i <= steps && m_points.size() < max_points; ++i) {
            float t = static_cast<float>(i) / static_cast<float>(steps);
            float u = 1.0f - t;
            append_to_current({
                u * u * start.x() + 2 * u * t * control.x() + t * t * point.x(),
                u * u * start.y() + 2 * u * t * control.y() + t * t * point.y(),
            });
        }
    }

    void cubic_bezier_curve_to(FloatPoint c1, FloatPoint c2, FloatPoint point) override
    {
        if (!m_has_current_point || !finite(c1) || !finite(c2) || !finite(point)) {
            line_to(point);
            return;
        }
        auto start = m_current_point;
        auto steps = curve_steps(start, c1, c2, point);
        for (size_t i = 1; i <= steps && m_points.size() < max_points; ++i) {
            float t = static_cast<float>(i) / static_cast<float>(steps);
            float u = 1.0f - t;
            append_to_current({
                u * u * u * start.x() + 3 * u * u * t * c1.x() + 3 * u * t * t * c2.x() + t * t * t * point.x(),
                u * u * u * start.y() + 3 * u * u * t * c1.y() + 3 * u * t * t * c2.y() + t * t * t * point.y(),
            });
        }
    }

    void text(Utf8View const&, Font const&) override { }
    void text(Utf16View const&, Font const&) override { }
    void glyph_run(GlyphRun const&) override { }

    void offset(FloatPoint const& delta) override
    {
        if (!finite(delta))
            return;
        for (auto& point : m_points)
            point = { point.x() + delta.x(), point.y() + delta.y() };
        if (m_has_current_point)
            m_current_point = { m_current_point.x() + delta.x(), m_current_point.y() + delta.y() };
    }

    void append_path(Path const& other) override
    {
        auto const* native = dynamic_cast<NativePathImpl const*>(&other.impl());
        if (!native || m_points.size() + native->m_points.size() > max_points || m_subpaths.size() + native->m_subpaths.size() > max_subpaths)
            return;
        auto point_offset = static_cast<u32>(m_points.size());
        for (auto const& point : native->m_points)
            m_points.append(point);
        for (auto const& path : native->m_subpaths)
            m_subpaths.append({ point_offset + path.first_point, path.point_count, path.closed });
        if (native->m_has_current_point) {
            m_current_point = native->m_current_point;
            m_has_current_point = true;
        }
    }

    void intersect(Path const&) override { }

    Vector<u8> serialize_to_bytes() const override
    {
        Vector<u8> bytes;
        append_u32(bytes, serialization_magic);
        append_u32(bytes, serialization_version);
        append_u32(bytes, m_winding_rule == WindingRule::EvenOdd ? 1 : 0);
        append_u32(bytes, static_cast<u32>(m_subpaths.size()));
        for (auto const& path : m_subpaths) {
            append_u32(bytes, path.closed ? 1 : 0);
            append_u32(bytes, path.point_count);
            for (u32 i = 0; i < path.point_count; ++i) {
                auto const& point = m_points[path.first_point + i];
                append_float(bytes, point.x());
                append_float(bytes, point.y());
            }
        }
        return bytes;
    }

    void deserialize_from_bytes(ReadonlyBytes bytes) override
    {
        clear();
        if (bytes.size() < 16 || bytes.size() > max_serialized_bytes)
            return;
        size_t offset = 0;
        u32 magic = 0, version = 0, winding = 0, subpath_count = 0;
        if (!read_u32(bytes, offset, magic) || !read_u32(bytes, offset, version) || !read_u32(bytes, offset, winding) || !read_u32(bytes, offset, subpath_count))
            return;
        if (magic != serialization_magic || version != serialization_version || winding > 1 || subpath_count > max_subpaths)
            return;
        Vector<FloatPoint> points;
        Vector<Subpath> subpaths;
        for (u32 path_index = 0; path_index < subpath_count; ++path_index) {
            u32 closed = 0, point_count = 0;
            if (!read_u32(bytes, offset, closed) || !read_u32(bytes, offset, point_count) || closed > 1 || point_count > max_points - points.size())
                return;
            auto first_point = static_cast<u32>(points.size());
            for (u32 point_index = 0; point_index < point_count; ++point_index) {
                float x = 0, y = 0;
                if (!read_float(bytes, offset, x) || !read_float(bytes, offset, y))
                    return;
                FloatPoint point { x, y };
                if (!finite(point))
                    return;
                points.append(point);
            }
            subpaths.append({ first_point, point_count, closed != 0 });
        }
        if (offset != bytes.size())
            return;
        m_points = move(points);
        m_subpaths = move(subpaths);
        m_winding_rule = winding ? WindingRule::EvenOdd : WindingRule::Nonzero;
        if (!m_subpaths.is_empty() && m_subpaths.last().point_count > 0) {
            auto const& last = m_subpaths.last();
            m_current_point = m_points[last.first_point + last.point_count - 1];
            m_has_current_point = true;
        }
    }

    bool is_empty() const override { return m_points.is_empty(); }

    FloatPoint last_point() const override { return m_has_current_point ? m_current_point : FloatPoint {}; }

    FloatRect bounding_box() const override
    {
        if (m_points.is_empty())
            return {};
        float left = m_points[0].x();
        float right = left;
        float top = m_points[0].y();
        float bottom = top;
        for (auto const& point : m_points) {
            left = min(left, point.x());
            right = max(right, point.x());
            top = min(top, point.y());
            bottom = max(bottom, point.y());
        }
        return { left, top, right - left, bottom - top };
    }

    void set_fill_type(WindingRule rule) override { m_winding_rule = rule; }

    bool contains(FloatPoint point, WindingRule rule) const override
    {
        if (!finite(point))
            return false;
        int winding = 0;
        bool even_odd = false;
        for (auto const& path : m_subpaths) {
            if (!path.closed || path.point_count < 3)
                continue;
            for (u32 i = 0; i < path.point_count; ++i) {
                auto const& a = m_points[path.first_point + i];
                auto const& b = m_points[path.first_point + ((i + 1) % path.point_count)];
                if ((a.y() > point.y()) == (b.y() > point.y()))
                    continue;
                float cross = (b.x() - a.x()) * (point.y() - a.y()) - (point.x() - a.x()) * (b.y() - a.y());
                if ((b.y() > a.y() && cross > 0) || (b.y() < a.y() && cross < 0)) {
                    even_odd = !even_odd;
                    winding += b.y() > a.y() ? 1 : -1;
                }
            }
        }
        return rule == WindingRule::EvenOdd ? even_odd : winding != 0;
    }

    NonnullOwnPtr<PathImpl> clone() const override { return adopt_own(*new NativePathImpl(*this)); }

    NonnullOwnPtr<PathImpl> copy_transformed(AffineTransform const& transform) const override
    {
        auto copy = adopt_own(*new NativePathImpl(*this));
        for (auto& point : copy->m_points)
            point = transform.map(point);
        if (copy->m_has_current_point)
            copy->m_current_point = transform.map(copy->m_current_point);
        return copy;
    }

    NonnullOwnPtr<PathImpl> place_text_along(Utf8View const&, Font const&) const override { return clone(); }
    NonnullOwnPtr<PathImpl> place_text_along(Utf16View const&, Font const&) const override { return clone(); }

    String to_svg_string() const override
    {
        StringBuilder builder;
        for (auto const& path : m_subpaths) {
            if (path.point_count == 0)
                continue;
            auto const& start = m_points[path.first_point];
            builder.appendff("M {} {}", start.x(), start.y());
            for (u32 i = 1; i < path.point_count; ++i) {
                auto const& point = m_points[path.first_point + i];
                builder.appendff(" L {} {}", point.x(), point.y());
            }
            if (path.closed)
                builder.append(" Z", 2);
            builder.append(' ');
        }
        return builder.to_string_without_validation();
    }

private:
    static bool finite(FloatPoint const& point)
    {
        return __builtin_isfinite(point.x()) && __builtin_isfinite(point.y());
    }

    static bool same_point(FloatPoint const& a, FloatPoint const& b)
    {
        return a.x() == b.x() && a.y() == b.y();
    }

    static size_t curve_steps(FloatPoint const& a, FloatPoint const& b, FloatPoint const& c)
    {
        float distance = fabsf(a.x() - b.x()) + fabsf(a.y() - b.y()) + fabsf(b.x() - c.x()) + fabsf(b.y() - c.y());
        if (!__builtin_isfinite(distance))
            return 8;
        if (distance >= 24.0f * 32.0f)
            return 32;
        return min(max(static_cast<size_t>(ceilf(distance / 24.0f)), size_t { 8 }), size_t { 32 });
    }

    static size_t curve_steps(FloatPoint const& a, FloatPoint const& b, FloatPoint const& c, FloatPoint const& d)
    {
        float distance = fabsf(a.x() - b.x()) + fabsf(a.y() - b.y()) + fabsf(b.x() - c.x()) + fabsf(b.y() - c.y()) + fabsf(c.x() - d.x()) + fabsf(c.y() - d.y());
        if (!__builtin_isfinite(distance))
            return 8;
        if (distance >= 24.0f * 32.0f)
            return 32;
        return min(max(static_cast<size_t>(ceilf(distance / 24.0f)), size_t { 8 }), size_t { 32 });
    }

    void append_to_current(FloatPoint const& point)
    {
        if (!finite(point) || m_subpaths.is_empty() || m_points.size() >= max_points || m_subpaths.last().point_count >= max_points)
            return;
        m_points.append(point);
        ++m_subpaths.last().point_count;
        m_current_point = point;
        m_has_current_point = true;
    }

    static void append_u32(Vector<u8>& bytes, u32 value)
    {
        for (size_t i = 0; i < 4; ++i)
            bytes.append(static_cast<u8>((value >> (i * 8)) & 0xff));
    }

    static void append_float(Vector<u8>& bytes, float value)
    {
        u32 bits = 0;
        memcpy(&bits, &value, sizeof(bits));
        append_u32(bytes, bits);
    }

    static bool read_u32(ReadonlyBytes bytes, size_t& offset, u32& value)
    {
        if (offset > bytes.size() || bytes.size() - offset < 4)
            return false;
        value = static_cast<u32>(bytes[offset])
            | (static_cast<u32>(bytes[offset + 1]) << 8)
            | (static_cast<u32>(bytes[offset + 2]) << 16)
            | (static_cast<u32>(bytes[offset + 3]) << 24);
        offset += 4;
        return true;
    }

    static bool read_float(ReadonlyBytes bytes, size_t& offset, float& value)
    {
        u32 bits = 0;
        if (!read_u32(bytes, offset, bits))
            return false;
        memcpy(&value, &bits, sizeof(value));
        return true;
    }

    Vector<FloatPoint> m_points;
    Vector<Subpath> m_subpaths;
    FloatPoint m_current_point {};
    WindingRule m_winding_rule { WindingRule::Nonzero };
    bool m_has_current_point { false };
};

NonnullOwnPtr<PathImpl> PathImpl::create()
{
    return adopt_own(*new NativePathImpl);
}

PathImpl::~PathImpl() = default;

}
