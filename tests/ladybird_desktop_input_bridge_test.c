#include <assert.h>
#include <stdio.h>

#include "../experiments/ladybird-native-sites/desktop_input_bridge.h"
#include "../experiments/ladybird-native-window/scroll_route.h"

int main(void)
{
    int x, y;
    assert(ladybird_desktop_pointer(0, 170, 1040, &x, &y) && x == 0 && y == 0);
    assert(ladybird_desktop_pointer(1119, 869, 1040, &x, &y) && x == 1598 && y == 998);
    assert(!ladybird_desktop_pointer(100, 169, 1040, &x, &y));
    assert(!ladybird_desktop_pointer(100, 870, 1040, &x, &y));
    assert(ladybird_desktop_pointer(0, 30, 760, &x, &y) && x == 0 && y == 0);
    assert(ladybird_desktop_pointer(1119, 729, 760, &x, &y) && x == 1598 && y == 998);
    assert(!ladybird_desktop_pointer(100, 29, 760, &x, &y));
    assert(!ladybird_desktop_pointer(100, 730, 760, &x, &y));

    struct ladybird_desktop_input_state state = {0};
    struct ladybird_desktop_input_event event;
    struct ladybird_desktop_input_record record = {
        .device_and_kind = LADYBIRD_INPUT_KEYBOARD | (1u << 16),
        .code = 42, .value = 1,
    };
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_KEY && event.a == 42 && event.b == 1 && event.flags == 1);
    record.code = 29;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040) && event.flags == 3);
    record.code = 42; record.value = 0;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040) && event.flags == 2);
    record.code = 700; record.value = 2;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_KEY && event.a == 700 && event.b == 1);

    record = (struct ladybird_desktop_input_record){
        .device_and_kind = LADYBIRD_INPUT_TABLET | (3u << 16),
        .packed_xy = 560u | (520u << 16),
    };
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_POINTER && event.a == 800 && event.b == 500);
    record.device_and_kind = LADYBIRD_INPUT_TABLET | (1u << 16);
    record.code = 272; record.value = 1;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_BUTTON && event.a == 1);
    record = (struct ladybird_desktop_input_record){
        .device_and_kind = LADYBIRD_INPUT_TABLET | (2u << 16),
        .code = 8, .value = (uint32_t)-120,
        .packed_xy = 560u | (520u << 16),
    };
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_SCROLL && event.a == -120 && event.b == 800 && event.flags == 500);
    unsigned routed_kind = 0;
    int amount = 0, routed_x = 0, routed_y = 0;
    assert(ladybird_native_window_scroll_route(2, 8, -1, 800, 500,
                                               &routed_kind, &amount,
                                               &routed_x, &routed_y));
    assert(routed_kind == 4 && amount == -1 && routed_x == 800 && routed_y == 500);
    assert(!ladybird_native_window_scroll_route(2, 7, -1, 800, 500,
                                                &routed_kind, &amount,
                                                &routed_x, &routed_y));
    assert(!ladybird_native_window_scroll_route(2, 8, 121, 800, 500,
                                                &routed_kind, &amount,
                                                &routed_x, &routed_y));
    record.packed_xy = 100u | (169u << 16);
    assert(!ladybird_decode_desktop_input(&record, &state, &event, 1040));
    record.device_and_kind = LADYBIRD_INPUT_RESET;
    record.code = 1; record.value = 1;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_RESET && !state.shift && !state.control && !state.alt);
    record.code = 0; record.value = 0;
    state.shift = true;
    assert(ladybird_decode_desktop_input(&record, &state, &event, 1040));
    assert(event.kind == LADYBIRD_EVENT_RESET && !state.shift);
    puts("PASS Ladybird desktop input mapping and reset");
}
