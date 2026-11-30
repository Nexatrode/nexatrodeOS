# SPDX-License-Identifier: BSD-2-Clause
"""Bind owned compile inputs and actual dependencies to the binaries tested."""
import hashlib,json,shlex
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def hashes(paths):return {str(p.resolve()):sha(p) for p in paths}
def inventory(here,stage):
 paths=[p for p in here.rglob('*') if p.is_file() and (p.suffix in ('.h','.hpp','.inc','.cpp','.c') or p.name in ('build.py','fingerprint.py'))]
 paths += [p for p in stage.iterdir() if p.is_file() and p.suffix in ('.h','.hpp','.inc')]
 return hashes(paths)
def begin(here,stage,extra):
 return dict(inventory=inventory(here,stage),inputs=hashes(extra))
def dependencies(path):
 text=path.read_text().replace('\\\n',' ')
 return [Path(p) for p in shlex.split(text.split(': ',1)[1])]
def finish(here,stage,before,deps,outputs):
 assert before['inventory']==inventory(here,stage),'owned inputs changed during build'
 for path,digest in before['inputs'].items():assert sha(Path(path))==digest,path
 inputs=dict(before['inputs']);inputs.update(hashes(deps))
 record=dict(inventory=before['inventory'],inputs=inputs,outputs=hashes(outputs))
 (stage/'compile-fingerprints.json').write_text(json.dumps(record,indent=2)+'\n')
 return record
def validate(here,stage):
 record=json.loads((stage/'compile-fingerprints.json').read_text())
 assert record['inventory']==inventory(here,stage),'owned sources/header inventory changed after compilation'
 assert record['outputs'],'no compiled outputs'
 for group in ('inputs','outputs'):
  for path,digest in record[group].items():assert sha(Path(path))==digest,path
 return record
