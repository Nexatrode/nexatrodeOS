#include <assert.h>
#include <stddef.h>
#include "../experiments/ladybird-native-sites/mobile_input_bridge.h"

static struct ladybird_mobile_input_record record(unsigned device, unsigned kind,
                                                   unsigned code, unsigned value,
                                                   unsigned xy)
{
    return (struct ladybird_mobile_input_record){
        .device_and_kind = device | (kind << 16),
        .code = code, .value = value, .packed_xy = xy,
    };
}

int main(void)
{
    struct ladybird_mobile_input_event event;
    struct ladybird_mobile_input_record r = record(3, 0, 0, 1, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_ACTIVE && event.value == 1);
    r.value = 0;
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_ACTIVE && event.value == 0);

    r = record(3, 1, 0, 480, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_RESIZE && event.value == 480);
    r.value = 720;
    assert(ladybird_decode_mobile_input(&r, &event));
    r.value = 721;
    assert(!ladybird_decode_mobile_input(&r, &event));
    r.value = 239;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(3, 2, 0, 0, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_HIDE_KEYBOARD);
    r = record(3, 3, 0, 0, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_CLEAR);
    r.value = 1;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(4, 0, 8, 0, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_TEXT && event.value == 8);
    r.code = 10;
    assert(ladybird_decode_mobile_input(&r, &event));
    r.code = 127;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(0, 1, 28, 2, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_KEY && event.code == 28 && event.value == 2);
    r.code = 768;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(1, 3, 0, 0, 700u | (uint32_t)(900u << 16));
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_POINTER && event.x == 700 && event.y == 900);
    r = record(1, 1, 272, 1, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_BUTTON && event.value == 1);
    r.code = 1;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(1, 2, 8, (uint32_t)-120, 700u | (uint32_t)(900u << 16));
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_SCROLL && (int32_t)event.value == -120);
    assert(event.x == 700 && event.y == 900);
    r.value = 120;
    assert(ladybird_decode_mobile_input(&r, &event));
    r.value = (uint32_t)-121;
    assert(!ladybird_decode_mobile_input(&r, &event));
    r.value = 1;
    r.code = 7;
    assert(!ladybird_decode_mobile_input(&r, &event));

    r = record(4, 0, 'A', 0, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_TEXT && event.value == 'A');
    r = record(4, 0, 0x00e9, 0, 0);
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.kind == LADYBIRD_MOBILE_TEXT && event.value == 0x00e9);
    r.code = 0x6771; /* 東 */
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.value == 0x6771);
    r.code = 0x1f642; /* 🙂 */
    assert(ladybird_decode_mobile_input(&r, &event));
    assert(event.value == 0x1f642);
    r.code = 0xd800;
    assert(!ladybird_decode_mobile_input(&r, &event));
    r.code = 0x110000;
    assert(!ladybird_decode_mobile_input(&r, &event));
    r.code = 127;
    assert(!ladybird_decode_mobile_input(&r, &event));
    r.value = 0;
    r.code = 0;
    assert(!ladybird_decode_mobile_input(&r, &event));
    assert(!ladybird_decode_mobile_input(NULL, &event));
    assert(!ladybird_decode_mobile_input(&r, NULL));
    return 0;
}
