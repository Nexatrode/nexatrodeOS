#!/usr/bin/env python3
"""Generate the pinned upstream Document and HTMLCollection WebIDL surface."""
import importlib.util,json,shutil,sys,re,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/('build/ladybird-adjacent-bindings' if os.getenv('LADYBIRD_ADJACENT_HTML_BINDINGS') else ('build/ladybird-body-bindings' if os.getenv('LADYBIRD_BODY_CHILDREN_BINDINGS') else ('build/ladybird-cookie-bindings' if os.getenv('LADYBIRD_COOKIE_BINDINGS') else ('build/ladybird-svg-bindings' if os.getenv('LADYBIRD_SVG_BINDING_PROFILE') else ('build/ladybird-bindings-regeneration' if os.getenv('LADYBIRD_BINDINGS_ISOLATED') else 'build/ladybird-native-network-next')))))
BASE=ROOT/'build/ladybird-native-fragments'

def configure_query_selector_bindings(profiles):
 methods = '''Element? querySelector(DOMString selectors);
[NewObject] NodeList querySelectorAll(DOMString selectors);'''
 for interface in ('DOM/Document', 'DOM/Element'):
  profiles[interface] = profiles.get(interface, '') + '\n' + methods
 profiles['DOM/NodeList'] = '''getter Node? item(unsigned long index);
readonly attribute unsigned long length;'''

def configure_domtokenlist_bindings(profiles):
 profiles['DOM/Element'] = profiles.get('DOM/Element', '') + '\n[SameObject] readonly attribute DOMTokenList classList;'

def configure_location_bindings(profiles):
 profiles['HTML/Location'] = '[LegacyUnforgeable] readonly attribute USVString href; [LegacyUnforgeable] attribute USVString hash; [LegacyUnforgeable] readonly attribute USVString pathname; [LegacyUnforgeable] readonly attribute USVString search;'

