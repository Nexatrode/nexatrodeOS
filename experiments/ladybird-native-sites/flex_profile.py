#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Generate checked, upstream-backed flex layout overlays for native-sites."""
import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "build/ladybird-native-sites"
FORMATTING = ROOT / "build/ladybird-native-forms/profile/FormattingContext.cpp"
EXPERIMENT = ROOT / "experiments/ladybird-native-flex"
INLINE_PARSER = ROOT / "experiments/ladybird-native-inline-style/inline_parser_profile.py"
INLINE_DIR = INLINE_PARSER.parent
FLEX_PROPERTIES = "flex-direction flex-wrap flex-grow flex-shrink flex-basis align-items align-self align-content justify-content row-gap column-gap min-width min-height max-width max-height order box-sizing position top right bottom left".split()
# These properties flow through the native layout/style and embedded font paths.
TYPOGRAPHY_PROPERTIES = "line-height text-align font-weight font-style".split()
IMAGE_PROPERTIES = "background-image background-repeat".split()
EFFECT_PROPERTIES = "opacity transform mix-blend-mode mask-image clip visibility".split()
BORDER_PROPERTIES = "border-width border-style border-color border-image border-top-width border-right-width border-bottom-width border-left-width border-top-style border-right-style border-bottom-style border-left-style border-top-color border-right-color border-bottom-color border-left-color border-image-source border-image-slice border-image-width border-image-outset border-image-repeat box-shadow".split()
if str(INLINE_DIR) not in sys.path:
    sys.path.append(str(INLINE_DIR))


def flex_parser(source: str) -> str:
    import importlib
    parser_module = importlib.import_module("inline_parser_profile")
    original = parser_module.active_properties
    # The shared inline-style profile intentionally rejects unresolved CSS
    # functions. For the bounded flex profile, let upstream CSS variable
    # substitution run while continuing to reject every other unresolved form.
    unresolved_guard = 'if(value.value()->is_unresolved()) {printf("LIBWEB|CSS|unsupported-substitution-ignored\\n");return {};}'
    variable_guard = 'if(value.value()->is_unresolved() && !property->is_custom_property() && !value.value()->as_unresolved().contains_arbitrary_substitution_function()) {printf("LIBWEB|CSS|unsupported-substitution-ignored\\n");return {};}'
    if unresolved_guard in source:
        assert source.count(unresolved_guard) == 1
        source = source.replace(unresolved_guard, variable_guard, 1)
    unresolved_include = '#include <LibWeb/CSS/StyleValues/UnresolvedStyleValue.h>'
    if unresolved_include not in source:
        marker = '#include <LibWeb/CSS/Parser/Parser.h>'
        assert source.count(marker) == 1
        source = source.replace(marker, marker + '\n' + unresolved_include, 1)

    def supported_properties():
        return original() | {parser_module.property_id(name): name for name in FLEX_PROPERTIES + TYPOGRAPHY_PROPERTIES + IMAGE_PROPERTIES + EFFECT_PROPERTIES + BORDER_PROPERTIES}
    parser_module.active_properties = supported_properties
    try:
        return parser_module.parser(source)
    finally:
        parser_module.active_properties = original


def overlays(element: str, formatting: str, css: str) -> tuple[str, str, str]:
    marker = "if(display.is_none())return {};"
    assert element.count(marker) == 1
    element = element.replace(
        marker,
        marker + "\nif(display.is_flex_inside())return document.heap().allocate<Layout::Box>(document,element,move(style));",
        1,
    )

    marker = "if(type.value()==Type::Block)return make<BlockFormattingContext>(state,layout_mode,as<BlockContainer>(child_box),this);"
    assert formatting.count(marker) == 1
    formatting = formatting.replace(
        marker,
        marker + "\nif(type.value()==Type::Flex)return make<FlexFormattingContext>(state,layout_mode,child_box,this);",
        1,
    )

    marker = "!display.is_flow_root_inside()"
    assert css.count(marker) == 1
    css = css.replace(marker, marker + " && !display.is_flex_inside()", 1)

    # Check resource limits before propagating partial layout invalidation.
    marker = "        if (local_layout) {"
    assert css.count(marker) == 1
    css = css.replace(
        marker,
        '''        if(display.is_flex_inside()){
            unsigned depth=1;
            for(auto ancestor=element.parent_element();ancestor;ancestor=ancestor->parent_element()){
                auto properties=ancestor->computed_properties();
                if(properties && properties->display().is_flex_inside())++depth;
            }
            if(!NativeFlex::admit(depth)){
                printf("SITE|FLEX-LIMIT|depth=%u\\n",depth);
                NativePage::fail("Flex nesting exceeds native limit");
                return TraversalDecision::Break;
            }
        }
'''
        + marker,
        1,
    )
    css = '#include "flex_limits.h"\n' + css
    return element, formatting, css


def generate() -> dict[str, str]:
    element, formatting, css = overlays(
        (HERE / "element.cpp").read_text(),
        FORMATTING.read_text(),
        (HERE / "native_css.cpp").read_text(),
    )
    outputs = {
        STAGE / "profile/NativeFlexElement.cpp": element,
        STAGE / "profile/NativeFlexFormattingContext.cpp": formatting,
        STAGE / "profile/NativeFlexCSS.cpp": css,
        STAGE / "profile/NativeFlexCSSParser.cpp": flex_parser((STAGE / "profile/CSSParser.cpp").read_text()),
        STAGE / "inline_properties.inc": "".join(
            f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n'
            for ident, name in sorted(_supported_properties().items())
        ),
        STAGE / "safe_shorthands.inc": _safe_shorthands_text(),
    }
    for path, text in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    import shutil
    shutil.copyfile(INLINE_DIR / "inline_limits.h", STAGE / "inline_limits.h")
    shutil.copyfile(HERE / "page_limits.h", STAGE / "page_limits.h")
    shutil.copyfile(HERE / "flex_limits.h", STAGE / "flex_limits.h")
    return {str(path): text for path, text in outputs.items()}


def _supported_properties() -> dict[str, str]:
    import importlib
    module = importlib.import_module("inline_parser_profile")
    return module.active_properties() | {module.property_id(name): name for name in FLEX_PROPERTIES + TYPOGRAPHY_PROPERTIES + IMAGE_PROPERTIES + EFFECT_PROPERTIES + BORDER_PROPERTIES}


def _safe_shorthands_text() -> str:
    import importlib
    module = importlib.import_module("inline_parser_profile")
    supported = _supported_properties()
    return "// Generated from complete CSS shorthand metadata.\n" + "".join(
        f'NATIVE_INLINE_PROPERTY({ident},"{name}")\n'
        for ident, name in sorted(module.safe_shorthands(supported).items())
    )


if __name__ == "__main__":
    generated = generate()
    print(json.dumps({path: len(text) for path, text in generated.items()}, indent=2))
