#!/usr/bin/env python3
"""Immutable classic-script prerequisite; owned native image source profile."""
import hashlib,json,shutil,importlib.util,os,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
import sys
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import manifest_tool,resolve_pinned_tool
from extend import function as extract_upstream_function
from extend import patch as patch_upstream_function
from adapt import masked as mask_cpp
import dialog_profile
import scroll_profile
import constructed_stylesheet_profile
BASE=ROOT/'build/ladybird-native-https';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-sites'
NATIVE_HISTORY_API_CANDIDATE=os.getenv('LADYBIRD_NATIVE_HISTORY_API_CANDIDATE','1')!='0'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def manifest_tool_from(manifests,name,cellar=None):
 failures=[]
 for manifest in manifests:
  if not Path(manifest).is_file():continue
  try:return manifest_tool(manifest,name) if cellar is None else manifest_tool(manifest,name,Path(cellar))
  except FileNotFoundError as error:failures.append(str(error))
 detail='; '.join(failures) if failures else 'no manifests were available'
 raise FileNotFoundError(f'No installed pinned {name}: {detail}')
def validate_base(*, allow_site_layout_overlay=False):
 m=json.loads((BASE/'build.json').read_text())
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 # The final native-sites link replaces the layout stage's headless service
 # object with HeadlessServicesTrustedTypes.o, compiled from the current
 # headless_services.cpp by this stage. The inherited HTTPS manifest still
 # fingerprints the old generated source and object, which are not consumed
 # by the final link. Verify the exact object is present and the replacement
 # is wired before excluding only those two obsolete inputs; all other
 # inherited hashes remain mandatory.
 replaced_headless_source=LAYOUT/'profile/NativeHeadlessServices.cpp'
 replaced_headless_object=LAYOUT/'objects/profile_NativeHeadlessServices.cpp.o'
 replaced_page_client_header=ROOT/'experiments/ladybird-native-layout/headless_page.h'
 replaced_layout_manifest=LAYOUT/'build.json'
 replaced_headless_adapter=ROOT/'experiments/ladybird-native-layout/headless_services.cpp'
 non_build_layout_verifier=ROOT/'experiments/ladybird-native-layout/verify.py'
 replaced_link_headers={
  ROOT/'experiments/ladybird-native-stylesheets/link_transport.h',
  ROOT/'experiments/ladybird-native-scripts/link_transport.h',
  ROOT/'experiments/ladybird-native-images/link_transport.h',
 }
 replaced_image_adapter=ROOT/'experiments/ladybird-native-images/images.cpp'
 inherited_link=json.loads((BASE/'link-command.json').read_text())
 sites_build=(HERE/'build.py').read_text()
 has_image_adapter_replacement=(
  str(BASE/'Images.o') in inherited_link
  and "('Images',image_source)" in sites_build
  and "replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}" in sites_build
 )
 unrelated_legacy_fixture=ROOT/'experiments/netsurf-native/fixtures.py'
 has_headless_replacement=(
  (str(replaced_headless_object) in inherited_link
   and "native_headless_services=str(ROOT/'build/ladybird-native-layout/objects/profile_NativeHeadlessServices.cpp.o')" in sites_build
   and "replace[native_headless_services]=str(STAGE/'HeadlessServicesTrustedTypes.o')" in sites_build
   and "prepare_trusted_types_candidate(STAGE,ROOT/'experiments/ladybird-native-layout/headless_services.cpp')" in sites_build)
  # The refreshed forms layer already replaces the old layout object with its
  # own verified no-forms service. In that chain the layout object is absent
  # from the inherited HTTPS link entirely, so the final stage must preserve
  # and verify the forms object instead of looking for a second replacement.
  or (str(replaced_headless_object) not in inherited_link
      and str(ROOT/'build/ladybird-native-forms/NativeHeadlessServicesNoForms.o') in inherited_link)
 )
 # The native-sites stage regenerates and recompiles its PageClient from this
 # shared header, then substitutes that object into the inherited link. Permit
 # a deliberate header update here only while that replacement path is wired;
 # the final sites manifest fingerprints the copied header and rebuilt object.
 has_page_client_replacement=(
  replaced_page_client_header.is_file()
  and 'headless_header_text=(ROOT/\'experiments/ladybird-native-layout/headless_page.h\').read_text()' in sites_build
  and 'replace[page_headless_client]=byname[\'HeadlessClientWithVTable\']' in sites_build
 )
 inherited_transport_object=BASE/'LinkTransport.o'
 has_link_transport_replacement=(
  str(inherited_transport_object) in inherited_link
  and "('LinkTransport',HERE/'link_transport.cpp')" in sites_build
  and "replace={str(BASE/(n+'.o')):o for n,o in byname.items() if str(BASE/(n+'.o')) in link}" in sites_build
 )
 missing_stage_tools=set()
 for group in ('inputs','port_sources'):
  for p,h in list(m[group].items()):
   # Finder metadata is not an input to the browser build and can change
   # independently of the source tree. Older manifests recorded it because
   # the recursive source collector did not filter it.
   if Path(p).name=='.DS_Store':
    m[group].pop(p,None)
    continue
   if group=='port_sources' and Path(p)==ROOT/'experiments/ladybird-native-window/router.c':
    assert str(Path(p)) not in json.loads((BASE/'link-command.json').read_text())
    continue
   if group in ('inputs','port_sources') and Path(p) in {replaced_headless_source,replaced_headless_object,replaced_layout_manifest,replaced_headless_adapter}:
    assert has_headless_replacement, 'Cannot exclude stale headless service provenance without its final-link replacement'
    continue
   if group in ('inputs','port_sources') and Path(p)==replaced_page_client_header:
    assert has_page_client_replacement, 'Cannot refresh the shared PageClient header without rebuilding and replacing its final-link object'
    m[group][str(replaced_page_client_header)]=sha(replaced_page_client_header)
    continue
   if group=='port_sources' and Path(p)==non_build_layout_verifier:
    # The inherited verifier is not compiled or linked by the browser stage;
    # this stage has its own current-source verification suite.
    continue
   if group=='port_sources' and Path(p) in replaced_link_headers:
    assert has_link_transport_replacement, 'Cannot exclude stale transport headers without replacing the inherited transport object'
    continue
   if group=='port_sources' and Path(p)==replaced_image_adapter:
    assert has_image_adapter_replacement, 'Cannot exclude image adapter provenance without replacing the inherited image object'
    m[group][str(replaced_image_adapter)]=sha(replaced_image_adapter)
    continue
   if group=='port_sources' and Path(p)==unrelated_legacy_fixture:
    # This inherited fixture is from the separate NetSurf experiment and is
    # not an input to the Ladybird build or its verification suite.
    continue
   if group=='inputs' and Path(p) in {ROOT/'build/ladybird-native-window/router.o',ROOT/'build/ladybird-native-window/build.json'}:
    # The HTTPS prerequisite inherited these native-window manifest entries,
    # but its recorded link command does not consume them. The final
    # native-sites image takes the independently verified router.elf from the
    # native-window stage and records that artifact below.
    link=json.loads((BASE/'link-command.json').read_text())
    assert str(Path(p)) not in link
    continue
   try:resolved=resolve_pinned_tool(Path(p),h)
   except FileNotFoundError:
    # Continue from a previously composed native-sites build only when that
    # build records an installed exact compiler/linker. All base objects and
    # source inputs remain independently hash-checked below.
    name=Path(p).name
    if group=='inputs' and '/.cache/sddf-personal-os/include/' in p:
     # The native-sites adapter links the already verified guest service
     # objects and only adds this directory as an optional include root for
     # the C raster unit. That unit consumes Microkit headers, not sDDF
     # headers, so a detached sDDF checkout is not part of this build input.
     continue
    pds_override=os.getenv('LADYBIRD_NATIVE_PDS_DIR')
    if group=='inputs' and '/.cache/utm-accelerated/pds/' in p and pds_override:
     active=Path(pds_override).resolve()/Path(p).name
     if active.is_file() and sha(active)==h:
      m[group].pop(p)
      m[group][str(active)]=h
      continue
    sdk_override=os.getenv('LADYBIRD_NATIVE_MICROKIT_SDK')
    path_parts=Path(p).parts
    if group=='inputs' and sdk_override and 'utm-accelerated' in path_parts and 'sdk' in path_parts:
     sdk_index=max(index for index,part in enumerate(path_parts) if part=='sdk')
     active=Path(sdk_override).resolve()/Path(*path_parts[sdk_index+1:])
     if active.is_file():
      m[group].pop(p)
      m[group][str(active)]=sha(active)
      continue
    if group=='inputs' and name in ('clang++','ld.lld'):
     current=manifest_tool_from((STAGE/'build.json',BASE/'build.json'),name)
     missing_stage_tools.add(name);m[group].pop(p);continue
    overlay=Path(p)
    site_manifest_path=STAGE/'build.json'
    site_manifest=json.loads(site_manifest_path.read_text()) if allow_site_layout_overlay and site_manifest_path.is_file() else {}
    site_recorded={**site_manifest.get('inputs',{}),**site_manifest.get('port_sources',{})}
    layout_roots=(ROOT/'build/ladybird-native-layout',ROOT/'experiments/ladybird-native-layout')
    # The native-sites stage may be rebuilt after an upstream prerequisite
    # advances. Accept an inherited input only when the existing site build
    # records its exact current digest. This keeps the inherited base
    # immutable while allowing a provenance-checked continuation from the
    # current site image; the recorded hash remains mandatory for every
    # changed input, not just the layout overlay.
    is_recorded_site_input=(overlay.is_file() and site_recorded.get(str(overlay))==sha(overlay))
    if not (allow_site_layout_overlay and is_recorded_site_input):
     raise
    resolved=overlay
    m[group][str(resolved)]=sha(resolved)
   current_hash=sha(resolved)
   if current_hash!=h:
    # The final native-sites link rebuilds against the freshly compiled
    # native-layout overlay. Its manifest is refreshed after compilation and
    # records the exact source/object bytes consumed by that link. Composition
    # may therefore accept a changed layout input only when the completed site
    # manifest records its current hash too; ordinary base validation remains
    # strict.
    site_manifest_path=STAGE/'build.json'
    site_manifest=json.loads(site_manifest_path.read_text()) if allow_site_layout_overlay and site_manifest_path.is_file() else {}
    site_recorded={**site_manifest.get('inputs',{}),**site_manifest.get('port_sources',{})}
    is_recorded_site_input=site_recorded.get(str(resolved))==current_hash
    if not (allow_site_layout_overlay and is_recorded_site_input):
     raise AssertionError(p)
    m[group][str(resolved)]=current_hash
 for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
 if missing_stage_tools:
  m['inputs']=dict(m['inputs'])
  for name in missing_stage_tools:
   active=manifest_tool_from((STAGE/'build.json',BASE/'build.json'),name)
   m['inputs'][str(active)]=sha(active)
 return m
def sync_tree(source,destination):
 source=Path(source);destination=Path(destination)
 temporary=destination.with_name(destination.name+'.sync-tmp')
 previous=destination.with_name(destination.name+'.sync-previous')
 for path in (temporary,previous):
  if path.exists():shutil.rmtree(path)
 shutil.copytree(source,temporary)
 if destination.exists():destination.rename(previous)
 try:temporary.rename(destination)
 except Exception:
  if previous.exists() and not destination.exists():previous.rename(destination)
  raise
 if previous.exists():shutil.rmtree(previous)
