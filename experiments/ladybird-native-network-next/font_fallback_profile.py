"""Ensure every computed native font cascade has a usable final fallback."""


def adapt(source: str) -> str:
    before = '''auto list=Gfx::FontCascadeList::create();
list->add(*Platform::FontPlugin::the().default_font(font_size.to_float()*0.75f));
return list;'''
    after = '''auto list=Gfx::FontCascadeList::create();
auto fallback_font=Platform::FontPlugin::the().default_font(font_size.to_float()*0.75f);
list->add(*fallback_font);
list->set_last_resort_font(*fallback_font);
return list;'''
    if source.count(after) == 1:
        return source
    if source.count(before) != 1:
        raise ValueError('expected the constrained native FontComputer fallback')
    return source.replace(before, after)
