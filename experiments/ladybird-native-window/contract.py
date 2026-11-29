"""One extra notify capability from a bounded software ticker to the browser."""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('forms_contract',ROOT/'experiments/ladybird-native-forms/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
ticker=ET.SubElement(root,'protection_domain',name='browser_tick',priority='1',budget='1000',period='10000',stack_size='0x4000')
ET.SubElement(ticker,'program_image',path='ticker.elf')
c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='browser_tick',id='0');ET.SubElement(c,'end',pd='ladybird_web',id='2')
SYSTEM=ET.tostring(root,encoding='unicode')
def validate(text):
    def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
    assert shape(ET.fromstring(text))==shape(ET.fromstring(SYSTEM)),'unexpected Window fixture authority'
