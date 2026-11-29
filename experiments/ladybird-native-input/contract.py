"""Exact authority: browser owns one surface; trusted router mediates input."""
import xml.etree.ElementTree as ET
from pathlib import Path
import importlib.util
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('paint_contract',ROOT/'experiments/ladybird-native-paint/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
for name,size in (('input_queues','0x4000'),('input_handoff','0x1000')):ET.SubElement(root,'memory_region',name=name,size=size,page_size='0x1000')
driver=ET.SubElement(root,'protection_domain',name='input_driver',priority='254',budget='1000',period='10000',stack_size='0x10000')
ET.SubElement(driver,'program_image',path='input_driver.elf')
for mr,addr,symbol in (('gpu_mmio','0x2000000','virtio_regs'),('input_queues','0x40000000','input_queues'),('input_handoff','0x41000000','input_handoff')):ET.SubElement(driver,'map',mr=mr,vaddr=addr,perms='rw',cached='false',setvar_vaddr=symbol)
ET.SubElement(driver,'setvar',symbol='input_queues_paddr',region_paddr='input_queues')
ET.SubElement(driver,'irq',irq='78',id='0',trigger='edge');ET.SubElement(driver,'irq',irq='77',id='1',trigger='edge')
router=ET.SubElement(root,'protection_domain',name='browser_input',priority='95',budget='900000',period='1000000',stack_size='0x10000')
ET.SubElement(router,'program_image',path='router.elf');ET.SubElement(router,'map',mr='input_handoff',vaddr='0x41000000',perms='rw',cached='false',setvar_vaddr='input_handoff')
ch=ET.SubElement(root,'channel');ET.SubElement(ch,'end',pd='input_driver',id='2');ET.SubElement(ch,'end',pd='browser_input',id='0',notify='false')
ch=ET.SubElement(root,'channel');ET.SubElement(ch,'end',pd='browser_input',id='1',pp='true',notify='false');ET.SubElement(ch,'end',pd='ladybird_web',id='1',notify='false')
SYSTEM=ET.tostring(root,encoding='unicode')
def validate(text):
    def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
    assert shape(ET.fromstring(text))==shape(ET.fromstring(SYSTEM)),'unexpected interactive browser authority'
