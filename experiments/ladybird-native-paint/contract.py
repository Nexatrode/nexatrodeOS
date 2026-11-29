"""Exact diskless browser surface / presentation-broker authority."""
import xml.etree.ElementTree as ET
SYSTEM='''<system>
 <memory_region name="heap" size="0x2000000" page_size="0x200000"/>
 <memory_region name="gc_pool" size="0x2000000" page_size="0x200000"/>
 <memory_region name="vm_stack" size="0x800000" page_size="0x200000"/>
 <memory_region name="frame" size="0x800000" page_size="0x200000"/>
 <memory_region name="gpu_mmio" size="0x4000" phys_addr="0xa000000"/>
 <memory_region name="gpu_dma" size="0x1000000" page_size="0x200000"/>
 <protection_domain name="paint_display" priority="110" budget="900000" period="1000000">
  <program_image path="display.elf"/>
  <map mr="gpu_mmio" vaddr="0x2000000" perms="rw" cached="false" setvar_vaddr="mmio"/>
  <map mr="gpu_dma" vaddr="0x60000000" perms="rw" cached="false" setvar_vaddr="dma"/>
  <map mr="frame" vaddr="0x50000000" perms="r" setvar_vaddr="paint_frame"/>
  <setvar symbol="dma_paddr" region_paddr="gpu_dma"/>
 </protection_domain>
 <protection_domain name="ladybird_web" priority="100" budget="900000" period="1000000" stack_size="0x100000">
  <program_image path="libweb_probe.elf"/>
  <map mr="heap" vaddr="0x40000000" perms="rw" setvar_vaddr="native_heap"/>
  <map mr="gc_pool" vaddr="0x44000000" perms="rw" setvar_vaddr="native_gc_pool"/>
  <map mr="vm_stack" vaddr="0x48000000" perms="rw" setvar_vaddr="native_vm_stack"/>
  <map mr="frame" vaddr="0x50000000" perms="rw" setvar_vaddr="paint_frame"/>
 </protection_domain>
 <channel><end pd="ladybird_web" id="0" pp="true" notify="false"/><end pd="paint_display" id="0" notify="false"/></channel>
</system>'''
def validate(text):
    def shape(e):return e.tag,e.attrib,tuple(shape(c) for c in e)
    assert shape(ET.fromstring(text))==shape(ET.fromstring(SYSTEM)),'unexpected native paint authority'
