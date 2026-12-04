#!/usr/bin/env python3
"""ELF-bound supplement for new direct measurement paths; not whole-program WCS."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,re,subprocess
BASE=Path(__file__).with_name('audit-runtime-handoff-stack.py')
spec=importlib.util.spec_from_file_location('handoff_stack',BASE);base=importlib.util.module_from_spec(spec);spec.loader.exec_module(base)
frame_from_disassembly=base.frame_from_disassembly

def selected_paths(graph,frames,root,targets):
 result={}
 for target in targets:
  needed={target}
  while True:
   expanded=needed|{a for a,children in graph.items()if children&needed}
   if expanded==needed:break
   needed=expanded
  memo={}
  def walk(node,active):
   if node not in needed:return None
   if node in active:raise ValueError('recursive selected direct path requires separate bound')
   if node in memo:return memo[node]
   if node==target:return {'bytes':frames[node],'path':[node]}
   children=[v for child in graph[node]if (v:=walk(child,active|{node}))is not None]
   if not children:memo[node]=None;return None
   v=max(children,key=lambda x:x['bytes']);v={'bytes':frames[node]+v['bytes'],'path':[node]+v['path']};memo[node]=v;return v
  path=walk(root,set())
  if path is None:raise ValueError('selected measurement function has no direct path from entry')
  result[target]=path
 return result

def inspect(elf):
 inherited=base.inspect(elf)
 text=subprocess.check_output([str(base.LLVM/'llvm-objdump'),'-d','--no-show-raw-insn','--demangle',str(elf)],text=True)
 blocks={};names={};current=None
 for line in text.splitlines():
  m=re.fullmatch(r'([0-9a-f]+) <(.+)>:',line)
  if m:current=int(m[1],16);blocks[current]=[];names[current]=m[2]
  elif current is not None:blocks[current].append(line)
 selected={a for a,n in names.items()if any(s in n for s in ['storage_trace::Capture>::gap_step','sunfish_linux_rmtfs::gap_work::','dispatch_linux_rmtfs_burst','storage_trace::Capture>::cost_step','sunfish_linux_rmtfs::costs::','>::profiled_observe','>::profiled_read','>::profiled_write'])}
 if not any('gap_work'in names[a]for a in selected):raise ValueError('missing new gap measurement symbols')
 if len(selected)<5:raise ValueError('missing required measurement frame symbols')
 root=int(inherited['frames']['entry']['address'],16);graph={a:set()for a in blocks}
 for a,lines in blocks.items():
  for line in lines:
   m=re.search(r'\b(?:bl|b)\s+0x([0-9a-f]+)(?:\s|$)',line)
   if m and (target:=int(m[1],16))in graph and target!=a:graph[a].add(target)
 # Only parse the direct ancestors relevant to new measurement targets. Other
 # branches remain outside this selected regression inventory.
 needed=set(selected)
 while True:
  expanded=needed|{a for a,c in graph.items()if c&needed}
  if expanded==needed:break
  needed=expanded
 frames={}
 for a in needed:
  dis='\n'.join(blocks[a])
  try:frames[a]=frame_from_disassembly(dis)
  except ValueError as e:
   # A pure unconditional tail forwarder allocates no stack. Nontrivial
   # unrecognized prologues fail closed instead of silently becoming zero.
   instructions=[m[1].strip()for line in blocks[a]if(m:=re.match(r'\s*[0-9a-f]+:\s+(.+)',line))]
   if (len(instructions)==1 and re.match(r'b\s+0x',instructions[0])) or (len(instructions)==2 and re.fullmatch(r'mov\s+x8, x0',instructions[0]) and re.match(r'b\s+0x',instructions[1])):frames[a]=0
   else:raise ValueError(names[a]+': '+str(e))from e
 paths=selected_paths(graph,frames,root,selected)
 peak=max(inherited['known_peak_bytes'],*(v['bytes']for v in paths.values()))
 rows={names[a]:{'frame':frames[a],'bytes':v['bytes'],'path':[{'symbol':names[b],'address':hex(b),'frame':frames[b]}for b in v['path']]}for a,v in paths.items()}
 return {'input_elf_sha256':hashlib.sha256(Path(elf).read_bytes()).hexdigest(),'parent_auditor_sha256':hashlib.sha256(BASE.read_bytes()).hexdigest(),'selected_symbols':sorted(names[a]for a in selected),'selected_paths':rows,'inherited_peak_bytes':inherited['known_peak_bytes'],'known_peak_bytes':peak,'mapped_stack_bytes':5242880,'required_headroom':262144,'remaining':5242880-peak,'passes':5242880-peak>=262144,'scope':'Inherited selected handoff plus direct paths to measurement/dispatch/gap frames; branch alternatives take max, not sum. Excludes TLS, indirect calls and unrelated descendants; not whole-program WCS.'}
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('--elf',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args();result=inspect(args.elf);args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items()if k not in ['selected_paths','selected_symbols']},indent=2));
 if not result['passes']:raise SystemExit('selected measurement paths exceed required stack budget')
