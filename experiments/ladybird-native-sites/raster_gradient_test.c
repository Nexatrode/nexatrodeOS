/* SPDX-License-Identifier: BSD-2-Clause */
#include <stdint.h>
#include <stdlib.h>
#include <stdio.h>
#include <string.h>
#define CHECK(condition) do { if (!(condition)) { fprintf(stderr, "gradient test failed at line %d\n", __LINE__); abort(); } } while (0)
#include "frame.h"
#include "display_list_surface.h"
#include "stb_truetype.h"

extern uintptr_t paint_frame;
void paint_begin(void);
extern const unsigned char native_roboto_start[];
extern const unsigned char native_roboto_bold_start[];
extern const unsigned char native_roboto_italic_start[];
extern const unsigned char native_roboto_bold_italic_start[];
extern const unsigned char native_source_code_pro_start[];
extern const unsigned char native_source_code_pro_bold_start[];
extern const unsigned char native_source_code_pro_italic_start[];
extern const unsigned char native_source_code_pro_bold_italic_start[];
const unsigned char native_roboto_start[1] = { 0 };
const unsigned char native_roboto_bold_start[1] = { 0 };
const unsigned char native_roboto_italic_start[1] = { 0 };
const unsigned char native_roboto_bold_italic_start[1] = { 0 };
#ifndef RASTER_EXTERNAL_MONO_FONTS
const unsigned char native_source_code_pro_start[1] = { 0 };
const unsigned char native_source_code_pro_bold_start[1] = { 0 };
const unsigned char native_source_code_pro_italic_start[1] = { 0 };
const unsigned char native_source_code_pro_bold_italic_start[1] = { 0 };
#endif
void native_browser_frame(void) { }
void native_browser_pump(void) { }

static uint32_t pixel(struct paint_frame const* frame, unsigned css_x, unsigned css_y)
{
    return frame->pixels[(css_y * PAINT_SCALE) * PAINT_WIDTH + css_x * PAINT_SCALE];
}

