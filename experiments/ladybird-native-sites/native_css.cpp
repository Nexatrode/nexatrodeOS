/* SPDX-License-Identifier: BSD-2-Clause */
// Native style host: document-owned linked sheets, conservative invalidation.
// Parsing, selectors, cascade, inheritance and value computation use LibWeb.
#include "native_css.h"
#include "css_limits.h"
#include "grid_limits.h"
#include "linked_resource_limits.h"
#include "page_limits.h"
#include <AK/QuickSort.h>
#include <AK/TemporaryChange.h>
#include <LibGC/Root.h>
#include <LibWeb/CSS/CSSRuleList.h>
#include <LibWeb/CSS/CSSMediaRule.h>
#include <LibWeb/CSS/CSSStyleRule.h>
#include <LibWeb/CSS/CSSStyleSheet.h>
#include <LibWeb/CSS/ComputedProperties.h>
#include <LibWeb/CSS/Parser/Parser.h>
#include <LibWeb/CSS/SelectorEngine.h>
#include <LibWeb/CSS/StyleComputer.h>
#include <LibWeb/CSS/StyleSheetList.h>
#include <LibWeb/CSS/MediaList.h>
#include <LibWeb/DOM/AbstractElement.h>
#include <LibWeb/DOM/Attr.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/NamedNodeMap.h>
#include <LibWeb/DOM/ShadowRoot.h>
namespace NativeCSS {
static GC::Root<Web::CSS::CSSStyleSheet> sheet,ua_sheet;
static GC::Root<Web::DOM::Document> owner;
static u64 last_style_dom_tree_version;
static u64 last_style_attribute_fingerprint;
static constexpr size_t max_media_depth=8;
struct AttributeFingerprint {
    u64 value;
    bool within_limits;
    bool has_shadow_tree;
    bool missing_style;
};
static AttributeFingerprint attribute_fingerprint(Web::DOM::Document& document)
{
    // DOM tree versions do not cover attribute-only changes. Keep a bounded
    // fingerprint so the native event loop can detect class/style/data changes
    // even if a caller incorrectly cleared every upstream dirty bit.
    u64 hash = 1469598103934665603ull;
    auto mix = [&](StringView value) {
        for (auto byte : value.bytes()) {
            hash ^= static_cast<u8>(byte);
            hash *= 1099511628211ull;
        }
        hash ^= 0xff;
        hash *= 1099511628211ull;
    };
    size_t elements = 0;
    bool within_limits = true;
    bool has_shadow_tree = false;
    bool missing_style = false;
    document.for_each_shadow_including_inclusive_descendant([&](Web::DOM::Node& node) {
        if (!node.is_element())
            return Web::TraversalDecision::Continue;
        auto& element = static_cast<Web::DOM::Element&>(node);
        has_shadow_tree |= element.shadow_root() != nullptr;
        missing_style |= !element.computed_properties();
        if (++elements > PageLimits::nodes) {
            within_limits = false;
            return Web::TraversalDecision::Break;
        }
        if (auto attributes = element.attributes()) {
            if (attributes->length() > 64) {
                within_limits = false;
                return Web::TraversalDecision::Break;
            }
            for (size_t i = 0; i < attributes->length(); ++i) {
                auto* attribute = attributes->item(i);
                if (!attribute) {
                    within_limits = false;
                    return Web::TraversalDecision::Break;
                }
                mix(attribute->name().bytes_as_string_view());
                mix(attribute->value().bytes_as_string_view());
            }
        }
        return Web::TraversalDecision::Continue;
    });
    return { hash, within_limits, has_shadow_tree, missing_style };
}
// These singleton roots belong to exactly one top-level Document. A new
// navigation may not install an author stylesheet (for example, a plain HTML
// page), so waiting for install() to replace `sheet` would keep the previous
// Document and its DOM subtree alive indefinitely. Drop both roots at the
// document boundary, before either stylesheet kind is queried.
static void select_document(Web::DOM::Document& document) {
    if (owner.ptr() == &document)
        return;
    sheet = nullptr;
    ua_sheet = nullptr;
    owner = &document;
    last_style_dom_tree_version = document.dom_tree_version();
    auto fingerprint = attribute_fingerprint(document);
    last_style_attribute_fingerprint = fingerprint.value;
    if (!fingerprint.within_limits)
        NativePage::fail("DOM exceeds the native style fingerprint limit");
}
void for_each_sheet(Web::DOM::Document const& document,Web::CSS::CascadeOrigin origin,Function<void(Web::CSS::CSSStyleSheet&)> const& callback) {
    if(owner.ptr()!=&document)return;
    if(origin==Web::CSS::CascadeOrigin::UserAgent){if(ua_sheet && !ua_sheet->disabled())callback(*ua_sheet);return;}
    if(origin!=Web::CSS::CascadeOrigin::Author)return;
    if(sheet && !sheet->disabled())callback(*sheet);
    if(document.style_sheets().length()>NativeResourceLimits::document_stylesheets){NativePage::fail("Too many stylesheets for this browser profile");return;}
    document.for_each_active_css_style_sheet([&](auto& entry) {
        if (!entry.disabled() && entry.media()->evaluate(document))
            callback(entry);
    });
}
void install(Web::DOM::Document& document,StringView css) {
    select_document(document);
    if(!NativeResourceLimits::admits_linked_bytes(css.length())){NativePage::fail("Stylesheet exceeds the native page limit");css=""sv;}
    if(NativeGrid::contains_oversized_repeat(css.characters_without_null_termination(),css.length())){
        NativePage::fail("Grid track count exceeds the native limit");
        sheet=nullptr;document.set_needs_style_update(true);return;
    }
    sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(document),css,{});
    if(!NativeCSSLimits::admits_rules(0,sheet->rules().length())){NativePage::fail("Too many CSS rules for this browser profile");sheet=nullptr;}
    document.set_needs_style_update(true);
}
void install_ua(Web::DOM::Document& document,StringView css) {
    VERIFY(css.length()<=4096);select_document(document);
#ifdef LADYBIRD_NATIVE_DIALOGS
    // Keep these UA rules in the same cascade as the existing native
    // stylesheet so author CSS can style the dialog and its backdrop.
    auto with_dialogs = MUST(String::formatted("{}{}", css,
        "dialog{display:none;position:absolute;left:0;right:0;width:fit-content;height:fit-content;"
        "margin:auto;padding:1em;border:solid;background-color:white;color:black;}"
        "dialog[open]{display:block;}"
        "dialog:modal{position:fixed;top:0;bottom:0;overflow:auto;"
        "max-width:calc(100% - 6px - 2em);max-height:calc(100% - 6px - 2em);}"
        "dialog::backdrop{background-color:rgba(0,0,0,.25);}"sv));
    css = with_dialogs;
#endif
    ua_sheet=Web::parse_css_stylesheet(Web::CSS::Parser::ParsingParams(document),css,{});
    VERIFY(ua_sheet->rules().length()<=32);document.set_needs_style_update(true);
}
// The document and its active sheets keep rules alive for one synchronous
// flush. Never reuse an index across script, media changes or navigation.
struct FlushIndex {
    Web::DOM::Document& document;
    Web::CSS::RuleCache rules;
    size_t selectors { 0 };
    bool usable { true };
    bool local_dependencies { true };
};
static FlushIndex* current_index;

