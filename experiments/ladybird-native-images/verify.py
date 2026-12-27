#!/usr/bin/env python3
import json,subprocess,sys,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,POLL_SYSTEM,validate
sys.path.insert(0,str(ROOT/'experiments/ladybird-native-layout'))
from adapt import function
class Contracts(unittest.TestCase):
 def test_authority(self):
  validate(SYSTEM);validate(POLL_SYSTEM,poll_only=True);root=ET.fromstring(SYSTEM)
  self.assertEqual({m.get('mr') for m in root.find("protection_domain[@name='ladybird_web']").findall('map')},{'heap','gc_pool','vm_stack','frame','image_decode_slot'})
  for name in ('input_handoff','input_queues','gpu_mmio','gpu_dma','disk'):
   changed=ET.fromstring(SYSTEM);ET.SubElement(changed.find("protection_domain[@name='ladybird_web']"),'map',mr=name,vaddr='0x70000000',perms='rw')
   with self.assertRaises(AssertionError):validate(ET.tostring(changed,encoding='unicode'))
 def test_genuine_cells(self):
  for relative in ('LibWeb/HTML/HTMLLinkElement.h','LibWeb/CSS/StyleSheetList.h','LibWeb/Fetch/Infrastructure/HTTP/Responses.h','LibWeb/Loader/LoadRequest.h','LibCore/Resource.h'):
   self.assertEqual((STAGE/'source/Libraries'/relative).read_bytes(),(BASE/'source/Libraries'/relative).read_bytes())
  original=(STAGE/'source/Libraries/LibWeb/HTML/HTMLLinkElement.cpp').read_text();native=(STAGE/'profile/HTMLLinkElement.cpp').read_text()
  for signature in ('HTMLLinkElement::HTMLLinkElement(', 'void HTMLLinkElement::initialize(', 'void HTMLLinkElement::visit_edges(', 'void HTMLLinkElement::inserted()', 'GC::Ptr<CSS::CSSStyleSheet> HTMLLinkElement::sheet() const'):
   self.assertEqual(function(original,signature),function(native,signature))
  factory=(STAGE/'profile/ElementFactory.cpp').read_text();self.assertIn('create<HTML::HTMLLinkElement>',factory)
 def test_upstream_sheet_ownership_and_order(self):
  original=(STAGE/'source/Libraries/LibWeb/CSS/StyleSheetList.cpp').read_text();native=(STAGE/'profile/StyleSheetList.cpp').read_text()
  for signature in ('GC::Ref<CSSStyleSheet> StyleSheetList::create_a_css_style_sheet(', 'void StyleSheetList::remove_a_css_style_sheet(', 'void StyleSheetList::add_a_css_style_sheet('):self.assertEqual(function(original,signature),function(native,signature))
  self.assertIn('compare_document_position(sheet.owner_node())',native)
  self.assertIn('document.style_sheets().sheets()', (HERE/'native_css.cpp').read_text())
  self.assertIn('.style_sheet_index=sheet_index',(HERE/'native_css.cpp').read_text())
 def test_transport_and_cleanup(self):
  profile=(STAGE/'profile/HTMLLinkElement.cpp').read_text();transport=(HERE/'link_transport.cpp').read_text()
  self.assertIn('self->process_stylesheet_resource(success,response,bytes)',profile)
  self.assertIn('fetch_generation!=self->m_current_fetch_generation',profile)
  self.assertIn('relevant_settings_object(self->document()).discarded()',profile)
  self.assertIn('GC_DEFINE_ALLOCATOR(Load)',transport)
  self.assertIn('body.size()+data.bytes().size()>65536',transport)
  self.assertNotIn('Fetch::Fetching::fetch(',profile)
  resources=(HERE/'resources.cpp').read_text();self.assertNotIn('tag=="link"',resources)
  self.assertIn('NativeLinks::pending()',resources)
 def test_bindings_and_bounds(self):
  p=json.loads((STAGE/'binding-profile.json').read_text())['interfaces'];self.assertIn('sheet;',p['HTML/HTMLLinkElement']);self.assertIn('style_sheets_for_bindings',p['DOM/Document'])
  a=json.loads((STAGE/'assets-manifest.json').read_text());self.assertLess(sum(v['size'] for v in a.values()),163840);self.assertEqual(len(a),54)
  self.assertEqual(a['exact-limit.js']['size'],65536);self.assertEqual(a['over-limit.js']['size'],65537)
  source=(STAGE/'profile/HTMLLinkElement.cpp').read_text();self.assertIn('style_sheets().length()>=8',source)
 def test_real_script_cells_and_records(self):
  web=STAGE/'source/Libraries/LibWeb';original=(BASE/'source/Libraries/LibWeb/HTML/HTMLScriptElement.h').read_text();adapted=(web/'HTML/HTMLScriptElement.h').read_text()
  self.assertEqual(original[original.index('protected:'):],adapted[adapted.index('protected:'):])
  self.assertIn('native_parser_created()',adapted);self.assertIn('native_mark_parser_started()',adapted);self.assertIn('native_parser_prepare()', (STAGE/'profile/ParserBridge.cpp').read_text())
  native=(STAGE/'profile/HTMLScriptElement.cpp').read_text();upstream=(web/'HTML/HTMLScriptElement.cpp').read_text()
  for signature in ('HTMLScriptElement::HTMLScriptElement(', 'void HTMLScriptElement::initialize(', 'void HTMLScriptElement::visit_edges(', 'bool HTMLScriptElement::async() const', 'void HTMLScriptElement::set_async('):self.assertEqual(function(upstream,signature),function(native,signature))
  self.assertNotIn('JS::Script::parse',(HERE/'resources.cpp').read_text())
  self.assertIn('ClassicScript::create',(HERE/'scripts.cpp').read_text());self.assertIn('as<ClassicScript>',native)
  self.assertIn('scripts_to_execute_in_order_as_soon_as_possible()',native)
  self.assertIn('add_script_to_execute_when_parsing_has_finished({}, *this)',native);self.assertIn('scripts_to_execute_when_parsing_has_finished()', (HERE/'scripts.cpp').read_text())
  profiles=__import__('json').loads((STAGE/'binding-profile.json').read_text())['interfaces'];self.assertIn('attribute boolean async',profiles['HTML/HTMLScriptElement']);self.assertIn('currentScript',profiles['DOM/Document'])
 def test_script_errors_and_bounds(self):
  source=(HERE/'scripts.cpp').read_text();profile=(STAGE/'profile/HTMLScriptElement.cpp').read_text()
  for boundary in ('admitted==8','outstanding==16','pending_loads()>=32','NativeResourceLimits::admits_linked_bytes(bytes.size())'):self.assertIn(boundary,source)
  self.assertNotIn('NativeLinks::pending()>=16',source);self.assertIn('m_already_started',profile);self.assertIn('native_ready_steps=move',profile)
  reporter=(STAGE/'profile/ExceptionReport.cpp').read_text();self.assertIn('event_init.cancelable = true',reporter);self.assertIn('m_error_reporting_mode',reporter);self.assertIn('ErrorEvent::create',reporter);self.assertIn('principal_realm_settings_object(realm).discarded()', (STAGE/'profile/EventDispatcher.cpp').read_text())
  for queue in ('scripts_to_execute_when_parsing_has_finished','scripts_to_execute_as_soon_as_possible','scripts_to_execute_in_order_as_soon_as_possible'):self.assertIn('doc.'+queue+'().clear()',source)
 def test_request_exhaustion_is_a_failure_not_abort(self):
  loader=(STAGE/'profile/ResourceLoader.cpp').read_text();transport=(HERE/'link_transport.cpp').read_text()
  self.assertIn('if(m_pending_loads>=32)',loader);self.assertNotIn('VERIFY(m_pending_loads<32)',loader)
  self.assertIn('if(!script_request && outstanding>=16)',transport);self.assertNotIn('VERIFY(outstanding<16)',transport)
 def test_fixture_entropy_capacity(self):
  import re
  text=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--defined-only',str(STAGE/'libweb_probe.elf')],text=True)
  symbols={name:int(value,16) for value,name in re.findall(r'^([0-9a-fA-F]+)\s+[A-Za-z]\s+(native_entropy_(?:start|end))$',text,re.M)}
  self.assertEqual(symbols['native_entropy_end']-symbols['native_entropy_start'],65536)
 def test_real_image_cells(self):
  web=STAGE/'source/Libraries/LibWeb';profile=STAGE/'profile'
  native_css_fetch=(profile/'NativeCSSFetch.cpp').read_text()
  self.assertIn('fetch_an_external_image_for_a_stylesheet',native_css_fetch)
  self.assertNotIn('SharedResourceRequest::image_data()',native_css_fetch)
  for name in ('HTMLImageElement','SharedResourceRequest'):
   before=(BASE/'source/Libraries/LibWeb/HTML'/(name+'.h')).read_text();after=(web/'HTML'/(name+'.h')).read_text()
   private=after[after.index('private:'):]
   if name=='SharedResourceRequest':
    private=private.replace('    bool m_native_cors_mode { false };\n    bool m_native_credentials { true };\n    GC::Ptr<JS::Cell> m_native_load_state;\n','')
   self.assertEqual(before[before.index('private:'):],private)
  original=(web/'HTML/HTMLImageElement.cpp').read_text();native=(profile/'HTMLImageElement.cpp').read_text()
  for signature in ('HTMLImageElement::HTMLImageElement(', 'void HTMLImageElement::initialize(', 'void HTMLImageElement::visit_edges(', 'bool HTMLImageElement::complete()', 'String HTMLImageElement::current_src()', 'void HTMLImageElement::upgrade_pending_request_to_current_request()'):
   self.assertEqual(function(original,signature),function(native,signature))
  self.assertIn('create<HTML::HTMLImageElement>',(profile/'ElementFactory.cpp').read_text())
  self.assertNotIn('package_decode_png',(HERE/'resources.cpp').read_text())
  bindings=json.loads((STAGE/'binding-profile.json').read_text())['interfaces']['HTML/HTMLImageElement']
  self.assertIn('attribute USVString srcset',bindings)
  self.assertIn('readonly attribute unsigned long naturalWidth',bindings)
  self.assertIn('SourceSet::create',native)
  self.assertIn('parse_a_sizes_attribute(element, child->get_attribute_value(HTML::AttributeNames::sizes), img)',native)
  self.assertIn('child->local_name() != TagNames::source',native)
  self.assertIn('is_supported_image_type(mime_type)',native)
  self.assertIn('parent_element()->local_name() == TagNames::picture',native)
  source=(profile/'HTMLSourceElement.cpp').read_text()
  self.assertIn('update_following_picture_images(*this)',source)
  self.assertIn('HTML::AttributeNames::srcset',source)
  self.assertIn('create<HTML::HTMLSourceElement>',(profile/'ElementFactory.cpp').read_text())
  self.assertIn('create<HTML::HTMLPictureElement>',(profile/'ElementFactory.cpp').read_text())
  picture_bindings=json.loads((STAGE/'binding-profile.json').read_text())['interfaces']['HTML/HTMLPictureElement']
  self.assertEqual(picture_bindings,'')
  source_bindings=json.loads((STAGE/'binding-profile.json').read_text())['interfaces']['HTML/HTMLSourceElement']
  self.assertIn('[Reflect] attribute USVString srcset',source_bindings)
  self.assertIn('document().page().client().device_pixel_ratio()',native)
  self.assertIn('m_last_seen_viewport_size',native)
  self.assertIn('set_current_pixel_density(pixel_density.value_or(1.0f))',native)
  media=(profile/'MediaQuery.cpp').read_text()
  self.assertIn('m_media_condition->evaluate',media)
  self.assertIn('document->window()->query_media_feature',media)
 def test_decoder_service_client_path(self):
  browser=(HERE/'images.cpp').read_text();client=(HERE/'image_decode_client.c').read_text();service=(HERE/'decoder_service.c').read_text();raster=(HERE/'raster.c').read_text()
  self.assertIn('image_decode_client_submit(',browser);self.assertIn('image_decode_client_poll(',browser)
  self.assertIn('image_decode_client_cancel(',browser);self.assertIn('NativeImages::pump()', (HERE/'painter.cpp').read_text())
  self.assertIn('channel==2 || channel==7',raster)
  self.assertIn('microkit_notify(7)',client);self.assertIn('microkit_notify(0)',service)
  self.assertIn('image_decode_slot',client);self.assertIn("setvar_vaddr='image_decode_slot'", (HERE/'contract.py').read_text())
  self.assertIn('section(".data")',client);self.assertIn('section(".data")',service)
  self.assertRegex(client,r'image_decode_slot[^;]*=\s*1\s*;')
  self.assertRegex(service,r'image_decode_slot[^;]*=\s*1\s*;')
  self.assertIn('image_decode_slot <= 1',client)
  self.assertIn('image_decode_slot <= 1',service)
  self.assertIn('visitor.visit(m_native_load_state)', (STAGE/'profile/SharedResourceRequest.cpp').read_text())
  self.assertIn('NativeImages::cancel_request(*this)', (STAGE/'profile/SharedResourceRequest.cpp').read_text())
 def test_fingerprints(self):
  validate_base();self.assertTrue(json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']);m=json.loads((STAGE/'build.json').read_text())
  for group in ('inputs','port_sources','licenses'):
   for p,h in m[group].items():self.assertEqual(sha(Path(p)),h,p)
  for p,h in m['artifacts'].items():self.assertEqual(sha(STAGE/p),h,p)
  for flag in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):self.assertFalse(m[flag])
 def test_strict_link(self):
  for name in ('libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf'):
   text=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/name)],text=True)
   self.assertLessEqual({s.strip() for s in text.splitlines()},{'w _user_strerror'})
if __name__=='__main__':unittest.main()
