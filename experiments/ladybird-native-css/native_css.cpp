/* SPDX-License-Identifier: BSD-2-Clause */
// Headless style host: one bounded author stylesheet, conservative invalidation.
// Parsing, selectors, cascade, inheritance and value computation use LibWeb.
#include "native_css.h"
#include <AK/QuickSort.h>
#include <LibGC/Root.h>
#include <LibWeb/CSS/CSSRuleList.h>
#include <LibWeb/CSS/CSSStyleRule.h>
#include <LibWeb/CSS/CSSStyleSheet.h>
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/CSS/Parser/Parser.h>
#include <LibWeb/CSS/SelectorEngine.h>
#include <LibWeb/CSS/StyleComputer.h>
#include <LibWeb/DOM/AbstractElement.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
namespace NativeCSS {
static GC::Root<Web::CSS::CSSStyleSheet> sheet;
static GC::Root<Web::DOM::Document> owner;
void install(Web::DOM::Document& document,StringView css) {
    VERIFY(css.length()<=16384);
    sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(document),css,{});
    owner=&document;
    VERIFY(sheet->rules().length()<=64);
    document.set_needs_style_update(true);
}
Vector<Web::CSS::MatchingRule> matching(Web::DOM::AbstractElement element) {
    using namespace Web;
    Vector<CSS::MatchingRule> matches;
    if(!sheet || sheet->disabled())return matches;
    for(size_t i=0;i<sheet->rules().length();++i) {
        auto* raw=sheet->rules().item(i);VERIFY(is<CSS::CSSStyleRule>(*raw));
        auto& rule=as<CSS::CSSStyleRule>(*raw);
        CSS::Selector const* best=nullptr;
        for(auto const& selector:rule.selectors()) {
            SelectorEngine::MatchContext context;
            context.style_sheet_for_rule=sheet.ptr();
            if(SelectorEngine::matches(*selector,element,nullptr,context) && (!best || selector->specificity()>best->specificity()))best=selector.ptr();
        }
        if(best)matches.append(CSS::MatchingRule{.rule=&rule,.sheet=sheet.ptr(),.selector=*best,.rule_index=i,.specificity=best->specificity(),.cascade_origin=CSS::CascadeOrigin::Author});
    }
    Vector<size_t> order;for(size_t i=0;i<matches.size();++i)order.append(i);
    quick_sort(order,[&](auto a,auto b){return matches[a].specificity==matches[b].specificity ? matches[a].rule_index<matches[b].rule_index : matches[a].specificity<matches[b].specificity;});
    Vector<CSS::MatchingRule> sorted;
    for(auto index:order)sorted.append(move(matches[index]));
    return sorted;
}
void flush(Web::DOM::Document& document) {
    using namespace Web;
    VERIFY(!document.navigable());
    if(owner.ptr()!=&document || (!document.needs_style_update() && !document.child_needs_style_update()))return;
    // All nodes are recomputed parent-first. This deliberately conservative
    // policy handles inherited, descendant and sibling dependencies without
    // pretending the production incremental invalidator is enabled yet.
    unsigned count=0;
    document.for_each_in_inclusive_subtree_of_type<DOM::Element>([&](auto& element){
        VERIFY(++count<=512 && !element.unsafe_layout_node());
        auto style=document.style_computer().compute_style(DOM::AbstractElement{element,{}});
        element.set_computed_properties({},style);
        element.set_needs_style_update(false);
        element.set_child_needs_style_update(false);
        return TraversalDecision::Continue;
    });
    document.for_each_in_inclusive_subtree([](DOM::Node& node){
        node.set_needs_style_update(false);node.set_child_needs_style_update(false);
        return TraversalDecision::Continue;
    });
}
}
