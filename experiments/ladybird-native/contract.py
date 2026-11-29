"""Authority and memory bounds for the diskless, single-mutator GC fixture."""
import xml.etree.ElementTree as ET

def validate(system):
    s=ET.fromstring(system) if isinstance(system,str) else system
    assert [c.tag for c in s]==['memory_region','memory_region','protection_domain']
    regions=s.findall('memory_region')
    assert [r.attrib for r in regions]==[
        dict(name='heap',size='0x2000000',page_size='0x200000'),
        dict(name='gc_pool',size='0x2000000',page_size='0x200000')]
    p=s.find('protection_domain')
    assert p.attrib==dict(name='ladybird_probe',priority='100',budget='900000',period='1000000',stack_size='0x100000')
    assert [c.tag for c in p]==['program_image','map','map']
    assert p.find('program_image').attrib==dict(path='libjs_probe.elf')
    assert [m.attrib for m in p.findall('map')]==[
        dict(mr='heap',vaddr='0x40000000',perms='rw',setvar_vaddr='native_heap'),
        dict(mr='gc_pool',vaddr='0x44000000',perms='rw',setvar_vaddr='native_gc_pool')]