int main(void)
{
    struct paint_frame* frame = calloc(1, sizeof(*frame));
    CHECK(frame);
    paint_frame = (uintptr_t)frame;
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;

    uint32_t colors[] = { 0xffff0000u, 0xffff0000u, 0xff0000ffu, 0xff0000ffu };
    float positions[] = { 0.0f, 0.3f, 0.7f, 1.0f };
    native_display_list_reset();
    CHECK(native_display_list_add_linear_gradient(10, 10, 100, 40, 90, 0, 1, colors, positions, 4, 0));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t red = pixel(frame, 20, 20), middle = pixel(frame, 60, 20), blue = pixel(frame, 100, 20);
    CHECK(red == 0xffff0000u);
    CHECK(((middle >> 16) & 255) > 100 && (middle & 255) > 100);
    CHECK(blue == 0xff0000ffu);

    // Upstream ApplyBackdropFilter is replayed against the pixels already
    // painted underneath it. The blur blends the red/blue boundary only in
    // its bounded region and leaves both outside regions untouched.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_rect(10, 10, 20, 24, 0xffff0000u));
    CHECK(native_display_list_add_rect(30, 10, 20, 24, 0xff0000ffu));
    // Put contrasting patches under the square bounds but outside all four
    // rounded corners. The backdrop filter must not alter any of them.
    CHECK(native_display_list_add_rect(20, 8, 4, 4, 0xff00ff00u));
    CHECK(native_display_list_add_rect(36, 8, 4, 4, 0xffffff00u));
    CHECK(native_display_list_add_rect(20, 32, 4, 4, 0xffff00ffu));
    CHECK(native_display_list_add_rect(36, 32, 4, 4, 0xff00ffffu));
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(22, 10, 16, 24, 8, 8, 8, 8, 8, 8, 8, 8, 0));
    CHECK(native_display_list_add_backdrop_blur(22, 10, 16, 24, 4));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t backdrop_boundary = pixel(frame, 29, 20);
    CHECK(((backdrop_boundary >> 16) & 255u) > 0);
    CHECK((backdrop_boundary & 255u) > 0);
    CHECK(pixel(frame, 22, 10) == 0xff00ff00u);
    CHECK(pixel(frame, 37, 10) == 0xffffff00u);
    CHECK(pixel(frame, 22, 33) == 0xffff00ffu);
    CHECK(pixel(frame, 37, 33) == 0xff00ffffu);
    CHECK(pixel(frame, 25, 10) == 0xffff0000u);
    CHECK(pixel(frame, 18, 20) == 0xffff0000u);
    CHECK(pixel(frame, 42, 20) == 0xff0000ffu);

    // Backdrop filter chains run in CSS order inside the same bounded
    // snapshot. A color matrix after blur changes the filtered backdrop but
    // cannot leak past the rounded element clip.
    static float const backdrop_invert_matrix[20] = {
        -1, 0, 0, 0, 1, 0, -1, 0, 0, 1,
        0, 0, -1, 0, 1, 0, 0, 0, 1, 0,
    };
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_rect(10, 10, 20, 24, 0xffff0000u));
    CHECK(native_display_list_add_rect(30, 10, 20, 24, 0xff0000ffu));
    CHECK(native_display_list_add_rect(20, 8, 4, 4, 0xff00ff00u));
    CHECK(native_display_list_add_rect(36, 8, 4, 4, 0xffffff00u));
    CHECK(native_display_list_add_rect(20, 32, 4, 4, 0xffff00ffu));
    CHECK(native_display_list_add_rect(36, 32, 4, 4, 0xff00ffffu));
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(22, 10, 16, 24, 8, 8, 8, 8, 8, 8, 8, 8, 0));
    CHECK(native_display_list_begin_backdrop_filter(22, 10, 16, 24));
    CHECK(native_display_list_add_filter_blur(0.5f, 0.5f));
    CHECK(native_display_list_add_filter_blur(0.5f, 0.5f));
    CHECK(native_display_list_add_filter_color_matrix(backdrop_invert_matrix));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t filtered_backdrop_boundary = pixel(frame, 29, 20);
    CHECK(((filtered_backdrop_boundary >> 16) & 255u) > 0);
    CHECK(((filtered_backdrop_boundary >> 8) & 255u) > 0);
    CHECK((filtered_backdrop_boundary & 255u) > 0);
    CHECK(pixel(frame, 22, 10) == 0xff00ff00u);
    CHECK(pixel(frame, 37, 10) == 0xffffff00u);
    CHECK(pixel(frame, 22, 33) == 0xffff00ffu);
    CHECK(pixel(frame, 37, 33) == 0xff00ffffu);
    uint32_t filtered_backdrop_edge = pixel(frame, 22, 20);
    CHECK(((filtered_backdrop_edge >> 16) & 255u) < 255u);
    CHECK((filtered_backdrop_edge & 255u) > 0);
    CHECK(pixel(frame, 18, 20) == 0xffff0000u);
    CHECK(pixel(frame, 42, 20) == 0xff0000ffu);

    // A bounded backdrop drop shadow is derived from the backdrop alpha and
    // shifted into transparent pixels before the element clip is applied.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0;
    native_display_list_reset();
    CHECK(native_display_list_add_rect(24, 16, 6, 10, 0xffffffffu));
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(22, 10, 16, 24, 8, 8, 8, 8, 8, 8, 8, 8, 0));
    CHECK(native_display_list_begin_backdrop_filter(22, 10, 16, 24));
    CHECK(native_display_list_add_filter_drop_shadow(0, 0, 2, 0, 0xffff00ffu));
    CHECK(native_display_list_add_filter_drop_shadow(0, 0, -2, 0, 0xff00ffffu));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 31, 20) == 0xffff00ffu);
    CHECK(pixel(frame, 22, 20) == 0xff00ffffu);
    CHECK(pixel(frame, 18, 20) == 0);

    // Opacity applies once to the completed group. The overlapping opaque
    // shapes inside the layer remain fully red before the half-alpha group is
    // composited over blue; the overlap must not become more opaque.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff0000ffu;
    native_display_list_reset();
    CHECK(native_display_list_save_layer(0.5f));
    CHECK(native_display_list_add_rect(10, 10, 30, 30, 0xffff0000u));
    CHECK(native_display_list_add_rect(20, 10, 30, 30, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t opacity_blend = pixel(frame, 25, 20);
    CHECK(((opacity_blend >> 16) & 255) >= 127 && ((opacity_blend >> 16) & 255) <= 129);
    CHECK(((opacity_blend >> 8) & 255) == 0);
    CHECK((opacity_blend & 255) >= 126 && (opacity_blend & 255) <= 128);
    CHECK(pixel(frame, 5, 5) == 0xff0000ffu);

    // CSS background-blend-mode uses one isolated layer per blended image.
    // Multiply red over blue is black; screen red over blue is magenta.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff0000ffu;
    native_display_list_reset();
    CHECK(native_display_list_save_effect_layer(1.0f, 2));
    CHECK(native_display_list_add_rect(10, 10, 20, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 15, 15) == 0xff000000u);
    CHECK(pixel(frame, 5, 5) == 0xff0000ffu);
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff0000ffu;
    native_display_list_reset();
    CHECK(native_display_list_save_effect_layer(1.0f, 3));
    CHECK(native_display_list_add_rect(10, 10, 20, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 15, 15) == 0xffff00ffu);

    // A standalone upstream CSS color matrix filters the isolated source
    // layer before it is composited over the page backdrop.
    static float invert_matrix[20] = {
        -1, 0, 0, 0, 1,
        0, -1, 0, 0, 1,
        0, 0, -1, 0, 1,
        0, 0, 0, 1, 0,
    };
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff0000ffu;
    native_display_list_reset();
    CHECK(native_display_list_save_color_filter_layer(1.0f, 1, invert_matrix));
    CHECK(native_display_list_add_rect(10, 10, 20, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 15, 15) == 0xff00ffffu);
    CHECK(pixel(frame, 5, 5) == 0xff0000ffu);

    static float grayscale_matrix[20] = {
        0.2126f, 0.7152f, 0.0722f, 0, 0,
        0.2126f, 0.7152f, 0.0722f, 0, 0,
        0.2126f, 0.7152f, 0.0722f, 0, 0,
        0, 0, 0, 1, 0,
    };
    native_display_list_reset();
    CHECK(native_display_list_save_color_filter_layer(1.0f, 1, grayscale_matrix));
    CHECK(native_display_list_add_rect(10, 10, 20, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t gray = pixel(frame, 15, 15);
    CHECK(((gray >> 16) & 255) >= 53 && ((gray >> 16) & 255) <= 55);
    CHECK(((gray >> 8) & 255) >= 53 && ((gray >> 8) & 255) <= 55);
    CHECK((gray & 255) >= 53 && (gray & 255) <= 55);

    // CSS separable blend modes share the same isolated layer and use the
    // W3C source/backdrop formulas. Exercise every operator admitted by the
    // native display-list profile with opaque, nontrivial channel values.
    static const uint32_t separable_blend_expected[] = {
        0xff202018u, // multiply
        0xffa0a0c8u, // screen
        0xff404020u, // darken
        0xff8080c0u, // lighten
        0xff414030u, // overlay
        0xffab8182u, // color-dodge
        0xff000000u, // color-burn
        0xff404191u, // hard-light
        0xff60403cu, // soft-light
        0xff4040a0u, // difference
        0xff8080b0u, // exclusion
    };
    for (uint32_t mode = 2; mode <= 12; ++mode) {
        paint_begin();
        for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
            frame->pixels[i] = 0xff804020u;
        native_display_list_reset();
        CHECK(native_display_list_save_effect_layer(1.0f, mode));
        CHECK(native_display_list_add_rect(10, 10, 20, 20, 0xff4080c0u));
        CHECK(native_display_list_restore());
        CHECK(native_display_list_render(0, 0, 0, 800, 500));
        CHECK(pixel(frame, 15, 15) == separable_blend_expected[mode - 2]);
        CHECK(pixel(frame, 5, 5) == 0xff804020u);
    }

    float repeating_positions[] = { 0.0f, 1.0f };
    uint32_t repeating_colors[] = { 0xff00ff00u, 0xffff00ffu };
    native_display_list_reset();
    CHECK(native_display_list_add_linear_gradient(10, 60, 100, 20, 90, 0, 0.5f, repeating_colors, repeating_positions, 2, 1));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 20, 65) == pixel(frame, 70, 65));

    // Upstream PaintRadialGradient uses an elliptical radius around the
    // command's translated center and clamps the final color at its edge.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    uint32_t radial_colors[] = { 0xffff0000u, 0xff0000ffu };
    float radial_positions[] = { 0.0f, 1.0f };
    CHECK(native_display_list_add_radial_gradient(180, 20, 40, 40, 200, 40, 20, 20,
        radial_colors, radial_positions, 2, 0));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(((pixel(frame, 200, 40) >> 16) & 255) > 245);
    CHECK((pixel(frame, 200, 40) & 255) < 10);
    CHECK((pixel(frame, 219, 40) & 255) > 240);
    CHECK(pixel(frame, 220, 40) == 0xff000000u);

    // Repeating radial gradients wrap their stops at each elliptical radius.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_radial_gradient(240, 20, 60, 40, 270.25f, 40, 10, 10,
        repeating_colors, repeating_positions, 2, 1));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 266, 40) == pixel(frame, 284, 40));

    // Conic gradients start at the top edge and advance clockwise, matching
    // CSS's default from-angle and centered position.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    uint32_t conic_colors[] = { 0xffff0000u, 0xffff0000u, 0xff00ff00u, 0xff00ff00u, 0xff0000ffu, 0xff0000ffu, 0xffffff00u, 0xffffff00u, 0xffff0000u };
    float conic_positions[] = { 0.0f, .124f, .125f, .374f, .375f, .624f, .625f, .874f, .875f };
    CHECK(native_display_list_add_conic_gradient(300, 20, 80, 80, 340, 60, 0,
        conic_colors, conic_positions, 9));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 340, 30) == 0xffff0000u);
    CHECK(pixel(frame, 370, 60) == 0xff00ff00u);
    CHECK(pixel(frame, 340, 90) == 0xff0000ffu);
    CHECK(pixel(frame, 310, 60) == 0xffffff00u);
    CHECK(!native_display_list_overflowed());

    // Inner shadows blur the rounded outline difference, then clip it to the
    // content shape so no shadow leaks beyond the element.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    struct native_display_list_rounded_rect inner_content = { .rect = { 100, 300, 80, 40 }, .radii = { 0 } };
    struct native_display_list_rounded_rect inner_outer = { .rect = { 100, 300, 80, 40 }, .radii = { 0 } };
    struct native_display_list_rounded_rect inner_cutout = { .rect = { 108, 308, 64, 24 }, .radii = { 0 } };
    CHECK(native_display_list_add_inner_box_shadow(&inner_content, &inner_outer, &inner_cutout, 4, 0xffff8000u));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t inner_edge = pixel(frame, 102, 320), inner_center = pixel(frame, 140, 320);
    CHECK(((inner_edge >> 16) & 255) > ((inner_edge >> 8) & 255));
    CHECK(inner_center == 0xff000000u);
    CHECK(pixel(frame, 98, 320) == 0xff000000u);

    // Exercise the same bounded rectangular clip stack used by the upstream
    // display-list player. A clip must affect pixels inside its saved scope
    // and stop affecting them immediately after Restore.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_clip_rect(10, 10, 20, 20));
    CHECK(native_display_list_add_rect(0, 0, 100, 100, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_add_rect(40, 10, 10, 10, 0xff0000ffu));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 15, 15) == 0xffff0000u);
    CHECK(pixel(frame, 35, 15) == 0xff000000u);
    CHECK(pixel(frame, 45, 15) == 0xff0000ffu);

    // SVG icon alpha multiplies the foreground without affecting the page below it.
    native_display_list_reset();
    CHECK(native_display_list_add_rect(0, 0, 80, 80, 0xff000000u));
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_clip_rect(10, 10, 30, 30));
    CHECK(native_display_list_save_mask_layer(0));
    CHECK(native_display_list_add_rect(10, 10, 30, 30, 0xffff0000u));
    CHECK(native_display_list_save_mask_layer(1));
    CHECK(native_display_list_add_rect(12, 12, 6, 6, 0xff00ff00u));
    CHECK(native_display_list_add_rect(22, 12, 6, 6, 0x80000000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_restore());
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 14, 14) == 0xffff0000u);
    CHECK(pixel(frame, 24, 14) == 0xff800000u);
    CHECK(pixel(frame, 34, 14) == 0xff000000u);

    // The upstream player emits this command for CSS rounded backgrounds.
    // Verify that corner pixels are clipped while the center and straight
    // edges remain filled by the same flat-page candidate raster.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_rounded_rect(100, 100, 20, 20,
        8, 8, 8, 8, 8, 8, 8, 8, 0xff00ff00u));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 100, 100) == 0xff000000u);
    CHECK(pixel(frame, 110, 110) == 0xff00ff00u);
    CHECK(pixel(frame, 100, 110) == 0xff00ff00u);

    // Default disc list markers use upstream FillEllipse. Keep rasterization
    // inside the ellipse bounds and preserve full coverage at its center.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_clip_rect(155, 100, 15, 20));
    CHECK(native_display_list_add_ellipse(150, 100, 20, 20, 0xffff00ffu));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_add_ellipse(180, 100, 20, 20, 0x800000ffu));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 150, 100) == 0xff000000u);
    CHECK(pixel(frame, 150, 110) == 0xff000000u);
    CHECK(pixel(frame, 160, 110) == 0xffff00ffu);
    CHECK(pixel(frame, 175, 110) == 0xff000000u);
    CHECK(pixel(frame, 190, 110) == 0xff000080u);

    // Stroke the ellipse outline without filling its interior.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_stroked_ellipse(100, 100, 20, 20, 4, 0xffffff00u));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 110, 98) == 0xffffff00u);
    CHECK(pixel(frame, 110, 110) == 0xff000000u);
    CHECK(pixel(frame, 110, 97) == 0xff000000u);

    // A solid DisplayList DrawLine uses a bounded butt-capped stroke.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_line(100, 100, 120, 100, 4, 0xff00ff00u, 0));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 110, 100) == 0xff00ff00u);
    CHECK(pixel(frame, 110, 97) == 0xff000000u);
    CHECK(pixel(frame, 99, 100) == 0xff000000u);

    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_line(100, 100, 120, 100, 4, 0xffff0000u, 1));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 100, 100) == 0xffff0000u);
    CHECK(pixel(frame, 105, 100) == 0xff000000u);
    CHECK(pixel(frame, 110, 100) == 0xffff0000u);

    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_line(100, 100, 132, 100, 4, 0xff0000ffu, 2));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 101, 100) == 0xff0000ffu);
    CHECK(pixel(frame, 108, 100) == 0xff000000u);
    CHECK(pixel(frame, 116, 100) == 0xff0000ffu);

    // Upstream DrawRect is a one-device-pixel outline, not a filled box.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_outline_rect(100, 100, 20, 20, 1, 0xffff00ffu));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 100, 110) == 0xffff00ffu);
    CHECK(pixel(frame, 110, 110) == 0xff000000u);
    CHECK(pixel(frame, 110, 90) == 0xff000000u);

    // Upstream Translate changes the current canvas transform and Restore
    // returns it to the saved state.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_translate(30, 20));
    CHECK(native_display_list_add_rect(10, 10, 10, 10, 0xffffff00u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_add_rect(10, 10, 10, 10, 0xff00ffffu));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 15, 15) == 0xff00ffffu);
    CHECK(pixel(frame, 45, 35) == 0xffffff00u);
    CHECK(pixel(frame, 15, 35) == 0xff000000u);

    // Affine subtrees render into a transparent full-frame layer, then scale
    // around their CSS transform origin when restored.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save_transform(2, 0, 0, 1, 0, 0, 100, 100));
    CHECK(native_display_list_add_rect(100, 100, 10, 10, 0xff00ff00u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 105, 105) == 0xff00ff00u);
    CHECK(pixel(frame, 115, 105) == 0xff00ff00u);
    CHECK(pixel(frame, 125, 105) == 0xff000000u);

    // A quarter-turn around the CSS origin rotates the layer footprint and
    // composites it through the restored parent clip.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save_transform(0, 1, -1, 0, 0, 0, 100, 100));
    CHECK(native_display_list_add_rect(100, 100, 10, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 85, 105) == 0xffff0000u);
    CHECK(pixel(frame, 105, 105) == 0xff000000u);

    // Text shadows use the same bounded group allocation and a 5x5
    // premultiplied-alpha blur before compositing back through the parent clip.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save_blur_layer(100, 100, 40, 40, 4));
    CHECK(native_display_list_add_rect(115, 115, 10, 10, 0xffffffffu));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    uint32_t shadow_center = pixel(frame, 120, 120), shadow_edge = pixel(frame, 112, 120);
    CHECK((shadow_center & 255) > (shadow_edge & 255));
    CHECK((shadow_edge & 255) > 0 && (shadow_center & 255) < 255);
    CHECK(pixel(frame, 150, 150) == 0xff000000u);

    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_translate(30, 20));
    CHECK(native_display_list_add_clip_rect(5, 5, 5, 5));
    CHECK(native_display_list_add_rect(0, 0, 20, 20, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 35, 25) == 0xffff0000u);
    CHECK(pixel(frame, 34, 25) == 0xff000000u);
    CHECK(pixel(frame, 40, 25) == 0xff000000u);

    // Upstream AddRoundedRectClip masks the clip corners, preserves the
    // straight edge, and is removed from the active clip stack by Restore.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(100, 100, 40, 40,
        12, 12, 12, 12, 12, 12, 12, 12, 0));
    CHECK(native_display_list_add_rect(90, 90, 60, 60, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_add_rect(150, 100, 10, 10, 0xff0000ffu));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 100, 100) == 0xff000000u);
    CHECK(pixel(frame, 120, 120) == 0xffff0000u);
    CHECK(pixel(frame, 100, 120) == 0xffff0000u);
    CHECK(pixel(frame, 145, 120) == 0xff000000u);
    CHECK(pixel(frame, 155, 105) == 0xff0000ffu);

    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(100, 100, 40, 40,
        0, 0, 0, 0, 0, 0, 0, 0, 1));
    CHECK(native_display_list_add_rect(90, 90, 60, 60, 0xffff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK(pixel(frame, 95, 95) == 0xffff0000u);
    CHECK(pixel(frame, 120, 120) == 0xff000000u);

    // Outer shadows are clipped out of the rounded content area, while their
    // bounded blur reaches nearby pixels and stops outside its support.
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_save());
    CHECK(native_display_list_add_rounded_clip(110, 110, 20, 20,
        5, 5, 5, 5, 5, 5, 5, 5, 1));
    CHECK(native_display_list_add_blurred_rounded_rect(100, 100, 40, 40,
        10, 10, 10, 10, 10, 10, 10, 10, 8, 0x80ff0000u));
    CHECK(native_display_list_restore());
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    CHECK((pixel(frame, 101, 120) & 0x00ff0000u) != 0);
    CHECK(pixel(frame, 120, 120) == 0xff000000u);
    CHECK(pixel(frame, 87, 120) == 0xff000000u);

    native_display_list_reset();
    float invalid_positions[] = { 0.7f, 0.2f };
    CHECK(!native_display_list_add_linear_gradient(0, 0, 10, 10, 0, 0, 1, repeating_colors, invalid_positions, 2, 0));
    CHECK(native_display_list_overflowed());
    native_display_list_reset();
    CHECK(!native_display_list_add_radial_gradient(0, 0, 10, 10, 5, 5, 0, 4,
        repeating_colors, repeating_positions, 2, 0));
    CHECK(native_display_list_overflowed());

    // Exercise the dynamic web-font display-list path with a licensed test
    // face supplied by the harness. Registration is bounded, copied into the
    // raster cache, and the resulting glyph pixels must reach the frame.
    char const* font_path = getenv("NATIVE_RASTER_TEST_FONT");
    CHECK(font_path && *font_path);
    FILE* font_file = fopen(font_path, "rb");
    CHECK(font_file);
    CHECK(fseek(font_file, 0, SEEK_END) == 0);
    long font_length = ftell(font_file);
    CHECK(font_length > 0 && font_length <= 1024 * 1024);
    CHECK(fseek(font_file, 0, SEEK_SET) == 0);
    uint8_t* web_font = malloc((size_t)font_length);
    CHECK(web_font);
    CHECK(fread(web_font, 1, (size_t)font_length, font_file) == (size_t)font_length);
    CHECK(fclose(font_file) == 0);
    stbtt_fontinfo parsed_font;
    CHECK(stbtt_InitFont(&parsed_font, web_font, 0));
    int glyph_a = stbtt_FindGlyphIndex(&parsed_font, 'A');
    CHECK(glyph_a > 0);
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_glyph(30, 70, 30, (uint32_t)glyph_a,
        0xffffffffu, 8, web_font, (uint32_t)font_length));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    int web_font_pixels = 0;
    for (unsigned y = 40; y < 75; ++y)
        for (unsigned x = 25; x < 55; ++x)
            if (pixel(frame, x, y) != 0xff000000u)
                ++web_font_pixels;
    CHECK(web_font_pixels > 0);
    stbtt_fontinfo mono_font;
    CHECK(stbtt_InitFont(&mono_font, native_source_code_pro_start, 0));
    int glyph_i = stbtt_FindGlyphIndex(&mono_font, 'i');
    int glyph_w = stbtt_FindGlyphIndex(&mono_font, 'W');
    int glyph_zero = stbtt_FindGlyphIndex(&mono_font, '0');
    CHECK(glyph_i > 0 && glyph_w > 0 && glyph_zero > 0);
    int advance_i = 0, advance_w = 0, advance_zero = 0, bearing = 0;
    stbtt_GetGlyphHMetrics(&mono_font, glyph_i, &advance_i, &bearing);
    stbtt_GetGlyphHMetrics(&mono_font, glyph_w, &advance_w, &bearing);
    stbtt_GetGlyphHMetrics(&mono_font, glyph_zero, &advance_zero, &bearing);
    CHECK(advance_i == advance_w && advance_w == advance_zero);
    paint_begin();
    for (size_t i = 0; i < PAINT_WIDTH * PAINT_HEIGHT; ++i)
        frame->pixels[i] = 0xff000000u;
    native_display_list_reset();
    CHECK(native_display_list_add_glyph(30, 70, 30, (uint32_t)glyph_w,
        0xffffffffu, 4, NULL, 0));
    CHECK(native_display_list_render(0, 0, 0, 800, 500));
    int monospace_pixels = 0;
    for (unsigned y = 40; y < 75; ++y)
        for (unsigned x = 25; x < 55; ++x)
            if (pixel(frame, x, y) != 0xff000000u)
                ++monospace_pixels;
    CHECK(monospace_pixels > 0);
    native_display_list_reset();
    CHECK(!native_display_list_add_glyph(30, 70, 30, (uint32_t)glyph_a,
        0xffffffffu, 16, web_font, (uint32_t)font_length));
    CHECK(native_display_list_overflowed());
    CHECK(native_display_list_count() == 0);
    native_display_list_reset();
    CHECK(!native_display_list_add_glyph(30, 70, 30, (uint32_t)glyph_a,
        0xffffffffu, 8, web_font, 1024 * 1024 + 1));
    CHECK(native_display_list_overflowed());
    CHECK(native_display_list_count() == 0);
    free(web_font);
    free(frame);
    return 0;
}
