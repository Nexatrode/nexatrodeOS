/* SPDX-License-Identifier: BSD-2-Clause */
#pragma once

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

void native_display_list_reset(void);
void native_display_list_reject(void);
struct native_display_list_rounded_rect { float rect[4]; float radii[8]; };
int native_display_list_save(void);
int native_display_list_save_layer(float opacity);
int native_display_list_save_mask_layer(int alpha_mask);
int native_display_list_save_effect_layer(float opacity, uint32_t compositing_operator);
int native_display_list_save_color_filter_layer(float opacity, uint32_t compositing_operator, float const matrix[20]);
int native_display_list_save_filter_chain_layer(float opacity, uint32_t compositing_operator);
int native_display_list_add_filter_color_matrix(float const matrix[20]);
int native_display_list_add_filter_blur(float radius_x, float radius_y);
int native_display_list_add_filter_drop_shadow(float radius_x, float radius_y, float offset_x, float offset_y, uint32_t argb);
int native_display_list_save_transform(float a, float b, float c, float d, float tx, float ty, float origin_x, float origin_y);
int native_display_list_save_blur_layer(float x, float y, float width, float height, float blur_radius);
int native_display_list_restore(void);
int native_display_list_translate(float delta_x, float delta_y);
int native_display_list_add_clip_rect(float x, float y, float width, float height);
int native_display_list_add_rounded_clip(float x, float y, float width, float height,
    float top_left_x, float top_left_y, float top_right_x, float top_right_y,
    float bottom_right_x, float bottom_right_y, float bottom_left_x, float bottom_left_y, uint32_t exclude_inside);
int native_display_list_add_blurred_rounded_rect(float x, float y, float width, float height,
    float top_left_x, float top_left_y, float top_right_x, float top_right_y,
    float bottom_right_x, float bottom_right_y, float bottom_left_x, float bottom_left_y,
    float blur_radius, uint32_t argb);
int native_display_list_begin_backdrop_filter(float x, float y, float width, float height);
int native_display_list_add_backdrop_blur(float x, float y, float width, float height, float blur_radius);
int native_display_list_add_inner_box_shadow(struct native_display_list_rounded_rect const* content,
    struct native_display_list_rounded_rect const* outer, struct native_display_list_rounded_rect const* inner,
    float blur_radius, uint32_t argb);
int native_display_list_add_rect(float x, float y, float width, float height, uint32_t argb);
int native_display_list_add_rounded_rect(float x, float y, float width, float height,
    float top_left_x, float top_left_y, float top_right_x, float top_right_y,
    float bottom_right_x, float bottom_right_y, float bottom_left_x, float bottom_left_y,
    uint32_t argb);
int native_display_list_add_ellipse(float x, float y, float width, float height, uint32_t argb);
int native_display_list_add_stroked_ellipse(float x, float y, float width, float height, float thickness, uint32_t argb);
int native_display_list_add_line(float from_x, float from_y, float to_x, float to_y, float thickness, uint32_t argb, uint32_t style);
int native_display_list_add_outline_rect(float x, float y, float width, float height, float thickness, uint32_t argb);
int native_display_list_add_glyph(float x, float baseline, float size, uint32_t glyph_id, uint32_t argb, uint32_t font_id,
    uint8_t const* font_data, uint32_t font_data_size);
int native_display_list_add_image(float x, float y, float width, float height,
    float clip_x, float clip_y, float clip_width, float clip_height,
    const uint32_t* argb_pixels, uint32_t image_width, uint32_t image_height);
int native_display_list_add_mask(float x, float y, float width, float height,
    float clip_x, float clip_y, float clip_width, float clip_height,
    const uint8_t* coverage, uint32_t mask_width, uint32_t mask_height, uint32_t argb);
int native_display_list_add_repeated_image(float x, float y, float width, float height,
    float clip_x, float clip_y, float clip_width, float clip_height,
    const uint32_t* argb_pixels, uint32_t image_width, uint32_t image_height, uint32_t repeat_flags);
int native_display_list_add_linear_gradient(float x, float y, float width, float height,
    float angle_degrees, float first_stop_position, float repeat_length,
    const uint32_t* argb_stops, const float* stop_positions, uint32_t stop_count, int repeating);
int native_display_list_add_radial_gradient(float x, float y, float width, float height,
    float center_x, float center_y, float radius_x, float radius_y,
    const uint32_t* argb_stops, const float* stop_positions, uint32_t stop_count, int repeating);
int native_display_list_add_conic_gradient(float x, float y, float width, float height,
    float center_x, float center_y, float start_angle,
    const uint32_t* argb_stops, const float* stop_positions, uint32_t stop_count);
uint32_t native_display_list_count(void);
uint32_t native_display_list_rendered_image_count(void);
uint32_t native_display_list_overflowed(void);
int native_display_list_render(float origin_x, float origin_y, float scroll_y, float viewport_width, float viewport_height);

#ifdef __cplusplus
}
#endif
