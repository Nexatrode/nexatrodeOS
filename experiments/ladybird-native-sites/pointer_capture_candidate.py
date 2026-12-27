"""Adapt upstream Element pointer-capture stubs to the bounded native input host."""

from __future__ import annotations


def adapt_pointer_capture(source: str) -> str:
    source = source.replace(
        '#include "inline_limits.h"',
        '#include "inline_limits.h"\n#include "pointer_capture.h"',
        1,
    )
    replacements = {
        '''void Element::set_pointer_capture(WebIDL::Long pointer_id)
{
    (void)pointer_id;
    dbgln("FIXME: Implement Element::setPointerCapture()");
}''': '''void Element::set_pointer_capture(WebIDL::Long pointer_id)
{
    (void)NativeInput::set_pointer_capture(*this, pointer_id);
}''',
        '''void Element::release_pointer_capture(WebIDL::Long pointer_id)
{
    (void)pointer_id;
    dbgln("FIXME: Implement Element::releasePointerCapture()");
}''': '''void Element::release_pointer_capture(WebIDL::Long pointer_id)
{
    NativeInput::release_pointer_capture(*this, pointer_id);
}''',
        '''bool Element::has_pointer_capture(WebIDL::Long pointer_id)
{
    (void)pointer_id;
    dbgln("FIXME: Implement Element::hasPointerCapture()");
    return false;
}''': '''bool Element::has_pointer_capture(WebIDL::Long pointer_id)
{
    return NativeInput::has_pointer_capture(*this, pointer_id);
}''',
    }
    for original, adapted in replacements.items():
        if source.count(original) != 1:
            raise ValueError("upstream Element pointer-capture stub changed")
        source = source.replace(original, adapted, 1)
    return source


def main() -> None:
    sample = '''#include "inline_limits.h"\nvoid Element::set_pointer_capture(WebIDL::Long pointer_id)\n{\n    (void)pointer_id;\n    dbgln("FIXME: Implement Element::setPointerCapture()");\n}\nvoid Element::release_pointer_capture(WebIDL::Long pointer_id)\n{\n    (void)pointer_id;\n    dbgln("FIXME: Implement Element::releasePointerCapture()");\n}\nbool Element::has_pointer_capture(WebIDL::Long pointer_id)\n{\n    (void)pointer_id;\n    dbgln("FIXME: Implement Element::hasPointerCapture()");\n    return false;\n}'''
    adapted = adapt_pointer_capture(sample)
    assert '#include "pointer_capture.h"' in adapted
    assert "NativeInput::set_pointer_capture(*this, pointer_id)" in adapted
    assert "NativeInput::release_pointer_capture(*this, pointer_id)" in adapted
    assert "return NativeInput::has_pointer_capture(*this, pointer_id);" in adapted
    print("pointer-capture source adapter: passed")


if __name__ == "__main__":
    main()
