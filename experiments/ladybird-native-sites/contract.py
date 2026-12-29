# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,os,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
network_spec=importlib.util.spec_from_file_location('ladybird_sites_network',Path(__file__).with_name('network.py'))
network=importlib.util.module_from_spec(network_spec);network_spec.loader.exec_module(network)
attach=network.attach
s=importlib.util.spec_from_file_location('images_contract',ROOT/'experiments/ladybird-native-images/contract.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
REPORT_POST=os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0'
FETCH_BODY=os.getenv('LADYBIRD_NATIVE_FETCH_CANDIDATE','1')!='0'
def size_browser_memory(text):
 system=ET.fromstring(text)
 # A long browser session can retain up to eight upstream history Documents
 # while repeatedly creating parser/style/JS objects. The original 32 MiB
 # pools passed isolated fixtures but exhausted allocator space in the full
 # interaction run. Keep the profile bounded and provision 64 MiB each.
 for name in ('heap','gc_pool'):
  region=system.find(f"memory_region[@name='{name}']")
  assert region is not None and region.get('size')=='0x2000000'
  region.set('size','0x4000000')
 browser=system.find("protection_domain[@name='ladybird_web']")
 assert browser is not None
 for name,address in (('heap','0x40000000'),('gc_pool','0x48000000'),('vm_stack','0x4c000000')):
  mapping=browser.find(f"map[@mr='{name}']")
  assert mapping is not None
  mapping.set('vaddr',address)
  if name=='gc_pool':
   mapping.set('setvar_size','native_gc_pool_size')
 return ET.tostring(system,encoding='unicode')
SYSTEM=size_browser_memory(ET.tostring(attach(ET.fromstring(m.SYSTEM),report_post=REPORT_POST,fetch_body=FETCH_BODY),encoding='unicode'))
POLL_SYSTEM=size_browser_memory(ET.tostring(attach(ET.fromstring(m.POLL_SYSTEM),report_post=REPORT_POST,fetch_body=FETCH_BODY),encoding='unicode'))
def validate(text,poll_only=False):
 def shape(e):
  attributes=dict(e.attrib)
  if e.tag=='protection_domain' and attributes.get('name')=='ladybird_web':
   images=[child for child in e if child.tag=='program_image']
   assert len(images)==1 and images[0].get('path') in ('libweb_probe.elf','ladybird_desktop.elf','ladybird_mobile.elf')
   images[0].set('path','libweb_probe.elf')
  return e.tag,attributes,tuple(shape(c) for c in e)
 assert shape(ET.fromstring(text))==shape(ET.fromstring(POLL_SYSTEM if poll_only else SYSTEM)),'unexpected HTTPS fixture authority'
