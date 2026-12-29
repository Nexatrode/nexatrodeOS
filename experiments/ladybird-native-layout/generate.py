#!/usr/bin/env python3
"""Generate an explicitly limited, headless WebIDL surface; never fabricate metadata."""
import json,re,subprocess
from prepare import ROOT,HERE,STAGE,sha
PROFILES={
 'HTML/HTMLElement':'', 'HTML/HTMLHtmlElement':'', 'HTML/HTMLHeadElement':'', 'HTML/HTMLBodyElement':'', 'HTML/HTMLDivElement':'', 'HTML/HTMLParagraphElement':'', 'HTML/HTMLSpanElement':'', 'HTML/HTMLHeadingElement':'',
 'CSS/CSSRule':'', 'CSS/CSSStyleRule':'', 'CSS/CSSGroupingRule':'', 'CSS/CSSNestedDeclarations':'', 'CSS/CSSStyleDeclaration':'', 'CSS/CSSStyleProperties':'',
 'Fullscreen/DocumentExtensions':'', 'Fullscreen/ElementExtensions':'',
 'DOM/Document':'[ImplementedAs=url_string] readonly attribute USVString URL; readonly attribute USVString documentURI; readonly attribute DOMString contentType; readonly attribute DOMString readyState; Element? getElementById(DOMString id); Element createElement(DOMString localName, optional DOMString options = ""); Text createTextNode(Utf16DOMString data); readonly attribute Element? documentElement;',
 'DOM/Node':'readonly attribute unsigned short nodeType; readonly attribute DOMString nodeName; readonly attribute boolean isConnected; boolean hasChildNodes(); readonly attribute Node? parentNode; readonly attribute Node? firstChild; readonly attribute Node? nextSibling; readonly attribute NodeList childNodes; attribute Utf16DOMString? textContent; Node appendChild(Node node); [ImplementedAs=pre_insert] Node insertBefore(Node node, Node? child); [ImplementedAs=pre_remove] Node removeChild(Node child);',
 'DOM/Element':'readonly attribute DOMString tagName; [Reflect] attribute DOMString id; [Reflect=class] attribute DOMString className; readonly attribute DOMTokenList classList; DOMString? getAttribute([FlyString] DOMString name); [ImplementedAs=set_attribute_for_bindings] undefined setAttribute(DOMString qualifiedName, Utf16DOMString value);',
 'Geometry/DOMRectReadOnly':'readonly attribute unrestricted double x; readonly attribute unrestricted double y; readonly attribute unrestricted double width; readonly attribute unrestricted double height; readonly attribute unrestricted double top; readonly attribute unrestricted double right; readonly attribute unrestricted double bottom; readonly attribute unrestricted double left;',
 'Geometry/DOMRect':'',
 'DOM/CharacterData':'attribute Utf16DOMString data; readonly attribute unsigned long length;',
 'DOM/Text':'', 'DOM/Comment':'', 'DOM/DocumentType':'readonly attribute DOMString name;', 'DOM/Attr':'', 'DOM/NamedNodeMap':'', 'DOM/DocumentFragment':'', 'DOM/MutationRecord':'',
 'DOM/EventTarget':'', 'CSS/FontFaceSet':'readonly attribute FontFaceSetLoadStatus status;',
 'Selection/Selection':'', 'CSS/CSSStyleSheet':'', 'CSS/StyleSheet':'', 'CSS/CSSRuleList':'', 'CSS/MediaList':'',
}
def main():
    web=STAGE/'source/Libraries/LibWeb';gen=STAGE/'generated/LibWeb';over=STAGE/'idl';over.mkdir(exist_ok=True)
    names=re.findall(r'^libweb_js_bindings\(([^)]+)\)',(web/'idl_files.cmake').read_text(),re.M)
    idls=[]
    for n in names:
        p=(gen if n.startswith('CSS/Generated') else web)/(n+'.idl')
        if n in PROFILES:
            s=p.read_text();m=re.search(r'interface\s+\w+\s*(?:\:\s*\w+\s*)?\{',s);assert m,n
            a=m.end();depth=1;b=a
            while depth:
                if s[b]=='{':depth+=1
                elif s[b]=='}':depth-=1
                b+=1
            # Exclude interface mixins on these deliberately limited interfaces.
            s=s[:a]+'\n'+PROFILES[n]+'\n'+s[b-1:]
            iface=n.split('/')[-1];s=re.sub(r'^'+iface+r' includes .*?;','',s,flags=re.M)
            p=over/'LibWeb'/(n+'.idl');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(s)
        original=p.read_text()
        clean=re.sub(r'^(?:'+ '|'.join(x.split('/')[-1] for x in PROFILES if x!='Fullscreen/DocumentExtensions')+r') includes .*?;','',original,flags=re.M)
        # Partial interfaces may share a file with an unrelated full interface.
        # Clear every unsupported partial body, not just the first body in a file.
        if 'HTML/Navigator' in PROFILES:
            clean=re.sub(r'partial interface Navigator\s*\{[^{}]*\}', 'partial interface Navigator {\n}',clean)
        for match in reversed(list(re.finditer(r'partial interface (?:Document|Element|Node|Text|CharacterData|CSSStyleRule|CSSStyleSheet|CSSStyleProperties|CSSStyleDeclaration|CSSRule|CSSGroupingRule|CSSNestedDeclarations|HTMLElement|HTMLHtmlElement|HTMLHeadElement|HTMLBodyElement|HTMLDivElement|HTMLParagraphElement|HTMLSpanElement|HTMLHeadingElement)\s*\{',clean))):
            a=match.end();depth=1;b=a
            while depth:
                if clean[b]=='{':depth+=1
                elif clean[b]=='}':depth-=1
                b+=1
            clean=clean[:a]+'\n'+clean[b-1:]
        if clean!=original:
            p=over/'LibWeb'/(n+'.idl');p.parent.mkdir(parents=True,exist_ok=True);p.write_text(clean)
        idls.append(p)
    # Preserve the preceding fixture's interface enum ABI, even though its two
    # experimental interfaces are not reachable from this native realm.
    idls += [ROOT/'build/ladybird-native-dom/overlay/LibWeb/DOM'/(n+'.idl') for n in ('ExperimentalNode','ExperimentalDocument')]
    tool=ROOT/'build/ladybird-native-dom/host-tools/bin/BindingsGenerator'
    cmd=[str(tool),'-o',str(gen/'Bindings'),'--header-include-path',str(over),'--header-include-path',str(web.parent),'--header-include-path',str(STAGE/'generated'),*map(str,idls)]
    subprocess.run(cmd,check=True)
    subprocess.run(["python3",str(STAGE/"source/Meta/Generators/generate_window_or_worker_interfaces.py"),"-o",str(gen/"Bindings"),*map(str,idls)],check=True)
    assert (gen/'Bindings/IntrinsicDefinitions.h').read_bytes()==(ROOT/'build/ladybird-native-page/generated/LibWeb/Bindings/IntrinsicDefinitions.h').read_bytes()
    (STAGE/'binding-profile.json').write_text(json.dumps(dict(interfaces=PROFILES,generator_sha256=sha(tool),document_constructor_exposed=False,network=False,storage=False),indent=2)+'\n')
if __name__=='__main__':main()
