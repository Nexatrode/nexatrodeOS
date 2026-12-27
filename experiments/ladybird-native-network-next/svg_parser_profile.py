#!/usr/bin/env python3
"""Isolate SVG tree construction while keeping other unsupported HTML gated."""

OLD_CLASSIFIER = 'let unsupported=if matches!(tag,"svg"|"math"){1}else if tag=="template"{2}else if tag.contains(\'-\'){3}else{0};'
SVG_CLASSIFIER = 'let unsupported=if tag=="math"{1}else if tag=="template"{2}else if tag.contains(\'-\'){3}else{0};'
OLD_FACTORY_GUARD = 'if(ns!=Namespace::HTML || prefix.has_value() || is.has_value() || local.to_string().contains(\'-\') || (registry.has<GC::Ptr<HTML::CustomElementRegistry>>() && registry.get<GC::Ptr<HTML::CustomElementRegistry>>()))'
SVG_FACTORY_GUARD = 'if((ns!=Namespace::HTML && ns!=Namespace::SVG) || prefix.has_value() || is.has_value() || local.to_string().contains(\'-\') || (registry.has<GC::Ptr<HTML::CustomElementRegistry>>() && registry.get<GC::Ptr<HTML::CustomElementRegistry>>()))'
NAMESPACE_FACTORY_GUARD = 'if(is.has_value() || local.to_string().contains(\'-\') || (registry.has<GC::Ptr<HTML::CustomElementRegistry>>() && registry.get<GC::Ptr<HTML::CustomElementRegistry>>()))'
REGISTRY_INDEPENDENT_FACTORY_GUARD = 'if(is.has_value() || local.to_string().contains(\'-\'))'
OLD_ATTRIBUTE_GUARD = 'if(namespace_.has_value()){printf("LIBWEB|DENY|attribute-namespace-unported\\n");VERIFY_NOT_REACHED();}'
SVG_ATTRIBUTE_GUARD = 'if(namespace_.has_value())return;'


def classify_unsupported_tag(tag: str) -> int:
    if tag == 'math':
        return 1
    if tag == 'template':
        return 2
    if '-' in tag:
        return 3
    return 0


def adapt(source: str) -> str:
    if source.count(SVG_CLASSIFIER) == 1:
        return source
    assert source.count(OLD_CLASSIFIER) == 1, 'unexpected parser admission classifier'
    return source.replace(OLD_CLASSIFIER, SVG_CLASSIFIER)


def adapt_element_factory(source: str) -> str:
    if NAMESPACE_FACTORY_GUARD in source or REGISTRY_INDEPENDENT_FACTORY_GUARD in source:
        return source
    if SVG_FACTORY_GUARD in source:
        return source
    assert source.count(OLD_FACTORY_GUARD) == 1, 'unexpected native element factory guard'
    source = source.replace(OLD_FACTORY_GUARD, SVG_FACTORY_GUARD)
    marker = '    auto name=QualifiedName(local,{},ns);\n'
    assert source.count(marker) == 1, 'unexpected native element factory name construction'
    return source.replace(marker, marker + '    if(ns==Namespace::SVG)return document.realm().create<Element>(document,move(name));\n')


def adapt_namespaced_attribute_callback(source: str) -> str:
    if SVG_ATTRIBUTE_GUARD in source:
        return source
    assert source.count(OLD_ATTRIBUTE_GUARD) == 1, 'unexpected namespaced attribute callback guard'
    return source.replace(OLD_ATTRIBUTE_GUARD, SVG_ATTRIBUTE_GUARD)
