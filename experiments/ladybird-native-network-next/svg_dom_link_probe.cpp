/* SPDX-License-Identifier: BSD-2-Clause */
// Link-only dependency probe; never invoked by the browser.
#include <LibWeb/DOM/Document.h>
#include <LibWeb/DOM/QualifiedName.h>
#include <LibWeb/Namespace.h>
#include <LibWeb/SVG/SVGPathElement.h>
#include <LibWeb/SVG/SVGSVGElement.h>
extern "C" void native_svg_dom_link_probe(Web::DOM::Document& document){
 auto root=document.realm().create<Web::SVG::SVGSVGElement>(document,Web::DOM::QualifiedName("svg"_fly_string,{},Web::Namespace::SVG));
 auto path=document.realm().create<Web::SVG::SVGPathElement>(document,Web::DOM::QualifiedName("path"_fly_string,{},Web::Namespace::SVG));
 (void)root;(void)path;
}
