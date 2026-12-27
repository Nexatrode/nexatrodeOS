#!/usr/bin/env python3
"""Compile upstream SVG units to inventory the native-port boundary.

These objects are not linked into the browser; admission remains unchanged.
"""
import json, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'build/ladybird-tokenizer-candidate/svg-inventory'
BASE=ROOT/'build/ladybird-native-fragments'
SOURCE=ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/SVG'
UNITS=('SVGElement','SVGGraphicsElement','SVGSVGElement','SVGPathElement','SVGCircleElement')
def main():
 STAGE.mkdir(parents=True,exist_ok=True)
 base=json.loads((BASE/'HTMLParser.command.json').read_text())
 result={}
 nm='/opt/homebrew/opt/llvm/bin/llvm-nm'
 existing=subprocess.run([nm,'--defined-only','--extern-only',str(STAGE.parent/'libweb_probe.elf')],check=True,text=True,capture_output=True).stdout
 provided={line.split()[-1] for line in existing.splitlines() if len(line.split())>=2}
 for name in UNITS:
  cmd=base.copy();cmd[cmd.index('-MF')+1]=str(STAGE/(name+'.d'));cmd[cmd.index('-c')+1]=str(SOURCE/(name+'.cpp'));cmd[cmd.index('-o')+1]=str(STAGE/(name+'.o'))
  with (STAGE/(name+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
  result[name]={'compiled':r.returncode==0}
  if r.returncode:
   result[name]['errors']=[line for line in (STAGE/(name+'.log')).read_text().splitlines() if 'error:' in line][:5]
  else:
   p=subprocess.run(['/opt/homebrew/opt/llvm/bin/llvm-nm','--undefined-only','--demangle',str(STAGE/(name+'.o'))],check=True,text=True,capture_output=True)
   lines=p.stdout.splitlines();(STAGE/(name+'.undefined.txt')).write_text(p.stdout)
   result[name]['undefined_count']=len(lines)
   raw=subprocess.run([nm,'--undefined-only',str(STAGE/(name+'.o'))],check=True,text=True,capture_output=True).stdout.splitlines()
   missing=[line.split()[-1] for line in raw if line.split() and line.split()[-1] not in provided]
   result[name]['missing_from_current_elf']=len(missing)
   demangled=subprocess.run(['/opt/homebrew/opt/llvm/bin/llvm-cxxfilt'],input='\n'.join(missing)+'\n',check=True,text=True,capture_output=True).stdout
   (STAGE/(name+'.missing.txt')).write_text(demangled)
   result[name]['svg_dependencies']=[line.strip() for line in lines if 'Web::SVG::' in line][:20]
 (STAGE/'inventory.json').write_text(json.dumps(result,indent=2)+'\n')
 print(json.dumps(result,indent=2))
if __name__=='__main__':main()
