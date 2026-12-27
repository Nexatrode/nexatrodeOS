"""Bounded browser tick, backed by the prepared HVF timer service."""
import copy,importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
spec=importlib.util.spec_from_file_location('forms_contract',ROOT/'experiments/ladybird-native-forms/contract.py');base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
root=ET.fromstring(base.SYSTEM)
accelerated=ET.parse(ROOT/'experiments/hvf-smp/accelerated.system').getroot()
# The tick PD uses a real one-shot timer request. Include only the timer service,
# its budgeted poller, their shared deadline page, and the two channels needed
# by this fixture; do not inherit the surrounding desktop/network system.
for name in ('timer_driver','timer_poller'):
    root.append(copy.deepcopy(accelerated.find(f"protection_domain[@name='{name}']")))
root.append(copy.deepcopy(accelerated.find("memory_region[@name='hvf_timer_shared']")))
for channel in accelerated.findall('channel'):
    ends={(e.get('pd'),e.get('id')) for e in channel.findall('end')}
    if ends=={('timer_poller','0'),('timer_driver','0')}:
        root.append(copy.deepcopy(channel))
ticker=ET.SubElement(root,'protection_domain',name='browser_tick',priority='1',budget='1000',period='10000',stack_size='0x4000')
ET.SubElement(ticker,'program_image',path='ticker.elf')
c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='browser_tick',id='0');ET.SubElement(c,'end',pd='ladybird_web',id='2')
c=ET.SubElement(root,'channel');ET.SubElement(c,'end',pd='browser_tick',id='1',pp='true',notify='false');ET.SubElement(c,'end',pd='timer_driver',id='9',notify='true')
SYSTEM=ET.tostring(root,encoding='unicode')
def validate(text):
    def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
    assert shape(ET.fromstring(text))==shape(ET.fromstring(SYSTEM)),'unexpected Window fixture authority'
