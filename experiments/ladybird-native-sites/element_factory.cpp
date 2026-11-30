#include <LibWeb/HTML/HTMLImageElement.h>
#include <LibWeb/HTML/HTMLScriptElement.h>
#include <LibWeb/HTML/HTMLLinkElement.h>
#include <LibWeb/HTML/HTMLFormElement.h>
#include <LibWeb/HTML/HTMLButtonElement.h>
#include <LibWeb/HTML/HTMLInputElement.h>
#include <LibWeb/HTML/HTMLAnchorElement.h>
/* SPDX-License-Identifier: BSD-2-Clause */
// Native inert profile: genuine DOM::Element instances in the HTML namespace,
// without HTML-specific loading, control, custom-element or rendering behavior.
#include <LibWeb/DOM/Document.h>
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
WebIDL::ExceptionOr<GC::Ref<Element>> create_element(Document& document,FlyString local,Optional<FlyString> ns,Optional<FlyString> prefix,Optional<String> is,bool,Variant<GC::Ptr<HTML::CustomElementRegistry>,Default> registry) {
    if(ns!=Namespace::HTML || prefix.has_value() || is.has_value() || local.to_string().contains('-') || (registry.has<GC::Ptr<HTML::CustomElementRegistry>>() && registry.get<GC::Ptr<HTML::CustomElementRegistry>>()))
        return WebIDL::NotSupportedError::create(document.realm(),"Unprovided namespace or custom element"_utf16);
    auto name=QualifiedName(local,{},ns);
    if(NativeLayout::real_elements_enabled()) {
        if(local=="img"sv)return document.realm().create<HTML::HTMLImageElement>(document,move(name));
        if(local=="script"sv)return document.realm().create<HTML::HTMLScriptElement>(document,move(name));
        if(local=="link"sv)return document.realm().create<HTML::HTMLLinkElement>(document,move(name));
        if(local=="form"sv)return document.realm().create<HTML::HTMLFormElement>(document,move(name));
        if(local=="button"sv)return document.realm().create<HTML::HTMLButtonElement>(document,move(name));
        if(local=="input"sv)return document.realm().create<HTML::HTMLInputElement>(document,move(name));
        if(local=="a"sv)return document.realm().create<HTML::HTMLAnchorElement>(document,move(name));
        if(local=="html"sv)return document.realm().create<HTML::HTMLHtmlElement>(document,move(name));
        if(local=="head"sv)return document.realm().create<HTML::HTMLHeadElement>(document,move(name));
        if(local=="body"sv)return document.realm().create<HTML::HTMLBodyElement>(document,move(name));
        if(local=="div"sv)return document.realm().create<HTML::HTMLDivElement>(document,move(name));
        if(local=="p"sv)return document.realm().create<HTML::HTMLParagraphElement>(document,move(name));
        if(local=="span"sv)return document.realm().create<HTML::HTMLSpanElement>(document,move(name));
        if(local=="h1"sv || local=="h2"sv || local=="h3"sv || local=="h4"sv || local=="h5"sv || local=="h6"sv)return document.realm().create<HTML::HTMLHeadingElement>(document,move(name));
        if(local!="title"sv && local!="style"sv)
            return document.realm().create<HTML::HTMLSpanElement>(document,move(name));
    }
    return document.realm().create<Element>(document,move(name));
}
}