def retain_incremental_read_callbacks():
 # ReadableStream releases its read request as soon as close/error steps run.
 # Those steps are queued for a later Fetch task, so a raw `this` capture can
 # leave the queued closure pointing at a collected GC cell. Retain the GC
 # callback values directly instead.
 path=STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/IncrementalReadLoopReadRequest.cpp'
 text=path.read_text()
 old='''void IncrementalReadLoopReadRequest::on_close()
{
    // 1. Queue a fetch task given processEndOfBody and taskDestination.
    Fetch::Infrastructure::queue_fetch_task(m_task_destination, GC::create_function(m_reader->heap(), [this] {
        m_process_end_of_body->function()();
    }));
}'''
 new='''void IncrementalReadLoopReadRequest::on_close()
{
    // 1. Queue a fetch task given processEndOfBody and taskDestination.
    auto process_end_of_body = m_process_end_of_body;
    Fetch::Infrastructure::queue_fetch_task(m_task_destination, GC::create_function(m_reader->heap(), [process_end_of_body] {
        process_end_of_body->function()();
    }));
}'''
 if old in text:
  text=text.replace(old,new,1)
 else:
  assert 'auto process_end_of_body = m_process_end_of_body;' in text, 'close callback lifetime adapter no longer matches upstream source'
 old='''void IncrementalReadLoopReadRequest::on_error(JS::Value error)
{
    // 1. Queue a fetch task to run processBodyError given e, with taskDestination.
    Fetch::Infrastructure::queue_fetch_task(m_task_destination, GC::create_function(m_reader->heap(), [this, error = move(error)] {
        m_process_body_error->function()(error);
    }));
}'''
 new='''void IncrementalReadLoopReadRequest::on_error(JS::Value error)
{
    // 1. Queue a fetch task to run processBodyError given e, with taskDestination.
    auto process_body_error = m_process_body_error;
    Fetch::Infrastructure::queue_fetch_task(m_task_destination, GC::create_function(m_reader->heap(), [process_body_error, error = move(error)] {
        process_body_error->function()(error);
    }));
}'''
 if old in text:
  text=text.replace(old,new,1)
 else:
  assert 'auto process_body_error = m_process_body_error;' in text, 'error callback lifetime adapter no longer matches upstream source'
 text=text.replace('void IncrementalReadLoopReadRequest::on_chunk(JS::Value chunk)\n{', 'void IncrementalReadLoopReadRequest::on_chunk(JS::Value chunk)\n{\n    printf("FETCH|INCREMENTAL-READ|CHUNK\\n");', 1)
 text=text.replace('void IncrementalReadLoopReadRequest::on_close()\n{', 'void IncrementalReadLoopReadRequest::on_close()\n{\n    printf("FETCH|INCREMENTAL-READ|CLOSE\\n");', 1)
 text=text.replace('void IncrementalReadLoopReadRequest::on_error(JS::Value error)\n{', 'void IncrementalReadLoopReadRequest::on_error(JS::Value error)\n{\n    printf("FETCH|INCREMENTAL-READ|ERROR\\n");', 1)
 text=text.replace('''            // 1. Run processBodyChunk given bytes.
            process_body_chunk->function()(move(bytes));''', '''            // 1. Run processBodyChunk given bytes.
            printf("FETCH|INCREMENTAL-READ|TASK-RUN\\n");
            process_body_chunk->function()(move(bytes));''', 1)
 path.write_text(text)
def allow_incremental_parse_before_document_activation():
 # A navigation response's parser begins before its new Document is fully
 # active. Global networking tasks are therefore correctly held by TaskQueue
 # until activation, while activation itself waits for parser completion. Use
 # Ladybird's parallel task destination for stream chunks; the callback still
 # enters the Document realm in IncrementalReadLoopReadRequest.
 path=STAGE/'source/Libraries/LibWeb/HTML/Parser/IncrementalDocumentParser.cpp'
 text=path.read_text()
 include='#include <LibWeb/HTML/Parser/HTMLParser.h>'
 assert text.count(include)==1
 if '#include <LibWeb/HTML/EventLoop/Task.h>' not in text:
  text=text.replace(include,'#include <LibWeb/HTML/EventLoop/Task.h>\n'+include,1)
 old='GC::Ref { m_document->realm().global_object() });'
 new='HTML::ParallelQueue::create());'
 assert text.count(old)==1, 'incremental parser task destination changed'
 path.write_text(text.replace(old,new,1))
 path=STAGE/'source/Libraries/LibWeb/Fetch/Infrastructure/HTTP/Bodies.cpp'
 text=path.read_text()
 old='incrementally_read_loop(reader, task_destination.get<GC::Ref<JS::Object>>(), process_body_chunk, process_end_of_body, process_body_error);'
 new='incrementally_read_loop(reader, task_destination, process_body_chunk, process_end_of_body, process_body_error);'
 assert text.count(old)==1, 'incremental body reader task destination forwarding changed'
 path.write_text(text.replace(old,new,1))
