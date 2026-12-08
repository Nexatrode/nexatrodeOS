#!/usr/bin/env python3
"""Durable local Wi-Fi inputs/evidence; disposable compiler targets only in cache.

Historical files are never rewritten. A snapshot verifies archived bytes, not a
fresh run of an old verifier against a different source revision. No device I/O.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import tempfile

ROOT = Path(__file__).resolve().parents[2]
RELOCATIONS = {
 'sunfish-native-wifi': 'evidence/sunfish-native-wifi',
 'pixel-sunfish': 'inputs/pixel-sunfish',
 'sunfish-mobian-comparison': 'evidence/sunfish-mobian-comparison',
 'microkit-src-2.3.1-sunfish': 'toolchains/microkit-src-2.3.1-sunfish',
 'sel4-src-16.0-sunfish': 'toolchains/sel4-src-16.0-sunfish',
 'sel4-venv': 'toolchains/sel4-venv',
}

def digest(f):
 with Path(f).open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()

def atomic_json(f,value,*,exclusive=False):
 f=Path(f);f.parent.mkdir(parents=True,exist_ok=True)
 fd,name=tempfile.mkstemp(prefix='.wifi-',dir=f.parent)
 try:
  with os.fdopen(fd,'w')as stream:json.dump(value,stream,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
  if exclusive:rename_noreplace(name,f)
  else:os.replace(name,f)
 finally:
  if os.path.exists(name):os.unlink(name)

def label(value):
 if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]*',value):raise ValueError('invalid release label')
 return value

def release_path(root,name):return Path(root)/'.wifi/releases'/label(name)
def target_path(root,name):return Path(root)/'.cache/sunfish-wifi-build'/label(name)

def check_parents(root,path):
 for parent in [path,*path.parents]:
  if parent==root:break
  if parent.is_symlink():raise ValueError('unexpected symlink in workspace path: '+str(parent))

def rename_noreplace(src,dst):
 """Atomic directory relocation; never replace even an empty destination."""
 import ctypes,errno,sys
 libc=ctypes.CDLL(None,use_errno=True);a=os.fsencode(src);b=os.fsencode(dst)
 if sys.platform=='darwin':
  call=libc.renamex_np;call.argtypes=[ctypes.c_char_p,ctypes.c_char_p,ctypes.c_uint];result=call(a,b,4) # RENAME_EXCL
 elif sys.platform.startswith('linux')and hasattr(libc,'renameat2'):
  call=libc.renameat2;call.argtypes=[ctypes.c_int,ctypes.c_char_p,ctypes.c_int,ctypes.c_char_p,ctypes.c_uint];result=call(-100,a,-100,b,1) # RENAME_NOREPLACE
 else:raise OSError(errno.ENOTSUP,'atomic non-replacing rename unavailable')
 if result!=0:
  code=ctypes.get_errno();raise OSError(code,os.strerror(code),str(dst))

def prepare(root):
 root=Path(root).resolve();vault=root/'.wifi';check_parents(root,vault);check_parents(root,root/'.cache')
 journal=vault/'storage-registry.json';check_parents(root,journal)
 if journal.exists():
  existing=json.loads(journal.read_text())
  if not isinstance(existing,dict):raise ValueError('unrecognized storage ownership journal')
  allowed={str(root/'.cache'/name)for name in RELOCATIONS}
  if existing!={'version':1,'pending':existing.get('pending'),'relocations':RELOCATIONS}or existing.get('pending')not in allowed|{None}:raise ValueError('unrecognized storage ownership journal')
 pairs=[]
 # Validate the complete move set before changing any source directory.
 for old,new in RELOCATIONS.items():
  src=root/'.cache'/old;dst=vault/new;check_parents(root,dst)
  if src.is_symlink():
   if src.resolve()!=dst.resolve():raise ValueError('unrelated cache link: '+str(src))
  elif src.exists() and dst.exists():raise FileExistsError('both source and durable destination exist: '+old)
  elif src.exists() and not src.is_dir():raise ValueError('cache source is not a directory: '+old)
  if dst.exists()and not dst.is_dir():raise ValueError('durable destination is not a directory')
  pairs.append((src,dst,src.lstat()if src.exists()and not src.is_symlink()else None))
 vault.mkdir(mode=0o700,exist_ok=True);vault.chmod(0o700)
 if not journal.exists():atomic_json(journal,{'version':1,'pending':None,'relocations':RELOCATIONS},exclusive=True)
 for src,dst,before in pairs:
  if src.exists()and not src.is_symlink():
   current=src.lstat()
   if before is None or(current.st_dev,current.st_ino)!=(before.st_dev,before.st_ino):raise ValueError('cache source changed during preparation')
   dst.parent.mkdir(parents=True,exist_ok=True);rename_noreplace(src,dst)
  if dst.is_dir()and not src.is_symlink():
   src.parent.mkdir(parents=True,exist_ok=True);src.symlink_to(dst,target_is_directory=True)
 return vault

def collect_bindings(p,manifest,add,load):
 if not manifest.get('verification_complete')or manifest.get('device_actions')!=[]:raise ValueError('not a completed offline release')
 if 'source-bindings.json'not in manifest['artifacts']:raise ValueError('release omits source bindings')
 for name,v in manifest['artifacts'].items():
  rel=Path(name)
  if rel.is_absolute()or '..'in rel.parts:raise ValueError('artifact path escapes profile')
  f=p/rel
  add(f,v['sha256'],v['bytes'])
 for f,h in load(p/'source-bindings.json').items():add(f,h)
 if 'preserved-parent.json'in manifest['artifacts']:
  v=load(p/'preserved-parent.json');add(Path(v['profile'])/'manifest.json',v['manifest_sha256'])
  for f,h in v['files'].items():add(f,h)
 if 'review-resolution.json'in manifest['artifacts']:
  v=load(p/'review-resolution.json');frozen=load(p/'review-inputs.json');add(p/'review-inputs.json',v['review_inputs_sha256'])
  for f,h in v['final_inputs'].items():add(f,h)
  for f,saved in v['original_snapshots'].items():add(saved,frozen[f])
 if 'release-package-bindings.json'in manifest['artifacts']:
  for v in load(p/'release-package-bindings.json')['sdk_live_bindings'].values():add(v['path'],v['sha256'])
 if 'native-inputs.json'in manifest['artifacts']:
  for f,v in load(p/'native-inputs.json')['exact_blobs'].items():add(f,v['sha256'])

def snapshot(root,profile):
 root=Path(root).resolve();p=Path(profile).absolute();manifest=json.loads((p/'manifest.json').read_text());bindings={}
 def add(path,expected,size=None):
  path=Path(path).absolute();key=str(path)
  if not re.fullmatch('[0-9a-f]{64}',expected):raise ValueError('invalid digest')
  if key in bindings:
   if bindings[key]!=expected:raise ValueError('conflicting digest for '+key)
   return
  if not path.is_file()or(size is not None and path.stat().st_size!=size)or digest(path)!=expected:raise ValueError('missing/changed bound input: '+key)
  bindings[key]=expected
 add(p/'manifest.json',digest(p/'manifest.json'))
 collect_bindings(p,manifest,add,lambda f:json.loads(f.read_text()))
 vault=root/'.wifi';check_parents(root,vault);objects=vault/'objects/sha256';check_parents(root,objects);check_parents(root,vault/'snapshots');objects.mkdir(parents=True,exist_ok=True);vault.chmod(0o700);inventory={}
 for f,h in bindings.items():
  src=Path(f);dst=objects/h;check_parents(root,dst)
  if dst.exists():
   if digest(dst)!=h:raise ValueError('corrupt existing archival object')
  else:
   fd,name=tempfile.mkstemp(prefix='.object-',dir=objects);os.close(fd)
   try:
    # clonefile/copy-on-write is an optimization only; verification is content based.
    if shutil.which('cp')and os.uname().sysname=='Darwin':result=os.spawnvp(os.P_WAIT,'cp',['cp','-c',str(src),name])
    else:result=1
    if result:shutil.copyfile(src,name)
    if digest(name)!=h:raise ValueError('input changed while snapshotting: '+f)
    Path(name).chmod(0o400);rename_noreplace(name,dst)
   finally:
    if os.path.exists(name):os.unlink(name)
  inventory[h]={'bytes':src.stat().st_size}
 index=vault/'snapshots'/(label(p.name)+'.json');value={'version':1,'purpose':'archived byte integrity, not fresh execution','profile':str(p),'source_revision':manifest['source_revision'],'manifest_sha256':bindings[str(p/'manifest.json')],'bindings':bindings,'objects':inventory}
 if index.exists()and json.loads(index.read_text())!=value:raise FileExistsError('immutable snapshot index already exists')
 check_parents(root,index)
 if not index.exists():atomic_json(index,value,exclusive=True)
 verify_snapshot(root,index);return index

def verify_snapshot(root,index):
 root=Path(root).resolve();v=json.loads(Path(index).read_text());objects=root/'.wifi/objects/sha256'
 if v.get('version')!=1 or not v.get('bindings')or not v.get('objects'):raise ValueError('incomplete archival index')
 if set(v['objects'])!=set(v['bindings'].values()):raise ValueError('incomplete archival object inventory')
 for h,entry in v['objects'].items():
  if not re.fullmatch('[0-9a-f]{64}',h):raise ValueError('invalid object digest')
  f=objects/h;check_parents(root,f)
  if not f.is_file()or f.stat().st_size!=entry['bytes']or digest(f)!=h:raise ValueError('missing/changed archival object: '+h)
 if v['bindings'].get(str(Path(v['profile'])/'manifest.json'))!=v['manifest_sha256']:raise ValueError('manifest is not bound')
 expected={};p=Path(v['profile'])
 def add(path,h,size=None):
  key=str(Path(path).absolute())
  if key in expected and expected[key]!=h:raise ValueError('conflicting archived binding')
  if v['bindings'].get(key)!=h or h not in v['objects']:raise ValueError('missing expected archival binding: '+key)
  if size is not None and v['objects'][h]['bytes']!=size:raise ValueError('archived artifact size differs')
  expected[key]=h
 def load(path):
  h=v['bindings'].get(str(Path(path).absolute()))
  if h is None:raise ValueError('missing bound metadata: '+str(path))
  return json.loads((objects/h).read_text())
 add(p/'manifest.json',v['manifest_sha256']);collect_bindings(p,load(p/'manifest.json'),add,load)
 if expected!=v['bindings']:raise ValueError('incomplete or extra archival bindings')

 return True

def verify_baseline(root):
 root=Path(root).resolve();pin=json.loads((root/'platforms/sunfish/wifi-storage-baseline.json').read_text())
 if pin.get('version')!=1:raise ValueError('unsupported tracked storage baseline')
 index=root/'.wifi/snapshots'/(label(pin['profile'])+'.json')
 if digest(index)!=pin['snapshot_index_sha256']:raise ValueError('archival index differs from tracked baseline')
 v=json.loads(index.read_text());p=Path(v['profile'])
 if v['source_revision']!=pin['source_revision']or v['manifest_sha256']!=pin['manifest_sha256']or v['bindings'].get(str(p/'fastboot.img'))!=pin['image_sha256']:raise ValueError('archived release identity differs from tracked baseline')
 return verify_snapshot(root,index)

def main():
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--root',type=Path,default=ROOT);sub=parser.add_subparsers(dest='command',required=True)
 sub.add_parser('prepare');sub.add_parser('status');sub.add_parser('verify-baseline');x=sub.add_parser('snapshot');x.add_argument('profile',type=Path);x=sub.add_parser('verify-snapshot');x.add_argument('index',type=Path);a=parser.parse_args()
 if a.command=='prepare':print(prepare(a.root))
 elif a.command=='snapshot':print(snapshot(a.root,a.profile))
 elif a.command=='verify-snapshot':verify_snapshot(a.root,a.index);print('Archived objects verified independently of cache/current source')
 elif a.command=='verify-baseline':verify_baseline(a.root);print('Tracked release identity and complete archived closure verified')
 else:
  for old,new in RELOCATIONS.items():print(old,'durable'if(a.root/'.wifi'/new).is_dir()else'not migrated')
if __name__=='__main__':main()
