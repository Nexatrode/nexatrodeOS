"""Add bounded input polling through the existing isolated driver broker."""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('window_contract',ROOT/'experiments/ladybird-native-window/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
# This package-only stage replaces the Window fixture's sDDF tick request with
# a local low-priority counter poller, so it does not inherit timer-driver
# authority or a now-unused protected-call endpoint.
for channel in list(root.findall('channel')):
 ends={(e.get('pd'),e.get('id')) for e in channel.findall('end')}
 if ends=={('browser_tick','1'),('timer_driver','9')} or ends=={('timer_poller','0'),('timer_driver','0')}:
  root.remove(channel)
for name in ('timer_driver','timer_poller'):
 pd=root.find(f"protection_domain[@name='{name}']")
 if pd is not None:root.remove(pd)
shared=root.find("memory_region[@name='hvf_timer_shared']")
if shared is not None:root.remove(shared)
for c in root.findall('channel'):
 if c.find("end[@pd='input_driver'][@id='2']") is not None:c.find("end[@pd='browser_input'][@id='0']").set('notify','true')
c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='browser_tick',id='1');ET.SubElement(c,'end',pd='browser_input',id='2')
SYSTEM=ET.tostring(root,encoding='unicode')
poll=ET.fromstring(SYSTEM);driver=poll.find("protection_domain[@name='input_driver']")
for irq in list(driver.findall('irq')):driver.remove(irq)
POLL_SYSTEM=ET.tostring(poll,encoding='unicode')
def validate(text,poll_only=False):
 def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
 assert shape(ET.fromstring(text))==shape(ET.fromstring(POLL_SYSTEM if poll_only else SYSTEM)),'unexpected packaged-resource fixture authority'
