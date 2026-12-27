#!/usr/bin/env python3
"""Diskless UTM QEMU smoke test of the successor HTTPS image."""
import hashlib,json,os,re,shutil,subprocess,sys,uuid
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/('build/ladybird-cookie-js' if os.getenv('LADYBIRD_COOKIE_JS_TEST') else ('build/ladybird-tokenizer-candidate' if os.getenv('LADYBIRD_TOKENIZER_1M_TEST') else 'build/ladybird-native-network-next'))
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-fragments'))
from runtime_utm import command,validate_command,prepare_launcher,clean_bundle,registry_has,FRAMEWORKS,ENGINE,SOURCE_LAUNCHER,QmpPipe
from input_ack import AcknowledgedInput
from net_fixture_server import serving
from driver import Driver
from public_probe_result import assert_example_page_exception, assert_guest_healthy, classify as classify_public_probe

class _FocusedSmokeComplete(Exception):
 pass

class ExamplePageDriver(Driver):
 def output(self):
  import re
  text=self.trace.read_text(errors='replace') if self.trace.exists() else ''
  assert_guest_healthy(text)
  if not (os.getenv('LADYBIRD_CLASS_COLLECTION_TEST') or os.getenv('LADYBIRD_ELEMENT_TAG_COLLECTION_TEST') or os.getenv('LADYBIRD_NAMESPACE_TAG_COLLECTION_TEST') or os.getenv('LADYBIRD_GET_ELEMENTS_BY_NAME_TEST') or os.getenv('LADYBIRD_DOCUMENT_COLLECTIONS_TEST') or os.getenv('LADYBIRD_ATTRIBUTE_NAMES_TEST') or os.getenv('LADYBIRD_ATTRIBUTE_METHODS_TEST') or os.getenv('LADYBIRD_NAMED_NODE_MAP_TEST') or os.getenv('LADYBIRD_MUTATION_OBSERVER_TEST') or os.getenv('LADYBIRD_INNER_HTML_TEST') or os.getenv('LADYBIRD_OUTER_HTML_TEST') or os.getenv('LADYBIRD_PARENT_NODE_TEST') or os.getenv('LADYBIRD_CHILD_NODE_TEST') or os.getenv('LADYBIRD_NODE_MIXIN_INTERFACES_TEST') or os.getenv('LADYBIRD_SESSION_STORAGE_TEST') or os.getenv('LADYBIRD_DOCUMENT_BODY_SETTER_TEST')):
   assert_example_page_exception(text)
  assert not re.search(r'NHTTPS\|CHECK\|fragment-[^\r\n]*\|ok=0',text),text[-3500:]
  return text

class LiveProbeDriver(Driver):
 def output(self):
  import re
  text=self.trace.read_text(errors='replace') if self.trace.exists() else ''
  assert_guest_healthy(text)
  assert not re.search(r'NHTTPS\|CHECK\|fragment-[^\r\n]*\|ok=0',text),text[-3500:]
  return text
 def address(self,path):
  from input_keys import keys_for_character
  start=len(self.output());self.keys(['ctrl','l']);self.wait(r'BROWSER\|ADDRESS-FOCUS',start)
  url=path if '://' in path else 'https://10.0.2.2:'+str(json.loads((self.stage/'fixture.json').read_text())['good_port'])+path
  for char in url:self.keys(keys_for_character(char))
  self.keys(['ret']);return self.wait(r'NHTTPS\|LOADING\|id=',start,30)

