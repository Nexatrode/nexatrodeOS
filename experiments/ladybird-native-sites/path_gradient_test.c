/* SPDX-License-Identifier: BSD-2-Clause */
#include "path_gradient.h"
#include <assert.h>
#include <math.h>

static void expect(float expected, float x, float y,
    float sx, float sy, float sr, float ex, float ey, float er)
{
    float actual = -999.0f;
    assert(native_radial_gradient_parameter(x, y, sx, sy, sr, ex, ey, er, &actual));
    assert(fabsf(actual - expected) < 1e-5f);
}

int main(void)
{
    // Concentric expansion/contraction and shifted two-circle cones.
    expect(0.5f, 5, 0, 0, 0, 0, 0, 0, 10);
    expect(0.5f, 15, 0, 0, 0, 10, 0, 0, 20);
    expect(0.5f, 5, 0, 0, 0, 10, 0, 0, 0);
    expect(0.25f, 5, 0, 0, 0, 0, 10, 0, 10);
    expect(0.5f, 5, 5, 0, 0, 0, 10, 0, 10);

    float parameter = 7.0f;
    assert(!native_radial_gradient_parameter(-5, 0, 0, 0, 0, 10, 0, 10, &parameter));
    expect(-0.5f, 15, 0, 0, 0, 10, 0, 0, 0);
    assert(!native_radial_gradient_parameter(1, 1, 0, 0, -1, 2, 2, 3, &parameter));
    assert(!native_radial_gradient_parameter(NAN, 1, 0, 0, 0, 2, 2, 3, &parameter));
    return 0;
}
