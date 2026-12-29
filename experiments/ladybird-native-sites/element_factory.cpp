#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/HTMLPictureElement.h>
#include <LibWeb/HTML/HTMLSourceElement.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/HTMLLinkElement.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#ifdef LADYBIRD_NATIVE_DIALOGS
#include <LibWeb/HTML/HTMLDialogElement.h>
#endif
#include <LibWeb/HTML/HTMLButtonElement.h>
#include <LibWeb/HTML/HTMLInputElement.h>
#include <LibWeb/HTML/HTMLTextAreaElement.h>
#include <LibWeb/HTML/HTMLSelectElement.h>
#include <LibWeb/HTML/HTMLOptionElement.h>
#include <LibWeb/HTML/HTMLOptGroupElement.h>
#include <LibWeb/HTML/HTMLAnchorElement.h>
#include <LibWeb/HTML/HTMLTemplateElement.h>
#include <LibWeb/HTML/HTMLStyleElement.h>
#include <LibWeb/HTML/CustomElements/CustomElementDefinition.h>
#include <LibWeb/HTML/CustomElements/CustomElementName.h>
#include <LibWeb/HTML/CustomElements/CustomElementRegistry.h>
#include <LibWeb/HTML/HTMLElement.h>
#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>
#include <LibWeb/HTML/WindowOrWorkerGlobalScope.h>
#include <LibWeb/SVG/SVGElement.h>
#include <LibWeb/SVG/SVGSVGElement.h>
#include <LibWeb/SVG/SVGPathElement.h>
#include <LibWeb/SVG/SVGDefsElement.h>
#include <LibWeb/SVG/SVGGradientElement.h>
#include <LibWeb/SVG/SVGLinearGradientElement.h>
#include <LibWeb/SVG/SVGStopElement.h>
/* SPDX-License-Identifier: BSD-2-Clause */
// Native inert profile: genuine DOM::Element instances in the HTML namespace,
// without HTML-specific loading, control, custom-element or rendering behavior.
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/Element.h>
#include <LibWeb/DOM/ElementFactory.h>
#include <LibWeb/DOM/QualifiedName.h>
#include <LibWeb/Namespace.h>
#include <LibWeb/WebIDL/DOMException.h>
#include "layout_host.h"
#include <LibWeb/HTML/HTMLHtmlElement.h>
#include <LibWeb/HTML/HTMLHeadElement.h>
#include <LibWeb/HTML/HTMLBodyElement.h>
#include <LibWeb/HTML/HTMLDivElement.h>
#include <LibWeb/HTML/HTMLParagraphElement.h>
#include <LibWeb/HTML/HTMLSpanElement.h>
#include <LibWeb/HTML/HTMLHeadingElement.h>
#include <stdio.h>
namespace Web::DOM {
WebIDL::ExceptionOr<GC::Ref<Element>> create_element(Document& document,FlyString local,Optional<FlyString> ns,Optional<FlyString> prefix,Optional<String> is,bool synchronous_custom_elements,Variant<GC::Ptr<HTML::CustomElementRegistry>,Default> initial_registry) {
    // The upstream create-element algorithm passes the document's default
    // custom-element registry even when the requested built-in is ordinary.
    // Registry presence alone is not a custom-element request; the custom
    // definition lookup and upgrade steps have already run upstream.
    if(!is_valid_element_local_name(local))
        return WebIDL::InvalidCharacterError::create(document.realm(),"Invalid character in tag name."_utf16);
    if(is.has_value())
        return WebIDL::NotSupportedError::create(document.realm(),"Unprovided namespace or custom element"_utf16);
    auto name=QualifiedName(local,prefix,ns);
    // Autonomous custom elements need the upstream HTMLElement base and
    // registry state so CustomElementRegistry::define can upgrade parser
    // created elements and document.createElement can construct registered
    // elements synchronously. Customized built-ins stay outside this profile.
    if(ns==Namespace::HTML && HTML::is_valid_custom_element_name(local.to_string())) {
        GC::Ptr<HTML::CustomElementRegistry> registry=initial_registry.visit(
            [&document](Default const&) { return HTML::look_up_a_custom_element_registry(document); },
            [&document](GC::Ptr<HTML::CustomElementRegistry> pointer) { return pointer ? pointer : HTML::look_up_a_custom_element_registry(document); });
        auto definition=HTML::look_up_a_custom_element_definition(registry,ns,local,is);
        auto element=document.realm().create<HTML::HTMLElement>(document,move(name));
        element->set_custom_element_registry(registry);
        element->set_custom_element_state(DOM::CustomElementState::Undefined);
        element->set_is_value(is);
        if(definition) {
            if(synchronous_custom_elements) {
                auto upgrade_result=element->upgrade_element(*definition);
                if(upgrade_result.is_throw_completion()) {
                    auto& global=as<HTML::WindowOrWorkerGlobalScopeMixin>(HTML::relevant_global_object(definition->constructor().callback));
                    global.report_an_exception(upgrade_result.error_value());
                    element->set_custom_element_state(DOM::CustomElementState::Failed);
                }
            } else {
                element->enqueue_a_custom_element_upgrade_reaction(*definition);
            }
        }
        return GC::Ref<Element>{*element};
    }
    // Build genuine nodes for the supported SVG painting chain. Returning
    // generic Element objects here preserves namespace strings but prevents
    // SVGGeometryElement from creating geometry boxes and path paintables.
    if(ns==Namespace::SVG) {
        if(local=="svg"sv)return document.realm().create<SVG::SVGSVGElement>(document,move(name));
        if(local=="path"sv)return document.realm().create<SVG::SVGPathElement>(document,move(name));
        if(local=="defs"sv)return document.realm().create<SVG::SVGDefsElement>(document,move(name));
        if(local=="linearGradient"sv)return document.realm().create<SVG::SVGLinearGradientElement>(document,move(name));
        if(local=="stop"sv)return document.realm().create<SVG::SVGStopElement>(document,move(name));
        return document.realm().create<SVG::SVGElement>(document,move(name));
    }
    // The HTML parser stores template children in HTMLTemplateElement's real
    // inert DocumentFragment rather than in the visible DOM child list.
    if(ns==Namespace::HTML && local=="template"sv)
        return document.realm().create<HTML::HTMLTemplateElement>(document,move(name));
    if(ns==Namespace::HTML && local=="style"sv)
        return document.realm().create<HTML::HTMLStyleElement>(document,move(name));
    // The upstream HTML parser configures parser-created links and scripts
    // before the layout host enables the broader interactive-element profile.
    // These two elements must retain their actual Ladybird classes even on
    // the first parse of a fresh browser realm, or upstream's checked parser
    // cast aborts during startup and its stylesheet/script hooks never run.
    if(ns==Namespace::HTML && local=="link"sv)
        return document.realm().create<HTML::HTMLLinkElement>(document,move(name));
    if(ns==Namespace::HTML && local=="script"sv)
        return document.realm().create<HTML::HTMLScriptElement>(document,move(name));
    // Parser callbacks and the first layout pass may run before the display
    // profile is enabled. Keep core upstream element classes from the first
    // parse so links, images, forms, and navigation work in fresh realms.
    if(ns==Namespace::HTML && local=="img"sv)return document.realm().create<HTML::HTMLImageElement>(document,move(name));
    if(ns==Namespace::HTML && local=="picture"sv)return document.realm().create<HTML::HTMLPictureElement>(document,move(name));
    if(ns==Namespace::HTML && local=="source"sv)return document.realm().create<HTML::HTMLSourceElement>(document,move(name));
    if(ns==Namespace::HTML && local=="form"sv)return document.realm().create<HTML::HTMLFormElement>(document,move(name));
#ifdef LADYBIRD_NATIVE_DIALOGS
    if(ns==Namespace::HTML && local=="dialog"sv)
        return document.realm().create<HTML::HTMLDialogElement>(document,move(name));
#endif
    if(ns==Namespace::HTML && local=="button"sv)return document.realm().create<HTML::HTMLButtonElement>(document,move(name));
    if(ns==Namespace::HTML && local=="input"sv)return document.realm().create<HTML::HTMLInputElement>(document,move(name));
    if(ns==Namespace::HTML && local=="textarea"sv)return document.realm().create<HTML::HTMLTextAreaElement>(document,move(name));
    if(ns==Namespace::HTML && local=="a"sv)return document.realm().create<HTML::HTMLAnchorElement>(document,move(name));
    if(ns==Namespace::HTML && local=="html"sv)return document.realm().create<HTML::HTMLHtmlElement>(document,move(name));
    if(ns==Namespace::HTML && local=="head"sv)return document.realm().create<HTML::HTMLHeadElement>(document,move(name));
    if(ns==Namespace::HTML && local=="body"sv)return document.realm().create<HTML::HTMLBodyElement>(document,move(name));
    if(ns==Namespace::HTML && local=="div"sv)return document.realm().create<HTML::HTMLDivElement>(document,move(name));
    if(ns==Namespace::HTML && local=="p"sv)return document.realm().create<HTML::HTMLParagraphElement>(document,move(name));
    if(ns==Namespace::HTML && local=="span"sv)return document.realm().create<HTML::HTMLSpanElement>(document,move(name));
    if(ns==Namespace::HTML && (local=="h1"sv || local=="h2"sv || local=="h3"sv || local=="h4"sv || local=="h5"sv || local=="h6"sv))return document.realm().create<HTML::HTMLHeadingElement>(document,move(name));
    // Select controls need to exist as their upstream DOM types during the
    // initial parse. The layout host enables the broader native-element
    // profile only after parsing, so keeping these behind that switch leaves
    // the parser-created controls as generic spans permanently.
    if(ns==Namespace::HTML && local=="select"sv)
        return document.realm().create<HTML::HTMLSelectElement>(document,move(name));
    if(ns==Namespace::HTML && local=="option"sv)
        return document.realm().create<HTML::HTMLOptionElement>(document,move(name));
    if(ns==Namespace::HTML && local=="optgroup"sv)
        return document.realm().create<HTML::HTMLOptGroupElement>(document,move(name));
    if(NativeLayout::real_elements_enabled()) {
        if(local=="form"sv)return document.realm().create<HTML::HTMLFormElement>(document,move(name));
        if(local=="button"sv)return document.realm().create<HTML::HTMLButtonElement>(document,move(name));
        if(local=="input"sv)return document.realm().create<HTML::HTMLInputElement>(document,move(name));
        if(local=="textarea"sv)return document.realm().create<HTML::HTMLTextAreaElement>(document,move(name));
        // Embedded plug-in/document loading is not part of this native profile;
        // leave <embed> on this profile's existing unknown-tag fallback.
        if(local!="title"sv && local!="style"sv)
            return document.realm().create<HTML::HTMLSpanElement>(document,move(name));
    }
    return document.realm().create<Element>(document,move(name));
}
}
