#include <assert.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#include "../experiments/ladybird-native-sites/mobile_surface_bridge.h"

int main(void)
{
    size_t source_size = sizeof(struct ladybird_mobile_argb_frame) +
        (size_t)LADYBIRD_MOBILE_WIDTH * LADYBIRD_MOBILE_MAX_HEIGHT * 4u;
    size_t target_size = sizeof(struct ladybird_mobile_rgb_frame) +
        (size_t)LADYBIRD_MOBILE_WIDTH * LADYBIRD_MOBILE_MAX_HEIGHT * 3u;
    struct ladybird_mobile_argb_frame *source = calloc(1, source_size);
    struct ladybird_mobile_rgb_frame *target = calloc(1, target_size);
    assert(source && target);

    source->revision = 2;
    source->width = LADYBIRD_MOBILE_WIDTH;
    source->height = LADYBIRD_MOBILE_MAX_HEIGHT;
    source->stride_bytes = LADYBIRD_MOBILE_WIDTH * 4u;
    source->pixels[0] = 0xff123456u;
    source->pixels[LADYBIRD_MOBILE_WIDTH - 1] = 0xffabcdefu;
    source->pixels[(size_t)LADYBIRD_MOBILE_WIDTH * LADYBIRD_MOBILE_MIN_HEIGHT] = 0xff010203u;

    assert(ladybird_publish_mobile_rgb888(source, source_size, target, target_size,
                                           LADYBIRD_MOBILE_MIN_HEIGHT));
    assert(target->revision == 2 && target->width == 1080 && target->height == 720);
    assert(target->stride_bytes == 3240 && target->format == LADYBIRD_MOBILE_RGB8);
    assert(target->pixels[0] == 0x12 && target->pixels[1] == 0x34 && target->pixels[2] == 0x56);
    size_t last = ((size_t)LADYBIRD_MOBILE_WIDTH - 1) * 3;
    assert(target->pixels[last] == 0xab && target->pixels[last + 1] == 0xcd && target->pixels[last + 2] == 0xef);
    source->pixels[0] = 0xff987654u;
    source->pixels[LADYBIRD_MOBILE_WIDTH] = 0xff887766u;
    assert(ladybird_publish_mobile_rgb888_rows(source, source_size, target, target_size, 720, 1));
    assert(target->revision == 4 && target->pixels[0] == 0x98);
    size_t second_row = (size_t)LADYBIRD_MOBILE_WIDTH * 3;
    assert(target->pixels[second_row] == 0);
    assert(!ladybird_publish_mobile_rgb888_rows(source, source_size, target, target_size, 720, 721));
    assert(ladybird_publish_mobile_rgb888_rows(source, source_size, target, target_size, 721, 1));
    assert(target->revision == 6 && target->height == 721);
    assert(target->pixels[second_row] == 0x88);
    assert(!ladybird_publish_mobile_rgb888(source, source_size, target, target_size, 719));
    assert(!ladybird_publish_mobile_rgb888(source, source_size, target, target_size, 2161));
    assert(!ladybird_publish_mobile_rgb888(source, source_size, target,
        sizeof(*target) + (size_t)1080 * 720 * 3u - 1u, 720));

    source->revision = 3;
    assert(!ladybird_publish_mobile_rgb888(source, source_size, target, target_size, 720));
    source->revision = 4;
    source->width = 1079;
    assert(!ladybird_publish_mobile_rgb888(source, source_size, target, target_size, 720));

    free(source);
    free(target);
    return 0;
}
