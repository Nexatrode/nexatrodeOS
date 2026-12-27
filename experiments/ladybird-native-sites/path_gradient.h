/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <math.h>

// Solve Ladybird's two-circle conical-gradient equation for the greatest
// finite parameter whose interpolated radius is nonnegative.
static inline int native_radial_gradient_parameter(float x, float y,
    float start_x, float start_y, float start_radius,
    float end_x, float end_y, float end_radius, float* parameter)
{
    if (!parameter || !isfinite(x) || !isfinite(y)
        || !isfinite(start_x) || !isfinite(start_y) || !isfinite(start_radius)
        || !isfinite(end_x) || !isfinite(end_y) || !isfinite(end_radius)
        || start_radius < 0 || end_radius < 0)
        return 0;

    double qx = (double)x - start_x;
    double qy = (double)y - start_y;
    double dx = (double)end_x - start_x;
    double dy = (double)end_y - start_y;
    double dr = (double)end_radius - start_radius;
    double a = dx * dx + dy * dy - dr * dr;
    double b = -2.0 * (qx * dx + qy * dy + (double)start_radius * dr);
    double c = qx * qx + qy * qy - (double)start_radius * start_radius;
    double candidates[2];
    unsigned candidate_count = 0;

    if (!isfinite(a) || !isfinite(b) || !isfinite(c))
        return 0;
    double a_scale = fmax(1.0, dx * dx + dy * dy + dr * dr);
    double epsilon = 1e-12 * a_scale;
    if (fabs(a) <= epsilon) {
        if (fabs(b) <= epsilon)
            return 0;
        candidates[candidate_count++] = -c / b;
    } else {
        double discriminant = b * b - 4.0 * a * c;
        if (!isfinite(discriminant) || discriminant < 0)
            return 0;
        double root = sqrt(discriminant);
        double q = -0.5 * (b + copysign(root, b));
        if (q == 0) {
            candidates[candidate_count++] = -b / (2.0 * a);
        } else {
            candidates[candidate_count++] = q / a;
            candidates[candidate_count++] = c / q;
        }
    }

    int found = 0;
    double best = -INFINITY;
    for (unsigned i = 0; i < candidate_count; ++i) {
        double candidate = candidates[i];
        double radius = start_radius + candidate * dr;
        if (isfinite(candidate) && isfinite(radius) && radius >= -1e-9
            && (!found || candidate > best)) {
            best = candidate;
            found = 1;
        }
    }
    if (!found || !isfinite(best) || fabs(best) > 1e12)
        return 0;
    *parameter = (float)best;
    return isfinite(*parameter);
}
