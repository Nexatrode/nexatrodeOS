"""Add bounded input polling through the existing isolated driver broker."""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('window_contract',ROOT/'experiments/ladybird-native-window/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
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
