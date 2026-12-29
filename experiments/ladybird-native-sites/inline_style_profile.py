#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
"""Join the tested upstream inline-CSSOM profile to the default sites build."""
import importlib.util
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve().parent
STAGE = ROOT / "build/ladybird-native-sites"
INLINE_STAGE = STAGE / "inline-style-profile"
LAYOUT = ROOT / "build/ladybird-native-layout"
INLINE_DIR = ROOT / "experiments/ladybird-native-inline-style"
FLEX_PROPERTIES = "flex-direction flex-wrap flex-grow flex-shrink flex-basis align-items align-self align-content justify-content row-gap column-gap min-width min-height max-width max-height order box-sizing position top right bottom left".split()
TYPOGRAPHY_PROPERTIES = "line-height text-align font-weight font-style".split()
GRID_PROPERTIES = "grid-template-columns grid-template-rows grid-auto-flow grid-auto-columns grid-auto-rows grid-column-start grid-column-end grid-row-start grid-row-end".split()
IMAGE_PROPERTIES = "background-image background-repeat".split()
EFFECT_PROPERTIES = "opacity transform mix-blend-mode filter backdrop-filter".split()
BORDER_PROPERTIES = "border-width border-style border-color border-image border-top-width border-right-width border-bottom-width border-left-width border-top-style border-right-style border-bottom-style border-left-style border-top-color border-right-color border-bottom-color border-left-color border-image-source border-image-slice border-image-width border-image-outset border-image-repeat border-top-left-radius border-top-right-radius border-bottom-right-radius border-bottom-left-radius box-shadow".split()


def prepare_inline_style_profile(*, focus_methods=False) -> None:
    if str(INLINE_DIR) not in sys.path:
        sys.path.insert(0, str(INLINE_DIR))
    import inline_profile
    from grid_profile import properties as grid_properties

    # Add named accessors for the admitted Flexbox longhands. Generic CSSOM
    # methods remain upstream and use the exact same generated property set.
    shared_properties = grid_properties()
    from inline_parser_profile import property_id
    shared_properties |= {
        property_id(name): name
        for name in TYPOGRAPHY_PROPERTIES + EFFECT_PROPERTIES + BORDER_PROPERTIES
    }

    for name in FLEX_PROPERTIES:
        parts = name.split("-")
        camel = parts[0] + "".join(part.capitalize() for part in parts[1:])
        inline_profile.NAMED[camel] = name.replace("-", "_")
    for name in GRID_PROPERTIES:
        parts = name.split("-")
        camel = parts[0] + "".join(part.capitalize() for part in parts[1:])
        inline_profile.NAMED[camel] = name.replace("-", "_")
    for name in TYPOGRAPHY_PROPERTIES + EFFECT_PROPERTIES + BORDER_PROPERTIES:
        parts = name.split("-")
        camel = parts[0] + "".join(part.capitalize() for part in parts[1:])
        inline_profile.NAMED[camel] = name.replace("-", "_")
    # Keep CSSOM named accessors aligned with the bounded background-image
    # declarations admitted by the native parser and packaged-page loader.
    for name in IMAGE_PROPERTIES:
        parts = name.split("-")
        camel = parts[0] + "".join(part.capitalize() for part in parts[1:])
        inline_profile.NAMED[camel] = name.replace("-", "_")

    # CSSOM named properties must match the shorthand closure admitted by
    # the parser and declaration storage profile. In particular, assigning
    # style.gap must call upstream CSSOM instead of creating a JS expando.
    for name in inline_profile.safe_shorthands(shared_properties).values():
        parts = name.split("-")
        camel = parts[0] + "".join(part.capitalize() for part in parts[1:])
        inline_profile.NAMED[camel] = name.replace("-", "_")

    inline_profile.prepare(
        INLINE_STAGE,
        html_element_methods=" undefined focus(); undefined blur();" if focus_methods else "",
    )

    # The shared profile must retain the flex parser's allowlist and safe
    # shorthand closure; inline_profile.prepare() also serves an older,
    # non-flex fixture stage.
    for name in ("inline_properties.inc", "safe_shorthands.inc", "inline_limits.h", "page_limits.h"):
        source = STAGE / name
        if not source.is_file():
            source = HERE / name
        shutil.copyfile(source, INLINE_STAGE / name)

    from grid_profile import grid_parser

    parser_source = (ROOT / "build/ladybird-native-paint/profile/CSSParser.cpp").read_text()
    (INLINE_STAGE / "CSSParser.cpp").write_text(grid_parser(parser_source))

    element, css, _named = inline_profile.overlay(
        (STAGE / "profile/NativeGridElement.cpp").read_text(),
        (LAYOUT / "profile/CSSStyleProperties.cpp").read_text(),
        STAGE / "source/Libraries/LibWeb",
    )
    (INLINE_STAGE / "Element.cpp").write_text(element)
    (INLINE_STAGE / "CSSStyleProperties.cpp").write_text(css)

    # The native-layout inline-style overlay intentionally keeps computed
    # CSSStyleProperties reads disabled. Reuse Ladybird's upstream resolver,
    # but always refresh layout in this bounded native profile: the generated
    # per-property layout hints are not part of its generated CSS metadata.
    # This is conservative and keeps used-value reads correct for our small
    # browser profile without linking another generated metadata subsystem.
    upstream_css = (STAGE / "source/Libraries/LibWeb/CSS/CSSStyleProperties.cpp").read_text()
    signature = "Optional<StyleProperty> CSSStyleProperties::get_direct_property(PropertyNameAndID const& property_name_and_id) const"
    start = upstream_css.index(signature)
    brace = upstream_css.index("{", start)
    depth = 0
    end = brace
    while end < len(upstream_css):
        if upstream_css[end] == "{":
            depth += 1
        elif upstream_css[end] == "}":
            depth -= 1
            if depth == 0:
                end += 1
                break
        end += 1
    upstream_method = upstream_css[start:end]
    upstream_method, replacements = re.subn(
        r"        bool const needs_layout = property_needs_layout_for_getcomputedstyle\(property_id\);\n"
        r"        bool const needs_layout_node = .*?\n\n"
        r"        if \(needs_layout \|\| needs_layout_node\) \{.*?\n        \}\n",
        """        // The compact native profile omits generated per-property layout hints.
        // Refresh layout for computed reads so resolved values always observe the current tree.
        abstract_element.document().update_layout(DOM::UpdateLayoutReason::ResolvedCSSStyleDeclarationProperty);
        layout_node = abstract_element.unsafe_layout_node();
""",
        upstream_method,
        count=1,
        flags=re.S,
    )
    if replacements != 1:
        raise RuntimeError("Upstream computed-style layout hint block changed")
    profile_signature = signature
    profile_start = css.index(profile_signature)
    profile_brace = css.index("{", profile_start)
    profile_depth = 0
    profile_end = profile_brace
    while profile_end < len(css):
        if css[profile_end] == "{":
            profile_depth += 1
        elif css[profile_end] == "}":
            profile_depth -= 1
            if profile_depth == 0:
                profile_end += 1
                break
        profile_end += 1
    (INLINE_STAGE / "CSSStyleProperties.cpp").write_text(css[:profile_start] + upstream_method + css[profile_end:])