def enable_native_inner_html_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 element=interfaces['DOM/Element']
 declaration='[CEReactions, LegacyNullToEmptyString] attribute (TrustedHTML or Utf16DOMString) innerHTML;'
 if ' innerHTML;' not in element:interfaces['DOM/Element']=element+' '+declaration
 window='HTML/Window'
 trusted_types='[SameObject] readonly attribute TrustedTypePolicyFactory trustedTypes;'
 if window not in interfaces:interfaces[window]=''
 if ' trustedTypes;' not in interfaces[window]:interfaces[window]=interfaces[window]+' '+trusted_types
 spec=importlib.util.spec_from_file_location('ladybird_layout_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=interfaces
 generator.main()
def enable_native_document_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 document=interfaces['DOM/Document']
 for declaration in ('readonly attribute boolean hidden;','readonly attribute DOMString visibilityState;'):
  if declaration not in document:document+=' '+declaration
 for declaration in ('[CEReactions] undefined write((TrustedHTML or Utf16DOMString)... text);','[CEReactions] undefined writeln((TrustedHTML or Utf16DOMString)... text);'):
  if declaration not in document:document+=' '+declaration
 upstream_document=(STAGE/'source/Libraries/LibWeb/DOM/Document.idl').read_text()
 for name in ('createTreeWalker','createNodeIterator'):
  declarations=re.findall(r'^\s*(\[NewObject\] \w+ '+name+r'\([^\n]+\);)$',upstream_document,re.M)
  assert len(declarations)==1,name
  if declarations[0] not in document:document+=' '+declarations[0]
 interfaces['DOM/Document']=document
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 spec=importlib.util.spec_from_file_location('ladybird_layout_visibility_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=interfaces
 generator.main()
def enable_native_element_geometry_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 declaration='[ImplementedAs=get_bounding_client_rect_for_bindings] DOMRect getBoundingClientRect();'
 element=profile['interfaces']['DOM/Element']
 if 'getBoundingClientRect()' not in element:
  profile['interfaces']['DOM/Element']=element+' '+declaration
 declaration='[ImplementedAs=get_client_rects_for_bindings] DOMRectList getClientRects();'
 element=profile['interfaces']['DOM/Element']
 if 'getClientRects()' not in element:
  profile['interfaces']['DOM/Element']=element+' '+declaration
 if NATIVE_HISTORY_API_CANDIDATE:
  scroll_profile.add_element_bindings(profile['interfaces'], STAGE/'source/Libraries/LibWeb')
 profile['interfaces']['Geometry/DOMRectReadOnly']='readonly attribute unrestricted double x; readonly attribute unrestricted double y; readonly attribute unrestricted double width; readonly attribute unrestricted double height; readonly attribute unrestricted double top; readonly attribute unrestricted double right; readonly attribute unrestricted double bottom; readonly attribute unrestricted double left;'
 profile['interfaces']['Geometry/DOMRect']=''
 profile['interfaces']['Geometry/DOMRectList']='getter DOMRect? item(unsigned long index); readonly attribute unsigned long length; iterable<DOMRect>;'
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
def enable_native_mutation_observer_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 profile['interfaces']['DOM/MutationObserver']='constructor(MutationCallback callback); undefined observe(Node target, optional MutationObserverInit options = {}); undefined disconnect(); sequence<MutationRecord> takeRecords();'
 profile['interfaces']['DOM/MutationRecord']='readonly attribute DOMString type; readonly attribute Node target; readonly attribute NodeList addedNodes; readonly attribute NodeList removedNodes; readonly attribute Node? previousSibling; readonly attribute Node? nextSibling; readonly attribute DOMString? attributeName; readonly attribute DOMString? attributeNamespace; readonly attribute DOMString? oldValue;'
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 spec=importlib.util.spec_from_file_location('ladybird_mutation_observer_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=profile['interfaces']
 generator.main()
def enable_native_resize_observer_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 interfaces['ResizeObserver/ResizeObserver']='constructor(ResizeObserverCallback callback); undefined observe(Element target, optional ResizeObserverOptions options = {}); undefined unobserve(Element target); undefined disconnect();'
 interfaces['ResizeObserver/ResizeObserverEntry']='readonly attribute Element target; readonly attribute DOMRectReadOnly contentRect; readonly attribute FrozenArray<ResizeObserverSize> borderBoxSize; readonly attribute FrozenArray<ResizeObserverSize> contentBoxSize; readonly attribute FrozenArray<ResizeObserverSize> devicePixelContentBoxSize;'
 interfaces['ResizeObserver/ResizeObserverSize']='readonly attribute unrestricted double inlineSize; readonly attribute unrestricted double blockSize;'
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 spec=importlib.util.spec_from_file_location('ladybird_resize_observer_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=interfaces
 generator.main()
def enable_native_template_bindings():
    profile_path=STAGE/'binding-profile.json'
    profile=json.loads(profile_path.read_text())
    # Expose the standard inert template fragment without opting into the
    # declarative-shadow-root reflection attributes from the full upstream IDL.
    profile['interfaces']['HTML/HTMLTemplateElement']='readonly attribute DocumentFragment content;'
    profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    spec=importlib.util.spec_from_file_location('ladybird_template_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
    generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
    generator.STAGE=STAGE;generator.PROFILES=profile['interfaces']
    generator.main()
def enable_native_shadow_root_bindings():
    profile_path=STAGE/'binding-profile.json'
    profile=json.loads(profile_path.read_text())
    interfaces=profile['interfaces']
    element=interfaces['DOM/Element']
    shadow_root='[ImplementedAs=shadow_root_for_bindings] readonly attribute ShadowRoot? shadowRoot;'
    if 'shadowRoot;' not in element:
        interfaces['DOM/Element']=element+' '+shadow_root
    # Keep this first native exposure on upstream ShadowRoot and
    # DocumentFragment implementations. The existing Node binding provides
    # inherited tree accessors such as textContent; only expose the attributes
    # currently backed by the real native object.
    interfaces['DOM/ShadowRoot']='readonly attribute ShadowRootMode mode; readonly attribute Element host;'
    if NATIVE_HISTORY_API_CANDIDATE:
        web=STAGE/'source/Libraries/LibWeb'
        constructed_stylesheet_profile.add_bindings(interfaces, web)
        attach_shadow='ShadowRoot attachShadow(ShadowRootInit init);'
        assert attach_shadow in (web/'DOM/Element.idl').read_text()
        if attach_shadow not in interfaces['DOM/Element']:
            interfaces['DOM/Element']+=' '+attach_shadow
        # The profile generator drops mixin includes on restricted interfaces.
        # Feed it the upstream mixin members directly for actual anchor cells.
        anchor=(web/'HTML/HTMLAnchorElement.idl').read_text()
        properties=re.search(r'^interface .*?\{\n(.*?)^};',anchor,re.M|re.S)[1]
        hyperlink=(web/'HTML/HTMLHyperlinkElementUtils.idl').read_text()
        members=re.search(r'^interface mixin .*?\{\n(.*?)^};',hyperlink,re.M|re.S)[1]
        interfaces['HTML/HTMLAnchorElement']=properties.replace('[HTMLConstructor] constructor();','')+members
    profile_path.write_text(json.dumps(profile,indent=2)+'\n')
    spec=importlib.util.spec_from_file_location('ladybird_shadow_root_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
    generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
    generator.STAGE=STAGE;generator.PROFILES=interfaces
    generator.main()
def enable_native_history_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 window='HTML/Window'
 if window not in interfaces:interfaces[window]=''
 declaration='[SameObject] readonly attribute History history;'
 if declaration not in interfaces[window]:interfaces[window]=interfaces[window]+' '+declaration
 scroll_profile.add_window_bindings(interfaces, STAGE/'source/Libraries/LibWeb')
 history_idl=(STAGE/'source/Libraries/LibWeb/HTML/History.idl').read_text()
 match=re.search(r'interface\s+History\s*\{(.*?)\};',history_idl,re.S)
 assert match
 interfaces['HTML/History']=match.group(1).strip()
 # The native profile commits same-document push/replace steps inline so
 # multiple calls within one JavaScript task remain traversable. Keep this
 # setter scoped to the generated candidate source tree; upstream defaults
 # and the regular browser profile remain unchanged.
 traversable_header=STAGE/'source/Libraries/LibWeb/HTML/TraversableNavigable.h'
 traversable=traversable_header.read_text()
 getter='    int current_session_history_step() const { return m_current_session_history_step; }'
 setter='    void set_current_session_history_step_for_native_history_api(int step) { m_current_session_history_step = step; }'
 if setter not in traversable:
  assert traversable.count(getter)==1
  traversable=traversable.replace(getter,getter+'\n'+setter,1)
  traversable_header.write_text(traversable)
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 spec=importlib.util.spec_from_file_location('ladybird_history_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=interfaces
 generator.main()
def enable_native_textarea_selection_bindings():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 # These upstream HTMLInputElement algorithms are already part of the bounded
 # native input object, but the inherited forms binding profile exposed only
 # value/disabled/readOnly/form. Publish the range and numeric properties and
 # stepping methods through the real WebIDL-generated JavaScript interface.
 profile['interfaces']['HTML/HTMLInputElement']='''
    [CEReactions] attribute DOMString type;
    [CEReactions, Reflect] attribute DOMString min;
    [CEReactions, Reflect] attribute DOMString max;
    [CEReactions, Reflect] attribute DOMString step;
    [CEReactions, Reflect] attribute DOMString pattern;
    [CEReactions, Reflect] attribute boolean required;
    [CEReactions, Reflect] attribute boolean disabled;
    [CEReactions, Reflect=readonly] attribute boolean readOnly;
    [CEReactions, Reflect=checked] attribute boolean defaultChecked;
    [CEReactions] attribute boolean checked;
    readonly attribute HTMLFormElement? form;
    [LegacyNullToEmptyString] attribute Utf16DOMString value;
    attribute unrestricted double valueAsNumber;
    readonly attribute boolean willValidate;
    readonly attribute ValidityState validity;
    readonly attribute Utf16DOMString validationMessage;
    boolean checkValidity();
    boolean reportValidity();
    undefined setCustomValidity(DOMString error);
    undefined stepUp(optional long n = 1);
    undefined stepDown(optional long n = 1);
'''
 profile['interfaces']['HTML/HTMLFormElement']='''
    [CEReactions, Reflect=noValidate] attribute boolean noValidate;
    boolean checkValidity();
    boolean reportValidity();
    [CEReactions] undefined reset();
'''
 profile['interfaces']['HTML/HTMLTextAreaElement']='''
    [CEReactions] attribute long maxLength;
    readonly attribute HTMLFormElement? form;
    readonly attribute DOMString type;
    [LegacyNullToEmptyString] attribute Utf16DOMString value;
    readonly attribute unsigned long textLength;
    [ImplementedAs=selection_start_binding] attribute unsigned long selectionStart;
    [ImplementedAs=selection_end_binding] attribute unsigned long selectionEnd;
    [ImplementedAs=selection_direction_binding] attribute DOMString selectionDirection;
    undefined setSelectionRange(unsigned long start, unsigned long end, optional DOMString direction);
'''
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 # Use the same upstream FormAssociatedTextControlElement algorithms as the
 # native forms stage, retaining selection state while its missing shadow-tree
 # paint path safely returns when no shadow text node exists.
 forms_selection=ROOT/'build/ladybird-native-forms/profile/FormAssociatedElement.cpp'
 assert forms_selection.is_file(),forms_selection
 upstream_associated=STAGE/'source/Libraries/LibWeb/HTML/FormAssociatedElement.cpp'
 associated=forms_selection.read_text()
 for signature in (
     'Optional<WebIDL::UnsignedLong> FormAssociatedTextControlElement::selection_start_binding() const',
     'WebIDL::UnsignedLong FormAssociatedTextControlElement::selection_start() const',
     'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_start_binding(',
     'Optional<WebIDL::UnsignedLong> FormAssociatedTextControlElement::selection_end_binding() const',
     'WebIDL::UnsignedLong FormAssociatedTextControlElement::selection_end() const',
     'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_end_binding(',
     'Optional<String> FormAssociatedTextControlElement::selection_direction() const',
     'void FormAssociatedTextControlElement::set_selection_direction(',
     'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_direction_binding(',
     'WebIDL::ExceptionOr<void> FormAssociatedTextControlElement::set_selection_range(',
     'void FormAssociatedTextControlElement::set_the_selection_range(',
     'void FormAssociatedTextControlElement::selection_was_changed(',
 ):
  method=extract_upstream_function(upstream_associated.read_text(),signature)
  body=method[method.index('{')+1:method.rindex('}')]
  associated=patch_upstream_function(associated,signature,body)
 associated=patch_upstream_function(associated,'void FormAssociatedTextControlElement::selection_was_changed(','''(void)source;
auto& element=text_control_to_html_element();
auto schedule=[&](auto& control){
    if(control.has_scheduled_selectionchange_event())return;
    control.set_scheduled_selectionchange_event(true);
    element.queue_an_element_task(Task::Source::UserInteraction,[&control]{
        control.set_scheduled_selectionchange_event(false);
        auto event=DOM::Event::create(control.realm(),EventNames::selectionchange,{.bubbles=true});
        control.dispatch_event(*event);
    });
};
if(auto* input=as_if<HTMLInputElement>(element))schedule(*input);
else if(auto* textarea=as_if<HTMLTextAreaElement>(element))schedule(*textarea);
else VERIFY_NOT_REACHED();''')
 enabled_assertion='VERIFY(is<HTMLInputElement>(element)||is<HTMLButtonElement>(element));'
 assert associated.count(enabled_assertion)==1
 associated=associated.replace(enabled_assertion,'VERIFY(is<HTMLInputElement>(element)||is<HTMLTextAreaElement>(element)||is<HTMLButtonElement>(element)||is<HTMLSelectElement>(element));')
 (STAGE/'profile/FormAssociatedElement.cpp').write_text(associated)
 spec=importlib.util.spec_from_file_location('ladybird_textarea_selection_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=profile['interfaces']
 generator.main()
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
def enable_native_session_storage_binding():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 window='HTML/Window'
 if window not in interfaces:interfaces[window]=''
 declaration='[SameObject] readonly attribute Storage sessionStorage;'
 if declaration not in interfaces[window]:interfaces[window]+=' '+declaration
 for declaration in ('[SameObject] readonly attribute Navigation navigation;', '[LegacyUnforgeable] readonly attribute Location location;'):
  if declaration not in interfaces[window]:interfaces[window]+=' '+declaration
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
 spec=importlib.util.spec_from_file_location('ladybird_session_storage_bindings_generator',ROOT/'experiments/ladybird-native-layout/generate.py')
 generator=importlib.util.module_from_spec(spec);spec.loader.exec_module(generator)
 generator.STAGE=STAGE;generator.PROFILES=interfaces
 generator.main()
 endpoint=STAGE/'source/Libraries/LibWeb/StorageAPI/StorageEndpoint.h'
 source=endpoint.read_text()
 default='static constexpr u64 SESSION_STORAGE_QUOTA = 5 * MiB;'
 bounded='static constexpr u64 SESSION_STORAGE_QUOTA = 256 * 1024;'
 assert source.count(default)==1
 endpoint.write_text(source.replace(default,bounded))
def enable_native_match_media_binding():
 profile_path=STAGE/'binding-profile.json'
 profile=json.loads(profile_path.read_text())
 interfaces=profile['interfaces']
 window='HTML/Window'
 if window not in interfaces:interfaces[window]=''
 declarations=(
  '[NewObject] MediaQueryList matchMedia(CSSOMString query);',
  '[Replaceable] readonly attribute long innerWidth;',
  '[Replaceable] readonly attribute long innerHeight;',
  '[Replaceable] readonly attribute double devicePixelRatio;',
 )
 for declaration in declarations:
  if declaration not in interfaces[window]:interfaces[window]+=' '+declaration
 profile_path.write_text(json.dumps(profile,indent=2)+'\n')
def enable_upstream_rust_css_tokenizer(path):
 text=path.read_text()
 include='#include <LibWeb/CSS/Parser/RustTokenizer.h>'
 if include not in text:
  marker='#include <LibWeb/CSS/Parser/Parser.h>'
  assert text.count(marker)==1
  text=text.replace(marker,marker+'\n'+include)
 call='Tokenizer::tokenize(input, encoding)'
 if 'RustTokenizer::tokenize(input, encoding)' not in text:
  assert text.count(call)==1
  text=text.replace(call,'RustTokenizer::tokenize(input, encoding)')
 path.write_text(text)
def enable_native_media_rule_parsing():
 # Keep upstream @media and @font-face parsing. Font faces are admitted as
 # real CSSFontFaceRule objects so Ladybird's FontComputer can drive the
 # bounded native HTTPS font loader; other at-rules remain inert.
 rule_source=STAGE/'source/Libraries/LibWeb/CSS/Parser/RuleParsing.cpp'
 rule=rule_source.read_text()
 signature='GC::Ptr<CSSRule> Parser::convert_to_rule(Rule const& rule, Nested nested)'
 rule=patch_upstream_function(rule,signature,'''return rule.visit(
    [this,nested](AtRule const& at_rule) -> GC::Ptr<CSSRule> {
        if (at_rule.name.equals_ignoring_ascii_case("media"sv)) {
            return convert_to_media_rule<NestedDeclarationsRule>(at_rule, nested);
        }
        if (at_rule.name.equals_ignoring_ascii_case("font-face"sv)) {
            if (nested == Nested::Yes)
                return {};
            return convert_to_font_face_rule(at_rule);
        }
        printf("LIBWEB|CSS|unsupported-at-rule-ignored\\n");
        return {};
    },
    [this,nested](QualifiedRule const& qualified) -> GC::Ptr<CSSRule> {return convert_to_style_rule(qualified,nested);});''')
 (STAGE/'profile/RuleParsing.cpp').write_text(rule)
 parser=STAGE/'profile/CSSParser.cpp';text=parser.read_text()
 style_guard='VERIFY(rule->type()==CSSRule::Type::Style);'
 assert text.count(style_guard)==1
 parser.write_text(text.replace(style_guard,'VERIFY(rule->type()==CSSRule::Type::Style || rule->type()==CSSRule::Type::Media || rule->type()==CSSRule::Type::FontFace);',1))
 stylesheet=STAGE/'profile/CSSStyleSheet.cpp';text=stylesheet.read_text()
 style_guard='m_rules->item(i)->type()==CSSRule::Type::Style'
 assert text.count(style_guard)==1
 stylesheet.write_text(text.replace(style_guard,'(m_rules->item(i)->type()==CSSRule::Type::Style || m_rules->item(i)->type()==CSSRule::Type::Media || m_rules->item(i)->type()==CSSRule::Type::FontFace)',1))
 text=stylesheet.read_text()
 add_owner='VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());m_owning_documents_or_shadow_roots.set(document_or_shadow_root);'
 add_owner_native='''VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());
m_owning_documents_or_shadow_roots.set(document_or_shadow_root);
if (!disabled() && m_owning_documents_or_shadow_roots.size() == 1)
    document_or_shadow_root.document().font_computer().load_fonts_from_sheet(*this);'''
 remove_owner='VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());m_owning_documents_or_shadow_roots.remove(document_or_shadow_root);'
 remove_owner_native='''VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());
m_owning_documents_or_shadow_roots.remove(document_or_shadow_root);
if (m_owning_documents_or_shadow_roots.is_empty())
    document_or_shadow_root.document().font_computer().unload_fonts_from_sheet(*this);'''
 assert text.count(add_owner)==1 and text.count(remove_owner)==1
 text=text.replace(add_owner,add_owner_native,1).replace(remove_owner,remove_owner_native,1)
 stylesheet.write_text(text)
 media_list=STAGE/'profile/MediaList.cpp';text=media_list.read_text()
 empty_only_guard='    VERIFY(m_media.is_empty());'
 assert text.count(empty_only_guard)==1
 media_list.write_text(text.replace(empty_only_guard,'    // CSS media rules retain upstream parsed queries for bounded native evaluation.',1))
def prepare_native_media_query_dump():
 source=STAGE/'source/Libraries/LibWeb/CSS/MediaQuery.cpp'
 method=extract_upstream_function(source.read_text(),'void MediaQuery::dump(')
 target=STAGE/'profile/MediaQueryDump.cpp'
 target.write_text('#include <LibWeb/CSS/MediaQuery.h>\n#include <LibWeb/Dump.h>\nnamespace Web::CSS {\n'+method+'\n}\n')
 return target
def prepare_native_media_intrinsics():
 source=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
 definitions=[]
 svg_filter_types=('SVGElement','SVGFilterElement','SVGAnimatedEnumeration','SVGAnimatedNumber','SVGAnimatedString','SVGComponentTransferFunctionElement','SVGFEBlendElement','SVGFEColorMatrixElement','SVGFEComponentTransferElement','SVGFECompositeElement','SVGFEDisplacementMapElement','SVGFEDropShadowElement','SVGFEFloodElement','SVGFEFuncAElement','SVGFEFuncBElement','SVGFEFuncGElement','SVGFEFuncRElement','SVGFEGaussianBlurElement','SVGFEImageElement','SVGFEMergeElement','SVGFEMergeNodeElement','SVGFEMorphologyElement','SVGFEOffsetElement','SVGFETurbulenceElement')
 # CSSLayerBlockRule and CSSLayerStatementRule constructors are already in
 # this upstream IntrinsicDefinitions translation unit. Do not clone them
 # into the extension unit (which would define their specializations twice).
 prototypes=('CSSConditionRulePrototype','CSSMediaRulePrototype','CSSFontFaceRulePrototype','CSSFontFaceDescriptorsPrototype','CSSFontFeatureValuesMapPrototype','CSSFontFeatureValuesRulePrototype','KeyframeEffectPrototype','VisualViewportPrototype','AnimationEffectPrototype','AnimationPlaybackEventPrototype','CSSStyleValuePrototype','CSSNumericValuePrototype','CSSNumericArrayPrototype','CSSUnitValuePrototype','CSSMathValuePrototype','CSSMathClampPrototype','CSSMathInvertPrototype','CSSMathMaxPrototype','CSSMathMinPrototype','CSSMathNegatePrototype','CSSMathProductPrototype','CSSMathSumPrototype')+tuple(t+'Prototype' for t in svg_filter_types)
 for prototype in prototypes:
  signature=f'WEB_API void Intrinsics::create_web_prototype_and_constructor<{prototype}>(JS::Realm& realm)'
  end=source.index(signature);start=source.rfind('template<>',0,end)
  opening=source.index('{',end);depth=1;cursor=opening+1
  while depth:
   if source[cursor]=='{':depth+=1
   elif source[cursor]=='}':depth-=1
   cursor+=1
  definitions.append(source[start:cursor])
 target=STAGE/'profile/MediaRuleIntrinsics.cpp'
 svg_binding_includes=''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in ('CSSStyleDeclaration','CSSFontFaceRule','CSSFontFaceDescriptors','CSSFontFeatureValuesMap','CSSFontFeatureValuesRule',*svg_filter_types))
 target.write_text('#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/EventTarget.h>\n#include <LibWeb/Bindings/Element.h>\n#include <LibWeb/Bindings/CSSRule.h>\n#include <LibWeb/Bindings/CSSConditionRule.h>\n#include <LibWeb/Bindings/CSSGroupingRule.h>\n#include <LibWeb/Bindings/CSSMediaRule.h>\n#include <LibWeb/Bindings/CSSLayerBlockRule.h>\n#include <LibWeb/Bindings/CSSLayerStatementRule.h>\n#include <LibWeb/Bindings/KeyframeEffect.h>\n#include <LibWeb/Bindings/AnimationEffect.h>\n#include <LibWeb/Bindings/AnimationPlaybackEvent.h>\n#include <LibWeb/Bindings/CSSStyleValue.h>\n#include <LibWeb/Bindings/CSSNumericValue.h>\n#include <LibWeb/Bindings/CSSNumericArray.h>\n#include <LibWeb/Bindings/CSSUnitValue.h>\n#include <LibWeb/Bindings/CSSMathValue.h>\n#include <LibWeb/Bindings/CSSMathClamp.h>\n#include <LibWeb/Bindings/CSSMathInvert.h>\n#include <LibWeb/Bindings/CSSMathMax.h>\n#include <LibWeb/Bindings/CSSMathMin.h>\n#include <LibWeb/Bindings/CSSMathNegate.h>\n#include <LibWeb/Bindings/CSSMathProduct.h>\n#include <LibWeb/Bindings/CSSMathSum.h>\n#include <LibWeb/Bindings/VisualViewport.h>\n'+svg_binding_includes+'namespace Web::Bindings {\n'+'\n'.join(definitions)+'\n}\n')
 return target
def prepare_native_navigation_intrinsics():
 source=(STAGE/'generated/LibWeb/Bindings/IntrinsicDefinitions.cpp').read_text()
 names=(('History','Storage','StorageEvent','Navigation','Location') if NATIVE_HISTORY_API_CANDIDATE else ())+('HashChangeEvent','PopStateEvent','ToggleEvent','CloseWatcher','HTMLDialogElement','CustomElementRegistry','CustomEvent','FontFaceSetLoadEvent',
        'NavigationDestination','NavigationHistoryEntry','NavigationTransition','NavigationCurrentEntryChangeEvent','NavigateEvent')
 blocks=[]
 for name in names:
  found=re.findall(r'template<>\nWEB_API void Intrinsics::create_web_prototype_and_constructor<'+name+r'Prototype>\(JS::Realm& realm\)\n\{.*?^\}',source,re.M|re.S)
  assert len(found)==1,(name,len(found))
  blocks.extend(found)
 inherited_names=set(re.findall(r'\b([A-Za-z0-9]+)(?:Prototype|Constructor)\b','\n'.join(blocks))) - set(names)
 available_headers=set(re.findall(r'^#include <LibWeb/Bindings/([A-Za-z0-9]+)\.h>$',source,re.M))
 inherited_includes=''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in sorted(inherited_names & available_headers))
 target=STAGE/'profile/NavigationIntrinsics.cpp'
 target.write_text('#include <LibJS/Runtime/Realm.h>\n#include <LibWeb/Bindings/Intrinsics.h>\n#include <LibWeb/Bindings/InterfaceObject.h>\n#include <LibWeb/Bindings/Event.h>\n#include <LibWeb/Bindings/EventTarget.h>\n'+inherited_includes+''.join('#include <LibWeb/Bindings/'+name+'.h>\n' for name in names)+'namespace Web::Bindings {\n'+'\n'.join(blocks)+'\n}\n')
 return target
def prepare_native_navigable_services():
 # The window stage already owns Navigable's core class implementation. Add
 # only the upstream methods needed by the current page lifecycle and scroll
 # paths, avoiding a second class/vtable definition.
 source=(STAGE/'source/Libraries/LibWeb/HTML/Navigable.cpp').read_text()
 methods=[]
 for signature in (
  'void Navigable::clear_navigation_load_event_guard()',
  'GC::Ref<WebIDL::Promise> Navigable::perform_a_scroll_of_the_viewport(',
  'void Navigable::perform_scroll_of_viewport_scrolling_box(',
  'void Navigable::scroll_offset_did_change()',
  'bool Navigable::is_focused() const',
  'bool Navigable::has_inclusive_ancestor_with_visibility_hidden() const',
 ):
  method=extract_upstream_function(source,signature)
  if signature.startswith('GC::Ref<WebIDL::Promise> Navigable::perform_a_scroll_of_the_viewport('):
   method=scroll_profile.adapt_viewport_scroll(method)
  methods.append(method)
 traversable=(STAGE/'source/Libraries/LibWeb/HTML/TraversableNavigable.cpp').read_text()
 methods.append(extract_upstream_function(traversable,'GC::Ptr<DOM::Node> TraversableNavigable::currently_focused_area()'))
 target=STAGE/'profile/NativeNavigableServices.cpp'
 target.write_text('#include <LibWeb/CSS/ComputedProperties.h>\n#include <LibWeb/CSS/VisualViewport.h>\n#include <LibWeb/DOM/Document.h>\n#include <LibWeb/HTML/Navigable.h>\n#include <LibWeb/HTML/NavigableContainer.h>\n#include <LibWeb/HTML/TraversableNavigable.h>\n#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>\n#include <LibWeb/Painting/PaintableBox.h>\n#include <LibWeb/WebIDL/Promise.h>\nnamespace Web::HTML {\n'+'\n'.join(methods)+'\n}\n')
 return target
def prepare_native_compositor_surface_clear_provider():
 source=(STAGE/'source/Libraries/LibWeb/Compositor/CompositorHost.cpp').read_text()
 method=extract_upstream_function(source,'void CompositorContextHandle::clear_compositor_surface(')
 includes=[]
 for line in source.splitlines():
  if line.startswith('#include '):includes.append(line)
  elif line.startswith('namespace '):break
 target=STAGE/'profile/NativeCompositorSurfaceClearProvider.cpp'
 target.write_text('\n'.join(includes)+'\nnamespace Web::Compositor {\n'+method+'\n}\n')
 return target
def enable_targeted_layout_style_recovery():
 document=STAGE/'profile/Document.cpp'
 text=document.read_text()
 if '#include "page_limits.h"' not in text:text='#include "page_limits.h"\n'+text
 if '#include <LibWeb/IntersectionObserver/IntersectionObserver.h>' not in text:
  text='#include <LibWeb/IntersectionObserver/IntersectionObserver.h>\n'+text
 destroy=extract_upstream_function(text,'void Document::destroy()')
 destroy_body=destroy[destroy.index('{')+1:destroy.rfind('}')]
 destroy_marker='// 3. Set document\'s salvageable state to false.'
 assert destroy_body.count(destroy_marker)==1
 destroy_body=destroy_body.replace(destroy_marker,'''// A destroyed document must not retain lazy image targets through its
// document-owned IntersectionObserver or through queued observer entries.
if (m_lazy_load_intersection_observer) {
    for (auto const& target : m_lazy_load_intersection_observer->observation_targets())
        target.target->take_lazy_load_resumption_steps({});
    m_lazy_load_intersection_observer->disconnect();
    m_lazy_load_intersection_observer->take_records();
    m_lazy_load_intersection_observer = nullptr;
}

'''+destroy_marker,1)
 text=patch_upstream_function(text,'void Document::destroy()',destroy_body)
 # Native text controls paint their caret and selection in the host widget.
 if '#include <LibWeb/HTML/HTMLTextAreaElement.h>' not in text:
  text='#include <LibWeb/HTML/HTMLTextAreaElement.h>\n'+text
 text=patch_upstream_function(text,'GC::Ptr<DOM::Position> Document::cursor_position() const',
  'return nullptr; // Native widget has no DOM shadow-text cursor.')
 text=patch_upstream_function(text,'GC::Ptr<CSS::ComputedProperties const> Document::update_style_for_element(','''VERIFY(!abstract_element.pseudo_element().has_value());
auto& element=const_cast<Element&>(abstract_element.element());
if(needs_style_update() || child_needs_style_update())update_style();
if(NativePage::failure)return {};
if(!element.computed_properties() || element.needs_style_update()){
    auto style=style_computer().compute_style_with_seeded_ancestors(abstract_element);
    element.set_computed_properties({},move(style));
    element.set_needs_style_update(false);
}
return element.computed_properties();''')
 document.write_text(text)
def main():
 validate_base(allow_site_layout_overlay=True);assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 # Recreate every generated/profile input from its pinned prerequisite before
 # layering this stage's native adaptations.  Merging profile/ was not
 # idempotent: each run accumulated WebIDL declarations (notably
 # Document.currentScript), yielding duplicate generated C++ members.
 for name in ('source','generated','profile'):
  sync_tree(BASE/name,STAGE/name)
 if NATIVE_HISTORY_API_CANDIDATE:
  constructed_stylesheet_profile.prepare_observable_array(STAGE)
 # The pinned Ladybird source archive is split: the worker host lives under
 # Services/WebWorker rather than Libraries. Keep that upstream implementation
 # in the staged source tree without pulling in Ladybird's POSIX service
 # manager. Its realm/script logic will be linked by the native worker target;
 # the Microkit transport and PageClient adapter remain Nexatrode-owned.
 worker_upstream=HERE/'upstream/Services/WebWorker'
 worker_stage=STAGE/'source/Services/WebWorker'
 upstream_commit=(worker_upstream/'UPSTREAM_COMMIT').read_text().strip()
 base_commit=json.loads((BASE/'build.json').read_text()).get('upstream_commit')
 if not upstream_commit or upstream_commit!=base_commit:
  raise RuntimeError(f'WebWorker source pin {upstream_commit!r} does not match Ladybird build pin {base_commit!r}')
 if worker_stage.exists():shutil.rmtree(worker_stage)
 shutil.copytree(worker_upstream,worker_stage,ignore=shutil.ignore_patterns('UPSTREAM_COMMIT'))
 document_header=STAGE/'source/Libraries/LibWeb/DOM/Document.h'
 document_header_text=document_header.read_text()
 parser_end_state_setter='    void set_html_parser_end_state(GC::Ptr<HTML::HTMLParserEndState>);'
 assert document_header_text.count(parser_end_state_setter)==1
 document_header_text=document_header_text.replace(parser_end_state_setter,parser_end_state_setter+'\n    GC::Ptr<HTML::HTMLParserEndState> native_html_parser_end_state() const { return m_html_parser_end_state; }',1)
 shadow_roots_disabled='bool m_allow_declarative_shadow_roots { false };'
 assert document_header_text.count(shadow_roots_disabled)==1
 document_header.write_text(document_header_text.replace(shadow_roots_disabled,'bool m_allow_declarative_shadow_roots { true };',1))
 # Restore upstream SVG root and graphics-element traversal in the native
 # layout profile. Its compact geometry adapter otherwise replaced these two
 # branches with hard VERIFY failures, which made the linked SVG path boxes
 # unreachable even though the SVG layout and paintable units were present.
 upstream_tree=(STAGE/'source/Libraries/LibWeb/Layout/TreeBuilder.cpp').read_text()
 native_tree_path=STAGE/'profile/TreeBuilder.cpp'
 native_tree=native_tree_path.read_text()
 def extract_branch(source,signature):
  masked_source=mask_cpp(source);start=source.index(signature);opening=masked_source.index('{',start);depth=1;end=opening+1
  while depth:
   if masked_source[end]=='{':depth+=1
   elif masked_source[end]=='}':depth-=1
   end+=1
  return source[start:end]
 for signature,disabled in (
  ('if (dom_node.is_svg_container())','    VERIFY(!dom_node.is_svg_container() && !dom_node.requires_svg_container());'),
  ('if (is<SVG::SVGGraphicsElement>(dom_node))','    VERIFY(!is<SVG::SVGGraphicsElement>(dom_node));'),
 ):
  upstream_branch=extract_branch(upstream_tree,signature)
  if signature=='if (dom_node.is_svg_container())':
   upstream_branch+=' else if (dom_node.requires_svg_container() && !context.has_svg_root) {\n        return;\n    }'
  assert native_tree.count(disabled)==1,signature
  native_tree=native_tree.replace(disabled,upstream_branch,1)
 native_tree_path.write_text(native_tree)
 retain_incremental_read_callbacks()
 allow_incremental_parse_before_document_activation()
 sys.path.insert(0,str(ROOT/'experiments/ladybird-native-scripts'))
 # Preserve useful page-script diagnostics in this isolated experiment. The
 # parent scripts profile is pinned and immutable; this local overlay reports
 # Ladybird's extracted exception message and source location.
 exception_report=STAGE/'profile/ExceptionReport.cpp'
 reporter=exception_report.read_text()
 marker='        printf("SCRIPT|UNHANDLED-EXCEPTION\\n");'
 assert reporter.count(marker)==1
 reporter=reporter.replace(marker,'''        auto details=extract_error_information(vm,exception);
        printf("SCRIPT|EXCEPTION-DETAIL|file=%s|line=%zu|column=%zu|message=%s\\n",details.filename.to_byte_string().characters(),details.lineno,details.colno,details.message.to_byte_string().characters());
        printf("SCRIPT|UNHANDLED-EXCEPTION\\n");''')
 reporter=reporter.replace('#include <stdio.h>','#include <stdio.h>\n#include <LibWeb/HTML/ErrorInformation.h>',1)
 exception_report.write_text(reporter)
 anchor=STAGE/'profile/HTMLAnchorElement.cpp'
 anchor_text=anchor.read_text()
 anchor_text=patch_upstream_function(anchor_text,'void HTMLAnchorElement::activation_behavior(','''(void)event; // Native pointer input owns cancelable link dispatch and destination policy.''')
 anchor.write_text(anchor_text)
 label=STAGE/'source/Libraries/LibWeb/HTML/HTMLLabelElement.cpp'
 label_text=label.read_text()
 label_needle='void HTMLLabelElement::activation_behavior(DOM::Event const& event)\n{'
 assert label_needle in label_text
 label_text=label_text.replace(label_needle,label_needle+'\n    printf("LABEL|ACTIVATION|trusted=%u\\n", event.is_trusted());',1)
 label.write_text(label_text)
 dispatcher=STAGE/'source/Libraries/LibWeb/DOM/EventDispatcher.cpp'
 dispatcher_text=dispatcher.read_text()
 dispatcher_text=dispatcher_text.replace('bool should_dispatch = is_activation_event;', 'if (event.is_trusted() && event.type() == HTML::EventNames::click) printf("DOM|CLICK-CONDITION|mouse=%u|activation=%u|target-has=%u\\n", is<UIEvents::MouseEvent>(event), is_activation_event, target->has_activation_behavior());\n    bool should_dispatch = is_activation_event;',1)
 dispatcher_text=dispatcher_text.replace('if (is_activation_event && target->has_activation_behavior())\n            activation_target = target;', 'if (is_activation_event && target->has_activation_behavior()) {\n            printf("DOM|ACTIVATION-TARGET|type=%s\\n", event.type().characters());\n            activation_target = target;\n        }',1)
 dispatcher_text=dispatcher_text.replace('if (activation_target) {\n        // 1. If event\'s canceled flag is unset', 'if (activation_target) {\n        printf("DOM|ACTIVATION-RUN|canceled=%u\\n", event.cancelled());\n        // 1. If event\'s canceled flag is unset',1)
 dispatcher.write_text(dispatcher_text)
 enable_targeted_layout_style_recovery()
 # Reuse upstream's rendering-opportunity admission and rendering task queue.
 # The headless display adapter runs animation-frame callbacks, while the
 # native browser pump captures resulting DOM changes for layout and paint.
 event_loop_source=(STAGE/'source/Libraries/LibWeb/HTML/EventLoop/EventLoop.cpp').read_text()
 event_loop_profile=STAGE/'profile/HTMLLoop.cpp'
 event_loop_text=event_loop_profile.read_text()
 event_loop_include_anchor='#include <LibWeb/HTML/EventLoop/EventLoop.h>'
 event_loop_preamble=event_loop_text.split('namespace Web::HTML {',1)[0]
 for include in (
  '#include <LibWeb/HTML/Navigable.h>',
  '#include <LibWeb/HTML/Scripting/Environments.h>',
  '#include <LibWeb/HTML/Window.h>',
  '#include <LibWeb/CSS/FontFaceSet.h>',
  '#include <LibWeb/HTML/Scripting/TemporaryExecutionContext.h>',
  '#include <LibWeb/HTML/ErrorEvent.h>',
  '#include <LibWeb/Bindings/ErrorEvent.h>',
  '#include <LibWeb/HighResolutionTime/Performance.h>',
  '#include <LibWeb/HighResolutionTime/TimeOrigin.h>',
 ):
  # Appended helper namespaces can already contain an include for a later
  # copied function. That does not make the type visible to EventLoop::process
  # above, so test only the translation unit's leading include block.
  if include not in event_loop_preamble:
   event_loop_text=event_loop_text.replace(event_loop_include_anchor,event_loop_include_anchor+'\n'+include,1)
   event_loop_preamble=event_loop_text.split('namespace Web::HTML {',1)[0]
 event_loop_text=event_loop_text.replace(
  'EventLoop::EventLoop(Type type):m_type(type) { m_task_queue=heap().allocate<TaskQueue>(*this); }',
  'EventLoop::EventLoop(Type type):m_type(type)\n{\n    m_task_queue=heap().allocate<TaskQueue>(*this);\n}')
 event_loop_text=event_loop_text.replace(
  'void EventLoop::queue_task_to_update_the_rendering() {\n    printf("LIBWEB|DENY|headless-rendering\\n");VERIFY_NOT_REACHED();\n}',
  'void EventLoop::queue_task_to_update_the_rendering()\n{\n    printf("LIBWEB|DENY|headless-rendering\\n");VERIFY_NOT_REACHED();\n}')
 for signature in (
  'EventLoop::EventLoop(Type type)',
  'void EventLoop::queue_task_to_update_the_rendering()',
 ):
  upstream=extract_upstream_function(event_loop_source,signature)
  body=upstream[upstream.index('{')+1:upstream.rfind('}')]
  event_loop_text=patch_upstream_function(event_loop_text,signature,body)
 # Only fully active navigable documents need CSS/layout work. Upstream may
 # retain old navigation documents while history/resource tasks drain, so do
 # not root and lay them out on every event-loop turn. Preserve the latest
 # detached document only for headless bootstrap probes without a navigable.
 weak_document_loop='for(auto const& weak:m_documents)if(auto document=weak.ptr()){VERIFY(documents.size()<32);documents.append(*document);}'
 assert event_loop_text.count(weak_document_loop)==2
 bounded_document_loop='''size_t discarded=0;
    for(auto const& weak:m_documents)if(auto document=weak.ptr()){
        if(relevant_settings_object(*document).discarded()){++discarded;continue;}
        // Detached bootstrap documents have no navigable activity state, but
        // native probes and headless callers still need their style flushes.
        // Keep every live detached document in the same bounded pass: the
        // native CSS host may own any one of them after document replacement.
        if(!document->navigable()){VERIFY(documents.size()<32);documents.append(*document);continue;}
        if(!document->is_active()||!document->is_fully_active())continue;
        VERIFY(documents.size()<32);documents.append(*document);
    }
    static size_t discarded_high_water;
    if(discarded>discarded_high_water){discarded_high_water=discarded;printf("BLOCK|EVENT-DOCUMENTS|active=%zu|discarded=%zu\\n",documents.size(),discarded);}'''
 event_loop_text=event_loop_text.replace(weak_document_loop,bounded_document_loop)
 layout_pass='''for(auto const& document:documents)if(!relevant_settings_object(*document).discarded()){NativeCSS::flush(*document);if(document->navigable())NativeLayout::layout(*document);}'''
 event_loop_text='namespace Web::DOM { class Document; }\nnamespace NativePaint { bool defer_task_layout(Web::DOM::Document&); }\n'+event_loop_text
 media_layout_pass='''for(auto const& document:documents)if(!relevant_settings_object(*document).discarded()){
        auto navigable = document->navigable();
        // A viewport update marks media evaluation pending and schedules this
        // event-loop turn. Run upstream resize steps and MediaQueryList change
        // dispatch before rebuilding styles and layout for the new viewport.
        // The bootstrap probe also retains standalone Documents that have no
        // browsing context. Resize events belong to an active navigable only.
        if (navigable) {
            document->run_the_resize_steps();
            document->evaluate_media_queries_and_report_changes();
        }
        // Layout already calls update_style. Avoid a second full-document
        // fingerprint and let the host batch automatic work across tasks.
        if(!navigable)
            NativeCSS::flush(*document);
        else if(!NativePaint::defer_task_layout(*document)){
            NativeLayout::layout(*document);
            // ResizeObserver callbacks run after layout. A callback may change
            // styles and therefore require another style/layout pass. Keep
            // that spec loop bounded so self-resizing pages cannot monopolize
            // the native browser pump.
            size_t resize_depth=0;
            unsigned resize_pass=0;
            for(;resize_pass<8;++resize_pass){
                document->gather_active_observations_at_depth(resize_depth);
                if(!document->has_active_resize_observations())break;
                resize_depth=document->broadcast_active_resize_observations();
                NativeLayout::layout(*document);
            }
            bool resize_observer_delivery_was_bounded=resize_pass==8&&document->has_active_resize_observations();
            if(document->has_skipped_resize_observations()||resize_observer_delivery_was_bounded) {
                Bindings::ErrorEventInit event_init {};
                event_init.cancelable = true;
                event_init.message = "ResizeObserver loop completed with undelivered notifications."_string;
                auto error_event = ErrorEvent::create(document->realm(), EventNames::error, event_init);
                document->window()->dispatch_event(error_event);
                printf("RESIZE|OBSERVER-LOOP-ERROR|passes=%u\\n",resize_pass);
            }
            if(resize_observer_delivery_was_bounded)
                printf("RESIZE|OBSERVER-DELIVERY-BOUND|passes=%u\\n",resize_pass);
        }
        // The native compositor runs layout/paint outside Ladybird's
        // rendering-task callback. Keep the upstream FontFaceSet environment
        // state in sync on every real document event-loop turn so `ready`
        // settles after loading and stylesheet work completes.
        TemporaryExecutionContext font_context(document->realm(), TemporaryExecutionContext::CallbacksEnabled::Yes);
        if (document->readiness() != DocumentReadyState::Loading)
            printf("FONT-ENV|readiness=%u|status=%u|loading=%zu\\n", static_cast<unsigned>(document->readiness()), static_cast<unsigned>(document->fonts()->status()), document->fonts()->loading_fonts().size());
        document->fonts()->set_is_pending_on_the_environment(document->readiness() == DocumentReadyState::Loading);
    }'''
 process_index=event_loop_text.index('void EventLoop::process()')
 process_prefix=event_loop_text[:process_index]
 process_body=event_loop_text[process_index:]
 assert process_body.count(layout_pass)==1
 event_loop_text=process_prefix+process_body.replace(layout_pass,media_layout_pass)
 queue_guard='''        auto document = navigable->active_document();
        if (!document)
            continue;'''
 guarded_queue='''        auto document = navigable->active_document();
        auto active_window = navigable->active_window();
        if (!document || !active_window)
            continue;'''
 assert event_loop_text.count(queue_guard)==1
 event_loop_text=event_loop_text.replace(queue_guard,guarded_queue)
 event_loop_text=event_loop_text.replace(
  'queue_global_task(Task::Source::Rendering, *navigable->active_window(), *m_rendering_task_function);',
  'queue_global_task(Task::Source::Rendering, *active_window, *m_rendering_task_function);')
 schedule_restart='''    if (!m_system_event_loop_timer->is_active())
        m_system_event_loop_timer->restart();'''
 assert event_loop_text.count(schedule_restart)==1
 event_loop_text=event_loop_text.replace(schedule_restart,'''    if (!m_system_event_loop_timer->is_active())
        m_system_event_loop_timer->restart();
    // Wake the native Core loop as well as arming Ladybird's zero-delay timer.
    // The kernel port drives both loops from bounded polling; a timer alone
    // can otherwise remain pending after a networking task is queued.
    Core::EventLoop::current().wake();''',1)
 event_loop_text+='''
namespace Web::HTML {
void EventLoop::update_the_rendering() {
    // NexatrodeOS currently presents via its native compositor. Run upstream
    // animation-frame callbacks, settle layout, and deliver intersection
    // observations before native_browser_pump() captures the frame.
    for (auto& navigable : all_navigables()) {
        if (!navigable->is_traversable() || !navigable->has_a_rendering_opportunity())
            continue;
        auto document = navigable->active_document();
        auto window = navigable->active_window();
        if (!document || !window)
            continue;
        auto timestamp = HighResolutionTime::relative_high_resolution_time(m_last_render_opportunity_time, relevant_global_object(*document));
        run_animation_frame_callbacks(*document, timestamp);
        document->update_layout(DOM::UpdateLayoutReason::HTMLEventLoopRenderingUpdate);
        document->run_the_update_intersection_observations_steps(timestamp);
        // Observer callbacks can synchronously change styles or DOM. Settle
        // those changes before the native compositor captures this rendering
        // opportunity; otherwise an observer-triggered mutation can leave a
        // frame with stale geometry or missing text until another event arrives.
        if (!document->layout_is_up_to_date())
            document->update_layout(DOM::UpdateLayoutReason::HTMLEventLoopRenderingUpdate);
    }
}
}
'''
 navigable_source=(STAGE/'source/Libraries/LibWeb/HTML/Navigable.cpp').read_text()
 rendering_opportunity=extract_upstream_function(
  navigable_source,'bool Navigable::has_a_rendering_opportunity() const')
 event_loop_text+='\nnamespace Web::HTML {\n'+rendering_opportunity+'\n}\n'
 event_loop_profile.write_text(event_loop_text)
 # Preserve Ladybird's real animation-frame callback driver in this bounded
 # Window profile. The narrower HTTPS prerequisite intentionally stubs most
 # Window services, but timer-driven browser rendering needs these upstream
 # methods to register, cancel, and report callbacks through PageClient.
 window_source=(STAGE/'source/Libraries/LibWeb/HTML/Window.cpp').read_text()
 window_profile=(STAGE/'profile/Window.cpp').read_text()
 # This compact Window profile initializes common global mixins directly and
 # intentionally skips the generated mega-list of exposed interfaces. Add the
 # upstream WebAssembly namespace binding explicitly so it is visible to page
 # scripts without pulling unrelated Window APIs into this profile.
 wasm_binding_include='#include <LibWeb/Bindings/WebAssembly.h>'
 if wasm_binding_include not in window_profile:
  assert '#include <LibWeb/Bindings/Window.h>' in window_profile
  window_profile=window_profile.replace('#include <LibWeb/Bindings/Window.h>', '#include <LibWeb/Bindings/Window.h>\n'+wasm_binding_include, 1)
 wasm_global_marker='auto& realm=this->realm();\nWEB_SET_PROTOTYPE_FOR_INTERFACE(Window);'
 wasm_global_binding='''auto& realm=this->realm();
auto wasm_namespace = realm.create<Bindings::WebAssemblyNamespace>(realm);
wasm_namespace->initialize(realm);
define_direct_property("WebAssembly"_utf16_fly_string, wasm_namespace, JS::Attribute::Writable | JS::Attribute::Configurable);
WEB_SET_PROTOTYPE_FOR_INTERFACE(Window);'''
 assert window_profile.count(wasm_global_marker)==1
 window_profile=window_profile.replace(wasm_global_marker,wasm_global_binding,1)
 if NATIVE_HISTORY_API_CANDIDATE:
  # The layout-only profile deliberately omits serialized session-history
  # state because that experiment has no History or Navigation API. Restore
  # upstream initialization in the browser profile: real navigations must
  # carry valid structured-serialization records into Document's history
  # restoration path.
  session_history_source=STAGE/'source/Libraries/LibWeb/HTML/SessionHistoryEntry.cpp'
  session_history_profile=STAGE/'profile/HistorySessionHistoryEntry.cpp'
  session_history_profile.write_text(session_history_source.read_text())
  # Keep the bounded profile fail-closed, but identify the exact upstream
  # Window service when the history candidate reaches an unported path.
  window_profile=window_profile.replace(
   r'printf("WINDOW|DENY|unprovided-window-service\n");VERIFY_NOT_REACHED();',
   r'printf("WINDOW|DENY|%s\n",__PRETTY_FUNCTION__);VERIFY_NOT_REACHED();')
 for signature in (
  'WebIDL::UnsignedLong Window::request_animation_frame(',
  'void Window::cancel_animation_frame(',
  'AnimationFrameCallbackDriver& Window::animation_frame_callback_driver()',
  'bool Window::has_animation_frame_callbacks()',
  'GC::Ref<CSS::CSSStyleProperties> Window::get_computed_style(DOM::Element& element, Optional<String> const& pseudo_element) const',
 ):
  upstream=extract_upstream_function(window_source,signature)
  body=upstream[upstream.index('{')+1:upstream.rfind('}')]
  window_profile=patch_upstream_function(window_profile,signature,body)
 if NATIVE_HISTORY_API_CANDIDATE:
  signature='GC::Ref<History> Window::history() const'
  upstream=extract_upstream_function(window_source,signature)
  body=upstream[upstream.index('{')+1:upstream.rfind('}')]
  window_profile=patch_upstream_function(window_profile,signature,body)
  # Upstream navigation checks the source Window's actual activation state.
  # Keep Ladybird's time-based checks and consumption algorithms; treating
  # these as fatal placeholder services prevents real Navigable navigation.
  for signature in (
   'void Window::for_each_active(',
   'bool Window::has_sticky_activation() const',
   'bool Window::has_transient_activation() const',
   'bool Window::has_history_action_activation() const',
   'void Window::consume_history_action_user_activation()',
   'void Window::consume_user_activation()',
   'GC::Ref<Navigation> Window::navigation()',
   'GC::Ref<Location> Window::location()',
   'GC::Ref<CustomElementRegistry> Window::custom_elements()',
  ):
   upstream=extract_upstream_function(window_source,signature)
   body=upstream[upstream.index('{')+1:upstream.rfind('}')]
   window_profile=patch_upstream_function(window_profile,signature,body)
  signature='WebIDL::ExceptionOr<GC::Ref<Storage>> Window::session_storage()'
  upstream=extract_upstream_function(window_source,signature)
  window_profile=patch_upstream_function(window_profile,signature,upstream[upstream.index('{')+1:upstream.rfind('}')])
 (STAGE/'profile/Window.cpp').write_text(window_profile)
 # Keep Ladybird's actual ordered-set algorithm for the history steps used by
 # this top-level traversable. The broader traversal queue is not linked yet,
 # but the browser can now query genuine upstream session-history state.
 traversable_source=(STAGE/'source/Libraries/LibWeb/HTML/TraversableNavigable.cpp').read_text()
 traversable_profile=STAGE/'profile/TraversableNavigable.cpp'
 traversable_text=traversable_profile.read_text()
 history_signatures=(
  'Vector<int> TraversableNavigable::get_all_used_history_steps() const',
  'TraversableNavigable::HistoryObjectLengthAndIndex TraversableNavigable::get_the_history_object_length_and_index(',
  'int TraversableNavigable::get_the_used_step(',
 )
 for history_signature in history_signatures:
  history_algorithm=extract_upstream_function(traversable_source,history_signature)
  if history_signature in traversable_text:
   assert history_algorithm in traversable_text
  else:
   traversable_text+='\nnamespace Web::HTML {\n'+history_algorithm+'\n}\n'
 viewport_factory='GC::Ref<TraversableNavigable> TraversableNavigable::create_native_layout_viewport(GC::Ref<Page> page,GC::Ref<DOM::Document> document) {'
 assert traversable_text.count(viewport_factory)==1
 viewport_body='    auto viewport=page->heap().allocate<TraversableNavigable>(page);'
 assert traversable_text.count(viewport_body)==1
 traversable_text=traversable_text.replace(viewport_body,viewport_body+'\n    // This native browser profile presents one foreground top-level tab.\n    viewport->m_system_visibility_state = VisibilityState::Visible;')
 ready_call='    viewport->set_has_session_history_entry_and_ready_for_navigation();'
 assert traversable_text.count(ready_call) in (0,1)
 if ready_call not in traversable_text:
  history_append='    viewport->m_session_history_entries.append(*entry);'
  assert traversable_text.count(history_append)==1
  traversable_text=traversable_text.replace(history_append,history_append+'\n'+ready_call)
 traversable_profile.write_text(traversable_text)
 # Keep upstream flex layout and add only bounded native admission/selection.
 # Inline-style binding generation consumes the base IDL profile, so stage
 # these immutable inputs before invoking its generator.
 for name in ('input_handoff.h','stb_image.h','binding-profile.json'):
  shutil.copyfile(BASE/name,STAGE/name)
 enable_native_match_media_binding()
 from flex_profile import generate as generate_flex
 generate_flex()
 from grid_profile import generate as generate_grid
 generate_grid()
 from inline_style_profile import prepare_inline_style_profile,INLINE_STAGE
 prepare_inline_style_profile(focus_methods=NATIVE_HISTORY_API_CANDIDATE)
 # The generated HTMLConstructor for HTMLElement is an upstream stub because
 # ordinary HTMLElement instances cannot be constructed from JS. Custom
 # element subclasses do need the HTML constructor path: during an upgrade,
 # the definition's construction stack contains the existing element and the
 # active constructor map authorizes that `super()` call. Implement that
 # narrow spec path in the staged binding so custom-element construction uses
 # the real upstream registry and construction state.
 html_constructor=INLINE_STAGE/'generated/LibWeb/Bindings/HTMLElement.cpp'
 html_constructor_text=html_constructor.read_text()
 html_constructor_stub='''    WebIDL::log_trace(constructor.vm(), "HTMLElementConstructor::construct");
    return constructor.vm().throw_completion<JS::TypeError>(JS::ErrorType::NotAConstructor, "HTMLElement");'''
 html_constructor_impl='''    WebIDL::log_trace(constructor.vm(), "HTMLElementConstructor::construct");
    auto& vm = constructor.vm();
    auto& agent = HTML::relevant_similar_origin_window_agent(new_target);
    auto active_registry = agent.active_custom_element_constructor_map.get(new_target);
    if (!active_registry.has_value())
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAConstructor, "HTMLElement");
    auto definition = active_registry.value()->get_definition_from_new_target(new_target);
    if (!definition || definition->construction_stack().is_empty())
        return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAConstructor, "HTMLElement");
    auto& construction_entry = definition->construction_stack().last();
    if (construction_entry.has<HTML::AlreadyConstructedCustomElementMarker>())
        return vm.throw_completion<JS::TypeError>("Custom element has already been constructed"sv);
    if (construction_entry.has<GC::Ref<DOM::Element>>()) {
        auto element = construction_entry.get<GC::Ref<DOM::Element>>();
        auto prototype = TRY(new_target.get(vm.names.prototype));
        if (!prototype.is_object())
            return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAConstructor, "HTMLElement");
        TRY(element->internal_set_prototype_of(&prototype.as_object()));
        definition->construction_stack().last() = HTML::AlreadyConstructedCustomElementMarker {};
        return GC::Ref<JS::Object> { element };
    }
    return vm.throw_completion<JS::TypeError>(JS::ErrorType::NotAConstructor, "HTMLElement");'''
 assert html_constructor_text.count(html_constructor_stub)==1
 html_constructor_text=html_constructor_text.replace(html_constructor_stub,html_constructor_impl,1)
 html_constructor_text=html_constructor_text.replace('#include <LibWeb/HTML/HTMLElement.h>','#include <LibWeb/HTML/HTMLElement.h>\n#include <LibWeb/HTML/CustomElements/CustomElementRegistry.h>\n#include <LibWeb/HTML/CustomElements/CustomElementDefinition.h>\n#include <LibWeb/HTML/Scripting/SimilarOriginWindowAgent.h>\n#include <LibWeb/DOM/Element.h>')
 html_constructor.write_text(html_constructor_text)
 from table_profile import generate as generate_tables
 generate_tables()
 native_formatting_path=STAGE/'profile/NativeGridFormattingContext.cpp'
 native_formatting=native_formatting_path.read_text()
 block_context='if(type.value()==Type::Block)return make<BlockFormattingContext>(state,layout_mode,as<BlockContainer>(child_box),this);'
 assert native_formatting.count(block_context)==1
 native_formatting=native_formatting.replace(block_context,block_context+'\nif(type.value()==Type::SVG)return make<SVGFormattingContext>(state,layout_mode,child_box,this);',1)
 native_formatting_path.write_text(native_formatting)
 enable_upstream_rust_css_tokenizer(INLINE_STAGE/'CSSParser.cpp')
 # This profile rejects unsupported CSS at-rules before conversion. Keep the
 # parser's @supports helpers inert too; pulling them in would add font-format,
 # selector-support and rule capability services that this image does not use.
 inline_css_parser=INLINE_STAGE/'CSSParser.cpp';inline_css_text=inline_css_parser.read_text()
 for signature in ('OwnPtr<BooleanExpression> Parser::parse_supports_feature(TokenStream<ComponentValue>& tokens)',
                   'OwnPtr<Supports::Declaration> Parser::parse_supports_declaration(TokenStream<ComponentValue>& tokens)'):
  inline_css_text=patch_upstream_function(inline_css_text,signature,'return {};')
 inline_css_parser.write_text(inline_css_text)
 from form_navigation_profile import prepare as prepare_form_navigation
 prepare_form_navigation(STAGE)
 enable_native_element_geometry_bindings()
 enable_native_document_bindings()
 enable_native_mutation_observer_bindings()
 enable_native_resize_observer_bindings()
 for name in ('assets','idl','licenses'):sync_tree(BASE/name,STAGE/name)
 for name in ('Assets.cpp','assets-manifest.json'):shutil.copyfile(BASE/name,STAGE/name)
 # A deterministic CSS background exercises Ladybird's real stylesheet image
 # loader and the native display-list repeated-image raster path in the local
 # packaged page, alongside the existing <img> image fixtures.
 theme=STAGE/'assets/theme.css';theme_text=theme.read_text()
 tiled_rule='#tiled{display:block;width:192px;height:64px;background-image:url("photo.png");background-repeat:repeat-x;}\n'
 assert '#tiled{' not in theme_text
 theme.write_text(theme_text+'\n'+tiled_rule)
 first_script=STAGE/'assets/first.js';first_text=first_script.read_text()
 page_transition_check="window.addEventListener('pageshow',event=>__fixturePageTransitionCheck(event instanceof PageTransitionEvent&&event.persisted===false&&event.isTrusted&&event.bubbles&&event.cancelable));"
 assert 'fixturePageTransitionCheck' not in first_text
 first_script.write_text(first_text+'\n'+page_transition_check+'\n')
 # Exercise the native module host with a tiny local dependency. This file is
 # included only in the generated disposable test package.
 (STAGE/'assets/module-leaf.js').write_text('export const nestedValue = 42;\n')
 (STAGE/'assets/module-dependency.js').write_text("import { nestedValue } from './module-leaf.js';\nexport const importedValue = nestedValue;\n")
 (STAGE/'assets/external-module.js').write_text("import { importedValue } from './module-dependency.js';\nglobalThis.externalModule = importedValue === 42;\n")
 (STAGE/'assets/external-module-bad-integrity.js').write_text("globalThis.badIntegrityModuleRan = true;\n")
 (STAGE/'assets/dynamic-module.js').write_text("import('./module-dependency.js').then(m => __scriptCheck('dynamic-module-script-ran', m.importedValue === 42 && import.meta.url === 'resource://ladybird-demo/assets/dynamic-module.js' && import.meta.resolve('./module-dependency.js') === 'resource://ladybird-demo/assets/module-dependency.js'), () => __scriptCheck('dynamic-module-script-ran', false));\n")
 (STAGE/'assets/module-data.json').write_text('{"value":42}\n')
 (STAGE/'assets/scoped-data.json').write_text('{"value":43}\n')
 (STAGE/'assets/packages/helper.js').parent.mkdir(parents=True,exist_ok=True)
 (STAGE/'assets/packages/helper.js').write_text('export const helperValue = 42;\n')
 (STAGE/'assets/scoped').mkdir(parents=True,exist_ok=True)
 (STAGE/'assets/scoped/importmap-scope-module.js').write_text("import data from 'nexa-data' with { type: 'json' };\nimport { helperValue } from 'nexa-package/helper.js';\n__scriptCheck('import-map-scopes-and-prefixes', data.value === 43 && helperValue === 42);\n")
 (STAGE/'assets/json-module.js').write_text("import data from './module-data.json' with { type: 'json' };\n__scriptCheck('json-module-ran', data.value === 42);\n")
 (STAGE/'assets/importmap-module.js').write_text("import data from 'nexa-data' with { type: 'json' };\n__scriptCheck('import-map-module-ran', data.value === 42);\n")
 from package_assets import generate as package_native_assets
 package_native_assets(STAGE)
 page_client=(ROOT/'experiments/ladybird-native-layout/headless_page.h').read_text()
 page_client=page_client.replace('    explicit HeadlessPageClient() = default;','''    using ActiveDocumentCallback = void (*)(Web::DOM::Document&);
    using NewDocumentCallback = void (*)(Web::DOM::Document&);
    explicit HeadlessPageClient() = default;
    void set_active_document_callback(ActiveDocumentCallback callback) { m_active_document_callback=callback; }
    void set_new_document_callback(NewDocumentCallback callback) { m_new_document_callback=callback; }''')
 page_client=page_client.replace('    virtual void page_did_create_new_document(Web::DOM::Document&) override { ++documents_created; }','''    virtual void page_did_create_new_document(Web::DOM::Document& document) override { ++documents_created;if(m_new_document_callback)m_new_document_callback(document); }
    virtual void page_did_start_loading(URL::URL const& url, bool is_redirect) override { printf("PAGE|START-LOADING|redirect=%u|url=%s\\n", is_redirect ? 1u : 0u, url.serialize().to_byte_string().characters()); }
    virtual void page_did_change_active_document_in_top_level_browsing_context(Web::DOM::Document& document) override { if(m_active_document_callback)m_active_document_callback(document); }''')
 page_client=page_client.replace('    GC::Ptr<Web::Page> m_page;','''    GC::Ptr<Web::Page> m_page;
    ActiveDocumentCallback m_active_document_callback { nullptr };
    NewDocumentCallback m_new_document_callback { nullptr };''')
 assert 'set_active_document_callback' in page_client and 'set_new_document_callback' in page_client
 (STAGE/'headless_page.h').write_text(page_client)
 window_host=(ROOT/'experiments/ladybird-native-images/window_host.h').read_text()
 signature='GC::Ref<Web::DOM::Document> replace(Web::DOM::Document&, char const* url);'
 assert window_host.count(signature)==1
 window_host=window_host.replace(signature,signature+'\nGC::Ptr<Web::DOM::Document> current_document();\nbool history_can_traverse(int direction);\nint current_history_step();\nint current_history_api_index();\nbool current_history_auto_scroll_restoration();\nbool current_history_entry_ever_populated();\nbool traverse_by_delta(int delta);\nbool traverse_to_url(char const* url, int direction);')
 (STAGE/'window_host.h').write_text(window_host)
 from parser_profile import prepare as parser_prepare
 parser_prepare(STAGE,ROOT,HERE)
 from upstream_parser_profile import prepare as upstream_parser_prepare
 upstream_parser_prepare(STAGE,ROOT,HERE)
 # Declarative shadow roots are now admitted by the HTML parser. The older
 # headless DOM profile assumed shadow roots could never exist; retain its
 # no-layout guards while propagating tree dirtiness through the host and
 # traversing shadow-including descendants for inherited event state.
 node_profile_path=STAGE/'profile/Node.cpp'
 node_profile=node_profile_path.read_text()
 upstream_node=(STAGE/'source/Libraries/LibWeb/DOM/Node.cpp').read_text()
 for signature in (
  'void Node::set_needs_layout_tree_update(bool value, SetNeedsLayoutTreeUpdateReason reason)',
  'void Node::update_inside_blocking_wheel_event_handler_state_for_subtree()',
 ):
  adapted=extract_upstream_function(node_profile,signature)
  native=extract_upstream_function(upstream_node,signature)
  assert node_profile.count(adapted)==1 and native.startswith(signature)
  node_profile=node_profile.replace(adapted,native,1)
 if NATIVE_HISTORY_API_CANDIDATE:
  node_profile=dialog_profile.adapt_node(node_profile)
 node_profile_path.write_text(node_profile)
 scope_path=STAGE/'profile/StyleScope.cpp'
 scope=scope_path.read_text()
 scope=scope.replace('#include <LibWeb/CSS/StyleScope.h>','#include <LibWeb/CSS/StyleScope.h>\n#include <LibWeb/DOM/ShadowRoot.h>',1)
 scope=patch_upstream_function(scope,'void StyleScope::for_each_stylesheet(CascadeOrigin cascade_origin, Function<void(CSS::CSSStyleSheet&)> const& callback) const','''if (node().is_shadow_root()) {
    auto& shadow_root = static_cast<DOM::ShadowRoot&>(node());
    if (cascade_origin == CascadeOrigin::UserAgent)
        NativeCSS::for_each_sheet(document(), cascade_origin, callback);
    else if (cascade_origin == CascadeOrigin::Author)
        shadow_root.for_each_active_css_style_sheet(callback);
    return;
}
VERIFY(node().is_document());
NativeCSS::for_each_sheet(document(),cascade_origin,callback);''')
 scope=scope.replace('''void StyleScope::build_counter_style_cache()
{
VERIFY(node().is_document());''','''void StyleScope::build_counter_style_cache()
{''',1)
 scope_path.write_text(scope)
 enable_native_media_rule_parsing()
 prepare_native_media_query_dump()
 prepare_native_media_intrinsics()
 prepare_native_navigation_intrinsics()
 nav_profile_spec=importlib.util.spec_from_file_location('ladybird_navigation_profile',ROOT/'experiments/ladybird-native-history/navigation_profile.py')
 nav_profile=importlib.util.module_from_spec(nav_profile_spec);nav_profile_spec.loader.exec_module(nav_profile)
 nav_profile.prepare_providers()
 if NATIVE_HISTORY_API_CANDIDATE:
  nav_profile.prepare()
  prepare_native_compositor_surface_clear_provider()
 prepare_native_navigable_services()
 # Native sites use the real viewport for width and height media queries.
 # Add the matching orientation feature after the bounded window profile is assembled.
 window_profile=(STAGE/'profile/Window.cpp').read_text()
 window_profile=window_profile.replace('#include <LibWeb/HTML/Window.h>','#include <LibWeb/HTML/Window.h>\n#include <LibWeb/CSS/StyleValues/KeywordStyleValue.h>\n#include <LibWeb/CSS/StyleValues/ResolutionStyleValue.h>\nnamespace NativePaint { int mobile_content_height(); }')
 window_profile=patch_upstream_function(window_profile,'Optional<CSS::FeatureValue> Window::query_media_feature(CSS::MediaFeatureID media_feature) const','''auto const& document = associated_document();
auto rect = document.viewport_rect();
#ifdef LADYBIRD_MOBILE_WINDOW
auto viewport_width = 360;
auto viewport_height = NativePaint::mobile_content_height();
#else
auto viewport_width = rect.width().to_int();
auto viewport_height = rect.height().to_int();
#endif
switch (media_feature) {
case CSS::MediaFeatureID::Width:
    return CSS::FeatureValue(CSS::FeatureValue::Type::Length, CSS::LengthStyleValue::create(CSS::Length::make_px(viewport_width)));
case CSS::MediaFeatureID::Height:
    return CSS::FeatureValue(CSS::FeatureValue::Type::Length, CSS::LengthStyleValue::create(CSS::Length::make_px(viewport_height)));
case CSS::MediaFeatureID::Orientation:
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(viewport_height >= viewport_width ? CSS::Keyword::Portrait : CSS::Keyword::Landscape));
case CSS::MediaFeatureID::AnyHover: {
#ifdef LADYBIRD_MOBILE_WINDOW
    auto keyword = CSS::Keyword::None;
#else
    auto keyword = CSS::Keyword::Hover;
#endif
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::Hover: {
#ifdef LADYBIRD_MOBILE_WINDOW
    auto keyword = CSS::Keyword::None;
#else
    auto keyword = CSS::Keyword::Hover;
#endif
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::AnyPointer: {
#ifdef LADYBIRD_MOBILE_WINDOW
    auto keyword = CSS::Keyword::Coarse;
#else
    auto keyword = CSS::Keyword::Fine;
#endif
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::Pointer: {
#ifdef LADYBIRD_MOBILE_WINDOW
    auto keyword = CSS::Keyword::Coarse;
#else
    auto keyword = CSS::Keyword::Fine;
#endif
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::PrefersColorScheme: {
    auto scheme = document.page().preferred_color_scheme();
    auto keyword = scheme == CSS::PreferredColorScheme::Dark ? CSS::Keyword::Dark : CSS::Keyword::Light;
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::PrefersReducedMotion: {
    auto preference = document.page().preferred_motion();
    auto keyword = preference == CSS::PreferredMotion::Reduce ? CSS::Keyword::Reduce : CSS::Keyword::NoPreference;
    return CSS::FeatureValue(CSS::FeatureValue::Type::Ident, CSS::KeywordStyleValue::create(keyword));
}
case CSS::MediaFeatureID::Resolution:
    return CSS::FeatureValue(CSS::FeatureValue::Type::Resolution, CSS::ResolutionStyleValue::create(CSS::Resolution::make_dots_per_pixel(device_pixel_ratio())));
default:
    return {};
}''')
 # CSS resolution media queries and scripts both depend on the real device
 # scale. The stock method only needs the PageClient, which is supplied by the
 # native headless page profile; do not infer DPR from a fixed viewport size.
 # The phone shell renders a 360 CSS-pixel viewport into a 1080-pixel-wide
 # framebuffer. Keep the desktop PageClient scale (2x) for its 1600x1000
 # surface, while the separately linked mobile Window reports the phone's
 # actual 3x device scale to JavaScript and resolution media queries.
 window_profile=patch_upstream_function(window_profile,'double Window::device_pixel_ratio() const','''#if defined(LADYBIRD_MOBILE_WINDOW)
    return 3;
#else
    return page().client().device_pixels_per_css_pixel();
#endif''')
 # Keep CSSOM View's upstream matchMedia algorithm. This uses the same
 # viewport-backed media features as stylesheet @media evaluation and returns
 # Ladybird's real MediaQueryList rather than a native-profile JS shim.
 match_media_signature='WebIDL::ExceptionOr<GC::Ref<CSS::MediaQueryList>> Window::match_media(String const& query)'
 match_media_upstream=extract_upstream_function(window_source,match_media_signature)
 match_media_body=match_media_upstream[match_media_upstream.index('{')+1:match_media_upstream.rfind('}')]
 # This native profile performs its first layout/media pass before application
 # scripts run. Seed the newly created upstream MediaQueryList from the active
 # document immediately so .matches reflects that same current viewport.
 register_media_query_list='associated_document().add_media_query_list(media_query_list);'
 assert match_media_body.count(register_media_query_list)==1
 match_media_body=match_media_body.replace(register_media_query_list,register_media_query_list+'\n    media_query_list->evaluate();',1)
 window_profile=patch_upstream_function(window_profile,match_media_signature,match_media_body)
 for signature in ('i32 Window::inner_width() const', 'i32 Window::inner_height() const'):
  viewport_getter=extract_upstream_function(window_source,signature)
  upstream_getter=viewport_getter[viewport_getter.index('{')+1:viewport_getter.rfind('}')]
  if signature=='i32 Window::inner_width() const':
   mobile_getter='''#if defined(LADYBIRD_MOBILE_WINDOW)
    return 360;
#else
'''+upstream_getter+'''\n#endif'''
  else:
   mobile_getter='''#if defined(LADYBIRD_MOBILE_WINDOW)
    return NativePaint::mobile_content_height();
#else
'''+upstream_getter+'''\n#endif'''
  window_profile=patch_upstream_function(window_profile,signature,mobile_getter)
 if os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0':
  from navigator_profile import window_with_navigator
  window_profile=window_with_navigator(window_profile,window_source,extract_upstream_function)
 if NATIVE_HISTORY_API_CANDIDATE:
  window_profile=dialog_profile.adapt_window(window_profile,window_source,extract_upstream_function)
  window_profile=scroll_profile.adapt_window(window_profile,window_source,extract_upstream_function)
  window_profile=constructed_stylesheet_profile.adapt_window(window_profile)
  window_profile=constructed_stylesheet_profile.expose_window_interfaces(window_profile, ('HTMLAnchorElement', 'ShadowRoot', 'MediaQueryList', 'MediaQueryListEvent'))
 (STAGE/'profile/Window.cpp').write_text(window_profile)
 nav_profile.prepare_upstream_traversable()
 if NATIVE_HISTORY_API_CANDIDATE:
  enable_native_history_bindings()
  enable_native_session_storage_binding()
 enable_native_textarea_selection_bindings()
 enable_native_shadow_root_bindings()
 enable_native_template_bindings()
 if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0':
  enable_native_inner_html_bindings()
 if os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0':
  from window_fetch_bindings import prepare_window_fetch_bindings
  prepare_window_fetch_bindings(ROOT,STAGE)
 shutil.copyfile(HERE/'element_factory.cpp',STAGE/'profile/ElementFactory.cpp')
 from fixture_server import prepare
 prepare(STAGE)
 from resource_loader_profile import prepare_loader
 prepare_loader(STAGE)
 from request_cancel_adapter import prepare as prepare_request_cancel_adapter
 prepare_request_cancel_adapter(STAGE)
 # PointerEvent's generated binding gates getCoalescedEvents() using the
 # secure-context algorithm. Keep upstream's worker-aware implementation here:
 # its first branch checks the serialized owner's secure-context result for
 # WorkerGlobalScope, whose top-level creation URL is intentionally null.
 environments=STAGE/'profile/Environments.cpp';environment_source=environments.read_text()
 environment_source=environment_source.replace('#include <LibWeb/HTML/Window.h>','#include <LibWeb/HTML/Window.h>\n#include <LibWeb/HTML/WorkerAgentParent.h>\n#include <LibWeb/HTML/WorkerGlobalScope.h>\n#include <LibWeb/SecureContexts/AbstractOperations.h>')
 # The restricted document profile retained the worker keep-alive member in
 # EnvironmentSettingsObject::visit_edges(), but its profile extractor omitted
 # the matching upstream mutators. Keep the actual upstream lifecycle methods
 # so worker startup failures can release that root and cannot strand a Worker
 # in the parent realm's GC graph.
 env_upstream=(STAGE/'source/Libraries/LibWeb/HTML/Scripting/Environments.cpp').read_text()
 secure_context_helpers='\n'.join((
  extract_upstream_function(env_upstream,'bool is_secure_context(Environment const& environment)'),
  extract_upstream_function(env_upstream,'bool is_non_secure_context(Environment const& environment)'),
 ))
 environment_source+='\nnamespace Web::HTML {\n'+secure_context_helpers+'\n}\n'
 worker_lifecycle='\n'.join((
  extract_upstream_function(env_upstream,'void EnvironmentSettingsObject::keep_worker_agent_alive_while_starting(WorkerAgentParent& worker_agent)'),
  extract_upstream_function(env_upstream,'void EnvironmentSettingsObject::release_worker_agent_from_startup_keep_alive(WorkerAgentParent& worker_agent)'),
 ))
 environment_source+='\nnamespace Web::HTML {\n'+worker_lifecycle+'\n}\n'
 if NATIVE_HISTORY_API_CANDIDATE:
  # Location navigation calls these environment algorithms. The profile has
  # one Window realm, so keep the upstream algorithms and their normal realm
  # semantics instead of introducing a site-specific navigation shortcut.
  env_helpers='\n'.join((
   extract_upstream_function(env_upstream,'Optional<URL::URL> EnvironmentSettingsObject::encoding_parse_url(StringView url)'),
   extract_upstream_function(env_upstream,'JS::Object& incumbent_global_object()'),
  ))
  environment_source=environment_source.replace('#include <LibWeb/HTML/Window.h>','#include <LibWeb/HTML/Window.h>\n#include <LibWeb/DOMURL/DOMURL.h>\n#include <LibURL/URL.h>')
  environment_source+='\nnamespace Web::HTML {\n'+env_helpers+'\n}\n'
 environments.write_text(environment_source)
 # In the joined browser image, earlier background tasks can precede the
 # style-recovery probe in the queue. Keep the probe deterministic by pumping
 # until its own mutation task executes, within a fixed bound.
 probe=(BASE/'profile/Probe.cpp').read_text()
 unsupported_custom='try{document.createElement(\'custom-widget\');}catch(e){if(e.name===\'NotSupportedError\')denied++;}'
 supported_custom='const custom=document.createElement(\'custom-widget\');'
 assert probe.count(unsupported_custom)==1
 probe=probe.replace(unsupported_custom,supported_custom,1)
 unsupported_apis="return denied===4 && typeof fetch==='undefined' && typeof readFile==='undefined' && typeof p.requestFullscreen==='undefined' && typeof p.computedStyleMap==='undefined';"
 # This bootstrap realm exposes the upstream Document but not Window's
 # HTMLElement constructor. The integrated browser fixture below separately
 # checks the real HTMLElement prototype and registry lifecycle callbacks.
 custom_element_result="return denied===3 && custom.localName==='custom-widget' && custom.nodeName==='CUSTOM-WIDGET';"
 assert probe.count(unsupported_apis)==1
 probe=probe.replace(unsupported_apis,custom_element_result,1)
 task_marker='    auto& loop=Web::HTML::main_thread_event_loop();\n    loop.task_queue().add(Web::HTML::Task::create(vm,Web::HTML::Task::Source::DOMManipulation,nullptr,GC::create_function(vm.heap(),[&]{'
 assert probe.count(task_marker)==1
 probe=probe.replace(task_marker,task_marker.replace('    loop.task_queue()', '    bool mutation_applied=false;\n    loop.task_queue()'),1)
 clear_marker='            return Web::TraversalDecision::Continue;\n        });\n    })));\n    loop.process(); // The native task boundary must flush dirty styles itself.'
 assert probe.count(clear_marker)==1
 probe=probe.replace(clear_marker,'            return Web::TraversalDecision::Continue;\n        });\n        mutation_applied=true;\n    })));\n    for(unsigned pass=0;pass<32&&!mutation_applied;++pass)loop.process();\n    VERIFY(mutation_applied); // The native task boundary must flush dirty styles itself.',1)
 (STAGE/'profile/Probe.cpp').write_text(probe)
 print('PASS isolated native HTTPS preparation')
if __name__=='__main__':main()
