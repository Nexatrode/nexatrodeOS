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
  self.assertEqual(ET.fromstring(POLL_SYSTEM).find("protection_domain[@name='input_driver']").findall('irq'),[])
  self.assertEqual({m.get('mr') for m in root.find("protection_domain[@name='ladybird_web']").findall('map')},{'heap','gc_pool','vm_stack','frame'})
  for name in ('input_handoff','input_queues','gpu_mmio','gpu_dma','disk'):
   changed=ET.fromstring(SYSTEM);ET.SubElement(changed.find("protection_domain[@name='ladybird_web']"),'map',mr=name,vaddr='0x70000000',perms='rw')
   with self.assertRaises(AssertionError):validate(ET.tostring(changed,encoding='unicode'))
 def test_real_resource_cells_and_byte_buffers(self):
  core=STAGE/'source/Libraries/LibCore'
  self.assertEqual((core/'Resource.h').read_bytes(),(BASE/'source/Libraries/LibCore/Resource.h').read_bytes())
  self.assertEqual((STAGE/'source/Libraries/LibWeb/Loader/LoadRequest.h').read_bytes(),(BASE/'source/Libraries/LibWeb/Loader/LoadRequest.h').read_bytes())
  source=(core/'Resource.cpp').read_text();native=(STAGE/'profile/CoreResource.cpp').read_text()
  for sig in ('Resource::Resource(String path, Scheme scheme, ByteBuffer', 'ErrorOr<NonnullRefPtr<Resource>> Resource::load_from_uri(', 'ReadonlyBytes Resource::data() const'):
   self.assertEqual(function(source,sig),function(native,sig))
  sig='NonnullRefPtr<Resource> ResourceImplementation::make_resource(String full_path, ByteBuffer'
  self.assertEqual(function((core/'ResourceImplementation.cpp').read_text(),sig),function((STAGE/'profile/ResourceImplementation.cpp').read_text(),sig))
 def test_explicit_loader_source_profile(self):
  header=(STAGE/'source/Libraries/LibWeb/Loader/ResourceLoader.h').read_text()
  original=(BASE/'source/Libraries/LibWeb/Loader/ResourceLoader.h').read_text()
  expected=original.replace('    static bool is_initialized();','    static void initialize_packaged(GC::Heap&);\n    static bool is_initialized();').replace('    struct FileLoadResult {','    explicit ResourceLoader(GC::Heap&);\n\n    struct FileLoadResult {')
  for line in ('    RefPtr<Requests::RequestClient>& request_client() { return m_request_client; }\n','    RefPtr<Requests::RequestClient> m_request_client;\n','    HashTable<NonnullRefPtr<Requests::Request>> m_active_requests;\n'):expected=expected.replace(line,'')
  self.assertEqual(header,expected)
  prerequisite=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','-C',str(BASE/'libweb_probe.elf')],text=True)
  self.assertNotIn('Web::ResourceLoader::',prerequisite)
  native=(STAGE/'profile/ResourceLoader.cpp').read_text();original=(STAGE/'source/Libraries/LibWeb/Loader/ResourceLoader.cpp').read_text()
  for delivery in ('on_headers_received->function()(load_result.response_headers, {}, {}, {}, {});','on_data_received->function()(Requests::ResponseData::from_bytes(load_result.data));','on_complete->function()(true, load_result.timing_info, {});'):
   self.assertIn(delivery,original);self.assertIn(delivery,native)
  self.assertNotIn('#include <LibRequests/RequestClient.h>',native)
  loop=(STAGE/'profile/HTMLLoop.cpp').read_text()
  self.assertEqual(loop.count('GC::RootVector<GC::Ref<DOM::Document>> documents;'),2)
  self.assertIn('GC::RootVector<GC::Ref<GC::Function<void()>>> tasks;',loop)
  link=json.loads((STAGE/'link-command.json').read_text())
  self.assertEqual(link.count(str(STAGE/'HTMLLoop.o')),1)
  self.assertNotIn(str(BASE/'HTMLLoop.o'),link)
 def test_bounds_and_package(self):
  assets=json.loads((STAGE/'assets-manifest.json').read_text());self.assertLess(sum(a['size'] for a in assets.values()),65536)
  self.assertEqual(len(assets),9)
  image=(HERE/'image.c').read_text();self.assertIn('STBI_NO_STDIO',image);self.assertIn('STBI_ONLY_PNG',image);self.assertIn('65536',image)
  self.assertEqual(sha(STAGE/'stb_image.h'),'dfc2aadda6295f67f677587773f25e5bf8c8ad427ed0db7c518525c91e72e020')
 def test_fingerprints(self):
  validate_base();self.assertTrue(json.loads((STAGE/'build-mode.json').read_text())['full_rebuild']);m=json.loads((STAGE/'build.json').read_text())
  for group in ('inputs','port_sources'):
   for p,h in m[group].items():self.assertEqual(sha(Path(p)),h,p)
  for p,h in m['artifacts'].items():self.assertEqual(sha(STAGE/p),h,p)
  for p,h in m['licenses'].items():self.assertEqual(sha(Path(p)),h,p)
  for flag in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):self.assertFalse(m[flag])
 def test_strict_link(self):
  for name in ('libweb_probe.elf','display.elf','input_driver.elf','router.elf','ticker.elf'):
   text=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/name)],text=True)
   self.assertLessEqual({s.strip() for s in text.splitlines()},{'w _user_strerror'})
if __name__=='__main__':unittest.main()
