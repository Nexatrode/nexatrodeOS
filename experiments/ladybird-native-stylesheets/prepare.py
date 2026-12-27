#!/usr/bin/env python3
"""Isolate upstream HTMLLinkElement lifecycle with a bounded package transport."""
import sys
import hashlib,json,shutil,sys,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from toolchain import resolve_pinned_tool
BASE=ROOT/'build/ladybird-native-resources';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-stylesheets'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=json.loads((BASE/'build.json').read_text())
 for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):assert not m[k]
 for group in ('inputs','port_sources'):
  for p,h in m[group].items():assert sha(resolve_pinned_tool(Path(p),h))==h,p
 for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 for name in ('source','generated'):
  if not (STAGE/name).exists():shutil.copytree(BASE/name,STAGE/name)
 shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)
 for name in ('input_handoff.h','stb_image.h'):shutil.copyfile(BASE/name,STAGE/name)
 sys.path.append(str(ROOT/'experiments/ladybird-native-layout'));from extend import patch
 from adapt import function
 web=STAGE/'source/Libraries/LibWeb';profile=STAGE/'profile'
 spec=importlib.util.spec_from_file_location('links_generate',ROOT/'experiments/ladybird-native-layout/generate.py');g=importlib.util.module_from_spec(spec);spec.loader.exec_module(g)
 g.PROFILES=json.loads((ROOT/'build/ladybird-native-window/binding-profile.json').read_text())['interfaces']
 g.PROFILES['HTML/HTMLLinkElement']='[Reflect] attribute USVString href; [Reflect] attribute DOMString rel; [Reflect] attribute DOMString type; [Reflect] attribute boolean disabled; attribute DOMString media; readonly attribute CSSStyleSheet? sheet;'
 g.PROFILES['CSS/StyleSheetList']='readonly attribute unsigned long length; getter CSSStyleSheet? item(unsigned long index);'
 g.PROFILES['DOM/Document']+=' [SameObject, ImplementedAs=style_sheets_for_bindings] readonly attribute StyleSheetList styleSheets;'
 g.PROFILES['DOM/Element']+=' undefined removeAttribute([FlyString] DOMString qualifiedName);'
 g.STAGE=STAGE;g.HERE=HERE;g.main()
 factory=(BASE/'profile/ElementFactory.cpp').read_text().replace('#include <LibWeb/HTML/HTMLFormElement.h>','#include <LibWeb/HTML/HTMLLinkElement.h>\n#include <LibWeb/HTML/HTMLFormElement.h>')
 factory=factory.replace('    if(NativeLayout::real_elements_enabled()) {','    if(NativeLayout::real_elements_enabled()) {\n        if(local=="link"sv)return document.realm().create<HTML::HTMLLinkElement>(document,move(name));')
 (profile/'ElementFactory.cpp').write_text(factory)
 document=(BASE/'profile/Document.cpp').read_text()
 document=patch(document,'bool Document::anything_is_delaying_the_load_event() const', 'VERIFY(descendant_navigables().is_empty());return m_number_of_things_delaying_the_load_event>0; // Nested browsing contexts are unavailable in this native fixture.')
 (profile/'Document.cpp').write_text(document)

 original=(web/'HTML/HTMLLinkElement.cpp').read_text();link=original
 keep=('HTMLLinkElement::HTMLLinkElement(', 'HTMLLinkElement::~HTMLLinkElement()', 'void HTMLLinkElement::initialize(', 'void HTMLLinkElement::visit_edges(', 'void HTMLLinkElement::inserted()', 'void HTMLLinkElement::removed_from(', 'void HTMLLinkElement::set_media(', 'String HTMLLinkElement::media() const', 'GC::Ptr<CSS::CSSStyleSheet> HTMLLinkElement::sheet() const', 'void HTMLLinkElement::finished_loading_critical_style_subresources(', 'void HTMLLinkElement::attribute_changed(', 'bool HTMLLinkElement::contributes_a_script_blocking_style_sheet() const', 'bool HTMLLinkElement::is_implicitly_potentially_render_blocking() const', 'void HTMLLinkElement::process_stylesheet_resource(')
 # Retain genuine cells and callbacks. Unported preload/icon/network paths are
 # explicit denials. The Fetch transport boundary is replaced, not its types.
 for match in reversed(list(re.finditer(r'^[^\n;{}]*HTMLLinkElement::[~\w]+\([^;{}]*?\)\s*(?:const\s*)?\n\{',link,re.M))):
  signature=match.group(0)[:-1].strip()
  if any(signature.startswith(k) for k in keep):continue
  if 'HTMLLinkElement::LinkProcessingOptions::' in signature:continue
  link=patch(link,signature,'printf("LINK|DENY|unprovided-link-service\\n");VERIFY_NOT_REACHED();')
 # Remove unrelated free favicon decoder (not a reachable supported service).
 link=patch(link,'static NonnullRefPtr<Core::Promise<NonnullRefPtr<Gfx::Bitmap const>>> decode_favicon(', 'VERIFY_NOT_REACHED();')
 link=patch(link,'bool HTMLLinkElement::should_fetch_and_process_resource_type() const','return m_relationship & Relationship::Stylesheet;')
 link=patch(link,'void HTMLLinkElement::fetch_and_process_linked_resource()', '''auto generation=++m_current_fetch_generation;
VERIFY(!m_fetch_controller);
document().script_blocking_style_sheet_set().remove(*this);
unblock_rendering();m_document_load_event_delayer.clear();
default_fetch_and_process_linked_resource(generation);''')
 link=patch(link,'void HTMLLinkElement::default_fetch_and_process_linked_resource(','''if(!has_attribute(AttributeNames::href)||href().is_empty()||has_attribute(AttributeNames::disabled))return;
auto href_value=href();auto parsed=URL::Parser::basic_parse(href_value.bytes_as_string_view(),document().base_url());
if(!parsed.has_value()){dispatch_event(*DOM::Event::create(realm(),EventNames::error));return;}
if(contributes_a_script_blocking_style_sheet())document().script_blocking_style_sheet_set().set(*this);
m_document_load_event_delayer.emplace(document());
NativeLinks::fetch(document(),parsed.release_value(),GC::create_function(heap(),[self=GC::Ref{*this},fetch_generation](bool success,Fetch::Infrastructure::Response& response,ReadonlyBytes bytes){
 if(fetch_generation!=self->m_current_fetch_generation || !self->is_browsing_context_connected() || relevant_settings_object(self->document()).discarded() || !self->document().is_fully_active()){
  if(fetch_generation==self->m_current_fetch_generation){self->document().script_blocking_style_sheet_set().remove(*self);self->unblock_rendering();self->m_document_load_event_delayer.clear();}printf("LINK|STALE-COMPLETION-SUPPRESSED\\n");return;
 }
 self->process_stylesheet_resource(success,response,bytes);
}));''')
 # Keep upstream style parsing, ownership, list insertion, events and load guards.
 # Package transport has a fixed UTF-8 MIME surface; no arbitrary header parsing.
 begin=link.index('    auto extracted_mime_type =',link.index('void HTMLLinkElement::process_stylesheet_resource('));end=link.index('\n    if (mime_type_string.has_value()',begin)
 link=link[:begin]+'''    auto mime=response.header_list()->get("Content-Type"sv);
    if(!mime.has_value() || mime.value()!="text/css"sv)success=false;
    if(body_bytes.size()>16384 || document().style_sheets().length()>=8)success=false;
'''+link[end:]
 # A synchronous load/error listener may replace, disable or remove this link.
 # The old completion must not clear a newer generation's load guards.
 method=function(link,'void HTMLLinkElement::process_stylesheet_resource(')
 guarded=method.replace('    // 1. If the resource\'s Content-Type metadata is not text/css, then set success to false.', '    auto const native_completion_generation=m_current_fetch_generation;\n\n    // 1. If the resource\'s Content-Type metadata is not text/css, then set success to false.')
 guarded=guarded.replace('    // 6. If el contributes a script-blocking style sheet, then:', '    if(native_completion_generation!=m_current_fetch_generation){printf("LINK|REENTRANT-COMPLETION-RETIRED\\n");return;}\n\n    // 6. If el contributes a script-blocking style sheet, then:')
 assert guarded!=method and 'auto const native_completion_generation=' in guarded
 link=link.replace(method,guarded)
 # URL/rel/disabled changes retire the old request and disassociate its sheet.
 needle='    // https://html.spec.whatwg.org/multipage/semantics.html#the-link-element:explicitly-enabled'
 link=link.replace(needle,'''    if((name==AttributeNames::rel && ((old_relationship ^ m_relationship) & (Relationship::Stylesheet | Relationship::Alternate))) || name==AttributeNames::href || name==AttributeNames::disabled){
        ++m_current_fetch_generation;
        document().script_blocking_style_sheet_set().remove(*this);unblock_rendering();m_document_load_event_delayer.clear();
        if(m_loaded_style_sheet){document_or_shadow_root_style_sheets().remove_a_css_style_sheet(*m_loaded_style_sheet);m_loaded_style_sheet=nullptr;}
    }
'''+needle)
 link=link.replace('|| !(old_relationship & Relationship::Stylesheet);','|| !(old_relationship & Relationship::Stylesheet) || ((old_relationship ^ m_relationship) & Relationship::Alternate);')
 link=link.replace('    Base::removed_from(is_subtree_root, old_ancestor, old_root);','    Base::removed_from(is_subtree_root, old_ancestor, old_root);\n    ++m_current_fetch_generation;document().script_blocking_style_sheet_set().remove(*this);unblock_rendering();m_document_load_event_delayer.clear();')
 # A stale request must not clear a newer request's load guard.
 link='#include "link_transport.h"\n#include <LibURL/Parser.h>\n#include <LibWeb/HTML/Scripting/Environments.h>\n#include <stdio.h>\n'+link
 (profile/'HTMLLinkElement.cpp').write_text(link)
 # Real response fields/layout and upstream constructors; no RequestServer or
 # Fetch stream objects are constructed by the bounded package adapter.
 response=(web/'Fetch/Infrastructure/HTTP/Responses.cpp').read_text()
 names=('GC::Ref<Response> Response::create(', 'Response::Response(', 'void Response::visit_edges(', 'Optional<URL::URL const&> Response::url() const')
 out=response[:response.index('namespace Web::Fetch::Infrastructure')]+ 'namespace Web::Fetch::Infrastructure {\nGC_DEFINE_ALLOCATOR(Response);\n'+'\n'.join(function(response,s) for s in names)+'\n}\n'
 (profile/'Responses.cpp').write_text(out)
 css=(BASE/'profile/CSSStyleSheet.cpp').read_text()
 css=patch(css,'void CSSStyleSheet::set_disabled(bool disabled)', 'm_did_match={};StyleSheet::set_disabled(disabled);invalidate_owners(DOM::StyleInvalidationReason::StyleSheetReplace);')
 css=patch(css,'void CSSStyleSheet::invalidate_owners(','''m_did_match={};invalidate_shared_style_cache();
for(auto const& owner:m_owning_documents_or_shadow_roots){VERIFY(owner->is_document());owner->document().set_needs_style_update(true);}''')
 css=patch(css,'void CSSStyleSheet::add_owning_document_or_shadow_root(', 'VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());m_owning_documents_or_shadow_roots.set(document_or_shadow_root);')
 css=patch(css,'void CSSStyleSheet::remove_owning_document_or_shadow_root(', 'VERIFY(document_or_shadow_root.is_document() && m_import_rules.is_empty());m_owning_documents_or_shadow_roots.remove(document_or_shadow_root);')
 css=patch(css,'void CSSStyleSheet::load_pending_image_resources(', 'VERIFY(m_pending_image_values.is_empty()); // CSS image resources are not admitted by this profile.')
 css=patch(css,'bool CSSStyleSheet::evaluate_media_queries(DOM::Document const& document, Function', 'bool now=m_media->evaluate(document);bool changed=m_did_match.has_value()&&m_did_match.value()!=now;m_did_match=now;return changed; // Only flat style rules; no nested @media rules.')
 (profile/'CSSStyleSheet.cpp').write_text(css)
 media=(BASE/'profile/MediaList.cpp').read_text()
 media=patch(media,'void MediaList::set_media_text(','''m_media.clear();
// Only empty/all and not-all are admitted. Unsupported media fail closed.
if(!text.is_empty() && !text.equals_ignoring_ascii_case("all"sv))m_media.append(MediaQuery::create_not_all());
if(m_associated_style_sheet)as<CSS::CSSStyleSheet>(*m_associated_style_sheet).invalidate_owners(DOM::StyleInvalidationReason::MediaListSetMediaText);''')
 (profile/'MediaList.cpp').write_text(media)
 query=(web/'CSS/MediaQuery.cpp').read_text()
 defs=('NonnullRefPtr<MediaQuery> MediaQuery::create_not_all()', 'bool MediaQuery::evaluate(', 'String MediaQuery::to_string() const', 'String serialize_a_media_query_list(', 'StringView to_string(MediaQuery::KnownMediaType')
 query=query[:query.index('namespace Web::CSS')]+ 'namespace Web::CSS {\n'+'\n'.join(function(query,k) for k in defs)+'\n}\n'
 query=query.replace('    if ((result != MatchResult::False) && m_media_condition)\n        result = result && m_media_condition->evaluate({ .document = document });','    VERIFY(!m_media_condition); // Feature queries are not exposed.')
 (profile/'MediaQuery.cpp').write_text(query)

 lists=(web/'CSS/StyleSheetList.cpp').read_text()
 # The rest of add/remove and tree ordering is verbatim upstream. This host
 # conservatively invalidates every element instead of using unported caches.
 lists=lists.replace('invalidate_style_for_stylesheet_change(document_or_shadow_root(), sheet, DOM::StyleInvalidationReason::StyleSheetListAddSheet);','document().set_needs_style_update(true);').replace('invalidate_style_for_stylesheet_change(document_or_shadow_root(), sheet, DOM::StyleInvalidationReason::StyleSheetListRemoveSheet);','document().set_needs_style_update(true);')
 (profile/'StyleSheetList.cpp').write_text(lists)
 from assets import generate
 generate(STAGE)
 print('PASS isolated upstream stylesheet-link preparation')
if __name__=='__main__':main()
