# SPDX-License-Identifier: BSD-2-Clause
"""Bind Rust directory dependencies as well as individual compiler inputs."""
import hashlib,json,shlex
from pathlib import Path

def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def tree(directory):return {str(p.relative_to(directory)):sha(p) for p in sorted(directory.rglob('*')) if p.is_file()}
def capture(depfile,destination):
 dependencies=[Path(p) for p in shlex.split(depfile.read_text().replace('\\\n',' ').split(': ',1)[1])]
 files={};directories={}
 for path in dependencies:
  path=path.resolve()
  if path.is_dir():
   directories[str(path)]=tree(path)
   for name,digest in directories[str(path)].items():files[str((path/name).resolve())]=digest
  else:
   assert path.is_file(),str(path)+' missing Rust dependency';files[str(path)]=sha(path)
 result=dict(dependency_file=str(depfile.resolve()),dependency_sha256=sha(depfile),files=files,directories=directories)
 destination.write_text(json.dumps(result,indent=2)+'\n');return result
def validate(record_path):
 result=json.loads(record_path.read_text());assert sha(Path(result['dependency_file']))==result['dependency_sha256']
 for name,expected in result['directories'].items():
  directory=Path(name);assert directory.is_dir() and tree(directory)==expected,name+' Rust directory changed'
 for name,expected in result['files'].items():
  path=Path(name);assert path.is_file() and sha(path)==expected,name+' Rust input changed'
 return result
