#!/usr/bin/env python3
"""Audit the real Document runtime link; unresolved imports stay unresolved."""
import concurrent.futures,json,re,subprocess
from pathlib import Path
from prepare import ROOT,STAGE,sha
from compile import flags
def main():
    directory=STAGE/'document-audit';directory.mkdir(exist_ok=True)
    helper=directory/'create.cpp'
    helper.write_text('#include <LibWeb/DOM/Document.h>\n#include <LibJS/Runtime/Realm.h>\nextern "C" __attribute__((used)) Web::DOM::Document* native_document_link_audit(JS::Realm& realm) { return Web::DOM::Document::create(realm).ptr(); }\n')
    names=['DOM/Document.cpp','DOM/Node.cpp','DOM/Element.cpp','DOM/EventTarget.cpp','DOM/ParentNode.cpp','Bindings/PrincipalHostDefined.cpp','HTML/EventLoop/EventLoop.cpp','HTML/EventLoop/Task.cpp','HTML/EventLoop/TaskQueue.cpp']
    sources=[(name,STAGE/'source/Libraries/LibWeb'/name) for name in names]+[('create.cpp',helper)]
    def compile_one(pair):
        name,p=pair;out=directory/(name.replace('/','_')+'.o')
        command=['/opt/homebrew/opt/llvm/bin/clang++',*flags(),'-c',str(p),'-o',str(out)]
        out.with_suffix('.command.json').write_text(json.dumps(command,indent=2)+'\n')
        with out.with_suffix('.log').open('w') as log:r=subprocess.run(command,stdout=log,stderr=subprocess.STDOUT)
        if r.returncode:raise RuntimeError(out.with_suffix('.log').read_text()[-4000:])
        return str(out)
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:objects=list(pool.map(compile_one,sources))
    link=json.loads((STAGE/'link-command.json').read_text());link[link.index('-o')+1]=str(directory/'not-a-runnable-document.elf')
    link+=['--error-limit=0','--undefined=native_document_link_audit',*objects]
    # Page.cpp is already linked. No fabricated constructors, vtables, data,
    # generic imports or automatic abort stubs are supplied to this audit.
    with (directory/'link.log').open('w') as log:r=subprocess.run(link,stdout=log,stderr=subprocess.STDOUT)
    text=(directory/'link.log').read_text();symbols=re.findall(r'undefined symbol: (.+)',text)
    names_demangled=[]
    if symbols:
        result=subprocess.run(['/opt/homebrew/opt/llvm/bin/llvm-cxxfilt'],input='\n'.join(symbols)+'\n',capture_output=True,text=True,check=True)
        names_demangled=result.stdout.splitlines()
    report=dict(upstream_commit='162412c81a44f37b9aa5686a431c1c5b0f9dd31c',
        native_sources_compiled=names,document_runtime_linked=r.returncode==0,document_executed=False,
        missing_symbols=names_demangled,missing_symbol_count=len(symbols),link_log_sha256=sha(directory/'link.log'),
        fake_vtables_or_data=False,unresolved_import_fallback=False)
    (directory/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Native Document compile/link audit:',json.dumps({k:report[k] for k in ('document_runtime_linked','document_executed','missing_symbol_count')}))
if __name__=='__main__':main()
