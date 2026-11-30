#!/usr/bin/env python3
# SPDX-License-Identifier: BSD-2-Clause
import hashlib,http.client,json,os,ssl,subprocess,sys,tempfile,unittest,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT,HERE,BASE,STAGE,sha,validate_base
from contract import SYSTEM,POLL_SYSTEM,validate
from fixture_server import serving,routes
class Contracts(unittest.TestCase):
 def test_compiled_policy(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'policy';subprocess.run(['c++','-std=c++20','-include','initializer_list','-I',str(HERE),str(HERE/'policy_test.cpp'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_public_worker_authority(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'authority';driver=Path(d)/'driver.rs';driver.write_text('#[path="'+str(HERE/'https-worker/src/authority.rs')+'"] mod authority; fn main(){for host in ["example.com","www.iana.org","www.w3.org"]{assert!(authority::allowed(host,443));assert!(!authority::allowed(host,444));}assert!(!authority::allowed("example.com.evil",443));}')
   subprocess.run(['rustc',str(driver),'-o',str(p)],env=dict(os.environ,LADYBIRD_GOOD_PORT='18443',LADYBIRD_BAD_PORT='18444'),check=True);subprocess.run([p],check=True)
 def test_parser_admission(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'limits';subprocess.run(['c++','-std=c++20','-I',str(HERE),str(HERE/'limits_test.cpp'),'-o',str(p)],check=True);subprocess.run([p],check=True)
 def test_url_keyboard_encoding(self):
  from input_keys import keys_for_character
  self.assertEqual(keys_for_character('H'),('shift','h'))
  self.assertEqual(keys_for_character('?'),('shift','slash'))
  self.assertEqual(keys_for_character('%'),('shift','5'))
  self.assertEqual(keys_for_character('/'),('slash',))
 def test_record_result_without_inherited_stress(self):
  import record
  m={key:False for key in ('scope','fixture','resolution','scale','upstream_commit','artifacts','licenses')};m.update(scope='public-sites',inputs={},port_sources={})
  result=record.record_result(m,[{'boot':1},{'boot':2}],[])
  self.assertEqual(result['scope'],'public-sites');self.assertNotIn('stress',result);self.assertEqual(len(result['boots']),2)
 def test_record_requires_disposable_deletion(self):
  import record
  record.require_cleanup(dict(passed=True,disposable_fixture_deleted=True))
  for v in (dict(passed=True),dict(passed=True,disposable_fixture_deleted=True,retained_running=True),dict(passed=True,disposable_fixture_deleted=True,cleanup_pending='locked'),dict(passed=True,disposable_fixture_deleted=True,cleanup_error='failed')):
   with self.assertRaises(AssertionError):record.require_cleanup(v)
 def test_worker_authority(self):
  with tempfile.TemporaryDirectory() as d:
   p=Path(d)/'authority';subprocess.run(['rustc','--test',str(HERE/'https-worker/src/authority.rs'),'-o',str(p)],env=dict(os.environ,LADYBIRD_GOOD_PORT='18443',LADYBIRD_BAD_PORT='18444'),check=True);subprocess.run([p],check=True)
 def test_exact_authority(self):
  validate(SYSTEM);validate(POLL_SYSTEM,True);r=ET.fromstring(SYSTEM);pd=r.find("protection_domain[@name='ladybird_web']")
  self.assertEqual({m.get('mr'):m.get('perms') for m in pd.findall('map')},{'heap':'rw','gc_pool':'rw','vm_stack':'rw','frame':'rw','https_request':'rw','https_response':'r'})
  ET.SubElement(pd,'map',mr='device_page_0',vaddr='0x74000000',perms='rw')
  with self.assertRaises(AssertionError):validate(ET.tostring(r,encoding='unicode'))
 def test_fixture_tls_and_routes(self):
  cfg=json.loads((STAGE/'fixture.json').read_text());cert=STAGE/'test-fixture-tls/ca.pem';ctx=ssl.create_default_context(cafile=str(cert))
  # Host connects to127.0.0.1 but authenticates the guest-visible10.0.2.2 SAN.
  import socket
  with serving(STAGE):
   with socket.create_connection(('127.0.0.1',cfg['good_port'])) as raw:
    with ctx.wrap_socket(raw,server_hostname='10.0.2.2') as tls:
     tls.sendall(b'GET /index.html HTTP/1.1\r\nHost: 10.0.2.2\r\nConnection: close\r\n\r\n');body=b''
     while chunk:=tls.recv(16384):body+=chunk
   self.assertIn(b'200 OK',body);self.assertIn(b'<script defer',body)
   with self.assertRaises(ssl.SSLCertVerificationError):
    with socket.create_connection(('127.0.0.1',cfg['bad_port'])) as raw:ctx.wrap_socket(raw,server_hostname='10.0.2.2')
  self.assertTrue({'/index.html','/style.css','/script.js','/photo.png','/photo.jpg'}<=set(routes()))
 def test_prepare_refreshes_ca_fingerprint(self):
  import shutil
  from fixture_server import prepare
  with tempfile.TemporaryDirectory() as d:
   stage=Path(d)
   shutil.copytree(STAGE/'test-fixture-tls',stage/'test-fixture-tls');shutil.copytree(STAGE/'bad-cert',stage/'bad-cert')
   original=json.loads((STAGE/'fixture.json').read_text());stale=dict(original,ca_sha256='old-certificate')
   (stage/'fixture.json').write_text(json.dumps(stale));actual=prepare(stage)
   self.assertEqual(actual['ca_sha256'],original['ca_sha256']);self.assertEqual(actual['good_port'],original['good_port']);self.assertEqual(actual['bad_port'],original['bad_port'])
 def test_donor_tampering_rejected(self):
  import network
  with tempfile.TemporaryDirectory() as d:
   donor=Path(d);artifacts={}
   for name in network.NETWORK_IMAGES:
    (donor/name).write_bytes(b'fixture ELF');artifacts[name]=sha(donor/name)
   (donor/'build.json').write_text(json.dumps(dict(artifacts=artifacts)))
   network.validate_donor(donor);(donor/network.NETWORK_IMAGES[0]).write_bytes(b'changed')
   with self.assertRaises(AssertionError):network.validate_donor(donor)
 def test_strict_link(self):
  text=subprocess.check_output(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only',str(STAGE/'libweb_probe.elf')],text=True)
  self.assertEqual(text.strip(),'w _user_strerror')
 def test_no_source_private_keys(self):
  self.assertFalse(any(p.suffix in ('.key','.pem','.der') for p in HERE.rglob('*')))
if __name__=='__main__':unittest.main()
