/* SPDX-License-Identifier: BSD-2-Clause */
// Explicit service backends for the inert DOM fixture, not undefined-symbol
// fallbacks. These paths maintain dirtiness but cannot compute/render styles.
#include <LibWeb/CSS/Invalidation/NodeInvalidator.h>
#include <LibWeb/CSS/Invalidation/AttributeInvalidator.h>
#include <LibWeb/CSS/Invalidation/ElementStateInvalidator.h>
#include <LibWeb/CSS/Invalidation/SlotInvalidator.h>
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/Text.h>
#include <LibWeb/DOM/Slottable.h>
#include <LibWeb/HTML/Scripting/Environments.h>
#include <LibWeb/TrustedTypes/TrustedTypePolicy.h>
#include <LibWeb/WebIDL/DOMException.h>
#include <stdio.h>
namespace Web::CSS::Invalidation {
static void dirty(DOM::Node& node){VERIFY(!node.document().browsing_context());node.set_needs_style_update(true);}
void invalidate_node_style(DOM::Node& node,DOM::StyleInvalidationReason){dirty(node);}
void invalidate_style_after_attribute_change(DOM::Element& element,FlyString const&,Optional<String> const&,Optional<String> const&){dirty(element);}
void invalidate_style_after_active_state_change(DOM::Element& element){dirty(element);}
void invalidate_style_after_slottable_assignment_change(DOM::Slottable const&){printf("LIBWEB|DENY|headless-slots\n");VERIFY_NOT_REACHED();}
}
namespace Web::Bindings {
void invoke_custom_element_reactions(Vector<GC::Weak<DOM::Element>>& queue){if(queue.is_empty())return;printf("LIBWEB|DENY|custom-element-reactions-unprovided\n");VERIFY_NOT_REACHED();}
void queue_mutation_observer_microtask(){printf("LIBWEB|DENY|mutation-observers-unprovided\n");VERIFY_NOT_REACHED();}
}
namespace Web::TrustedTypes {
WebIDL::ExceptionOr<Utf16String> get_trusted_types_compliant_attribute_value(FlyString const& name,Optional<Utf16String> ns,DOM::Element const& element,Variant<GC::Ref<TrustedHTML>,GC::Ref<TrustedScript>,GC::Ref<TrustedScriptURL>,Utf16String> const& value){
    VERIFY(!element.document().browsing_context());
    auto text=name.to_string();
    if(ns.has_value() || name=="style"sv || text.bytes_as_string_view().starts_with("on"sv) || !value.has<Utf16String>())
        return WebIDL::NotSupportedError::create(element.realm(),"Unprovided attribute sink"_utf16);
    return value.get<Utf16String>();
}
}
