#!/usr/bin/env python3
"""Compile regenerated upstream SVG bindings without enabling SVG at runtime."""
import json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
STAGE=ROOT/'build/ladybird-bindings-regeneration'
OUT=STAGE/'svg-binding-inventory'
BASE=ROOT/'build/ladybird-native-fragments'
UNITS=('SVGElement','SVGGraphicsElement','SVGGeometryElement','SVGSVGElement','SVGPathElement','SVGCircleElement')
def main():
 OUT.mkdir(parents=True,exist_ok=True)
 template=json.loads((BASE/'binding_Location.command.json').read_text())
 report={}
 for n in UNITS:
  src=STAGE/'generated/LibWeb/Bindings'/(n+'.cpp');assert src.exists()
  cmd=template.copy();cmd[1:1]=['-I',str(STAGE/'generated')]
  if '-MF' in cmd:cmd[cmd.index('-MF')+1]=str(OUT/(n+'.d'))
  cmd[cmd.index('-c')+1]=str(src);cmd[cmd.index('-o')+1]=str(OUT/(n+'.o'))
  with (OUT/(n+'.log')).open('w') as f:r=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT)
  errors=[line for line in (OUT/(n+'.log')).read_text().splitlines() if 'error:' in line][:5]
  report[n]={'compiled':r.returncode==0,'errors':errors}
 (OUT/'report.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
