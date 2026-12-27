"""Small bounded GC pool profiles for disposable browser candidates."""


def adapt_platform(source: str, heap_mib: int) -> str:
    if heap_mib not in (32, 64):
        raise ValueError("only the reviewed 32 MiB and 64 MiB profiles are supported")
    marker = "VERIFY(chunk_bytes<=0x2000000-chunk);"
    if source.count(marker) != 1:
        raise ValueError("upstream GC heap allocation guard changed")
    limit = 0x2000000 if heap_mib == 32 else 0x4000000
    source = source.replace("0x2000000-chunk", f"0x{limit:x}-chunk")
    assertion = 'extern "C" void ak_verification_failed(char const* s){printf("LADYBIRD|FAIL|VERIFY|%s\\n",s);abort();}'
    if source.count(assertion) != 1:
        raise ValueError("candidate assertion hook changed")
    source = source.replace(assertion, 'extern "C" void dump_backtrace(unsigned,unsigned);extern "C" void ak_verification_failed(char const* s){printf("LADYBIRD|FAIL|VERIFY|%s\\n",s);dump_backtrace(0,32);abort();}')
    backtrace = 'extern "C" void dump_backtrace(unsigned,unsigned){printf("LADYBIRD|DIAGNOSTIC|backtrace-unavailable\\n");}'
    if source.count(backtrace) != 1:
        raise ValueError("candidate backtrace stub changed")
    trace = '''extern "C" void dump_backtrace(unsigned skip,unsigned max){uintptr_t fp;asm volatile("mov %0, x29":"=r"(fp));for(unsigned i=0;i<max&&fp;i++){if((fp&15)||fp<0x10000)break;auto* frame=reinterpret_cast<uintptr_t*>(fp);auto prev=frame[0];auto pc=frame[1];if(i>=skip&&pc)printf("LADYBIRD|TRACE|frame=%u|pc=0x%lx\\n",i,(unsigned long)(pc-4));if(prev<=fp||prev-fp>0x100000)break;fp=prev;}}'''
    return source.replace(backtrace, trace)


def adapt_system(source: str, heap_mib: int) -> str:
    if heap_mib not in (32, 64):
        raise ValueError("only the reviewed 32 MiB and 64 MiB profiles are supported")
    old = '<memory_region name="gc_pool" size="0x2000000" page_size="0x200000" />'
    if source.count(old) != 1:
        raise ValueError("expected exactly one default 32 MiB GC pool")
    size = 0x2000000 if heap_mib == 32 else 0x4000000
    return source.replace(old, f'<memory_region name="gc_pool" size="0x{size:x}" page_size="0x200000" />')