template<typename Visitor>
static void visit_rules(Web::DOM::Document& document, Web::CSS::CascadeOrigin origin,
    Web::DOM::ShadowRoot* shadow_root, Visitor visit)
{
    using namespace Web;
    size_t sheet_index=0;
    auto rule_limit = document.url().scheme() == "https"sv
        ? NativeCSSLimits::html_document_rule_visits
        : NativeCSSLimits::author_rule_visits;
    auto collect_matching_rules=[&](auto&& self,CSS::CSSRuleList& rules,CSS::CSSStyleSheet& selected,size_t& rule_index,size_t& visited,size_t limit,unsigned media_depth)->void {
        for(size_t i=0;i<rules.length();++i) {
            if(!NativeCSSLimits::admits_rules(visited,1,limit)){NativePage::fail("Too many CSS rules for this browser profile");return;}
            ++visited;
            auto current_rule_index=rule_index++;
            auto* raw=rules.item(i);
            if(is<CSS::CSSMediaRule>(*raw)) {
                if(media_depth>=max_media_depth){NativePage::fail("CSS media-rule nesting exceeds the native limit");return;}
                auto& media_rule=as<CSS::CSSMediaRule>(*raw);
                if(media_rule.evaluate(document))self(self,media_rule.css_rules(),selected,rule_index,visited,limit,media_depth+1);
                if(NativePage::failure)return;
                continue;
            }
            if(!is<CSS::CSSStyleRule>(*raw))continue;
            auto& rule=as<CSS::CSSStyleRule>(*raw);
            visit(selected, rule, sheet_index, current_rule_index);
        }
    };
    size_t visited=0;
    size_t linked_visited=0;
    Function<void(CSS::CSSStyleSheet&)> collect_sheet = [&](CSS::CSSStyleSheet& selected) {
        size_t rule_index=0;
        auto location = selected.location();
        if (origin == CSS::CascadeOrigin::Author && location.has_value() && location->scheme() == "https"sv)
            collect_matching_rules(collect_matching_rules,selected.rules(),selected,rule_index,linked_visited,NativeCSSLimits::https_stylesheet_rule_visits,0);
        else
            collect_matching_rules(collect_matching_rules,selected.rules(),selected,rule_index,visited,rule_limit,0);
        ++sheet_index;
    };
    if (origin != CSS::CascadeOrigin::Author || !shadow_root || shadow_root->uses_document_style_sheets())
        for_each_sheet(document, origin, collect_sheet);
    if (origin == CSS::CascadeOrigin::Author && shadow_root) {
        shadow_root->for_each_active_css_style_sheet([&](auto& selected) {
            if (selected.media()->evaluate(document))
                collect_sheet(selected);
        });
    }
}

