/* SPDX-License-Identifier: BSD-2-Clause */
// Disposable guest probe: actual upstream parser, no SVG DOM or renderer.
#include <AK/StringView.h>
#include <LibWeb/SVG/AttributeParser.h>
#include <LibWeb/SVG/Path.h>
#include <stdio.h>

extern "C" bool native_svg_path_probe()
{
    using namespace Web::SVG;
    auto path=AttributeParser::parse_path_data("M10 20 L30 40 h5 v-2 Z"sv);
    auto i=path.instructions();
    bool straight=i.size()==5 && i[0].type==PathInstructionType::Move && i[0].absolute && i[0].data.size()==2 && i[0].data[0]==10 && i[0].data[1]==20
        && i[1].type==PathInstructionType::Line && i[1].data.size()==2 && i[1].data[0]==30 && i[1].data[1]==40
        && i[2].type==PathInstructionType::HorizontalLine && !i[2].absolute && i[2].data[0]==5
        && i[3].type==PathInstructionType::VerticalLine && !i[3].absolute && i[3].data[0]==-2
        && i[4].type==PathInstructionType::ClosePath;
    auto curves=AttributeParser::parse_path_data("M0 0 c1 2 3 4 5 6 Q7 8 9 10 A5 6 0 0 1 20 30"sv);
    auto c=curves.instructions();
    bool curve=c.size()==4 && c[1].type==PathInstructionType::Curve && !c[1].absolute && c[1].data.size()==6
        && c[2].type==PathInstructionType::QuadraticBezierCurve && c[2].absolute && c[2].data.size()==4
        && c[3].type==PathInstructionType::EllipticalArc && c[3].data.size()==7;
    auto invalid=AttributeParser::parse_path_data("L1 2"sv);
    auto partial=AttributeParser::parse_path_data("M0 0 L9"sv);
    bool errors=invalid.instructions().is_empty() && partial.instructions().size()==1 && partial.instructions()[0].type==PathInstructionType::Move;
    bool ok=straight&&curve&&errors;
    printf("SVG-PATH|CHECK|upstream-parser|ok=%u|straight=%u|curves=%u|malformed=%u\n",ok,straight,curve,errors);
    return ok;
}
