/* SPDX-License-Identifier: BSD-2-Clause */
// Explicit service backends for the inert DOM fixture, not undefined-symbol
// fallbacks. These paths maintain dirtiness but cannot compute/render styles.
#include <LibWeb/CSS/Invalidation/NodeInvalidator.h>
#include <LibWeb/CSS/Invalidation/AttributeInvalidator.h>
#include <LibWeb/CSS/Invalidation/ElementStateInvalidator.h>
#include <LibWeb/CSS/Invalidation/SlotInvalidator.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#include <LibWeb/HTML/FormAssociatedElement.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/Text.h>
#include <LibWeb/DOM/Slottable.h>
#include <LibWeb/HTML/CustomElements/CustomElementDefinition.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/TrustedTypes/TrustedTypePolicy.h>
#include <LibWeb/WebIDL/AbstractOperations.h>
#include <LibWeb/WebIDL/DOMException.h>
#include <stdio.h>
namespace Web::CSS::Invalidation {
static void dirty(DOM::Node& node){node.set_needs_style_update(true);}
void invalidate_node_style(DOM::Node& node,DOM::StyleInvalidationReason){dirty(node);}
void invalidate_style_after_attribute_change(DOM::Element& element,FlyString const&,Optional<String> const&,Optional<String> const&){dirty(element);}
void invalidate_style_after_active_state_change(DOM::Element& element){dirty(element);}
void invalidate_style_after_slottable_assignment_change(DOM::Slottable const&){printf("LIBWEB|DENY|headless-slots\n");VERIFY_NOT_REACHED();}
void invalidate_style_after_custom_element_state_change(DOM::Element& element){dirty(element);}
}
namespace Web::Bindings {
void invoke_custom_element_reactions(Vector<GC::Weak<DOM::Element>>& element_queue)
{
    // Keep the headless service aligned with upstream's custom-elements
    // reaction algorithm: upgrades and lifecycle callbacks are both delivered
    // in queue order, and callback exceptions are reported to their realm.
    while (!element_queue.is_empty()) {
        auto element = element_queue.take_first();
        if (!element)
            continue;
        auto* reactions = element->custom_element_reaction_queue();
        if (!reactions)
            continue;
        while (!reactions->is_empty()) {
            auto reaction = reactions->take_first();
            reaction.visit(
                [&](DOM::CustomElementUpgradeReaction const& upgrade) {
                    auto result = element->upgrade_element(*upgrade.custom_element_definition);
                    if (result.is_error()) {
                        // This bounded realm has no Window error-reporting
                        // surface. Preserve the failed upgrade state and emit
                        // a diagnostic instead of crossing into an absent API.
                        element->set_custom_element_state(DOM::CustomElementState::Failed);
                        printf("LIBWEB|ERROR|custom-element-upgrade\n");
                    }
                },
                [&](DOM::CustomElementCallbackReaction& callback) {
                    (void)WebIDL::invoke_callback(*callback.callback, element.ptr(), WebIDL::ExceptionBehavior::Report, callback.arguments);
                });
        }
    }
}
void queue_mutation_observer_microtask(){printf("LIBWEB|DENY|mutation-observers-unprovided\n");VERIFY_NOT_REACHED();}
}
namespace Web::HTML {
void HTMLFormElement::add_associated_element(Badge<FormAssociatedElement>, HTMLElement& element)
{
    m_associated_elements.append(element);
}
void HTMLFormElement::remove_associated_element(Badge<FormAssociatedElement>, HTMLElement& element)
{
    m_associated_elements.remove_first_matching([&](auto& entry) { return entry.ptr() == &element; });
    m_past_names_map.remove_all_matching([&](auto&, auto const& entry) { return entry.node == &element; });
}
}
namespace Web::TrustedTypes {
WebIDL::ExceptionOr<Utf16String> get_trusted_types_compliant_attribute_value(FlyString const& name,Optional<Utf16String> ns,DOM::Element const& element,Variant<GC::Ref<TrustedHTML>,GC::Ref<TrustedScript>,GC::Ref<TrustedScriptURL>,Utf16String> const& value){

    auto text=name.to_string();
    // Namespaced attributes such as xml:lang are not Trusted Types sinks. Keep
    // rejecting the HTML/CSS/script sink cases until the headless fixture has
    // a complete trusted-types sink table.
    if(name=="style"sv || text.bytes_as_string_view().starts_with("on"sv) || !value.has<Utf16String>())
        return WebIDL::NotSupportedError::create(element.realm(),"Unprovided attribute sink"_utf16);
    return value.get<Utf16String>();
}
}