def main():
 import re
 settle_timeout=int(os.getenv('LADYBIRD_PUBLIC_PROBE_SETTLE_TIMEOUT','75'))
 if settle_timeout<1 or settle_timeout>600:raise ValueError('public probe settle timeout must be 1..600 seconds')
 if os.getenv('LADYBIRD_COOKIE_JS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'cookie candidate uses the 1 MiB fixture profile'
 if os.getenv('LADYBIRD_SRI_ONLY_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_SCRIPT_SRI_TEST') and os.getenv('LADYBIRD_STYLE_SRI_TEST'), 'focused SRI test requires script and stylesheet integrity support'
 if os.getenv('LADYBIRD_IMAGE_CORS_ONLY_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'), 'focused image CORS test requires the isolated candidate and trusted secondary fixture'
 if os.getenv('LADYBIRD_LOADING_PARTIAL_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST'), 'loading redraw test requires the isolated candidate'
 if os.getenv('LADYBIRD_LOADING_FALLBACK_TEST'):
  assert os.getenv('LADYBIRD_LOADING_PARTIAL_TEST'), 'fallback test requires the partial redraw test'
 if os.getenv('LADYBIRD_COOKIE_SEND_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'), 'send test requires the isolated cookie candidate and trusted second fixture'
 if os.getenv('LADYBIRD_SRI_CROSS_REDIRECT_TEST') or os.getenv('LADYBIRD_SRI_CHAIN_TEST'):
  assert os.getenv('LADYBIRD_SRI_TRUST_SECONDARY') or os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'), 'cross-origin SRI test requires a trusted second fixture'
 if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST'), 'parser diagnostics require the isolated candidate'
 if os.getenv('LADYBIRD_NODES_2048_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_NODES_2048_CANDIDATE'), '2048-node test requires the isolated bounded candidate'
 if os.getenv('LADYBIRD_NODES_4096_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'larger node test requires the isolated candidate'
 if os.getenv('LADYBIRD_LARGE_CSS_ONLY_TEST'):
  assert os.getenv('LADYBIRD_LARGE_CSS_CANDIDATE'), 'focused large stylesheet test requires the bounded stylesheet candidate'
 if os.getenv('LADYBIRD_LARGE_SCRIPT_ONLY_TEST'):
  assert os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'), 'focused large script test requires the bounded script candidate'
 if os.getenv('LADYBIRD_SCRIPT_EXEC_TRACE_TEST'):
  assert os.getenv('LADYBIRD_LARGE_SCRIPT_ONLY_TEST'), 'execution trace test uses the controlled external classic-script fixture'
 if os.getenv('LADYBIRD_ELEMENT_GLOBAL_TEST'):
  assert os.getenv('LADYBIRD_LARGE_SCRIPT_CANDIDATE'), 'DOM constructor test requires the generated interface candidate'
 if os.getenv('LADYBIRD_ELEMENT_SELECTOR_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_ELEMENT_SELECTOR_CANDIDATE'), 'Element selector test requires the isolated binding candidate'
 if os.getenv('LADYBIRD_CLASS_COLLECTION_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'class collection test requires the isolated native browser candidate'
 if os.getenv('LADYBIRD_ELEMENT_TAG_COLLECTION_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Element tag collection test requires the isolated native collection candidate'
 if os.getenv('LADYBIRD_NAMESPACE_TAG_COLLECTION_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'namespace tag collection test requires the isolated native collection candidate'
 if os.getenv('LADYBIRD_GET_ELEMENTS_BY_NAME_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'getElementsByName test requires the isolated native collection candidate'
 if os.getenv('LADYBIRD_DOCUMENT_COLLECTIONS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Document collections test requires the isolated native collection candidate'
 if os.getenv('LADYBIRD_ATTRIBUTE_NAMES_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'getAttributeNames test requires the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_ATTRIBUTE_METHODS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Element attribute method test requires the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_NAMED_NODE_MAP_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'NamedNodeMap test requires the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_DOCUMENT_ATTRIBUTES_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Document attribute factories require the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_DOCUMENT_NODE_FACTORIES_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Document node factories require the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_DOCUMENT_ELEMENT_NAMESPACE_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'createElementNS requires the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_NODE_STRUCTURAL_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Node structural methods require the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_NODE_RELATIONS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_NODE_STRUCTURAL_CANDIDATE'), 'Node relationships require the isolated native structural binding candidate'
 if os.getenv('LADYBIRD_NODE_CLONE_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'Node.cloneNode requires the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CLASS_COLLECTION_CANDIDATE'), 'CharacterData methods require the isolated native DOM binding candidate'
 if os.getenv('LADYBIRD_TEXT_METHODS_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_CANDIDATE'), 'Text methods require the isolated upstream CharacterData binding candidate'
 if os.getenv('LADYBIRD_MUTATION_OBSERVER_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_MUTATION_OBSERVER_CANDIDATE'), 'MutationObserver runtime test requires the isolated observer candidate'
 if os.getenv('LADYBIRD_INNER_HTML_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'), 'innerHTML runtime test requires the isolated innerHTML candidate'
 if os.getenv('LADYBIRD_OUTER_HTML_TEST'):
  assert os.getenv('LADYBIRD_INNER_HTML_TEST'), 'outerHTML regression also runs its innerHTML prerequisite'
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_INNER_HTML_CANDIDATE'), 'outerHTML runtime test requires the isolated native fragment candidate'
 if os.getenv('LADYBIRD_FRAGMENT_SET_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'combined fragment test requires the isolated cookie and 1 MiB browser candidate'
  assert os.getenv('LADYBIRD_ADJACENT_HTML_CANDIDATE'), 'combined fragment test requires upstream insertAdjacentHTML bindings'
 if os.getenv('LADYBIRD_PARENT_NODE_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'ParentNode test requires the isolated HTTPS candidate'
  assert os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE'), 'ParentNode test requires the generated mixin binding candidate'
 if os.getenv('LADYBIRD_CHILD_NODE_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'ChildNode test requires the isolated HTTPS candidate'
  assert os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'), 'ChildNode test requires the generated mixin binding candidate'
 if os.getenv('LADYBIRD_NODE_MIXIN_INTERFACES_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'Node mixin interface test requires the isolated HTTPS candidate'
  assert os.getenv('LADYBIRD_PARENT_NODE_CANDIDATE') and os.getenv('LADYBIRD_CHILD_NODE_CANDIDATE'), 'Node mixin interface test requires both generated mixin candidates'
 if os.getenv('LADYBIRD_SESSION_STORAGE_TEST'):
  assert os.getenv('LADYBIRD_COOKIE_JS_TEST') and os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'sessionStorage test requires the isolated HTTPS candidate'
  assert os.getenv('LADYBIRD_SESSION_STORAGE_CANDIDATE'), 'sessionStorage test requires the generated upstream storage binding candidate'
  assert os.getenv('LADYBIRD_CORS_GOOD_SECONDARY') or os.getenv('LADYBIRD_SRI_TRUST_SECONDARY'), 'sessionStorage origin isolation test requires a trusted second-origin TLS endpoint'
 if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_TEST'):
  assert os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'), 'URLSearchParams runtime test requires the isolated upstream binding candidate'
 if os.getenv('LADYBIRD_DOCUMENT_BODY_SETTER_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'), 'Document.body setter test requires the isolated upstream DOM binding candidate'
 if os.getenv('LADYBIRD_REALTIME_TEST'):
  assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST'), 'wall-clock runtime test requires the native candidate with the read-only RTC mapping'
 tag=str(uuid.uuid4()).upper();assert not registry_has(tag)
 bundle=STAGE/('Runtime-'+tag);bundle.mkdir();procs=[];q=None
 mozilla_asset=STAGE/'mozilla-monitor-logo.svg' if os.getenv('LADYBIRD_SVG_IMAGE_TEST') else None
 result=dict(passed=False,uuid=tag,saved_data_used=False,storage=False,regular_vm_touched=False,pixel_wifi_touched=False,loader_sha256=hashlib.sha256((STAGE/'loader.img').read_bytes()).hexdigest(),checks=[])
 try:
  if mozilla_asset:
   from urllib.request import Request,urlopen
   request=Request('https://www.mozilla.org/media/protocol/img/logos/firefox/monitor/logo.d97e5516f9e6.svg',headers={'User-Agent':'NexatrodeOS-Ladybird-SVG-test/1.0'})
   with urlopen(request,timeout=15) as response:
    assert response.geturl().startswith('https://www.mozilla.org/'),response.geturl();svg_bytes=response.read(65537)
   assert 0<len(svg_bytes)<=65536,"Mozilla Monitor SVG exceeds the decoder's encoded byte limit"
   mozilla_asset.write_bytes(svg_bytes);result['mozilla_svg_sha256']=hashlib.sha256(svg_bytes).hexdigest()
  shutil.copyfile(STAGE/'loader.img',bundle/'loader.img')
  data=bundle/'boot-1';data.mkdir()
  for suffix in ('.in','.out'):os.mkfifo(str(data/'monitor')+suffix,0o600)
  launcher=prepare_launcher(STAGE);args=command(launcher,ENGINE,bundle,tag,1);validate_command(args,launcher,ENGINE,bundle,tag,1)
  with serving(STAGE):
   with (STAGE/'smoke-runtime.log').open('w') as log:
    p=subprocess.Popen(args,env=dict(os.environ,DYLD_FRAMEWORK_PATH=str(FRAMEWORKS)),stdout=log,stderr=subprocess.STDOUT);procs.append(p)
    try:
     q=QmpPipe(data/'monitor');q.connect();q=AcknowledgedInput(q,data/'trace.log');driver_type=LiveProbeDriver if os.getenv('LADYBIRD_PUBLIC_PROBE') else ExamplePageDriver;d=driver_type(q,data/'trace.log',STAGE,1,{'checks':[],'scanout_sha256':{}})
     d.wait(r'BROWSER\|READY\|interactive-local-forms');d.settled(0)
     if os.getenv('LADYBIRD_LARGE_CSS_ONLY_TEST'):
      start=d.address('/large-css.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*large-style.css\|ok=1',start,100);d.wait(r'NHTTPS\|CHECK\|large-css\|ok=1',start,100);d.idle(start)
      start=d.address('/too-large-css.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*too-large-style.css\|ok=0',start,100);d.wait(r'NHTTPS\|CHECK\|too-large-css\|ok=1',start,100);d.idle(start)
      result['checks'].append('480 KiB linked stylesheet loaded and attached; stylesheet above 512 KiB rejected recoverably')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_LARGE_SCRIPT_ONLY_TEST'):
      start=d.address('/large-script.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*large-script.js\|ok=1',start,100);d.wait(r'NHTTPS\|CHECK\|large-script\|ok=1',start,100);d.idle(start)
      if os.getenv('LADYBIRD_SCRIPT_EXEC_TRACE_TEST'):
       chunk=d.output()[start:];assert 'SCRIPT|FETCH-READY|external=1' in chunk and 'SCRIPT|FETCH-READY-END|external=1' in chunk and 'SCRIPT|EXEC-START|external=1' in chunk and 'SCRIPT|EXEC-END|external=1' in chunk and 'SCRIPT|EXEC-METHOD-END|external=1' in chunk,chunk[-3000:]
      start=d.address('/too-large-script.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*too-large-script.js\|ok=0',start,100);d.wait(r'NHTTPS\|CHECK\|too-large-script\|ok=1',start,100);d.idle(start)
      result['checks'].append('24 KiB classic script executed; script above 64 KiB rejected recoverably')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_ELEMENT_GLOBAL_TEST'):
      start=d.address('/element-global.html');d.wait(r'NHTTPS\|CHECK\|eventtarget-global\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|node-global\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|element-global\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-property-present\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-tag\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-tags-count\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-tags-instanceof\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|query-selector-identity\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|query-selector-all-count\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|query-selector-all-instanceof\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-instanceof-node\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|body-instanceof-element\|ok=1',start,40);d.idle(start)
      result['checks'].append('EventTarget, Node and Element globals; Document body, tag and selector APIs; Node/Element instance checks')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_ELEMENT_SELECTOR_TEST'):
      start=d.address('/element-selectors.html');d.wait(r'NHTTPS\|CHECK\|element-selector-methods-present\|ok=1',start,30);d.wait(r'NHTTPS\|CHECK\|element-matches\|ok=1',start,30);d.wait(r'NHTTPS\|CHECK\|element-closest\|ok=1',start,30);d.idle(start)
      d.wait(r'NHTTPS\|CHECK\|element-invalid-selector\|ok=1',start,30);d.wait(r'NHTTPS\|CHECK\|element-selector-after-error\|ok=1',start,30);d.idle(start)
      result['checks'].append('upstream Element.matches and closest bindings, including valid matches, null ancestor, SyntaxError for invalid selectors, and recovery')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_CLASS_COLLECTION_TEST'):
      start=d.address('/class-collection.html');d.wait(r'NHTTPS\|CHECK\|class-collection-live\|ok=1',start,30);d.idle(start)
      result['checks'].append('Document and Element getElementsByClassName bindings return live collections across class changes and insertion')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_ELEMENT_TAG_COLLECTION_TEST'):
      start=d.address('/element-tag-collection.html');d.wait(r'NHTTPS\|CHECK\|element-tag-collection-live\|ok=1',start,30);d.idle(start)
      result['checks'].append('Element.getElementsByTagName returns a scoped live collection with indexed access and wildcard matching')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NAMESPACE_TAG_COLLECTION_TEST'):
      start=d.address('/namespace-tag-collection.html');d.wait(r'NHTTPS\|CHECK\|namespace-tag-collection-live\|ok=1',start,30);d.idle(start)
      result['checks'].append('Document and Element getElementsByTagNameNS namespace filters and wildcard matching remain live across removal and reinsertion')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_GET_ELEMENTS_BY_NAME_TEST'):
      start=d.address('/get-elements-by-name.html')
      for check in ('initial','remove','rename','insert'):
       d.wait(r'NHTTPS\|CHECK\|get-elements-by-name-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Document.getElementsByName returns a live NodeList for exact name matching, removal, rename and insertion')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_DOCUMENT_COLLECTIONS_TEST'):
      start=d.address('/document-collections.html')
      for check in ('present','initial-applets','initial-anchors','initial-images','initial-embeds','initial-plugins','initial-links','initial-forms','initial-scripts','same-object','live-forms','live-images','live-embeds','live-anchors','live-links'):
       d.wait(r'NHTTPS\|CHECK\|document-collections-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Document applets, anchors, images, embeds, plugins, links, forms and scripts are SameObject live HTMLCollections')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_ATTRIBUTE_NAMES_TEST'):
      start=d.address('/attribute-names.html')
      for check in ('initial','current-order','fresh-sequence','empty'):
       d.wait(r'NHTTPS\|CHECK\|attribute-names-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Element.getAttributeNames returns a fresh ordered sequence and reflects added and removed attributes')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_ATTRIBUTE_METHODS_TEST'):
      start=d.address('/element-attribute-methods.html')
      for check in ('present','has-attributes','has-attribute','get-attribute-ns','has-attribute-ns','remove-attribute-ns','toggle-attribute','toggle-attribute-invalid-name'):
       d.wait(r'NHTTPS\|CHECK\|element-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Element attribute query methods, namespace removal, toggle force semantics and upstream InvalidCharacterError behavior')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NAMED_NODE_MAP_TEST'):
      start=d.address('/named-node-map.html')
      for check in ('present','initial','same-object','legacy-properties','live-properties','live','removal-methods','removal','attr-value-setter','attr-detached-state','ns-detached-state','set-methods','set-name','set-ns-no-error','set-ns-return','set-ns-count','set-ns-lookup','set-ns-attr','replace-ns-return','replace-ns-detached','replace-ns-owner','replace-ns-count','replace-ns-value','set-in-use'):
       d.wait(r'NHTTPS\|CHECK\|named-node-map-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Element.attributes exposes a live SameObject NamedNodeMap with indexed/named access, detached Attr metadata, namespace-aware insertion/replacement and ownership errors')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_DOCUMENT_NODE_FACTORIES_TEST'):
      start=d.address('/document-node-factories.html')
      for check in ('present','fragment-state','comment-state','fragment-children','fragment-insertion'):
       d.wait(r'NHTTPS\|CHECK\|document-node-factories-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Document.createDocumentFragment and createComment produce upstream DOM nodes; fragment append and insertion drain correctly and connect the inserted comment')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_DOCUMENT_ELEMENT_NAMESPACE_TEST'):
      start=d.address('/document-element-namespace.html')
      for check in ('present','creation','metadata','null-prefix','null-namespace','generic','invalid-namespace'):
       d.wait(r'NHTTPS\|CHECK\|document-element-namespace-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Document.createElementNS exposes upstream namespace-aware creation, Element namespace metadata, and qualified-name/namespace exceptions')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NODE_STRUCTURAL_TEST'):
      start=d.address('/node-structural.html')
      for check in ('present','equality','root','normalize','document-root','position','contains','required-arguments','null-namespace-element','namespace-prefix','namespace-default','namespace-lookup-prefix','namespace-default-check'):
       d.wait(r'NHTTPS\|CHECK\|node-structural-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Node identity/equality, getRootNode, normalize, compareDocumentPosition, contains, and namespace lookup use upstream DOM algorithms')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_MUTATION_OBSERVER_TEST'):
      start=d.address('/mutation-observer.html')
      for check in ('present','deferred','callback','microtask-order','disconnect','take-records','take-records-no-callback','attribute-record','attribute-filter-old-value','character-data-record','character-data-old-value','invalid-options','reentrant-microtask-order'):
       d.wait(r'NHTTPS\|CHECK\|mutation-observer-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('upstream MutationObserver delivery preserves callback/promise order, requeues mutations made by callbacks, exposes child-list/filtered-attribute/character-data records and old values, and supports takeRecords, disconnect, and option validation')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_CHARACTER_DATA_METHODS_TEST'):
      start=d.address('/character-data-methods.html')
      for check in ('present','results','index-error'):
       d.wait(r'NHTTPS\|CHECK\|character-data-methods-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('upstream CharacterData substring, append, insert, delete and replace methods with IndexSizeError')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_TEXT_METHODS_TEST'):
      start=d.address('/text-methods.html')
      for check in ('present','results','index-error'):
       d.wait(r'NHTTPS\|CHECK\|text-methods-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('upstream Text splitText and wholeText behavior, sibling relationships, and IndexSizeError')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NODE_RELATIONS_TEST'):
      start=d.address('/node-relations.html')
      for check in ('present','parent-element-detached','last-child','previous-sibling','connected'):
       d.wait(r'NHTTPS\|CHECK\|node-relations-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('parentElement, lastChild and previousSibling are bound to upstream Node relationships and return null correctly for detached/text cases')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NODE_CLONE_TEST'):
      start=d.address('/node-clone.html')
      for check in ('present','shallow-distinct','shallow-type','shallow-name','shallow-attribute','shallow-no-children','shallow-owner','shallow','deep-distinct','deep-attribute','deep-count','deep-name','deep-text','deep-child-distinct','deep-owner','deep','independent'):
       d.wait(r'NHTTPS\|CHECK\|node-clone-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('upstream Node.cloneNode shallow/deep copies preserve attributes and ownerDocument, recursively copy descendants, and remain independent')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_DOCUMENT_ATTRIBUTES_TEST'):
      start=d.address('/document-attributes.html')
      for check in ('present','state','value','ns-state','invalid-character','invalid-namespace'):
       d.wait(r'NHTTPS\|CHECK\|document-create-attribute-'+check+r'\|ok=1',start,30)
      d.idle(start)
      result['checks'].append('Document.createAttribute and createAttributeNS expose upstream-created detached Attrs, normalized names, namespace metadata, value setting, and InvalidCharacterError/NamespaceError')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_URL_SEARCH_PARAMS_TEST'):
      start=d.address('/url-search-params.html');d.wait(r'NHTTPS\|CHECK\|url-search-params\|ok=1',start,40);d.idle(start)
      result['checks'].append('upstream URLSearchParams constructor, duplicate keys, form decoding, append/set/delete, and serialization')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_DOCUMENT_BODY_SETTER_TEST'):
      assert os.getenv('LADYBIRD_URL_SEARCH_PARAMS_CANDIDATE'), 'Document.body setter test requires the isolated native DOM binding profile'
      start=d.address('/document-body-setter.html');d.wait(r'NHTTPS\|CHECK\|document-body-setter\|ok=1',start,40);d.idle(start)
      result['checks'].append('Document.body setter calls upstream Document::set_body, replaces a valid body, preserves the replacement after invalid body and null assignments, and reports HierarchyRequestError')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_REALTIME_TEST'):
      start=d.address('/realtime.html');d.wait(r'NHTTPS\|CHECK\|realtime-date-now\|ok=1',start,40);d.idle(start)
      result['checks'].append('JavaScript Date.now and Date use the read-only PL031 RTC bridge; wall clock advances while monotonic timers remain scheduled')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_QUERY_SELECTOR_TEST'):
      start=d.address('/query-selector-all.html');d.wait(r'NHTTPS\|CHECK\|query-selector-all\|ok=1',start,30);d.idle(start);result['checks'].append('upstream querySelector/querySelectorAll bindings on Document and Element, indexed NodeList access, and static result snapshots');result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_SVG_IMAGE_TEST'):
      assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'SVG image test requires the isolated bounded candidate'
      start=d.address('/svg-image.html');loaded=d.wait(r'NHTTPS\|CHECK\|svg-image-load\|ok=1',start,30);d.idle(loaded);chunk=d.output()[start:]
      assert 'IMAGE|DECODE|mime=image/svg+xml' in chunk and 'IMAGE|PATH-RASTER|commands=' in chunk and 'NHTTPS|CHECK|svg-image-error' not in chunk,chunk[-2000:]
      import re
      command_counts=[int(value) for value in re.findall(r'IMAGE\|PATH-RASTER\|commands=(\d+)',chunk)]
      assert len(command_counts)==6 and sum(command_counts)>=22,command_counts
      raw=d.csnapshot('svg-image');pixel=(240*1600+120)*3;assert raw[pixel:pixel+3]==bytes((0,255,0)),('SVG line path reached scanout',raw[pixel:pixel+3]);arc_pixel=(216*1600+136)*3;assert raw[arc_pixel:arc_pixel+3]==bytes((255,0,0)),('SVG elliptical arc and alpha composition reached scanout',raw[arc_pixel:arc_pixel+3]);group_pixel=(188*1600+164)*3;assert raw[group_pixel:group_pixel+3]==bytes((255,0,170)),('inherited #RGB group fill reached scanout',raw[group_pixel:group_pixel+3]);style_pixel=(244*1600+108)*3;assert raw[style_pixel:style_pixel+3]==bytes((0,0,255)),('inline SVG fill style reached scanout',raw[style_pixel:style_pixel+3]);class_pixel=(226*1600+146)*3;assert raw[class_pixel:class_pixel+3]==bytes((255,0,255)),('SVG class fill rule reached scanout',raw[class_pixel:class_pixel+3])
      start=d.address('/svg-gradient.html');loaded=d.wait(r'NHTTPS\|CHECK\|svg-gradient-load\|ok=1',start,30);d.idle(loaded);chunk=d.output()[start:]
      assert 'IMAGE|GRADIENT|count=1|stops=2' in chunk and 'IMAGE|DECODE|mime=image/svg+xml|width=32|height=32' in chunk,chunk[-2500:]
      gradient_frame=d.csnapshot('svg-gradient')
      left=(200*1600+110)*3;right=(200*1600+164)*3
      assert gradient_frame[left]>220 and gradient_frame[left+2]<40,('linear gradient start reaches red scanout',gradient_frame[left:left+3])
      assert gradient_frame[right]<40 and gradient_frame[right+2]>220,('linear gradient end reaches blue scanout',gradient_frame[right:right+3])
      start=d.address('/svg-symbol.html');loaded=d.wait(r'NHTTPS\|CHECK\|svg-symbol-load\|ok=1',start,30);d.idle(loaded);chunk=d.output()[start:]
      symbol_commands=re.findall(r'IMAGE\|PATH-RASTER\|commands=(\d+)',chunk)
      assert 'IMAGE|GRADIENT|count=6|stops=3' in chunk and len(symbol_commands)==6 and 'IMAGE|DECODE|mime=image/svg+xml|width=80|height=80' in chunk,chunk[-3000:]
      symbol_frame=d.csnapshot('svg-symbol');sample=(204*1600+150)*3
      assert symbol_frame[sample:sample+3]!=bytes((255,255,255)),('local SVG symbol renders pixels to scanout',symbol_frame[sample:sample+3])
      start=d.address('/svg-mozilla-asset.html');loaded=d.wait(r'NHTTPS\|CHECK\|mozilla-monitor-svg\|ok=1',start,90);d.idle(loaded);chunk=d.output()[start:]
      good_port=json.loads((STAGE/'fixture.json').read_text())['good_port']
      assert f'IMAGE|FETCH|url=https://10.0.2.2:{good_port}/svg-mozilla-real.svg' in chunk and 'IMAGE|GRADIENT|count=6' in chunk and len(re.findall(r'IMAGE\|PATH-RASTER\|commands=',chunk))==6 and 'IMAGE|DECODE|mime=image/svg+xml|width=80|height=80' in chunk,chunk[-3500:]
      real_logo_frame=d.csnapshot('mozilla-monitor-svg');logo_sample=(204*1600+150)*3
      assert real_logo_frame[logo_sample:logo_sample+3]!=bytes((255,255,255)),('Mozilla Monitor logo reaches scanout',real_logo_frame[logo_sample:logo_sample+3])
      result['checks'].append('real Mozilla Monitor SVG fetched over verified HTTPS, decoded, rendered six symbol paths and reached scanout pixels')
      start=d.address('/svg-use-external.html');loaded=d.wait(r'NHTTPS\|CHECK\|svg-use-external-rejected\|ok=1',start,30);d.idle(loaded);chunk=d.output()[start:]
      assert 'IMAGE|ERROR|svg-symbol-use-reference' in chunk and 'IMAGE|DECODE|mime=image/svg+xml' not in chunk and 'example.invalid' not in chunk,chunk[-2000:]
      start=d.address('/svg-external-paint.html');loaded=d.wait(r'NHTTPS\|CHECK\|svg-external-paint-rejected\|ok=1',start,30);d.idle(loaded);chunk=d.output()[start:]
      assert 'IMAGE|ERROR|svg-external-or-unknown-paint-reference' in chunk and 'IMAGE|DECODE|mime=image/svg+xml' not in chunk,chunk[-2000:]
      start=d.address('/svg-active.html');active=d.wait(r'NHTTPS\|CHECK\|svg-active-rejected\|ok=1',start,30);d.idle(active);chunk=d.output()[start:]
      assert 'IMAGE|ERROR|svg-active-or-external' in chunk and 'IMAGE|DECODE|mime=image/svg+xml' not in chunk,chunk[-2000:]
      start=d.address('/svg-onload.html');onload=d.wait(r'NHTTPS\|CHECK\|svg-onload-rejected\|ok=1',start,30);d.idle(onload);chunk=d.output()[start:]
      assert 'IMAGE|ERROR|' in chunk and 'IMAGE|DECODE|mime=image/svg+xml' not in chunk,chunk[-2000:]
      start=d.address('/svg-external.html');external=d.wait(r'NHTTPS\|CHECK\|svg-external-rejected\|ok=1',start,30);d.idle(external);chunk=d.output()[start:]
      assert 'IMAGE|ERROR|' in chunk and 'IMAGE|DECODE|mime=image/svg+xml' not in chunk and 'file:///private/fixture' not in chunk,chunk[-2000:]
      start=d.address('/svg-large.html');large=d.wait(r'NHTTPS\|CHECK\|svg-size-bounded\|ok=1',start,30);d.idle(large);chunk=d.output()[start:]
      assert 'IMAGE|DECODE|mime=image/svg+xml|width=128|height=1' in chunk,chunk[-2000:]
      result['checks'].append('upstream SVG path parser covers line, cubic, quadratic, smooth and elliptical-arc commands through bounded tiny-skia rasterization');result['checks'].append('viewBox fitting, root metadata, group inheritance, #RGB and inline fill styles render within a 128-pixel raster');result['checks'].append('local SVG linearGradient paint server with two stops decodes and reaches scanout');result['checks'].append('six bounded user-space gradients, stop opacity, local xlink symbol paths and translate use render to scanout');result['checks'].append('remote xlink use targets are rejected before fetch or decode');result['checks'].append('embedded scripts, event handlers, external references and unsafe source remain rejected');result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_PUBLIC_PROBE_ONLY'):
      assert os.getenv('LADYBIRD_PUBLIC_PROBE'), 'focused public probe requires a named target'
      start=d.address('/probe-exception.html');d.wait(r'SCRIPT\|DIAGNOSTIC\|[^\r\n]*nexatrode-diagnostic-fixture',start,30);d.settled(start)
      start=d.address('/domtokenlist.html');d.wait(r'NHTTPS\|CHECK\|domtokenlist\|ok=1',start,30);d.idle(start);result['checks'].append('upstream DOMTokenList classList contains/add/remove/toggle/replace behavior')
      if os.getenv('LADYBIRD_CSS_RULES_1024_TEST'):
       start=d.address('/rules-257.html');d.wait(r'NHTTPS\|PAGE\|url=[^\r\n]*rules-257.html',start,60);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:];result['checks'].append('257 linked CSS rules accepted under 1024-rule profile')
       start=d.address('/rules-1025.html');d.wait(r'SITE\|PAGE-ERROR\|reason=Too many CSS rules for this browser profile',start,60);result['checks'].append('1025 linked CSS rules rejected recoverably')
      if os.getenv('LADYBIRD_FLEX_BLOCK_FALLBACK_TEST'):
       start=d.address('/display-flex.html');d.wait(r'NHTTPS\|PAGE\|url=[^\r\n]*display-flex.html',start,60);d.idle(start);result['checks'].append('CSS flex container survives explicit block-layout fallback')
      url={'rfc':'https://www.rfc-editor.org/','wiki':'https://en.wikipedia.org/wiki/HTML','mozilla':'https://www.mozilla.org/'}.get(os.getenv('LADYBIRD_PUBLIC_PROBE'))
      assert url, 'unknown focused public probe target'
      start=d.address(url)
      try:
       page_end=d.wait(r'NHTTPS\|PAGE\|url=[^\r\n]+|NHTTPS\|NAVIGATION-FAILED',start,100)
       chunk=d.output()[start:]
       if 'NHTTPS|PAGE|url=' in chunk and 'SITE|PAGE-ERROR' not in chunk:
        try:d.wait(r'SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR',page_end,settle_timeout)
        except TimeoutError:pass
       chunk=d.output()[start:]
       (STAGE/'public-probe-trace.log').write_text(chunk)
       result['public_probe']=[dict(url=url,**classify_public_probe(chunk))]
      except TimeoutError:
       result['public_probe']=[dict(url=url,loaded=False,errors=['navigation timeout'])]
      (STAGE/'public-probe.json').write_text(json.dumps(result['public_probe'],indent=2)+'\n')
      result['checks'].append('focused live HTTPS probe completed with guest fault monitoring')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_SVG_NAMESPACE_TEST'):
      assert os.getenv('LADYBIRD_TOKENIZER_1M_TEST') and os.getenv('LADYBIRD_NODE_LIMIT_CANDIDATE'), 'SVG namespace test requires isolated bounded parser candidate'
      start=d.address('/svg-namespace.html');d.wait(r'NHTTPS\|CHECK\|svg-namespace\|ok=1',start,40);d.idle(start)
      start=d.address('/unsupported-math.html');d.wait(r'SITE\|PAGE-ERROR\|reason=Inline SVG or MathML is not supported yet',start,40)
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,60);d.idle(start)
      result['checks'].append('upstream HTML parser creates SVG namespace DOM nodes with bounded attributes; MathML remains recoverably rejected')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_IMAGE_CORS_ONLY_TEST'):
      cfg=json.loads((STAGE/'fixture.json').read_text());request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
      expected='https://10.0.2.2:'+str(cfg['good_port']);start=d.address('/cors-images.html')
      for ident,ok in (('allow',1),('deny',0),('wrong',0),('credential',0),('plain',1)):
       d.wait(r'NHTTPS\|CHECK\|cors-image-'+ident+r'\|ok='+str(ok),start,40)
      d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      assert all(any(r['path']=='/cors-image-'+name+'.png' and r['origin']==expected for r in rows) for name in ('allow','deny','wrong')),rows
      allow_rows=[r for r in rows if r['path']=='/cors-image-allow.png']
      assert sum(r['origin']==expected for r in allow_rows)==2,allow_rows
      assert sum(r['origin'] is None for r in allow_rows)==1,allow_rows
      result['checks'].append('anonymous CORS images honor ACAO; unauthorized CORS images fail; no-CORS images load as opaque resources')
      offset=request_log.stat().st_size;start=d.address('/cors-image-redirects.html');d.wait(r'NHTTPS\|CHECK\|cors-image-redirect-allowed\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|cors-image-redirect-denied\|ok=1',start,40);d.wait(r'NHTTPS\|CORS-REDIRECT-DENIED',start,40);d.idle(start)
      rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      assert any(r['path']=='/cors-image-redirect-allow.png' and r['origin']==expected for r in rows),rows
      assert any(r['path']=='/cors-image-allow.png' and r['port']==cfg['bad_port'] and r['origin']==expected for r in rows),rows
      assert any(r['path']=='/cors-image-redirect-deny.png' and r['origin']==expected for r in rows),rows
      assert not any(r['path']=='/cors-image-redirected-deny.png' for r in rows),rows
      result['checks'].append('image CORS redirect follows an authorized hop and stops before an unauthorized destination')
      offset=request_log.stat().st_size;start=d.address('/cors-image-cache.html');d.wait(r'NHTTPS\|CHECK\|cors-image-cache-allowed\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|cors-image-cache-no-cors\|ok=1',start,40);d.idle(start)
      rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      allow_rows=[r for r in rows if r['path']=='/cors-image-allow.png']
      assert sum(r['origin']==expected for r in allow_rows)==1,allow_rows
      assert sum(r['origin'] is None for r in allow_rows)==1,allow_rows
      result['checks'].append('shared image cache keeps CORS and no-CORS request modes isolated')
      result['passed']=True
      raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_SRI_ONLY_TEST'):
      start=d.address('/sri-malformed.html');done=d.wait(r'NHTTPS\|CHECK\|sri-malformed\|ok=1',start,40);d.idle(done)
      chunk=d.output()[start:];assert 'PARSER|SCOPE-OWNER|' not in chunk and 'LADYBIRD|FAIL|' not in chunk,chunk[-2500:]
      assert 'LINK|COMPLETE|url=https://' in chunk and 'sri-good.css|ok=1' in chunk and 'sri-bad.css|ok=1' in chunk,chunk[-2500:]
      result['checks'].append('malformed script and stylesheet SRI metadata is handled without parser-owner faults; recognized mismatches remain blocked')
      result['passed']=True
      raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_OUTER_HTML_ONLY_TEST'):
      start=d.address('/inner-html.html')
      for check in ('present','replaces-children','parses-nested-markup','serializes-fragment','inserted-script-inert','null-clears'):
       d.wait(r'NHTTPS\|CHECK\|inner-html-'+check+r'\|ok=1',start,40)
      d.idle(start)
      start=d.address('/outer-html.html')
      for check in ('present','replaces-element','nested-markup','serializes-element','inserted-script-inert','detached-noop','document-parent-denied','null-removes'):
       d.wait(r'NHTTPS\|CHECK\|outer-html-'+check+r'\|ok=1',start,40)
      d.idle(start)
      result['checks'].append('upstream innerHTML and outerHTML parsing, serialization, replacement, exception, null conversion and inert-script behavior')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_PARENT_NODE_TEST'):
      start=d.address('/parent-node-methods.html');d.wait(r'NHTTPS\|CHECK\|parent-node-methods\|ok=1',start,40);d.idle(start)
      result['checks'].append('upstream Element ParentNode append, prepend and replaceChildren methods preserve ordering and parentage')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_CHILD_NODE_TEST'):
      start=d.address('/child-node-methods.html');d.wait(r'NHTTPS\|CHECK\|child-node-methods\|ok=1',start,40);d.idle(start)
      result['checks'].append('upstream Element ChildNode before, after, replaceWith and remove preserve sibling order, parentage and detached no-op behavior')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_NODE_MIXIN_INTERFACES_TEST'):
      start=d.address('/node-mixin-interfaces.html')
      checks=('document-append','document-prepend','document-replaceChildren','document-parent-node','document-fragment-parent-node','character-data-child-node','document-type-child-node')
      for check in checks:
       d.wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=[01]',start,40)
      d.idle(start)
      observed=d.output()[start:]
      failures=[check for check in checks if not re.search(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',observed)]
      assert not failures, 'Node mixin interface checks failed: '+', '.join(failures)
      result['checks'].append('ParentNode methods on Document and DocumentFragment; ChildNode methods on CharacterData and DocumentType')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_SESSION_STORAGE_TEST'):
      start=d.address('/session-storage.html')
      for check in ('secure-context','window-origin'):
       d.wait(r'NHTTPS\|CHECK\|'+check+r'\|ok=[01]',start,40)
      security_output=d.output()[start:]
      security_failures=[check for check in ('secure-context','window-origin') if not re.search(r'NHTTPS\|CHECK\|'+check+r'\|ok=1',security_output)]
      assert not security_failures, 'secure context/origin checks failed: '+', '.join(security_failures)
      for check in ('api','write'):
       d.wait(r'NHTTPS\|CHECK\|session-storage-'+check+r'\|ok=[01]',start,40)
      observed=d.output()[start:]
      failures=[check for check in ('api','write') if not re.search(r'NHTTPS\|CHECK\|session-storage-'+check+r'\|ok=1',observed)]
      assert not failures, 'sessionStorage API/write checks failed: '+', '.join(failures)
      d.wait(r'NHTTPS\|CHECK\|session-storage-remove-clear\|ok=1',start,40)
      for check in ('api','write','remove-clear'):
       d.wait(r'NHTTPS\|CHECK\|local-storage-'+check+r'\|ok=[01]',start,40)
      local_output=d.output()[start:]
      failures=[check for check in ('api','write','remove-clear') if not re.search(r'NHTTPS\|CHECK\|local-storage-'+check+r'\|ok=1',local_output)]
      assert not failures, 'localStorage API checks failed: '+', '.join(failures)
      next_start=d.address('/session-storage-next.html')
      d.wait(r'NHTTPS\|CHECK\|session-storage-navigation-retained\|ok=[01]',next_start,40)
      d.wait(r'NHTTPS\|CHECK\|local-storage-navigation-retained\|ok=[01]',next_start,40)
      next_output=d.output()[next_start:]
      assert re.search(r'NHTTPS\|CHECK\|session-storage-navigation-retained\|ok=1',next_output), 'sessionStorage did not survive same-tab navigation'
      assert re.search(r'NHTTPS\|CHECK\|local-storage-navigation-retained\|ok=1',next_output), 'localStorage did not survive same-tab navigation'
      cfg=json.loads((STAGE/'fixture.json').read_text())
      cross_start=d.address('https://10.0.2.2:'+str(cfg['bad_port'])+'/session-storage-cross.html')
      d.wait(r'NHTTPS\|CHECK\|session-storage-origin-isolated\|ok=[01]',cross_start,40)
      d.wait(r'NHTTPS\|CHECK\|local-storage-origin-isolated\|ok=[01]',cross_start,40)
      cross_output=d.output()[cross_start:]
      assert re.search(r'NHTTPS\|CHECK\|session-storage-origin-isolated\|ok=1',cross_output), 'sessionStorage leaked across origins'
      assert re.search(r'NHTTPS\|CHECK\|local-storage-origin-isolated\|ok=1',cross_output), 'localStorage leaked across origins'
      return_start=d.address('/session-storage-return.html')
      d.wait(r'NHTTPS\|CHECK\|session-storage-origin-restored\|ok=[01]',return_start,40)
      d.wait(r'NHTTPS\|CHECK\|local-storage-origin-restored\|ok=[01]',return_start,40)
      return_output=d.output()[return_start:]
      assert re.search(r'NHTTPS\|CHECK\|session-storage-origin-restored\|ok=1',return_output), 'same-origin sessionStorage was lost after cross-origin navigation'
      assert re.search(r'NHTTPS\|CHECK\|local-storage-origin-restored\|ok=1',return_output), 'same-origin localStorage was lost after cross-origin navigation'
      d.idle(return_start)
      result['checks'].append('upstream sessionStorage and localStorage APIs; same-tab retention across same-origin navigation; origin isolation and return across trusted different-port navigation')
      result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_FRAGMENT_SET_TEST'):
      assert os.getenv('LADYBIRD_ADJACENT_HTML_TEST'), 'combined fragment test requires insertAdjacentHTML coverage'
      start=d.address('/adjacent-html.html');d.wait(r'NHTTPS\|CHECK\|adjacent-html\|ok=1',start,40);d.idle(start)
      start=d.address('/inner-html.html')
      for check in ('present','replaces-children','parses-nested-markup','serializes-fragment','inserted-script-inert','null-clears'):
       d.wait(r'NHTTPS\|CHECK\|inner-html-'+check+r'\|ok=1',start,40)
      d.idle(start)
      start=d.address('/outer-html.html')
      for check in ('present','replaces-element','nested-markup','serializes-element','inserted-script-inert','detached-noop','document-parent-denied','null-removes'):
       d.wait(r'NHTTPS\|CHECK\|outer-html-'+check+r'\|ok=1',start,40)
      d.idle(start)
      result['checks'].append('upstream insertAdjacentHTML, innerHTML and outerHTML parsing, serialization, replacement, exceptions, null conversion and inert-script behavior')
      result['passed']=True;raise _FocusedSmokeComplete()
     start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);d.wait(r'RESOURCE\|DESTINATION\|style',start);d.wait(r'RESOURCE\|DESTINATION\|script',start);d.wait(r'RESOURCE\|DESTINATION\|image',start);result['checks'].append('fixture HTTPS resources carry script, style and image destinations')
     if os.getenv('LADYBIRD_NODES_4096_TEST'):
      for _ in range(3):
       start=d.address('/nodes-3000.html');d.wait(r'NHTTPS\|CHECK\|nodes-3000\|ok=1',start,60);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:]
      start=d.address('/nodes-4300.html');d.wait(r'SITE\|PAGE-ERROR\|reason=HTML exceeds the native page limit',start,60)
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,60);d.idle(start);result['checks'].append('three 3000-node pages, 4300-node rejection and subsequent recovery')
     if os.getenv('LADYBIRD_BOXES_2200_TEST'):
      import re
      start=d.address('/boxes-2200.html');ready=d.wait(r'NHTTPS\|CHECK\|boxes-2200\|ok=1',start,60);d.idle(ready);chunk=d.output()[start:];counts=[int(x) for x in re.findall(r'PAINT\|CAPTURE\|\d+\|boxes=(\d+)',chunk)];assert counts and max(counts)>2048,counts
      before=d.csnapshot('boxes-before');pixel=(102*2*1600+62*2)*3;assert before[pixel:pixel+3]==bytes((255,0,0)),before[pixel:pixel+3];cursor=len(d.output());d.keys(['pgdn']);scrolled=d.wait(r'BROWSER\|SCROLL\|y=(?:[1-9]\d*)',cursor,30);d.wait(r'PAINT\|FRAME\|',scrolled,30);after=d.csnapshot('boxes-after');assert after[pixel:pixel+3]==bytes((0,255,0)),after[pixel:pixel+3];assert 'SITE|PAGE-ERROR' not in d.output()[start:];result['checks'].append('more than 2048 styled layout boxes paint and scroll')
     if os.getenv('LADYBIRD_TEXT_3300_TEST'):
      import re
      for trial in range(3):
       start=d.address('/text-3300.html');ready=d.wait(r'NHTTPS\|CHECK\|text-3300\|ok=1',start,90);d.idle(ready);chunk=d.output()[start:];captures=re.findall(r'PAINT\|CAPTURE\|\d+\|boxes=(\d+)\|glyphs=(\d+)',chunk);assert captures and max(int(glyphs) for _,glyphs in captures)>=4400,captures;assert 'SITE|PAGE-ERROR' not in chunk
       cursor=len(d.output());d.keys(['pgdn']);scrolled=d.wait(r'BROWSER\|SCROLL\|y=(?:[1-9]\d*)',cursor,30);d.wait(r'PAINT\|FRAME\|',scrolled,30)
      start=d.address('/index.html');ready=d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,60);d.idle(ready);result['checks'].append('three 3300-node styled text pages render, scroll and recover')
     if os.getenv('LADYBIRD_LARGE_IMAGE_TEST'):
      start=d.address('/image-large.html');d.wait(r'NHTTPS\|CHECK\|large-image-page\|ok=1',start,90);loaded=d.wait(r'NHTTPS\|CHECK\|large-image-load\|ok=1',start,90);d.idle(loaded);chunk=d.output()[start:];assert 'IMAGE|DECODE|mime=image/png' in chunk and 'SITE|PAGE-ERROR' not in chunk;result['checks'].append('large styled page decodes image and updates DOM on load')
      import gates
      path='/fragments-large-image-slow.png';gates.arm(path);start=d.address('/image-large-pending.html');d.wait(r'NHTTPS\|CHECK\|large-pending-start\|ok=1',start,60);gates.wait_entered(path,20)
      after=d.address('/index.html');gates.release(path);commit=d.wait(r'HISTORY\|COMMIT\|[^\r\n]*url=https://10\.0\.2\.2:[0-9]+/index\.html',after,100);ready=d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',commit,100);d.idle(ready);chunk=d.output()[after:];retired=d.output()[commit:];assert 'NHTTPS|CHECK|large-retired-load' not in retired and 'NHTTPS|CHECK|large-retired-error' not in retired;assert 'NHTTPS|CANCELED|count=1' in chunk and 'IMAGE|RETIRED|decoded-bytes=0' in chunk;result['checks'].append('pending image on large page canceled and retired without callbacks after replacement')
     if os.getenv('LADYBIRD_INLINE_EVENT_TEST'):
      start=d.address('/inline-event-load.html');d.wait(r'NHTTPS\|CHECK\|inline-event-ready\|ok=1',start,15);loaded=d.wait(r'NHTTPS\|CHECK\|inline-event-load\|ok=1',start,15);d.idle(loaded);result['checks'].append('inline onload handler receives the event and image this binding')
     if os.getenv('LADYBIRD_UPSTREAM_MIME_TEST'):
      start=d.address('/mime-multiple-accept.html');d.wait(r'NHTTPS\|CHECK\|mime-multiple-accept\|ok=1',start,20)
      start=d.address('/mime-multiple-reject.html');failed=d.wait(r'NHTTPS\|NAVIGATION-FAILED',start,20);assert 'NHTTPS|CHECK|mime-multiple-reject-executed' not in d.output()[start:failed]
      after=d.address('/index.html');ready=d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',after,30);d.idle(ready);result['checks'].append('upstream MIME extraction handles repeated Content-Type and recovers after rejection')
     if os.getenv('LADYBIRD_SUBRESOURCE_MIME_TEST'):
      start=d.address('/mime-subresources.html');d.wait(r'NHTTPS\|CHECK\|mime-resources\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|mime-image-good\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|mime-image-bad\|ok=1',start,40);d.idle(start);result['checks'].append('MIME parameters and javascript essence accepted for script, style and image; incorrect types rejected')
     if os.getenv('LADYBIRD_CSS_CHARSET_TEST'):
      start=d.address('/css-charset.html');ready=d.wait(r'NHTTPS\|CHECK\|css-charset-ready\|ok=1',start,40);d.idle(ready);raw=d.csnapshot('css-charset');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),('stylesheet charset rendering',raw[pixel:pixel+3]);result['checks'].append('HTTP charset decodes non-ASCII stylesheet selector before painting')
     if os.getenv('LADYBIRD_SCRIPT_CHARSET_TEST'):
      start=d.address('/script-charset.html');d.wait(r'NHTTPS\|CHECK\|script-charset\|ok=1',start,40);d.idle(start);result['checks'].append('classic scripts honor HTTP charset and UTF-8 byte-order-mark precedence')
     if os.getenv('LADYBIRD_SCRIPT_SRI_TEST'):
      start=d.address('/script-sri.html');ready=d.wait(r'NHTTPS\|CHECK\|script-sri\|ok=1',start,40);d.idle(ready);result['checks'].append('matching script integrity executes, mismatching integrity blocks, absent integrity executes')
      if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY') or os.getenv('LADYBIRD_SRI_TRUST_SECONDARY'):
       start=d.address('/script-sri-cors.html');ready=d.wait(r'NHTTPS\|CHECK\|sri-cors\|ok=1',start,40);d.idle(ready);result['checks'].append('cross-origin scripts require successful CORS and matching integrity')
      import gates
      path='/fragments-sri-slow.js';gates.arm(path);start=d.address('/script-sri-inflight.html');ready=d.wait(r'NHTTPS\|CHECK\|sri-ready\|ok=1',start,30);gates.wait_entered(path,15);d.keys(['m']);mutated=d.wait(r'NHTTPS\|CHECK\|sri-mutated\|ok=1',ready,30);assert 'NHTTPS|CHECK|sri-inflight' not in d.output()[start:];gates.release(path);done=d.wait(r'NHTTPS\|CHECK\|sri-inflight\|ok=1',mutated,40);d.idle(done);result['checks'].append('script integrity captured before in-flight attribute mutation')
     if os.getenv('LADYBIRD_STYLE_SRI_TEST'):
      for label in ('good','bad','plain'):
       start=d.address('/style-sri-'+label+'.html');ready=d.wait(r'NHTTPS\|CHECK\|style-sri-'+label+r'\|ok=1',start,40);d.idle(ready)
       if label!='bad':
        raw=d.csnapshot('style-sri-'+label);pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),(label,raw[pixel:pixel+3])
      result['checks'].append('stylesheet integrity matches render, mismatches reject and absent metadata renders')
      import gates
      path='/fragments-style-sri-slow.css';gates.arm(path);start=d.address('/style-sri-inflight.html');ready=d.wait(r'NHTTPS\|CHECK\|style-sri-ready\|ok=1',start,30);gates.wait_entered(path,15);d.keys(['m']);mutated=d.wait(r'NHTTPS\|CHECK\|style-sri-mutated\|ok=1',ready,30);assert 'NHTTPS|CHECK|style-sri-inflight' not in d.output()[start:];gates.release(path);done=d.wait(r'NHTTPS\|CHECK\|style-sri-inflight\|ok=1',mutated,40);d.idle(done);raw=d.csnapshot('style-sri-inflight');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3];result['checks'].append('stylesheet integrity captured before in-flight attribute mutation')
      if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY') or os.getenv('LADYBIRD_SRI_TRUST_SECONDARY'):
       for label in ('good','bad','deny'):
        start=d.address('/style-sri-cors-'+label+'.html');ready=d.wait(r'NHTTPS\|CHECK\|style-sri-cors-'+label+r'\|ok=1',start,40);d.idle(ready)
        if label=='good':
         raw=d.csnapshot('style-sri-cors-good');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3]
       result['checks'].append('cross-origin stylesheet requires successful CORS and matching integrity')
     if os.getenv('LADYBIRD_SRI_REDIRECT_TEST'):
      request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
      start=d.address('/script-sri-redirect.html');ready=d.wait(r'NHTTPS\|CHECK\|script-sri-redirect\|ok=1',start,40);d.idle(ready)
      for label in ('good','bad'):
       start=d.address('/style-sri-redirect-'+label+'.html');ready=d.wait(r'NHTTPS\|CHECK\|style-sri-redirect-'+label+r'\|ok=1',start,40);d.idle(ready)
       if label=='good':
        raw=d.csnapshot('style-sri-redirect-good');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3]
      rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];paths={r['path'] for r in rows};assert {'/sri-redirect-good.js','/sri-good.js','/sri-redirect-bad.js','/sri-bad.js','/sri-redirect-good.css','/sri-good.css','/sri-redirect-bad.css','/sri-bad.css'}<=paths,paths
      result['checks'].append('same-origin redirects apply integrity to final script and stylesheet bytes')
     if os.getenv('LADYBIRD_SRI_CROSS_REDIRECT_TEST'):
      request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
      start=d.address('/script-sri-cross-hop.html');ready=d.wait(r'NHTTPS\|CHECK\|sri-cross-hop\|ok=1',start,50);d.idle(ready)
      for label in ('good','bad','deny'):
       start=d.address('/style-sri-cross-hop-'+label+'.html');ready=d.wait(r'NHTTPS\|CHECK\|style-sri-cross-hop-'+label+r'\|ok=1',start,50);d.idle(ready)
       if label=='good':
        raw=d.csnapshot('style-sri-cross-hop-good');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3]
      cfg=json.loads((STAGE/'fixture.json').read_text());rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];origin='https://10.0.2.2:'+str(cfg['good_port'])
      for ext in ('js','css'):
       for label in ('good','bad','deny'):
        path='/sri-cors-'+label+'.'+ext;assert any(r['path']==path and r['port']==cfg['bad_port'] and r['origin']==origin for r in rows),(path,rows)
      result['checks'].append('cross-origin redirect checks CORS and final integrity for scripts and stylesheets')
     if os.getenv('LADYBIRD_SRI_EVENTS_TEST'):
      start=d.address('/sri-events.html');d.wait(r'NHTTPS\|CHECK\|sri-events-ready\|ok=1',start,40);done=d.wait(r'NHTTPS\|CHECK\|sri-events\|ok=1',start,40);d.idle(done);result['checks'].append('dynamic integrity-protected scripts and sheets deliver load or error appropriately')
     if os.getenv('LADYBIRD_SRI_MALFORMED_TEST'):
      start=d.address('/sri-malformed.html');done=d.wait(r'NHTTPS\|CHECK\|sri-malformed\|ok=1',start,40);d.idle(done);raw=d.csnapshot('sri-malformed');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3];result['checks'].append('malformed integrity metadata does not crash or bypass a recognized mismatch')
     if os.getenv('LADYBIRD_SRI_STRONG_TEST'):
      start=d.address('/sri-strong.html');done=d.wait(r'NHTTPS\|CHECK\|sri-strong\|ok=1',start,40);d.idle(done)
      for label in ('384','512','strong-bad'):
       start=d.address('/style-sri-strong-'+label+'.html');done=d.wait(r'NHTTPS\|CHECK\|style-sri-strong-'+label+r'\|ok=1',start,40);d.idle(done)
       if label!='strong-bad':
        raw=d.csnapshot('style-sri-strong-'+label);pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3]
      result['checks'].append('SHA-384 and SHA-512 resource integrity and strongest-hash precedence')
     if os.getenv('LADYBIRD_SRI_CHAIN_TEST'):
      request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
      start=d.address('/script-sri-chain.html');done=d.wait(r'NHTTPS\|CHECK\|sri-chain\|ok=1',start,50);d.idle(done)
      for label in ('good','bad','deny'):
       start=d.address('/style-sri-chain-'+label+'.html');done=d.wait(r'NHTTPS\|CHECK\|style-sri-chain-'+label+r'\|ok=1',start,50);d.idle(done)
       if label=='good':
        raw=d.csnapshot('style-sri-chain-good');pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),raw[pixel:pixel+3]
      cfg=json.loads((STAGE/'fixture.json').read_text());rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];origin='https://10.0.2.2:'+str(cfg['good_port'])
      for ext in ('js','css'):
       for label in ('good','bad','deny'):
        hop='/sri-chain-hop-'+label+'.'+ext;final='/sri-chain-final-'+label+'.'+ext
        assert any(r['path']==hop and r['port']==cfg['bad_port'] and r['origin']==origin for r in rows),(hop,rows)
        assert any(r['path']==final and r['port']==cfg['good_port'] and r['origin']=='null' for r in rows),(final,rows)
      result['checks'].append('tainted-origin redirect chain enforces CORS and final integrity for scripts and styles')
     if os.getenv('LADYBIRD_SRI_RETIRE_TEST'):
      import gates
      for resource,page,ready_marker,forbidden in (('/fragments-sri-slow.js','/script-sri-inflight.html','sri-ready','sri-inflight'),('/fragments-style-sri-slow.css','/style-sri-inflight.html','style-sri-ready','style-sri-inflight')):
       gates.arm(resource);start=d.address(page);d.wait(r'NHTTPS\|CHECK\|'+ready_marker+r'\|ok=1',start,40);gates.wait_entered(resource,15)
       after=d.address('/index.html');gates.release(resource);commit=d.wait(r'HISTORY\|COMMIT\|[^\r\n]*url=https://10\.0\.2\.2:[0-9]+/index\.html',after,100);ready=d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',commit,100);d.idle(ready);chunk=d.output()[after:ready];assert 'NHTTPS|CANCELED|count=1' in chunk,chunk[-2000:];assert 'NHTTPS|CHECK|'+forbidden not in d.output()[commit:]
      result['checks'].append('navigation cancels pending integrity-protected resources and suppresses callbacks after commit')
     if os.getenv('LADYBIRD_SCRIPT_CHARSET_ATTRIBUTE_TEST'):
      start=d.address('/script-charset-attribute.html');d.wait(r'NHTTPS\|CHECK\|script-charset-attribute\|ok=1',start,40);d.idle(start);result['checks'].append('classic script charset attribute, response header precedence and invalid-label fallback')
     if os.getenv('LADYBIRD_SCRIPT_CHARSET_INFLIGHT_TEST'):
      import gates
      path='/fragments-charset-slow.js';gates.arm(path);start=d.address('/script-charset-inflight.html');ready=d.wait(r'NHTTPS\|CHECK\|script-charset-ready\|ok=1',start,30);gates.wait_entered(path,15);d.keys(['m']);mutated=d.wait(r'NHTTPS\|CHECK\|script-charset-mutated\|ok=1',ready,30);assert 'NHTTPS|CHECK|script-charset-inflight' not in d.output()[start:];gates.release(path);done=d.wait(r'NHTTPS\|CHECK\|script-charset-inflight\|ok=1',mutated,40);d.idle(done);result['checks'].append('script charset captured before in-flight attribute mutation')
     if os.getenv('LADYBIRD_HTML_CHARSET_TEST'):
      for path,label in (('/html-charset.html','html-charset'),('/html-bom.html','html-bom'),('/html-utf8.html','html-utf8')):
       start=d.address(path);d.wait(r'NHTTPS\|CHECK\|'+label+r'\|ok=1',start,40);d.idle(start)
      result['checks'].append('top-level HTML honors HTTP charset and UTF-8 BOM precedence in controlled cases')
     if os.getenv('LADYBIRD_DOCUMENT_ENCODING_TEST'):
      for suffix in ('legacy','bom'):
       start=d.address('/html-dependent-'+suffix+'.html');ready=d.wait(r'NHTTPS\|CHECK\|html-dependent-'+suffix+r'\|ok=1',start,40);d.idle(ready);raw=d.csnapshot('html-dependent-'+suffix);pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),('document encoding stylesheet',suffix,raw[pixel:pixel+3])
      result['checks'].append('document encoding propagates to charset-less scripts and styles including BOM override')
     if os.getenv('LADYBIRD_HTML_META_CHARSET_TEST'):
      for label in ('html-meta-charset','html-meta-pragma','html-meta-http-priority'):
       start=d.address('/'+label+'.html');d.wait(r'NHTTPS\|CHECK\|'+label+r'\|ok=1',start,40);d.idle(start)
      result['checks'].append('HTML meta prescan honors charset, pragma, comments and HTTP precedence')
      for suffix in ('meta','meta-bom'):
       start=d.address('/html-dependent-'+suffix+'.html');ready=d.wait(r'NHTTPS\|CHECK\|html-dependent-'+suffix+r'\|ok=1',start,40);d.idle(ready);raw=d.csnapshot('html-dependent-'+suffix);pixel=(102*2*1600+62*2)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)),('meta document encoding stylesheet',suffix,raw[pixel:pixel+3])
      result['checks'].append('meta document encoding reaches dependent scripts and styles; BOM overrides meta')
     if os.getenv('LADYBIRD_BODY_CHILDREN_TEST'):
      start=d.address('/document-body-children.html');d.wait(r'NHTTPS\|CHECK\|document-body-children\|ok=1',start,30);d.idle(start);result['checks'].append('document.body and live element.children reflect DOM mutations')
     if os.getenv('LADYBIRD_ADJACENT_HTML_TEST'):
      start=d.address('/adjacent-html.html');d.wait(r'NHTTPS\|CHECK\|adjacent-html\|ok=1',start,40);d.idle(start);result['checks'].append('insertAdjacentHTML positions, exceptions and inert inserted script')
      if os.getenv('LADYBIRD_FRAGMENT_SET_TEST'):
       start=d.address('/inner-html.html')
       for check in ('present','replaces-children','parses-nested-markup','serializes-fragment','inserted-script-inert','null-clears'):
        d.wait(r'NHTTPS\|CHECK\|inner-html-'+check+r'\|ok=1',start,40)
       d.idle(start)
       start=d.address('/outer-html.html')
       for check in ('present','replaces-element','nested-markup','serializes-element','inserted-script-inert','detached-noop','document-parent-denied','null-removes'):
        d.wait(r'NHTTPS\|CHECK\|outer-html-'+check+r'\|ok=1',start,40)
       d.idle(start)
       result['checks'].append('combined upstream insertAdjacentHTML, innerHTML and outerHTML fragment insertion, serialization, exceptions, null conversion and inert-script behavior')
       result['passed']=True
       raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_INNER_HTML_TEST'):
      start=d.address('/inner-html.html')
      for check in ('present','replaces-children','parses-nested-markup','serializes-fragment','inserted-script-inert','null-clears'):
       d.wait(r'NHTTPS\|CHECK\|inner-html-'+check+r'\|ok=1',start,40)
      d.idle(start);result['checks'].append('upstream Element.innerHTML getter/setter parse and serialize nested fragments, replace children, keep inserted scripts inert, and apply legacy null-to-empty conversion')
     if os.getenv('LADYBIRD_OUTER_HTML_TEST'):
      start=d.address('/outer-html.html')
      for check in ('present','replaces-element','nested-markup','serializes-element','inserted-script-inert','detached-noop','document-parent-denied','null-removes'):
       d.wait(r'NHTTPS\|CHECK\|outer-html-'+check+r'\|ok=1',start,40)
      d.idle(start);result['checks'].append('upstream Element.outerHTML getter/setter serialize and replace attached elements, preserve sibling order, keep inserted scripts inert, no-op on detached nodes, reject Document-parent replacement, and convert null to empty')
      if os.getenv('LADYBIRD_OUTER_HTML_ONLY_TEST'):
       result['passed']=True;raise _FocusedSmokeComplete()
     if os.getenv('LADYBIRD_CSP_GUARD_TEST'):
      request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0;start=d.address('/csp-protected.html');error=d.wait(r'SITE\|PAGE-ERROR\|reason=Content Security Policy is not supported yet',start,15)
      d.wait(r'NHTTPS\|PAGE\|url=',error,30);chunk=d.output()[start:];assert 'NHTTPS|CHECK|csp-inline-executed' not in chunk and 'NHTTPS|CHECK|csp-external-executed' not in chunk;assert '/csp-forbidden.js' not in request_log.read_text()[offset:];
      if os.getenv('LADYBIRD_UPSTREAM_HEADER_TEST'): assert 'HTTP|UPSTREAM-HEADER|quoted-list-ok' in chunk
      after=d.address('/index.html');ready=d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',after,30);d.idle(ready);result['checks'].append('CSP-protected response rejected before scripts or subresource requests, with recovery')
      if os.getenv('LADYBIRD_UPSTREAM_HEADER_TEST'): result['checks'].append('upstream HTTP header parser preserved quoted comma in actual response')
     if os.getenv('LADYBIRD_LOADING_PARTIAL_TEST'):
      before=d.csnapshot('loading-before');start=d.address('/loading-slow.html');d.wait(r'PAINT\|LOADING-CHROME\|partial',start,30);after=d.csnapshot('loading-after')
      for y in range(250,600):assert before[(y*1600+200)*3:(y*1600+1200)*3]==after[(y*1600+200)*3:(y*1600+1200)*3],y
      assert any(before[(y*1600+200)*3:(y*1600+1200)*3]!=after[(y*1600+200)*3:(y*1600+1200)*3] for y in range(884,920)), 'loading status did not change'
      d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);result['checks'].append('loading chrome updates while the existing page pixels stay unchanged')
     if os.getenv('LADYBIRD_LOADING_FALLBACK_TEST'):
      for reason in ('missing-frame','changed-capture','changed-scroll'):
       before=d.csnapshot('fallback-before-'+reason);start=d.address('/loading-slow.html?fallback='+reason)
       d.wait(r'PAINT\|LOADING-CHROME\|fallback',start,5);after=d.csnapshot('fallback-after-'+reason)
       for y in range(250,600):assert before[(y*1600+200)*3:(y*1600+1200)*3]==after[(y*1600+200)*3:(y*1600+1200)*3],(reason,y)
       assert any(before[(y*1600+200)*3:(y*1600+1200)*3]!=after[(y*1600+200)*3:(y*1600+1200)*3] for y in range(884,920)), reason
       d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start)
      result['checks'].append('full redraw fallback preserves page and updates status for each stale-frame condition')
     if os.getenv('LADYBIRD_LABEL_DOM_TEST'):
      start=d.address('/label-dom.html');d.wait(r'NHTTPS\|CHECK\|label-dom\|ok=1',start,15);d.idle(start);result['checks'].append('upstream label control lookup supports explicit and nested controls')
     if os.getenv('LADYBIRD_LABEL_CLICK_TEST'):
      start=d.address('/label-click.html');d.wait(r'NHTTPS\|CHECK\|label-click-ready\|ok=1',start,15);d.idle(start);cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(72*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(100*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
      q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|label-click\|ok=1',cursor,10);result['checks'].append('clicking visible label text activates its radio')
      for case in ('cancel','disabled','nested'):
       start=d.address('/label-'+case+'.html');d.wait(r'NHTTPS\|CHECK\|label-'+case+r'-ready\|ok=1',start,15);d.idle(start);cursor=len(d.output())
       q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(72*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(100*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
       q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|label-'+case+r'\|ok=1',cursor,10)
       assert 'NHTTPS|CHECK|label-cancel-change' not in d.output()[start:] and 'NHTTPS|CHECK|label-disabled-control-click' not in d.output()[start:]
      result['checks'].append('label clicks respect canceled events and disabled controls and activate nested controls')
     if os.getenv('LADYBIRD_LABEL_BACKGROUND_TEST'):
      start=d.address('/label-background.html');d.wait(r'NHTTPS\|CHECK\|label-background-ready\|ok=1',start,15);d.idle(start);cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(252*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(120*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
      q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|label-background\|ok=1',cursor,10);result['checks'].append('clicking label background activates its radio')
      start=d.address('/label-link.html');d.wait(r'NHTTPS\|CHECK\|label-link-ready\|ok=1',start,15);d.idle(start);cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(72*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(100*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
      q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|label-link\|ok=1',cursor,10);assert 'NHTTPS|CHECK|label-link-change' not in d.output()[start:];result['checks'].append('interactive link inside label receives click without selecting control')
     if os.getenv('LADYBIRD_LABEL_HIDDEN_TEST'):
      start=d.address('/label-hidden.html');ready=d.wait(r'NHTTPS\|CHECK\|label-hidden-ready\|ok=1',start,15);d.idle(ready);raw=d.csnapshot('label-hidden');pixel=(240*1600+504)*3;assert raw[pixel:pixel+3]!=bytes((255,0,0)), 'hidden label background was painted';cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(72*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(100*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
      q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});after=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',after,30)
      chunk=d.output()[start:];assert 'NHTTPS|CHECK|label-hidden-click' not in chunk and 'NHTTPS|CHECK|label-hidden-change' not in chunk, 'hidden label intercepted the click';result['checks'].append('hidden label text does not receive pointer clicks')
     if os.getenv('LADYBIRD_VISIBILITY_EXTENDED_TEST'):
      start=d.address('/visibility-inline.html');ready=d.wait(r'NHTTPS\|CHECK\|visibility-inline-ready\|ok=1',start,15);d.idle(ready);raw=d.csnapshot('visibility-inline');pixel=(240*1600+504)*3;assert raw[pixel:pixel+3]!=bytes((255,0,0)), 'inline hidden background was painted';cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(72*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(100*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20);q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});after=d.address('/visibility-child.html');ready=d.wait(r'NHTTPS\|CHECK\|visibility-child-ready\|ok=1',after,30)
      chunk=d.output()[start:];assert 'NHTTPS|CHECK|visibility-inline-click' not in chunk and 'NHTTPS|CHECK|visibility-inline-change' not in chunk, 'inline hidden label intercepted the click';d.idle(ready)
      raw=d.csnapshot('visibility-child');pixel=(240*1600+504)*3;assert raw[pixel:pixel+3]==bytes((0,255,0)), ('visible child was not painted',raw[pixel:pixel+3]);cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(252*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(120*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20);q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|visibility-child-click\|ok=1',cursor,10);result['checks'].append('inline hidden label suppressed and visible descendant paints and receives clicks')
     if os.getenv('LADYBIRD_VISIBILITY_FOCUS_TEST'):
      start=d.address('/visibility-focus.html');ready=d.wait(r'NHTTPS\|CHECK\|visibility-focus-ready\|ok=1',start,15);d.idle(ready);d.keys(['tab']);d.wait(r'NHTTPS\|CHECK\|visibility-focus-skip\|ok=1',start,15);d.keys(['tab']);d.wait(r'NHTTPS\|CHECK\|visibility-focus-restored\|ok=1',start,15);d.keys(['spc']);d.keys(['tab']);d.wait(r'NHTTPS\|CHECK\|visibility-focus-after-hide\|ok=1',start,15);assert 'NHTTPS|CHECK|visibility-focus-hidden-change' not in d.output()[start:];result['checks'].append('hidden control rejects focus and activation; Tab finds it after visibility restoration')
     if os.getenv('LADYBIRD_VISIBILITY_TOGGLE_TEST'):
      start=d.address('/visibility-toggle.html');ready=d.wait(r'NHTTPS\|CHECK\|visibility-toggle-ready\|ok=1',start,15);d.idle(ready);raw=d.csnapshot('toggle-before');pixel=(240*1600+504)*3;assert raw[pixel:pixel+3]==bytes((255,0,0)), ('initial label background',raw[pixel:pixel+3])
      d.keys(['h']);hidden=d.wait(r'NHTTPS\|CHECK\|visibility-toggle-hidden\|ok=1',start,15);d.wait(r'PAINT\|FRAME\|',hidden,20);raw=d.csnapshot('toggle-hidden');assert raw[pixel:pixel+3]!=bytes((255,0,0)), 'hidden label background still painted';cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round(252*32767/800)}},{'type':'abs','data':{'axis':'y','value':round(120*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20);q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.keys(['v']);visible=d.wait(r'NHTTPS\|CHECK\|visibility-toggle-visible\|ok=1',start,15);d.wait(r'NHTTPS\|CHECK\|visibility-toggle-before-show\|ok=1',start,15);d.wait(r'PAINT\|FRAME\|',visible,20);raw=d.csnapshot('toggle-visible');assert raw[pixel:pixel+3]==bytes((255,0,0)), 'visible label background not restored';cursor=len(d.output())
      q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});d.wait(r'NHTTPS\|CHECK\|visibility-toggle-click\|ok=1',cursor,10);result['checks'].append('dynamic visibility invalidates rendering and pointer hit regions')
     if os.getenv('LADYBIRD_BACKGROUND_COLOR_ONLY_TEST'):
      start=d.address('/background-color-only.html');ready=d.wait(r'NHTTPS\|CHECK\|background-color-only-ready\|ok=1',start,15);d.idle(ready);raw=d.csnapshot('background-color-only')
      for y,expected in ((102,bytes((255,0,0))),(142,bytes((0,255,0)))):
       pixel=(y*2*1600+62*2)*3;assert raw[pixel:pixel+3]==expected,(y,raw[pixel:pixel+3])
      pixel=(182*2*1600+62*2)*3;assert raw[pixel:pixel+3]!=bytes((0,0,255)), 'unsupported image background was partially applied';assert 'LIBWEB|CSS|background-non-color-unsupported' in d.output()[start:];assert '/background-unsupported.png' not in (STAGE/'requests.jsonl').read_text();result['checks'].append('stylesheet color-only background shorthand paints hex and rgb and rejects image-bearing value')
     if os.getenv('LADYBIRD_RADIO_TEST'):
      start=d.address('/radio-input.html');d.wait(r'NHTTPS\|CHECK\|radio-ready\|ok=1',start,15);d.idle(start);d.keys(['spc']);d.wait(r'NHTTPS\|CHECK\|radio-step-1\|ok=1',start,15);d.keys(['spc']);d.wait(r'NHTTPS\|CHECK\|radio-step-2\|ok=1',start,15);result['checks'].append('radio group exclusivity, keyboard activation and canceled click rollback')
      start=d.address('/radio-dynamic.html')
      for label in ('set-checked','change-name','change-default'):d.wait(r'NHTTPS\|CHECK\|radio-'+label+r'\|ok=1',start,15)
      d.idle(start);result['checks'].append('radio script checked, group name and default checked mutations maintain exclusivity')
      start=d.address('/radio-dirty.html')
      for label in ('same-value','group','false'):d.wait(r'NHTTPS\|CHECK\|radio-dirty-'+label+r'\|ok=1',start,15)
      d.idle(start);result['checks'].append('radio script checked state remains dirty after same-value assignment')
      import re
      start=d.address('/radio-pointer.html');d.wait(r'NHTTPS\|CHECK\|radio-pointer-ready\|ok=1',start,15);d.idle(start)
      def radio_click(name):
       matches=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',d.output()[start:]);assert matches,name
       x,y,w,h=map(float,matches[-1]);cursor=len(d.output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
       q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});return x,y
      before=d.csnapshot('radio-before');cursor=len(d.output());x,y=radio_click('radio-next');d.wait(r'NHTTPS\|CHECK\|radio-pointer\|ok=1',cursor,20);clicked=d.wait(r'FORMS\|CLICK',cursor,20);d.wait(r'PAINT\|FRAME\|',clicked,20);after=d.csnapshot('radio-after');pixel=(round((92+y+6)*2)*1600+round((52+x+6)*2))*3;assert before[pixel:pixel+3]!=after[pixel:pixel+3];radio_click('radio-disabled');d.wait(r'FORMS\|DISABLED-CLICK-IGNORED',start,20);assert 'NHTTPS|CHECK|radio-disabled-click' not in d.output()[start:];result['checks'].append('radio pointer selection redraw and disabled control rejection')
     if os.getenv('LADYBIRD_COOKIE_JS_TEST'):
      start=d.address('/cookie-js.html');d.wait(r'NHTTPS\|CHECK\|cookie-js-write\|ok=1',start,40);d.idle(start)
      start=d.address('/scoped/cookie-js.html');d.wait(r'NHTTPS\|CHECK\|cookie-js-scoped\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|cookie-js-delete\|ok=1',start,40);d.idle(start)
      result['checks'].append('document.cookie set, path isolation, navigation and deletion')
      start=d.address('/cookie-limits.html')
      for label in ('edge','size','attrs-edge','attrs','cleanup'):d.wait(r'NHTTPS\|CHECK\|cookie-limit-'+label+r'\|ok=1',start,40)
      d.idle(start);result['checks'].append('cookie parser input and attribute limits reject excess without breaking normal writes')
      start=d.address('/cookie-capacity.html')
      for label in ('filled','reject','update','delete','reuse'):d.wait(r'NHTTPS\|CHECK\|cookie-cap-'+label+r'\|ok=1',start,40)
      d.idle(start);result['checks'].append('cookie capacity rejects new entries while allowing updates, deletion and slot reuse')
      if os.getenv('LADYBIRD_PAGE_LIMIT_DIAGNOSTICS_TEST'):
       for name in ('adoption','table'):
        start=d.address('/parser-'+name+'.html');d.wait(r'NHTTPS\|CHECK\|parser-'+name+r'\|ok=1',start,60);d.idle(start)
        d.wait(r'PAGE-TOKEN\|tokens=\d+\|peak-created=\d+\|nodes=\d+',start,30)
       result['checks'].append('malformed adoption and table pages parsed with per-token node instrumentation')
      start=d.address('/cookie-response.html');d.wait(r'NHTTPS\|CHECK\|cookie-response\|ok=1',start,40);d.idle(start)
      result['checks'].append('top-level HTTPS Set-Cookie reaches document while HttpOnly remains hidden')
      if os.getenv('LADYBIRD_COOKIE_SEND_TEST'):
       request_log=STAGE/'requests.jsonl'
       offset=request_log.stat().st_size
       start=d.address('/cookie-send-start.html');d.wait(r'NHTTPS\|CHECK\|cookie-send-start\|ok=1',start,40);d.idle(start)
       start=d.address('/cookie-resources.html');d.wait(r'NHTTPS\|CHECK\|cookie-resources\|ok=1',start,60);d.idle(start)
       start=d.address('/cookie-resource-redirect.html');d.wait(r'NHTTPS\|CHECK\|cookie-resource-redirect\|ok=1',start,60);d.idle(start)
       start=d.address('/cookie-error-resource.html');d.wait(r'NHTTPS\|CHECK\|cookie-resource-error\|ok=1',start,60);d.idle(start)
       start=d.address('/cookie-error.html');d.wait(r'NHTTPS\|HTTP-ERROR\|status=503',start,40);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start,40)
       start=d.address('/cookie-after-error.html');d.wait(r'NHTTPS\|CHECK\|cookie-after-error\|ok=1',start,40);d.idle(start)
       start=d.address('/cookie-set-hop');d.wait(r'NHTTPS\|CHECK\|cookie-after-hop\|ok=1',start,60);d.idle(start)
       start=d.address('/cookie-send-next.html');d.wait(r'NHTTPS\|CHECK\|cookie-send-next\|ok=1',start,40);d.idle(start)
       start=d.address('/cookie-send-hop');d.wait(r'NHTTPS\|CHECK\|cookie-send-dest\|ok=1',start,60);d.idle(start)
       rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
       def row(path):
        matches=[r for r in rows if r['path']==path];assert len(matches)==1,(path,len(matches));return matches[0]
       assert row('/cookie-send-next.html')['cookie_visible'] and row('/cookie-send-next.html')['cookie_hidden']
       for path in ('/cookie-resource.css','/cookie-resource.js'):
        assert row(path)['cookie_visible'] and row(path)['cookie_hidden']
       for path in ('/cookie-anonymous.js','/cookie-cross.js'):
        assert not row(path)['cookie_visible'] and not row(path)['cookie_hidden']
       assert row('/cookie-resource-after.js')['resource_hop']
       for path in ('/cookie-anon-hop.js','/cookie-anon-after.js'):
        assert not row(path)['cookie_visible'] and not row(path)['cookie_hidden'] and not row(path)['anon_hop'] and not row(path)['resource_hop']
       assert row('/cookie-after-hop.html')['hop_visible'] and row('/cookie-after-hop.html')['hop_hidden']
       assert row('/cookie-send-hop')['cookie_visible'] and row('/cookie-send-hop')['cookie_hidden']
       assert not row('/cookie-send-dest.html')['cookie_visible'] and not row('/cookie-send-dest.html')['cookie_hidden']
       assert not row('/cookie-send-dest.html')['hop_visible'] and not row('/cookie-send-dest.html')['hop_hidden']
       result['checks'].append('same-origin navigation sends visible and HttpOnly cookies; cross-origin redirect strips them')
       result['checks'].append('same-origin redirect sets visible and HttpOnly cookies before next request')
       result['checks'].append('credentialed same-origin script and stylesheet cookies; anonymous and cross-origin resources omit them')
       result['checks'].append('credentialed resource redirect applies cookies; anonymous redirect neither sends nor stores them')
       result['checks'].append('HTTPS error responses store eligible cookies and reject anonymous resource cookies')
     start=d.address('/redirect');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);result['checks'].append('same-origin fixture redirect')
     start=d.address('https://127.0.0.1/');d.wait(r'HTTPS\|ERROR\|id=\d+\|host=127\.0\.0\.1\|code=4\|Destination address denied',start,100);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('loopback destination denied')
     for host in ('192.31.196.1','192.52.193.1','192.175.48.1'):
      start=d.address('https://'+host+'/');d.wait(r'HTTPS\|ERROR\|id=\d+\|host='+host.replace('.',r'\.')+r'\|code=4\|Destination address denied',start,40);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('IANA special-purpose destination denied: '+host)
     cfg=json.loads((STAGE/'fixture.json').read_text())
     if not os.getenv('LADYBIRD_CORS_GOOD_SECONDARY') and not os.getenv('LADYBIRD_SRI_TRUST_SECONDARY'):
      start=d.address('https://10.0.2.2:'+str(cfg['bad_port'])+'/index.html');d.wait(r'HTTPS\|ERROR\|id=\d+\|host=10\.0\.2\.2\|code=9',start,100);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('untrusted fixture certificate rejected')
     start=d.address('https://127.0.0.1.nip.io/');d.wait(r'HTTPS\|ERROR\|id=\d+\|host=127\.0\.0\.1\.nip\.io\|code=4\|Destination address denied',start,100);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('DNS name resolving to loopback denied')
     request_log=STAGE/'requests.jsonl';offset=request_log.stat().st_size if request_log.exists() else 0
     start=d.address('/cors-mode.html');d.wait(r'RESOURCE\|MODE\|style\|cors',start,100);d.wait(r'RESOURCE\|MODE\|script\|cors',start,100);d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];expected='https://10.0.2.2:'+str(cfg['good_port']);assert any(r['path']=='/cors-clean.js' and r['origin']==expected for r in rows),rows;assert any(r['path']=='/style.css' and r['origin']==expected for r in rows),rows;assert any(r['path']=='/cors-mode.html' and r['origin'] is None for r in rows),rows;result['checks'].append('script and style crossorigin mode propagated with Origin header')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      offset=request_log.stat().st_size;start=d.address('/cors-cross.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*cors-allow.css\|ok=1',start,30);d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*cors-allow.js\|ok=1',start,30);d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*cors-deny.js\|ok=0',start,30);d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*cors-wrong.js\|ok=0',start,30);d.wait(r'NHTTPS\|CHECK\|cors-execution\|ok=1',start,30);d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];assert not any(r['path'] in ('/cors-credential.js','/cors-no-cors.js') for r in rows),rows;assert all(r['origin']==expected for r in rows if r['path'] in ('/cors-allow.js','/cors-allow.css','/cors-deny.js','/cors-wrong.js')),rows;result['checks'].append('cross-origin CORS checks and execution; credentialed and no-CORS requests denied')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      offset=request_log.stat().st_size;start=d.address('/cors-images.html')
      for ident,ok in (('allow',1),('deny',0),('wrong',0),('credential',0),('plain',1)):
       d.wait(r'NHTTPS\|CHECK\|cors-image-'+ident+r'\|ok='+str(ok),start,40)
      d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      assert all(any(r['path']=='/cors-image-'+name+'.png' and r['origin']==expected for r in rows) for name in ('allow','deny','wrong')),rows
      allow_rows=[r for r in rows if r['path']=='/cors-image-allow.png']
      assert sum(r['origin']==expected for r in allow_rows)==2,allow_rows
      assert sum(r['origin'] is None for r in allow_rows)==1,allow_rows
      result['checks'].append('anonymous cross-origin image loads only with ACAO; denied, wrong-origin, credentialed and no-CORS images fail')
      offset=request_log.stat().st_size;start=d.address('/cors-image-redirects.html');d.wait(r'NHTTPS\|CHECK\|cors-image-redirect-allowed\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|cors-image-redirect-denied\|ok=1',start,40);d.wait(r'NHTTPS\|CORS-REDIRECT-DENIED',start,40);d.idle(start)
      rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      assert any(r['path']=='/cors-image-redirect-allow.png' and r['origin']==expected for r in rows),rows
      assert any(r['path']=='/cors-image-allow.png' and r['port']==cfg['bad_port'] and r['origin']==expected for r in rows),rows
      assert any(r['path']=='/cors-image-redirect-deny.png' and r['origin']==expected for r in rows),rows
      assert not any(r['path']=='/cors-image-redirected-deny.png' for r in rows),rows
      result['checks'].append('image CORS redirect follows an authorized hop and stops before an unauthorized destination')
      offset=request_log.stat().st_size;start=d.address('/cors-image-cache.html');d.wait(r'NHTTPS\|CHECK\|cors-image-cache-allowed\|ok=1',start,40);d.wait(r'NHTTPS\|CHECK\|cors-image-cache-no-cors\|ok=1',start,40);d.idle(start)
      rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()]
      allow_rows=[r for r in rows if r['path']=='/cors-image-allow.png']
      assert sum(r['origin']==expected for r in allow_rows)==1,allow_rows
      assert sum(r['origin'] is None for r in allow_rows)==1,allow_rows
      result['checks'].append('shared image cache keeps CORS and no-CORS request modes isolated')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      start=d.address('/cors-origin-hop.html');d.wait(r'NHTTPS\|CHECK\|cors-origin-hop\|ok=1',start,30);d.idle(start);result['checks'].append('same-origin CORS redirect reaches authorized cross-origin target and rejects unauthorized final response')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      offset=request_log.stat().st_size;start=d.address('/cors-redirect.html');d.wait(r'NHTTPS\|CHECK\|cors-redirect\|ok=1',start,30);d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];assert not any(r['path']=='/cors-redirected-deny.js' for r in rows),rows;assert any(r['path']=='/cors-redirected-allow.js' and r['origin']==expected for r in rows),rows;result['checks'].append('CORS checks applied to every cross-origin redirect response')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      offset=request_log.stat().st_size;start=d.address('/cors-taint.html');d.wait(r'NHTTPS\|CHECK\|cors-taint\|ok=1',start,30);d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];assert all(any(r['path']==path and r['origin']=='null' for r in rows) for path in ('/cors-null.js','/cors-original.js')),rows;result['checks'].append('tainted redirect sends null Origin and checks final response')
     if os.getenv('LADYBIRD_CORS_GOOD_SECONDARY'):
      start=d.address('/cors-third-origin.html');d.wait(r'HTTPS\|DONE\|id=\d+\|host=example\.org\|status=200',start,100);d.wait(r'RESOURCE\|CORS\|denied',start,30);d.idle(start);result['checks'].append('cross-origin CORS third origin contacted and unauthorized response denied')
     if os.getenv('LADYBIRD_UNSUPPORTED_DIAGNOSTICS_TEST'):
      for path,kind,reason in (('unsupported-svg',1,'Inline SVG or MathML is not supported yet'),('unsupported-template',2,'HTML templates are not supported yet'),('unsupported-custom',3,'Custom elements are not supported yet')):
       start=d.address('/'+path+'.html');d.wait(r'PARSER\|UNSUPPORTED\|kind='+str(kind),start,100);d.wait(r'SITE\|PAGE-ERROR\|reason='+reason,start,100)
       result['checks'].append('recoverable '+path+' identifies missing feature')
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);result['checks'].append('valid page loads after unsupported feature errors')
     if os.getenv('LADYBIRD_IMAGE_RETIRE_TEST'):
      import gates
      path='/fragments-image-slow.png';gates.arm(path)
      start=d.address('/fragments-image-pending.html');d.wait(r'NHTTPS\|CHECK\|image-page-started\|ok=1',start,60);gates.wait_entered(path,20)
      after=d.address('/index.html');gates.release(path);d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',after,100);d.idle(after)
      chunk=d.output()[after:];assert 'NHTTPS|CHECK|retired-image-load' not in chunk and 'NHTTPS|CHECK|retired-image-error' not in chunk
      assert 'NHTTPS|CANCELED|count=1' in chunk and 'IMAGE|RETIRED|decoded-bytes=0' in chunk;result['checks'].append('pending image canceled on navigation without retired page callbacks')
     if os.getenv('LADYBIRD_LARGE_CSS_TEST'):
      start=d.address('/large-css.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*large-style.css\|ok=1',start,100);d.wait(r'NHTTPS\|CHECK\|large-css\|ok=1',start,100);d.idle(start);result['checks'].append('480 KiB linked stylesheet loaded and attached')
      start=d.address('/too-large-css.html');d.wait(r'LINK\|COMPLETE\|url=[^\r\n]*too-large-style.css\|ok=0',start,100);d.wait(r'NHTTPS\|CHECK\|too-large-css\|ok=1',start,100);d.idle(start);result['checks'].append('stylesheet above 512 KiB rejected and document recovered')
     if os.getenv('LADYBIRD_CSS_RULE_TEST'):
      start=d.address('/rules-128.html');d.wait(r'NHTTPS\|CHECK\|rules-128\|ok=1',start,100);d.wait(r'STYLE\|RULE-TEST\|color=rgb\(10, 20, 30\)',start,100);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:];result['checks'].append('128 linked CSS rules accepted without page error')
      if os.getenv('LADYBIRD_CSS_RULES_1024_TEST'):
       start=d.address('/rules-257.html');d.wait(r'NHTTPS\|PAGE\|url=[^\r\n]*rules-257.html',start,100);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:];result['checks'].append('257 linked CSS rules accepted under 1024-rule profile')
       start=d.address('/rules-1025.html');d.wait(r'SITE\|PAGE-ERROR\|reason=Too many CSS rules for this browser profile',start,100);result['checks'].append('1025 linked CSS rules rejected recoverably')
      else:
       start=d.address('/rules-257.html');d.wait(r'SITE\|PAGE-ERROR\|reason=Too many CSS rules for this browser profile',start,100);result['checks'].append('257 linked CSS rules rejected recoverably')
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);result['checks'].append('valid page loads after CSS rule-limit rejection')
     if os.getenv('LADYBIRD_NODE_LIMIT_TEST'):
      for _ in range(3):
       start=d.address('/nodes-700.html');d.wait(r'NHTTPS\|CHECK\|nodes-700\|ok=1',start,100);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:]
      result['checks'].append('three 700-node pages parsed and recovered')
      start=d.address('/nodes-1100.html');d.wait(r'SITE\|PAGE-ERROR\|reason=HTML exceeds the native page limit',start,100)
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);result['checks'].append('over-budget node page rejected recoverably')
     if os.getenv('LADYBIRD_NODES_2048_TEST'):
      repetitions=10 if os.getenv('LADYBIRD_NODES_2048_STRESS_TEST') else 3
      for _ in range(repetitions):
       start=d.address('/nodes-1500.html');d.wait(r'NHTTPS\|CHECK\|nodes-1500\|ok=1',start,100);d.idle(start);assert 'SITE|PAGE-ERROR' not in d.output()[start:]
      result['checks'].append(f'{repetitions} 1500-node fixture pages parsed and recovered')
      start=d.address('/nodes-2200.html');d.wait(r'SITE\|PAGE-ERROR\|reason=HTML exceeds the native page limit',start,100)
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);result['checks'].append('over-2048-node fixture rejected recoverably')
     if os.getenv('LADYBIRD_SVG_PATH_TEST'):
      start=d.address('/svg-path-probe.html');d.wait(r'NHTTPS\|CHECK\|svg-path-fixture\|ok=1',start,100);d.idle(start);assert 'SVG-PATH|CHECK|upstream-parser|ok=1' in d.output()[start:];result['checks'].append('native upstream SVG path parser cases passed')
      if os.getenv('LADYBIRD_SVG_GEOMETRY_TEST'):
       assert 'SVG-GEOMETRY|CHECK|upstream-conversion|ok=1' in d.output()[start:];result['checks'].append('upstream SVG path conversion to recorded geometry passed')
       if os.getenv('LADYBIRD_SVG_RASTER_TEST'):
        assert 'SVG-RASTER|CHECK|filled-path|ok=1' in d.output()[start:];result['checks'].append('native SVG path rasterization pixels passed')
        if os.getenv('LADYBIRD_DISPLAY_LIST_TEST'):
         assert 'DISPLAY-LIST|CHECK|rect-commands|ok=1' in d.output()[start:];result['checks'].append('upstream display list records rectangle commands')
         if os.getenv('LADYBIRD_DISPLAY_LIST_REPLAY_TEST'):
          assert 'DISPLAY-LIST|REPLAY|unsupported-denied=1' in d.output()[start:]
          raw=d.csnapshot('display-list');pixel=raw[(420*1600+990)*3:(420*1600+990)*3+3];assert pixel==bytes((255,0,0)),pixel;result['checks'].append('recorded rectangle replay visible on scanout')
          if os.getenv('LADYBIRD_DISPLAY_LIST_PATH_TEST'):
           assert 'DISPLAY-LIST|CHECK|path-command|ok=1' in d.output()[start:];raw=d.csnapshot('display-list-path');pixel=raw[(688*1600+1168)*3:(688*1600+1168)*3+3];assert pixel==bytes((255,0,0)),pixel;result['checks'].append('recorded path replay visible on scanout')
           if os.getenv('LADYBIRD_DISPLAY_LIST_STYLE_TEST'):
            assert 'DISPLAY-LIST|CHECK|path-style|ok=1' in d.output()[start:];ring=raw[(664*1600+1144)*3:(664*1600+1144)*3+3];assert 120<=ring[0]<=135 and ring[1]==0 and 120<=ring[2]<=135,ring;result['checks'].append('recorded path opacity and even-odd hole rendered')
           if os.getenv('LADYBIRD_PATH_CLONE_TEST'):
            assert 'DISPLAY-LIST|CHECK|path-clone|ok=1' in d.output()[start:];result['checks'].append('copied path retains independent geometry')
           if os.getenv('LADYBIRD_PATH_TRANSFORM_TEST'):
            assert 'DISPLAY-LIST|CHECK|path-transform|ok=1' in d.output()[start:];result['checks'].append('transformed path copy retains independent geometry and renders')
           if os.getenv('LADYBIRD_SVG_ARC_TEST'):
            assert 'DISPLAY-LIST|CHECK|arc-transform|ok=1' in d.output()[start:];result['checks'].append('transformed SVG arc rasterizes bounded circle')
          start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);raw=d.csnapshot('display-list-after');pixel=raw[(420*1600+990)*3:(420*1600+990)*3+3];assert pixel!=bytes((255,0,0)),pixel;result['checks'].append('display-list fixture absent after navigation and unsupported command denied')
          if os.getenv('LADYBIRD_DISPLAY_LIST_PATH_TEST'):
           path_pixel=raw[(688*1600+1168)*3:(688*1600+1168)*3+3];assert path_pixel!=bytes((255,0,0)),path_pixel;result['checks'].append('recorded path fixture absent after navigation')
        if os.getenv('LADYBIRD_SVG_DISPLAY_TEST'):
         raw=d.csnapshot('svg-display');inside=raw[(480*1600+680)*3:(480*1600+680)*3+3];outside=raw[(400*1600+600)*3:(400*1600+600)*3+3];assert inside==bytes((255,0,0)) and outside!=bytes((255,0,0)),(inside,outside);result['checks'].append('SVG raster fixture visible at expected scanout pixels')
         start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);raw=d.csnapshot('svg-after-navigation');pixel=raw[(480*1600+680)*3:(480*1600+680)*3+3];assert pixel!=bytes((255,0,0)),pixel;result['checks'].append('SVG fixture absent after navigation')
     if os.getenv('LADYBIRD_SVG_DOM_PATH_TEST'):
      start=d.address('/svg-dom-fixture.html');d.wait(r'NHTTPS\|CHECK\|svg-dom-fixture\|ok=1',start,100);d.idle(start)
      if os.getenv('LADYBIRD_SVG_ARC_DOM_TEST'):
       assert 'SVG-DOM-ARC|CHECK|ok=1|valid=1|arc=1|oversize=1|count=1|bounds=1|overflow=1' in d.output()[start:]
      else:
       assert 'SVG-DOM-PATH|CHECK|ok=1|valid=1|arc-denied=1|oversize-denied=1|count-denied=1|range-denied=1' in d.output()[start:]
      raw=d.csnapshot('svg-dom-input');inside=raw[(480*1600+680)*3:(480*1600+680)*3+3];outside=raw[(400*1600+600)*3:(400*1600+600)*3+3];lower=raw[(576*1600+680)*3:(576*1600+680)*3+3];assert inside==bytes((255,0,0)) and outside!=bytes((255,0,0)) and (lower==bytes((255,0,0)) if os.getenv('LADYBIRD_SVG_ARC_DOM_TEST') else lower!=bytes((255,0,0))),(inside,outside,lower);result['checks'].append('bounded document path rendered and invalid inputs denied')
      start=d.address('/index.html');d.wait(r'NHTTPS\|CHECK\|resources\|ok=1',start,100);d.idle(start);raw=d.csnapshot('svg-dom-after');pixel=raw[(480*1600+680)*3:(480*1600+680)*3+3];assert pixel!=bytes((255,0,0)),pixel;result['checks'].append('document path image absent after navigation')
     start=d.address('/large-document.html');d.wait(r'NHTTPS\|CHECK\|large-document\|ok=1',start,30);d.idle(start);result['checks'].append('128 KiB top-level HTML loaded')
     start=d.address('/boundary-document.html');d.wait(r'NHTTPS\|CHECK\|boundary-document\|ok=1',start,100);d.idle(start);result['checks'].append('exactly 1 MiB top-level HTML loaded' if os.getenv('LADYBIRD_TOKENIZER_1M_TEST') else 'exactly 256 KiB top-level HTML loaded')
     if os.getenv('LADYBIRD_TOKENIZER_1M_TEST'):
      for _ in range(2):
       start=d.address('/boundary-document.html');d.wait(r'NHTTPS\|CHECK\|boundary-document\|ok=1',start,100);d.idle(start)
      result['checks'].append('three consecutive 1 MiB comment navigations completed')
     if os.getenv('LADYBIRD_TOKENIZER_ATTRIBUTE_TEST'):
      start=d.address('/large-attribute.html');d.wait(r'NHTTPS\|CHECK\|large-attribute\|ok=1',start,100);d.idle(start);result['checks'].append('exactly 1 MiB attribute page loaded')
     start=d.address('/oversized-document.html');d.wait((r'NHTTPS\|ERROR\|code=0\|status=200\|length=10485[0-9]+' if os.getenv('LADYBIRD_TOKENIZER_1M_TEST') else r'NHTTPS\|ERROR\|code=0\|status=200\|length=2621[0-9]+'),start,80);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('top-level HTML above 1 MiB rejected' if os.getenv('LADYBIRD_TOKENIZER_1M_TEST') else 'top-level HTML above 256 KiB rejected')
     offset=request_log.stat().st_size;start=d.address('/navigator.html');d.wait(r'NHTTPS\|CHECK\|navigator-basic\|ok=1',start,30);d.idle(start);rows=[json.loads(x) for x in request_log.read_text()[offset:].splitlines()];ua='NetSurf-NexatrodeOS/0.1' if os.getenv('LADYBIRD_UA_LEGACY_TEST') else 'Ladybird-NexatrodeOS/0.1';assert any(r['path']=='/navigator.html' and r['user_agent']==ua for r in rows),rows;result['checks'].append('upstream navigator identity matches HTTP user-agent')
     start=d.address('/domtokenlist.html');d.wait(r'NHTTPS\|CHECK\|domtokenlist\|ok=1',start,30);d.idle(start);result['checks'].append('upstream DOMTokenList classList contains/add/remove/toggle/replace behavior')
     if os.getenv('LADYBIRD_LANGUAGE_TEST'):
      start=d.address('/navigator-language.html');d.wait(r'NHTTPS\|CHECK\|navigator-language\|ok=1',start,30);d.idle(start);result['checks'].append('navigator language and frozen languages reflect current default')
     if os.getenv('LADYBIRD_SEARCH_INPUT_TEST'):
      start=d.address('/search-input.html');d.wait(r'NHTTPS\|CHECK\|search-ready\|ok=1',start,40);d.idle(start);d.keys(['end']);d.keys(['x']);d.wait(r'NHTTPS\|CHECK\|search-input\|ok=1',start,40);d.keys(['ret']);d.wait(r'NHTTPS\|CHECK\|search-enter\|ok=1',start,40);result['checks'].append('search input supports focus, typing, Enter, input events and text/search transition')
      start=d.address('/search-unsupported.html');d.wait(r'SITE\|PAGE-ERROR\|reason=This input type is not supported yet',start,40);start=d.address('/navigator.html');d.wait(r'NHTTPS\|CHECK\|navigator-basic\|ok=1',start,40);result['checks'].append('unsupported radio still fails recoverably and next page loads')
     if os.getenv('LADYBIRD_HIDDEN_INPUT_TEST'):
      start=d.address('/hidden-input.html');d.wait(r'NHTTPS\|CHECK\|hidden-behavior\|ok=1',start,40);d.idle(start);chunk=d.output()[start:];assert 'FORMS|BOX|id=hidden-field|' not in chunk;assert 'FORMS|BOX|id=visible-field|' in chunk;d.keys(['end']);d.keys(['x']);d.wait(r'NHTTPS\|CHECK\|hidden-visible-input\|ok=1',start,40);result['checks'].append('hidden input reflects values, cannot focus or render, and text transitions preserve value')
     if os.getenv('LADYBIRD_CHECKBOX_TEST'):
      start=d.address('/checkbox-input.html');d.wait(r'NHTTPS\|CHECK\|checkbox-ready\|ok=1',start,40);d.idle(start);d.keys(['spc']);d.wait(r'NHTTPS\|CHECK\|checkbox-step-1\|ok=1',start,40);d.keys(['spc']);d.wait(r'NHTTPS\|CHECK\|checkbox-step-2\|ok=1',start,40);result['checks'].append('checkbox state, keyboard activation, input/change and canceled click rollback')
      import re
      start=d.address('/checkbox-pointer.html');d.wait(r'NHTTPS\|CHECK\|checkbox-disabled-focus\|ok=1',start,40);d.idle(start)
      def pointer(name):
       matches=re.findall(r'FORMS\|BOX\|id='+re.escape(name)+r'\|x=([\d.-]+)\|y=([\d.-]+)\|w=([\d.-]+)\|h=([\d.-]+)',d.output()[start:]);assert matches,name
       x,y,w,h=map(float,matches[-1]);cursor=len(d.output());q.send('input-send-event',{'events':[{'type':'abs','data':{'axis':'x','value':round((52+x+w/2)*32767/800)}},{'type':'abs','data':{'axis':'y','value':round((92+y+h/2)*32767/500)}}]});d.wait(r'PAINT\|FRAME\|',cursor,20)
       q.send('input-send-event',{'events':[{'type':'btn','data':{'down':v,'button':'left'}} for v in (True,False)]});return x,y,w,h
      before=d.csnapshot('checkbox-before');cursor=len(d.output());x,y,w,h=pointer('checkbox-pointer');d.wait(r'NHTTPS\|CHECK\|checkbox-pointer\|ok=1',cursor,40);clicked=d.wait(r'FORMS\|CLICK',cursor,40);d.wait(r'PAINT\|FRAME\|',clicked,40);after=d.csnapshot('checkbox-after');pixel=(round((92+y+4)*2)*1600+round((52+x+4)*2))*3;assert before[pixel:pixel+3]!=after[pixel:pixel+3];pointer('checkbox-disabled');d.wait(r'FORMS\|DISABLED-CLICK-IGNORED',start,40);assert 'NHTTPS|CHECK|checkbox-disabled-click' not in d.output()[start:];result['checks'].append('checkbox pointer activation, visible redraw and disabled control rejection')
     start=d.address('/tag-collection.html');d.wait(r'NHTTPS\|CHECK\|tag-collection\|ok=1',start,30);d.idle(start);result['checks'].append('live DOM getElementsByTagName collection')
     start=d.address('/cross-resource.html');d.wait(r'NHTTPS\|REDIRECT-DENIED',start,100);d.idle(start);assert 'host=example.org' not in d.output()[start:];result['checks'].append('cross-origin script redirect denied without destination request')
     start=d.address('/downgrade');d.wait(r'NHTTPS\|REDIRECT-DENIED',start,100);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('HTTPS downgrade redirect denied')
     start=d.address('/loop');d.wait(r'NHTTPS\|REDIRECT-DENIED',start,100);d.wait(r'NHTTPS\|NAVIGATION-FAILED',start);result['checks'].append('redirect loop bounded')
     if not os.getenv('LADYBIRD_CONTROLLED_ONLY_TEST'):
      start=d.address('/public-cross');d.wait(r'HTTPS\|DONE\|id=\d+\|host=example\.org\|status=200',start,120);d.wait(r'NHTTPS\|PAGE\|url=https://example\.org/',start,120);result['checks'].append('cross-origin top-level HTTPS redirect')
      start=d.address('https://example.org/');d.wait(r'HTTPS\|DONE\|id=\d+\|host=example\.org\|status=200',start,120);d.wait(r'NHTTPS\|PAGE\|url=https://example\.org/',start,120)
      eof=d.wait(r'COMPLETE\|PARSER-EOF\|attached=1',start,120);idle=d.wait(r'SITE\|IDLE\|pending=0',eof,40);d.wait(r'PAINT\|FRAME\|',idle,40)
      chunk=d.output()[start:];assert 'PARSER|SCOPE-OWNER|' not in chunk and 'LADYBIRD|FAIL|' not in chunk,chunk[-2500:]
      result['checks'].append('new public host guest DNS, verified HTTPS, and external-script parser resume to EOF')
     if os.getenv('LADYBIRD_PUBLIC_PROBE'):
      start=d.address('/probe-exception.html');d.wait(r'SCRIPT\|DIAGNOSTIC\|[^\r\n]*nexatrode-diagnostic-fixture',start,30);d.settled(start)
      result['public_probe']=[]
      urls={'rfc':('https://www.rfc-editor.org/',),'wiki':('https://en.wikipedia.org/wiki/HTML',),'mozilla':('https://www.mozilla.org/',)}.get(os.getenv('LADYBIRD_PUBLIC_PROBE'),('https://www.mozilla.org/','https://en.wikipedia.org/wiki/HTML','https://www.rfc-editor.org/'))
      for url in urls:
       start=d.address(url)
       try:
        page_end=d.wait(r'NHTTPS\|PAGE\|url=[^\r\n]+|NHTTPS\|NAVIGATION-FAILED',start,100)
        chunk=d.output()[start:]
        loaded='NHTTPS|PAGE|url=' in chunk
        if loaded and 'SITE|PAGE-ERROR' not in chunk:
         try:d.wait(r'SITE\|IDLE\|pending=0|SITE\|PAGE-ERROR',page_end,settle_timeout)
         except TimeoutError:pass
        chunk=d.output()[start:]
        result['public_probe'].append(dict(url=url,**classify_public_probe(chunk)))
       except TimeoutError:
        result['public_probe'].append(dict(url=url,loaded=False,errors=['navigation timeout']))
      (STAGE/'public-probe.json').write_text(json.dumps(result['public_probe'],indent=2)+'\n')
     result['passed']=True
    finally:
     if p.poll() is None:
      if q:
       try:q.send('quit')
       except Exception:pass
      try:p.wait(timeout=15)
      except subprocess.TimeoutExpired:p.terminate();p.wait(timeout=10)
     if q:q.close()
     if (data/'trace.log').exists():shutil.copyfile(data/'trace.log',STAGE/'smoke-trace.log')
     result['process_cleanup']={'pid':p.pid,'exit_code':p.returncode}
     assert p.returncode==0,p.returncode
 except _FocusedSmokeComplete:
  pass
 except BaseException as e:
  result['error']=repr(e);raise
 finally:
  if mozilla_asset and mozilla_asset.exists():mozilla_asset.unlink()
  clean_bundle(STAGE,bundle,tag,procs);result['disposable_fixture_deleted']=not bundle.exists() and not registry_has(tag)
  (STAGE/'smoke-validation.json').write_text(json.dumps(result,indent=2)+'\n')
 print('PASS',result['checks'])
if __name__=='__main__':main()