static void build_index(FlushIndex& index)
{
    using namespace Web;
    // Class matching in quirks mode is case-insensitive. The upstream class
    // buckets use exact keys, so keep the direct matcher for these pages.
    if (index.document.in_quirks_mode()) {
        index.usable = false;
        return;
    }
    visit_rules(index.document, CSS::CascadeOrigin::Author, nullptr,
        [&](CSS::CSSStyleSheet& selected, CSS::CSSStyleRule& rule, size_t sheet_index, size_t rule_index) {
            for (auto const& selector : rule.selectors()) {
                // A single comma-separated rule can contain many selectors.
                // Bound additional storage independently of the rule budget.
                if (!index.usable || index.selectors >= 8192) {
                    index.usable = false;
                    return;
                }
                ++index.selectors;
                for (auto const& compound : selector->compound_selectors()) {
                    if (compound.combinator != CSS::Selector::Combinator::None)
                        index.local_dependencies = false;
                    for (auto const& simple : compound.simple_selectors) {
                        if (simple.type == CSS::Selector::SimpleSelector::Type::PseudoClass
                            || simple.type == CSS::Selector::SimpleSelector::Type::PseudoElement)
                            index.local_dependencies = false;
                    }
                }
                index.rules.add_rule({ .rule = &rule, .sheet = &selected, .selector = *selector,
                    .style_sheet_index = sheet_index, .rule_index = rule_index,
                    .specificity = selector->specificity(), .cascade_origin = CSS::CascadeOrigin::Author }, {}, false);
            }
        });
}

