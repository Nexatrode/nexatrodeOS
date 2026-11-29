#!/usr/bin/env python3
"""Link the native headless Page and cooperative platform event-loop fixture."""
import argparse
import concurrent.futures
import hashlib
import json
import re
import subprocess
from pathlib import Path
from prepare import ROOT,HERE,STAGE,sha,verify_base_inputs
from compile import flags

def function(text,signature):
    start=text.index(signature);opening=text.index('{',start);depth=1;end=opening+1
    while depth:
        if text[end]=='{':depth+=1
        if text[end]=='}':depth-=1
        end+=1
    return text[start:end]

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('--denial-test',choices=('queue-limit','thread-wait'));args=ap.parse_args()
    assert (STAGE/'.disposable-build').is_file()
    base=ROOT/'build/ladybird-native-dom'
    manifest=json.loads((base/'build.json').read_text())
    verify_base_inputs(manifest)
    profile=STAGE/'profile';profile.mkdir(exist_ok=True)
    # These are genuine upstream destructors, not replacement vtables or fake
    # rendering implementations. Constructors requiring Skia stay unprovided.
    lifetimes='#include <LibGfx/Bitmap.h>\n#include <LibGfx/ShareableBitmap.h>\n#include <LibCore/AnonymousBuffer.h>\n#include <LibIPC/File.h>\n#include <unistd.h>\n#include <sys/mman.h>\nextern "C" int munmap(void*,size_t);\n'
    for namespace,name,signature in [('Gfx','LibGfx/Bitmap.cpp','Bitmap::~Bitmap()'),('Core','LibCore/AnonymousBuffer.cpp','AnonymousBufferImpl::~AnonymousBufferImpl()')]:
        text=(STAGE/'source/Libraries'/name).read_text()
        lifetimes+=text[:text.index('#include')]+f'namespace {namespace} {{\n'+function(text,signature)+'\n}\n'
    system=(STAGE/'source/Libraries/LibCore/System.cpp').read_text()
    lifetimes+=system[:system.index('#include')]+'namespace Core::System {\n'+function(system,'ErrorOr<void> close(int fd)')+'\n}\n'
    ipc=(STAGE/'source/Libraries/LibIPC/File.cpp').read_text()
    lifetimes+=ipc[:ipc.index('#include')]+'namespace IPC {\n'+function(ipc,'File::~File()')+'\n}\n'
    share=(STAGE/'source/Libraries/LibGfx/ShareableBitmap.cpp').read_text()
    assert 'ShareableBitmap::~ShareableBitmap() = default;' in share
    lifetimes+=share[:share.index('#include')]+'namespace Gfx { ShareableBitmap::~ShareableBitmap() = default; }\n'
    (profile/'lifetimes.cpp').write_text(lifetimes)
    probe=(base/'profile/probe.cpp').read_text()
    assert '#define NATIVE_WEB_TEST_DENIAL' not in probe
    point=probe.index('extern "C" void init()')
    probe=probe[:point]+f'#include "{HERE/"probe.cpp.inc"}"\n'+probe[point:]
    probe=probe.replace('extern "C" void init(){','extern "C" void init(){\n    Core::EventLoop native_loop;')
    probe=probe.replace('bindings_init(realm);','bindings_init(realm);\n    headless_checks(*vm,realm);\n    headless_cleanup_checks(*vm);')
    if args.denial_test:
        point=probe.index('printf("LIBWEB|PASS|')
        code='''printf("LIBWEB|CHECK|testing-headless-event-queue-limit\\n");
    for(unsigned i=0;i<257;++i)native_loop.deferred_invoke([]{});
    VERIFY_NOT_REACHED();
''' if args.denial_test=='queue-limit' else '''printf("LIBWEB|CHECK|testing-native-thread-wait\\n");
    Sync::Mutex mutex;mutex.lock();Sync::ConditionVariable condition(mutex);condition.wait();VERIFY_NOT_REACHED();
'''
        probe='#include <LibSync/ConditionVariable.h>\n'+probe[:point]+code+probe[point:]
    (profile/'probe.cpp').write_text(probe)
    output=STAGE/'runtime-objects';output.mkdir(exist_ok=True)
    prefix=flags();jobs=[];replacements={}
    # Recompile every previous DOM unit against the extended native backend.
    for p in sorted((base/'runtime-objects').glob('*.command.json')):
        command=json.loads(p.read_text());old_out=command[-1];source=command[command.index('-c')+1]
        if p.name=='probe.command.json':source=str(profile/'probe.cpp')
        target=output/Path(old_out).name
        jobs.append((target,[command[0],*prefix,'-I',str(HERE),'-c',source,'-o',str(target)]))
        replacements[old_out]=str(target)
    # Only these two borrowed GC units define Core::Timer. Rebuild them too;
    # all other borrowed VM headers only forward-declare it, preserving ODR.
    vm=ROOT/'build/ladybird-native-vm'
    for name in ('Libraries_LibGC_Heap.cpp','Libraries_LibGC_Timer.cpp'):
        command=json.loads((vm/'support-objects'/(name+'.command.json')).read_text())
        target=output/(name+'.o');old_out=command[-1]
        command=[command[0],'-I',str(STAGE/'support'),*command[1:]];command[-1]=str(target)
        jobs.append((target,command));replacements[old_out]=str(target)
    for name,source in [('Page',STAGE/'source/Libraries/LibWeb/Page/Page.cpp'),
        ('PlatformTimer',STAGE/'source/Libraries/LibWeb/Platform/Timer.cpp'),
        ('EventLoopPlugin',STAGE/'source/Libraries/LibWeb/Platform/EventLoopPlugin.cpp'),
        ('NativeLoop',HERE/'event_loop.cpp'),('HeadlessClient',HERE/'headless_page.cpp'),('Lifetimes',profile/'lifetimes.cpp')]:
        target=output/(name+'.o');jobs.append((target,['/opt/homebrew/opt/llvm/bin/clang++',*prefix,'-I',str(HERE),'-c',str(source),'-o',str(target)]))
    target=output/'FileRequest.o';jobs.append((target,['/opt/homebrew/opt/llvm/bin/clang++',*prefix,'-c',str(STAGE/'source/Libraries/LibWeb/Loader/FileRequest.cpp'),'-o',str(target)]))
    def compile_one(job):
        target,command=job;target.with_suffix('.command.json').write_text(json.dumps(command,indent=2)+'\n')
        with target.with_suffix('.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError(target.with_suffix('.log').read_text()[-5000:])
        return str(target)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,jobs))
    link=json.loads((base/'link-command.json').read_text())
    link=[replacements.get(p,p) for p in link];link[link.index('-o')+1]=str(STAGE/'libweb_probe.elf')
    link+=[p for p in objects if p not in replacements.values()]
    (STAGE/'link-command.json').write_text(json.dumps(link,indent=2)+'\n')
    with (STAGE/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    if r.returncode:raise RuntimeError((STAGE/'link.log').read_text()[-8000:])
    (STAGE/'profile.json').write_text(json.dumps(dict(denial_test=bool(args.denial_test),
        denial_kind={'queue-limit':'headless-queue','thread-wait':'native-thread'}.get(args.denial_test,'svg'),
        base_manifest_sha256=sha(base/'build.json'),upstream_document_backend=False,
        page_backend='actual upstream Web::Page',event_loop_backend='native Core backend + upstream Platform plugin and Timer',
        html_event_loop_executed=False,document_executed=False),indent=2)+'\n')
    print('PASS native upstream Page, platform timers and event-loop backend linked')
if __name__=='__main__':main()
