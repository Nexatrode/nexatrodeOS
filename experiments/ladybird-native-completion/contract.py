# SPDX-License-Identifier: BSD-2-Clause
"""Exact predecessor authority plus one read-only hardware RTC mapping."""
import importlib.util,xml.etree.ElementTree as ET
from pathlib import Path
from prepare import ROOT
spec=importlib.util.spec_from_file_location('completion_sites_contract',ROOT/'experiments/ladybird-native-sites/contract.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
RTC=dict(mr='rtc',vaddr='0x73000000',perms='r',cached='false',setvar_vaddr='native_rtc')
def attach(text):
 parent.validate(text)
 tree=ET.fromstring(text);web=tree.find("protection_domain[@name='ladybird_web']");assert web is not None
 ET.SubElement(web,'map',**RTC)
 return ET.tostring(tree,encoding='unicode')
def validate(text,poll_only=False):
 assert poll_only is False,'completion has no polling-only runtime'
 tree=ET.fromstring(text);web=tree.find("protection_domain[@name='ladybird_web']");assert web is not None
 maps=web.findall("map[@mr='rtc']");assert len(maps)==1 and maps[0].attrib==RTC,'unexpected RTC authority'
 web.remove(maps[0]);parent.validate(ET.tostring(tree,encoding='unicode'))
