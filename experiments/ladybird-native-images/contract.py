"""Add bounded input polling through the existing isolated driver broker."""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('resource_contract',ROOT/'experiments/ladybird-native-resources/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
# Decode PNG/JPEG bytes in a separate lower-priority PD. The shared region is
# bounded to 2 MiB and mapped only into the browser and decoder processes.
ET.SubElement(root,'memory_region',name='image_decode_slot',size='0x200000')
decoder=ET.SubElement(root,'protection_domain',name='image_decoder',priority='90',budget='3000',period='10000',stack_size='0x4000')
ET.SubElement(decoder,'program_image',path='image_decoder.elf')
ET.SubElement(decoder,'map',mr='image_decode_slot',vaddr='0x52000000',perms='rw',cached='true',setvar_vaddr='image_decode_slot')
browser=root.find("protection_domain[@name='ladybird_web']")
ET.SubElement(browser,'map',mr='image_decode_slot',vaddr='0x52000000',perms='rw',cached='true',setvar_vaddr='image_decode_slot')
channel=ET.SubElement(root,'channel')
ET.SubElement(channel,'end',pd='ladybird_web',id='7',notify='true')
ET.SubElement(channel,'end',pd='image_decoder',id='0',notify='true')
SYSTEM=ET.tostring(root,encoding='unicode')
poll=ET.fromstring(SYSTEM);driver=poll.find("protection_domain[@name='input_driver']")
for irq in list(driver.findall('irq')):driver.remove(irq)
POLL_SYSTEM=ET.tostring(poll,encoding='unicode')
def validate(text,poll_only=False):
 def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
 assert shape(ET.fromstring(text))==shape(ET.fromstring(POLL_SYSTEM if poll_only else SYSTEM)),'unexpected packaged-resource fixture authority'
