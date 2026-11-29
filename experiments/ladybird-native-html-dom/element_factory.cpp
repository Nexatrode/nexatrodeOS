/* SPDX-License-Identifier: BSD-2-Clause */
// Native inert profile: genuine DOM::Element instances in the HTML namespace,
// without HTML-specific loading, control, custom-element or rendering behavior.
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/ElementFactory.h>
#include <LibWeb/DOM/QualifiedName.h>
#include <LibWeb/Namespace.h>
#include <LibWeb/WebIDL/DOMException.h>
#include <stdio.h>
namespace Web::DOM {
WebIDL::ExceptionOr<GC::Ref<Element>> create_element(Document& document,FlyString local,Optional<FlyString> ns,Optional<FlyString> prefix,Optional<String> is,bool,Variant<GC::Ptr<HTML::CustomElementRegistry>,Default> registry) {
    if(ns!=Namespace::HTML || prefix.has_value() || is.has_value() || local.to_string().contains('-') || (registry.has<GC::Ptr<HTML::CustomElementRegistry>>() && registry.get<GC::Ptr<HTML::CustomElementRegistry>>()))
        return WebIDL::NotSupportedError::create(document.realm(),"Unprovided namespace or custom element"_utf16);
    return document.realm().create<Element>(document,QualifiedName(local,{},ns));
}
}