Vector<Web::CSS::MatchingRule> matching(Web::DOM::AbstractElement element, Web::CSS::CascadeOrigin origin)
{
    using namespace Web;
    Vector<CSS::MatchingRule> matches;
    auto& document = element.element().document();
    auto* shadow_root = as_if<DOM::ShadowRoot>(element.element().root());
    if (origin == CSS::CascadeOrigin::Author && current_index && current_index->usable
        && &current_index->document == &document && !shadow_root) {
        // A selector list may hit several buckets. Apply its declaration once
        // at the highest matching specificity, then restore cascade order.
        HashMap<u64, CSS::MatchingRule const*> winners;
        current_index->rules.for_each_matching_rules(element, [&](auto const& candidates) {
            for (auto const& candidate : candidates) {
                // The same sheet may occur at multiple positions.
                u64 position = (static_cast<u64>(candidate.style_sheet_index) << 32) | candidate.rule_index;
                SelectorEngine::MatchContext context;
                context.style_sheet_for_rule = candidate.sheet;
                if (!SelectorEngine::matches(candidate.selector, element, nullptr, context))
                    continue;
                auto& best = winners.ensure(position);
                if (!best || best->specificity < candidate.specificity)
                    best = &candidate;
            }
            return IterationDecision::Continue;
        });
        for (auto const& winner : winners)
            matches.append(*winner.value);
    } else {
        visit_rules(document, origin, shadow_root, [&](CSS::CSSStyleSheet& selected,
            CSS::CSSStyleRule& rule, size_t sheet_index, size_t rule_index) {
            CSS::Selector const* best = nullptr;
            for (auto const& selector : rule.selectors()) {
                SelectorEngine::MatchContext context;
                context.style_sheet_for_rule = &selected;
                if (SelectorEngine::matches(*selector, element, nullptr, context)
                    && (!best || selector->specificity() > best->specificity()))
                    best = selector.ptr();
            }
            if (best)
                matches.append(CSS::MatchingRule { .rule = &rule, .sheet = &selected, .selector = *best,
                    .style_sheet_index = sheet_index, .rule_index = rule_index,
                    .specificity = best->specificity(), .cascade_origin = origin });
        });
    }
    Vector<size_t> order;for(size_t i=0;i<matches.size();++i)order.append(i);
    quick_sort(order,[&](auto a,auto b){return matches[a].specificity==matches[b].specificity ? (matches[a].style_sheet_index==matches[b].style_sheet_index ? matches[a].rule_index<matches[b].rule_index : matches[a].style_sheet_index<matches[b].style_sheet_index) : matches[a].specificity<matches[b].specificity;});
    Vector<CSS::MatchingRule> sorted;
    for(auto index:order)sorted.append(move(matches[index]));
    return sorted;
}
void flush(Web::DOM::Document& document) {
    using namespace Web;
    if(owner.ptr()!=&document)return;
    printf("NATIVE-CSS|FLUSH-ENTER|version=%llu|needs=%u|child=%u|sheets=%zu\n",static_cast<unsigned long long>(document.dom_tree_version()),document.needs_style_update()?1u:0u,document.child_needs_style_update()?1u:0u,document.style_sheets().length());
    bool needs_style_update=document.needs_full_style_update() || document.needs_style_update() || document.child_needs_style_update();
    bool dom_tree_changed=last_style_dom_tree_version!=document.dom_tree_version();
    auto current_attribute_fingerprint=attribute_fingerprint(document);
    printf("NATIVE-CSS|FINGERPRINT-DONE|within=%u\n",current_attribute_fingerprint.within_limits?1u:0u);
    if (!current_attribute_fingerprint.within_limits) {
        NativePage::fail("DOM exceeds the native style fingerprint limit");
        return;
    }
    bool attributes_changed=last_style_attribute_fingerprint!=current_attribute_fingerprint.value;
    if(!needs_style_update && !dom_tree_changed && !attributes_changed) {
        // Upstream layout can request a targeted style update when it finds
        // an element whose computed style is missing, even if no dirty bit is
        // set (for example, after parsing a subtree hidden by display:none).
        // The native profile handles that request through this document-wide
        // flush, so include missing styles in the no-op decision.
        bool missing_computed_properties=false;
        document.for_each_in_inclusive_subtree_of_type<DOM::Element>([&](auto& element){
            // Mutations can leave only the element dirty in this constrained
            // profile, without propagating a document-level dirty bit. Keep
            // the full-tree fallback active for those updates as well.
            if(!element.computed_properties() || element.needs_style_update() || element.child_needs_style_update()) {
                missing_computed_properties=true;
                return TraversalDecision::Break;
            }
            return TraversalDecision::Continue;
        });
        if(!missing_computed_properties)return;
    }
    if(NativePage::failure)return;
    FlushIndex index { document };
    build_index(index);
    if (NativePage::failure)
        return;
    TemporaryChange active_index { current_index, &index };
    // Node::set_needs_style_update propagates child dirtiness up to the
    // document. Limit purely local state changes to the dirty subtrees.
    // Structural, sheet, attribute and relational changes keep the full pass.
    bool incremental = index.usable && index.local_dependencies
        && !current_attribute_fingerprint.has_shadow_tree && !current_attribute_fingerprint.missing_style
        && !dom_tree_changed && !attributes_changed && document.child_needs_style_update()
        && !document.needs_full_style_update() && !document.needs_style_update()
        && !document.entire_subtree_needs_style_update();
    document.style_computer().reset_has_result_cache();
    document.style_computer().reset_ancestor_filter();
    // A local state change on an existing leaf can use TreeBuilder's
    // replacement path. Never downgrade a pending structural invalidation.
    bool local_layout = incremental && document.navigable() && document.unsafe_layout_node()
        && !document.needs_full_layout_tree_update() && !document.needs_layout_tree_update()
        && !document.child_needs_layout_tree_update();
    if (document.navigable() && !local_layout)
        document.set_needs_full_layout_tree_update(true);
    unsigned count=0;
    unsigned reused=0;
    document.for_each_shadow_including_inclusive_descendant([&](DOM::Node& node){
        if (!node.is_element())
            return TraversalDecision::Continue;
        auto& element = static_cast<DOM::Element&>(node);
        if(++count>PageLimits::nodes){NativePage::fail("Too many styled elements");return TraversalDecision::Break;}
        if (incremental) {
            auto parent = element.parent_element();
            if (parent && parent->entire_subtree_needs_style_update())
                element.set_entire_subtree_needs_style_update(true);
            if (!element.needs_style_update() && !element.entire_subtree_needs_style_update()) {
                ++reused;
                return TraversalDecision::Continue;
            }
            // Inherited properties can change anywhere below this element.
            element.set_entire_subtree_needs_style_update(true);
        }
        if(auto inline_css=element.attribute("style"_fly_string);inline_css.has_value()){
            auto view=inline_css->bytes_as_string_view();
            auto oversized_grid_repeat=NativeGrid::contains_oversized_repeat(view.characters_without_null_termination(),view.length());
            if(view.contains("repeat("sv))printf("SITE|GRID|inline-scan|length=%zu|oversized=%u\n",view.length(),oversized_grid_repeat?1:0);
            if(oversized_grid_repeat){
                NativePage::fail("Grid track count exceeds the native limit");
                return TraversalDecision::Break;
            }
        }
        auto abstract_element=DOM::AbstractElement{element,{}};
        auto style=document.style_computer().compute_style_with_seeded_ancestors(abstract_element);
        if(NativePage::failure)return TraversalDecision::Break;
        auto display=style->display();
        if(!display.is_none() && !display.is_contents() && !display.is_flow_inside() && !display.is_flow_root_inside()){printf("SITE|UNSUPPORTED-DISPLAY|%s\n",display.to_string().to_byte_string().characters());NativePage::fail("This CSS display mode is not supported yet");return TraversalDecision::Break;}
        if (local_layout) {
            auto previous = element.computed_properties();
            // Preserve insertion order and anonymous wrappers. Propagation
            // through an anonymous parent is handled by DOM::Node.
            if (element.is_html_element() && !element.has_children() && element.unsafe_layout_node()
                && !element.rendered_in_top_layer() && previous && previous->display() == display
                && !display.is_none() && !display.is_contents() && !display.is_internal()) {
                element.set_needs_layout_tree_update(true, DOM::SetNeedsLayoutTreeUpdateReason::StyleChange);
            } else {
                local_layout = false;
                document.set_needs_full_layout_tree_update(true);
            }
        }
        element.set_computed_properties({},style);
        element.set_needs_style_update(false);
        element.set_child_needs_style_update(false);
        return TraversalDecision::Continue;
    });
    document.for_each_shadow_including_inclusive_descendant([](DOM::Node& node){
        node.set_needs_style_update(false);node.set_child_needs_style_update(false);
        node.set_entire_subtree_needs_style_update(false);
        return TraversalDecision::Continue;
    });
    document.set_needs_full_style_update(false);
    last_style_dom_tree_version=document.dom_tree_version();
    last_style_attribute_fingerprint=current_attribute_fingerprint.value;
    printf("NATIVE-CSS|INDEX|selectors=%zu|active=%u|reused=%u\n", index.selectors, index.usable ? 1u : 0u, reused);
    printf("NATIVE-CSS|FLUSH-RETURN|count=%u|failed=%u\n",count,NativePage::failure?1u:0u);
}
}