def main():
 STAGE.mkdir(parents=True,exist_ok=True)
 if not (STAGE/'source').exists():(STAGE/'source').symlink_to(ROOT/'build/ladybird-native-sites/source',target_is_directory=True)
 if not (STAGE/'generated').exists():shutil.copytree(BASE/'generated',STAGE/'generated')
 sys.path.insert(0,str(ROOT/'experiments/ladybird-native-fragments'))
 generator=(ROOT/'experiments/ladybird-native-layout/generate.py').read_text()
 assert generator.count('partial interface (?:Document|')==1
 generator=generator.replace('partial interface (?:Document|','partial interface (?:SVGElement|SVGGraphicsElement|SVGGeometryElement|SVGSVGElement|SVGPathElement|Navigator|Document|')
 import types
 g=types.ModuleType('tag_webidl');exec(compile(generator,str(ROOT/'experiments/ladybird-native-layout/generate.py'),'exec'),g.__dict__)
 g.STAGE=STAGE;g.PROFILES=json.loads((ROOT/'build/ladybird-native-selection/binding-profile.json').read_text())['interfaces']
 configure_query_selector_bindings(g.PROFILES)
 configure_domtokenlist_bindings(g.PROFILES)
 g.PROFILES['HTML/Window']+='\n[LegacyUnforgeable] readonly attribute Location location; [SameObject] readonly attribute Navigator navigator;'
 if os.getenv('LADYBIRD_SESSION_STORAGE_BINDINGS'):
  g.PROFILES['HTML/Window']+=' [Replaceable] readonly attribute USVString origin; readonly attribute boolean isSecureContext; [SameObject] readonly attribute Storage localStorage; [SameObject] readonly attribute Storage sessionStorage;'
  g.PROFILES['HTML/Storage']='readonly attribute unsigned long length; DOMString? key(unsigned long index); getter DOMString? getItem(DOMString key); setter undefined setItem(DOMString key, DOMString value); deleter undefined removeItem(DOMString key); undefined clear();'
  g.PROFILES['HTML/StorageEvent']='constructor(DOMString type, optional StorageEventInit eventInitDict = {}); readonly attribute DOMString? key; readonly attribute DOMString? oldValue; readonly attribute DOMString? newValue; readonly attribute USVString url; readonly attribute Storage? storageArea; undefined initStorageEvent(DOMString type, optional boolean bubbles = false, optional boolean cancelable = false, optional DOMString? key = null, optional DOMString? oldValue = null, optional DOMString? newValue = null, optional USVString url = "", optional Storage? storageArea = null);'
 g.PROFILES['HTML/Navigator']='readonly attribute DOMString appCodeName; readonly attribute DOMString appName; readonly attribute DOMString product; readonly attribute DOMString platform; readonly attribute DOMString userAgent; readonly attribute DOMString language; readonly attribute FrozenArray<DOMString> languages;'
 configure_location_bindings(g.PROFILES)
 g.PROFILES['DOM/Document']+='\nHTMLCollection getElementsByTagName([FlyString] DOMString qualifiedName);'
 if os.getenv('LADYBIRD_COOKIE_BINDINGS'):
  g.PROFILES['DOM/Document']+='\nattribute DOMString cookie;'
 if os.getenv('LADYBIRD_BODY_CHILDREN_BINDINGS'):
  g.PROFILES['DOM/Document']+='\n[CEReactions] attribute HTMLElement? body;'
  g.PROFILES['DOM/Element']+='\n[SameObject] readonly attribute HTMLCollection children;'
 if os.getenv('LADYBIRD_ADJACENT_HTML_BINDINGS'):
  assert os.getenv('LADYBIRD_BODY_CHILDREN_BINDINGS')
  g.PROFILES['DOM/Element']+='\nHTMLCollection getElementsByTagName([FlyString] DOMString qualifiedName); [CEReactions, LegacyNullToEmptyString] attribute (TrustedHTML or Utf16DOMString) innerHTML; [CEReactions, LegacyNullToEmptyString] attribute (TrustedHTML or Utf16DOMString) outerHTML; [CEReactions] undefined insertAdjacentHTML(DOMString position, (TrustedHTML or Utf16DOMString) text);'
  if os.getenv('LADYBIRD_PARENT_NODE_BINDINGS'):
   g.PROFILES['DOM/Element']+=' [CEReactions, Unscopable] undefined prepend((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined append((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceChildren((Node or Utf16DOMString)... nodes);'
   if os.getenv('LADYBIRD_CHILD_NODE_BINDINGS'):
    g.PROFILES['DOM/Element']+=' [CEReactions, Unscopable] undefined before((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined after((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceWith((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable, ImplementedAs=remove_binding] undefined remove();'
    g.PROFILES['DOM/CharacterData']+=' [CEReactions, Unscopable] undefined before((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined after((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceWith((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable, ImplementedAs=remove_binding] undefined remove();'
    g.PROFILES['DOM/DocumentType']+=' [CEReactions, Unscopable] undefined before((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined after((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceWith((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable, ImplementedAs=remove_binding] undefined remove();'
   g.PROFILES['DOM/Document']+=' [CEReactions, Unscopable] undefined prepend((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined append((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceChildren((Node or Utf16DOMString)... nodes); DocumentFragment createDocumentFragment(); Comment createComment(Utf16DOMString data);'
   g.PROFILES['DOM/DocumentFragment']='[CEReactions, Unscopable] undefined prepend((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined append((Node or Utf16DOMString)... nodes); [CEReactions, Unscopable] undefined replaceChildren((Node or Utf16DOMString)... nodes);'
  for path in ('DOM/CDATASection','DOM/ProcessingInstruction','TrustedTypes/TrustedHTML','TrustedTypes/TrustedScript','TrustedTypes/TrustedScriptURL','TrustedTypes/TrustedTypePolicyFactory','ContentSecurityPolicy/SecurityPolicyViolationEvent'):
   g.PROFILES[path]=''
 if os.getenv('LADYBIRD_CHECKBOX_BINDINGS'):
  g.PROFILES['HTML/HTMLInputElement']+=' [CEReactions, Reflect=checked] attribute boolean defaultChecked; [ImplementedAs=checked_binding] attribute boolean checked; attribute boolean indeterminate;'
 if os.getenv('LADYBIRD_LABEL_BINDINGS'):
  g.PROFILES['HTML/HTMLLabelElement']='readonly attribute HTMLElement? control;'
 if os.getenv('LADYBIRD_INLINE_EVENT_BINDINGS'):
  g.PROFILES['HTML/HTMLFrameSetElement']=''
  g.PROFILES['HTML/BeforeUnloadEvent']=''
 if os.getenv('LADYBIRD_SVG_BINDING_PROFILE'):
  for name in ('SVGElement','SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement','SVGTitleElement','SVGDescElement','SVGAnimatedRect','SVGMaskElement','SVGClipPathElement','SVGGradientElement','SVGPatternElement','SVGFilterElement'):g.PROFILES['SVG/'+name]=''
  for name in ('SVGFEFloodElement','SVGFEFuncAElement','SVGFEFuncBElement','SVGFEFuncGElement','SVGFEFuncRElement','SVGFEBlendElement','SVGFEComponentTransferElement','SVGFECompositeElement','SVGFEGaussianBlurElement','SVGFEColorMatrixElement','SVGFEImageElement','SVGFEMergeElement','SVGFEMorphologyElement','SVGFEOffsetElement','SVGFEDropShadowElement','SVGFETurbulenceElement','SVGFEDisplacementMapElement','SVGFEMergeNodeElement','SVGComponentTransferFunctionElement','SVGAnimatedNumber','SVGAnimatedString','SVGAnimatedInteger','SVGAnimatedEnumeration'):g.PROFILES['SVG/'+name]=''
  for name in ('SVGNumber','SVGNumberList','SVGAnimatedNumberList'):g.PROFILES['SVG/'+name]=''
  for name in ('SVGLength','SVGAnimatedLength'):g.PROFILES['SVG/'+name]=''
 # The checked-out host tools retain old absolute build paths. Resolve their
 # dylibs from the mounted Ladybird checkout for this child generator only.
 host_lib=Path(os.environ.get('LADYBIRD_HOST_LIBRARY_DIR','/Volumes/untitled/github/ladybird/Build/release/vcpkg_installed/arm64-osx-dynamic/lib'))
 required=('libcpptrace.1.0.2.dylib','libicui18n.78.2.dylib','libicuuc.78.2.dylib','libicudata.78.2.dylib')
 previous=os.environ.get('DYLD_LIBRARY_PATH')
 if all((host_lib/name).is_file() for name in required):
  os.environ['DYLD_LIBRARY_PATH']=str(host_lib)+((':'+previous) if previous else '')
 try:g.main()
 finally:
  if previous is None:os.environ.pop('DYLD_LIBRARY_PATH',None)
  else:os.environ['DYLD_LIBRARY_PATH']=previous
 text=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
 matches=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<HTMLCollectionPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(matches)==1
 (STAGE/'CollectionIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLCollection.h>\nnamespace Web::Bindings {\n'+matches[0]+'\n}\n')
 nav=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<NavigatorPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(nav)==1
 (STAGE/'NavigatorIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Navigator.h>\nnamespace Web::Bindings {\n'+nav[0]+'\n}\n')
 domtoken=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<DOMTokenListPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(domtoken)==1
 (STAGE/'DOMTokenListIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/DOMTokenList.h>\nnamespace Web::Bindings {\n'+domtoken[0]+'\n}\n')
 for name in ('HTMLPictureElement','HTMLSourceElement'):
  pattern=r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}'
  items=re.findall(pattern,text,re.M|re.S);assert len(items)==1,name
  (STAGE/(name+'Intrinsic.cpp')).write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/'+name+'.h>\nnamespace Web::Bindings {\n'+items[0]+'\n}\n')
 if os.getenv('LADYBIRD_LABEL_BINDINGS'):
  label=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<HTMLLabelElementPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(label)==1
  (STAGE/'LabelIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/HTMLElement.h>\n#include <LibWeb/Bindings/HTMLLabelElement.h>\nnamespace Web::Bindings {\n'+label[0]+'\n}\n')
 if os.getenv('LADYBIRD_INLINE_EVENT_BINDINGS'):
  for name,parent in (('HTMLFrameSetElement','HTMLElement'),('BeforeUnloadEvent','Event')):
   pattern=r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}'
   items=re.findall(pattern,text,re.M|re.S);assert len(items)==1,name
   (STAGE/(name+'Intrinsic.cpp')).write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/'+parent+'.h>\n#include <LibWeb/Bindings/'+name+'.h>\nnamespace Web::Bindings {\n'+items[0]+'\n}\n')
 if os.getenv('LADYBIRD_SESSION_STORAGE_BINDINGS'):
  storage=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<StoragePrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(storage)==1
  (STAGE/'StorageIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Storage.h>\nnamespace Web::Bindings {\n'+storage[0]+'\n}\n')
  storage_event=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<StorageEventPrototype>\(JS::Realm& realm\)\n\{.*?^\}',text,re.M|re.S);assert len(storage_event)==1
  (STAGE/'StorageEventIntrinsic.cpp').write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/StorageEvent.h>\n#include <LibWeb/Bindings/Event.h>\nnamespace Web::Bindings {\n'+storage_event[0]+'\n}\n')
 if os.getenv('LADYBIRD_ADJACENT_HTML_BINDINGS'):
  for name,parent in (('CDATASection','Text'),('ProcessingInstruction','CharacterData'),('TrustedHTML',None),('TrustedScript',None),('TrustedScriptURL',None),('TrustedTypePolicyFactory',None),('SecurityPolicyViolationEvent','Event')):
   pattern=r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}'
   items=re.findall(pattern,text,re.M|re.S);assert len(items)==1,name
   include_parent='#include <LibWeb/Bindings/'+parent+'.h>\n' if parent else ''
   (STAGE/(name+'Intrinsic.cpp')).write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n'+include_parent+'#include <LibWeb/Bindings/'+name+'.h>\nnamespace Web::Bindings {\n'+items[0]+'\n}\n')
 print('PASS generated upstream collection bindings')
if __name__=='__main__':main()
