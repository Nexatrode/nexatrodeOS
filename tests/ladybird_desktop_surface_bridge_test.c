#include <assert.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "../experiments/ladybird-native-sites/desktop_surface_bridge.h"

int main(void)
{
    assert(ladybird_display_mode_ready(NULL, true));
    assert(!ladybird_display_mode_ready(NULL, false));
    assert(ladybird_display_app_height(NULL, true) == 520);
    assert(ladybird_display_app_height(NULL, false) == 0);
    struct ladybird_display_mode mode = { .revision=2, .serial=1, .width=2560,
        .height=1600, .scale=2, .app_height=520 };
    assert(ladybird_display_mode_ready(&mode, false));
    assert(ladybird_display_app_height(&mode, false) == 520);
    mode.width=1600;mode.height=1200;mode.app_height=380;mode.revision=4;
    assert(ladybird_display_mode_ready(&mode, false));
    assert(ladybird_display_app_height(&mode, false) == 380);
    mode.revision=3;
    assert(!ladybird_display_mode_ready(&mode, false));
    assert(ladybird_display_app_height(&mode, false) == 0);
    mode.revision=4; mode.serial=0;
    assert(!ladybird_display_mode_ready(&mode, false));

    _Alignas(8) uint8_t source_memory[sizeof(struct ladybird_argb_frame) + 4 * 4];
    _Alignas(8) uint8_t target_memory[sizeof(struct ladybird_rgb_frame) + 8 * 4 * 3];
    memset(target_memory, 0, sizeof(target_memory));
    struct ladybird_argb_frame *source = (void *)source_memory;
    struct ladybird_rgb_frame *target = (void *)target_memory;
    source->revision = 2;
    source->width = 2;
    source->height = 2;
    source->stride_bytes = 8;
    const uint32_t colors[4] = {0xffff0000, 0xff00ff00, 0xff0000ff, 0x80ffffff};
    memcpy(source->pixels, colors, sizeof(colors));
    assert(ladybird_publish_rgb888(source, sizeof(source_memory), target,
                                   sizeof(target_memory), 8, 4));
    assert(target->revision == 2 && target->width == 8 &&
           target->height == 4 && target->stride_bytes == 24 &&
           target->format == 1 && target->damage_y == 0 &&
           target->damage_height == 4);
    uint8_t *pixels = target->pixels;
    /* The 2:2 source scales to 4x4, centered with two dark columns each side. */
    for (unsigned row = 0; row < 4; ++row) {
        assert(pixels[row * 24 + 0] == 8);
        assert(pixels[row * 24 + 3] == 8);
    }
    assert(pixels[6] == 255 && pixels[7] == 0 && pixels[8] == 0);
    assert(pixels[12] == 0 && pixels[13] == 255 && pixels[14] == 0);
    assert(pixels[2 * 24 + 6] == 0 && pixels[2 * 24 + 7] == 0 &&
           pixels[2 * 24 + 8] == 255);
    /* Half-transparent white is composited over #081b2c. */
    assert(pixels[2 * 24 + 12] == 132 && pixels[2 * 24 + 13] == 141 &&
           pixels[2 * 24 + 14] == 150);

    _Alignas(8) uint8_t unchanged_memory[sizeof(struct ladybird_rgb_frame) + 8 * 4 * 3] = {0};
    struct ladybird_rgb_frame *unchanged = (void *)unchanged_memory;
    assert(!ladybird_publish_rgb888(source, sizeof(source_memory), unchanged,
                                    sizeof(unchanged_memory) - 1, 8, 4));
    assert(unchanged->revision == 0);
    source->revision = 3;
    assert(!ladybird_publish_rgb888(source, sizeof(source_memory), unchanged,
                                    sizeof(unchanged_memory), 8, 4));
    assert(unchanged->revision == 0);
    puts("PASS Ladybird ARGB to bounded desktop RGB surface bridge");
}
