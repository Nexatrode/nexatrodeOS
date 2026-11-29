"""Exact diskless authority/memory profile for the experimental LibWeb host."""
import xml.etree.ElementTree as ET
SYSTEM='''<system>
  <memory_region name="heap" size="0x2000000" page_size="0x200000" />
  <memory_region name="gc_pool" size="0x2000000" page_size="0x200000" />
  <memory_region name="vm_stack" size="0x800000" page_size="0x200000" />
  <protection_domain name="ladybird_web" priority="100" budget="900000" period="1000000" stack_size="0x100000">
    <program_image path="libweb_probe.elf" />
    <map mr="heap" vaddr="0x40000000" perms="rw" setvar_vaddr="native_heap" />
    <map mr="gc_pool" vaddr="0x44000000" perms="rw" setvar_vaddr="native_gc_pool" />
    <map mr="vm_stack" vaddr="0x48000000" perms="rw" setvar_vaddr="native_vm_stack" />
  </protection_domain>
</system>
'''
def validate(system):
    actual=ET.fromstring(system) if isinstance(system,str) else system
    def layout(e):return e.tag,e.attrib,tuple(layout(c) for c in e)
    assert layout(actual)==layout(ET.fromstring(SYSTEM)),'unexpected authority or memory in LibWeb fixture'
