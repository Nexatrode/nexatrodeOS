# SPDX-License-Identifier: BSD-2-Clause
"""Loopback fixture barriers, shared only by the disposable test controller."""
import json,threading,time
from pathlib import Path
_lock=threading.Lock();_pairs={};_stage=None
class Pair:
 def __init__(self):self.entered=threading.Event();self.release=threading.Event()
def configure(stage):
 global _stage
 release_all();_stage=Path(stage)
def note(action,path):
 if _stage:
  with _lock:
   with (_stage/'gate-events.jsonl').open('a') as f:f.write(json.dumps(dict(action=action,path=path,monotonic=time.monotonic()))+'\n')
def arm(path):
 assert path.startswith(('/blocking-','/completion-','/fragments-')) and path.endswith(('.js','.css','.png','.jpg','.html'))
 with _lock:
  old=_pairs.get(path);assert old is None or old.release.is_set(),'prior barrier still armed'
  _pairs[path]=Pair()
 note('armed',path)
def wait_entered(path,timeout=8):
 with _lock:pair=_pairs[path]
 assert pair.entered.wait(timeout),'fixture request did not reach '+path
def release(path):
 with _lock:pair=_pairs[path]
 pair.release.set();note('released',path)
def release_all():
 with _lock:pairs=list(_pairs.values())
 for pair in pairs:pair.release.set()
class Content(dict):
 def __getitem__(self,path):
  with _lock:pair=_pairs.get(path)
  if pair and not pair.release.is_set():
   pair.entered.set();note('entered',path)
   assert pair.release.wait(15),'fixture barrier exceeded its bounded wait'
  return super().__getitem__(path)
