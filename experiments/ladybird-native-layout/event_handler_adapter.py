#!/usr/bin/env python3
"""Adapt upstream pointer/keyboard event handling to Nexatrode's native input."""
from prepare import STAGE
from adapt import function


def main():
    upstream = STAGE / 'source/Libraries/LibWeb/Page/EventHandler.cpp'
    text = upstream.read_text()
    # The OS supplies pointer, keyboard, paste and scroll input through its own
    # compositor bridge. It has no SDL gamepad service, so retain upstream DOM
    # event dispatch while explicitly leaving gamepad polling unavailable.
    for include in ('#include <SDL3/SDL_events.h>\n', '#include <SDL3/SDL_joystick.h>\n'):
        assert text.count(include) == 1
        text = text.replace(include, '')
    method = function(text, 'void EventHandler::handle_sdl_input_events()')
    replacement = 'void EventHandler::handle_sdl_input_events()\n{\n    // Gamepad input is not provided by this OS profile.\n}'
    text = text.replace(method, replacement)
    assert not any(token in text for token in ('SDL_Event', 'SDL_PollEvent', 'SDL_EVENT_'))
    profile = STAGE / 'profile/EventHandler.cpp'
    profile.parent.mkdir(exist_ok=True)
    profile.write_text(text)
    print('PASS native input adapter: upstream DOM dispatch retained; SDL gamepad polling unavailable')


if __name__ == '__main__':
    main()
