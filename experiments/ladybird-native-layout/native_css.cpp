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
static GC::Root<Web::CSS::CSSStyleSheet> sheet,ua_sheet;
static GC::Root<Web::DOM::Document> owner;
static u64 last_style_dom_tree_version;
void for_each_sheet(Web::DOM::Document const& document,Web::CSS::CascadeOrigin origin,Function<void(Web::CSS::CSSStyleSheet&)> const& callback) {
    if(owner.ptr()!=&document)return;
    auto* selected=origin==Web::CSS::CascadeOrigin::UserAgent ? ua_sheet.ptr() : origin==Web::CSS::CascadeOrigin::Author ? sheet.ptr() : nullptr;
    if(selected && !selected->disabled())callback(*selected);
}
void install(Web::DOM::Document& document,StringView css) {
    VERIFY(css.length()<=16384);
    sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(document),css,{});
    owner=&document;
    last_style_dom_tree_version=document.dom_tree_version();
    VERIFY(sheet->rules().length()<=64);
    document.set_needs_style_update(true);
}
void install_ua(Web::DOM::Document& document,StringView css) {
    VERIFY(css.length()<=4096);owner=&document;
    ua_sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(document),css,{});
    VERIFY(ua_sheet->rules().length()<=32);document.set_needs_style_update(true);
}
Vector<Web::CSS::MatchingRule> matching(Web::DOM::AbstractElement element,Web::CSS::CascadeOrigin origin) {
    using namespace Web;
    Vector<CSS::MatchingRule> matches;
    auto* selected=origin==CSS::CascadeOrigin::UserAgent ? ua_sheet.ptr() : sheet.ptr();
    if(!selected || selected->disabled())return matches;
    for(size_t i=0;i<selected->rules().length();++i) {
        auto* raw=selected->rules().item(i);VERIFY(is<CSS::CSSStyleRule>(*raw));
        auto& rule=as<CSS::CSSStyleRule>(*raw);
        CSS::Selector const* best=nullptr;
        for(auto const& selector:rule.selectors()) {
            SelectorEngine::MatchContext context;
            context.style_sheet_for_rule=selected;
            if(SelectorEngine::matches(*selector,element,nullptr,context) && (!best || selector->specificity()>best->specificity()))best=selector.ptr();
        }
        if(best)matches.append(CSS::MatchingRule{.rule=&rule,.sheet=selected,.selector=*best,.rule_index=i,.specificity=best->specificity(),.cascade_origin=origin});
    }
    Vector<size_t> order;for(size_t i=0;i<matches.size();++i)order.append(i);
    quick_sort(order,[&](auto a,auto b){return matches[a].specificity==matches[b].specificity ? matches[a].rule_index<matches[b].rule_index : matches[a].specificity<matches[b].specificity;});
    Vector<CSS::MatchingRule> sorted;
    for(auto index:order)sorted.append(move(matches[index]));
    return sorted;
}
void flush(Web::DOM::Document& document) {
    using namespace Web;
    if(owner.ptr()!=&document)return;
    bool dom_tree_changed=last_style_dom_tree_version!=document.dom_tree_version();
    if(!document.needs_style_update() && !document.child_needs_style_update() && !dom_tree_changed) {
        // Some native-profile DOM mutations mark only the element, or do not
        // propagate a dirty bit to Document. A changed DOM version requires a
        // complete style pass so inherited and ancestor-dependent selectors
        // cannot keep stale computed values.
        bool dirty_or_missing_style=false;
        document.for_each_in_inclusive_subtree_of_type<DOM::Element>([&](auto& element){
            if(!element.computed_properties() || element.needs_style_update() || element.child_needs_style_update()) {
                dirty_or_missing_style=true;
                return TraversalDecision::Break;
            }
            return TraversalDecision::Continue;
        });
        if(!dirty_or_missing_style)return;
    }
    // All nodes are recomputed parent-first. This deliberately conservative
    // policy handles inherited, descendant and sibling dependencies without
    // pretending the production incremental invalidator is enabled yet.
    // The adapter bypasses Document::update_style(), so it must also clear
    // Ladybird's selector-result and ancestor caches before matching against
    // mutated classes/attributes. Without this, a changed ancestor selector
    // can leave a child with its previous inherited computed value.
    document.style_computer().reset_has_result_cache();
    document.style_computer().reset_ancestor_filter();
    if(document.navigable())document.set_needs_full_layout_tree_update(true);
    unsigned count=0;
    document.for_each_in_inclusive_subtree_of_type<DOM::Element>([&](auto& element){
        VERIFY(++count<=512);
        auto style=document.style_computer().compute_style_with_seeded_ancestors(DOM::AbstractElement{element,{}});
        element.set_computed_properties({},style);
        element.set_needs_style_update(false);
        element.set_child_needs_style_update(false);
        return TraversalDecision::Continue;
    });
    document.for_each_in_inclusive_subtree([](DOM::Node& node){
        node.set_needs_style_update(false);node.set_child_needs_style_update(false);
        return TraversalDecision::Continue;
    });
    last_style_dom_tree_version=document.dom_tree_version();
}
}
