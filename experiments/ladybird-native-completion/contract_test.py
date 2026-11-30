# SPDX-License-Identifier: BSD-2-Clause
import unittest,xml.etree.ElementTree as ET
from contract import attach,validate,parent
def tree():return ET.fromstring(attach(parent.SYSTEM))
def checked(t):validate(ET.tostring(t,encoding='unicode'))
class Contract(unittest.TestCase):
 def test_exact_read_only_rtc(self):checked(tree())
 def test_mutated_rtc_authority_rejected(self):
  for key,value in (('perms','rw'),('vaddr','0x74000000'),('cached','true'),('setvar_vaddr','native_heap')):
   t=tree();t.find("protection_domain[@name='ladybird_web']/map[@mr='rtc']").set(key,value)
   with self.subTest(key=key),self.assertRaises(AssertionError):checked(t)
 def test_missing_duplicate_rtc_rejected(self):
  for duplicate in (False,True):
   t=tree();web=t.find("protection_domain[@name='ladybird_web']");rtc=web.find("map[@mr='rtc']")
   if duplicate:ET.SubElement(web,'map',**rtc.attrib)
   else:web.remove(rtc)
   with self.subTest(duplicate=duplicate),self.assertRaises(AssertionError):checked(t)
 def test_extra_memory_rejected(self):
  t=tree();web=t.find("protection_domain[@name='ladybird_web']");ET.SubElement(web,'map',mr='https_heap',vaddr='0x74000000',perms='rw')
  with self.assertRaises(AssertionError):checked(t)
 def test_predecessor_authority_preserved(self):
  t=tree();t.find('channel/end').set('id','9')
  with self.assertRaises(AssertionError):checked(t)
if __name__=='__main__':unittest.main()
