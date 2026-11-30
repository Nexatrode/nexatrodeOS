# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
from network import attach
ROOT=Path(__file__).resolve().parents[2]
s=importlib.util.spec_from_file_location('images_contract',ROOT/'experiments/ladybird-native-images/contract.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
SYSTEM=ET.tostring(attach(ET.fromstring(m.SYSTEM)),encoding='unicode')
POLL_SYSTEM=ET.tostring(attach(ET.fromstring(m.POLL_SYSTEM)),encoding='unicode')
def validate(text,poll_only=False):
 def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
 assert shape(ET.fromstring(text))==shape(ET.fromstring(POLL_SYSTEM if poll_only else SYSTEM)),'unexpected HTTPS fixture authority'
