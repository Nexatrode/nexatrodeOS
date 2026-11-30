#!/usr/bin/env python3
"""Immutable classic-script prerequisite; owned native image source profile."""
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
BASE=ROOT/'build/ladybird-native-https';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-sites'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=json.loads((BASE/'build.json').read_text())
 assert not any(m[k] for k in ('saved_data_used','storage','regular_vm_touched','pixel_wifi_touched'))
 for group in ('inputs','port_sources'):
  for p,h in m[group].items():assert sha(Path(p))==h,p
 for p,h in m['artifacts'].items():assert sha(BASE/p)==h,p
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 for name in ('source','generated'):
  if not (STAGE/name).exists():shutil.copytree(BASE/name,STAGE/name)
 shutil.copytree(BASE/'profile',STAGE/'profile',dirs_exist_ok=True)
 for name in ('input_handoff.h','stb_image.h','binding-profile.json'):shutil.copyfile(BASE/name,STAGE/name)
 for name in ('assets','idl','licenses'):shutil.copytree(BASE/name,STAGE/name,dirs_exist_ok=True)
 for name in ('Assets.cpp','assets-manifest.json'):shutil.copyfile(BASE/name,STAGE/name)
 from parser_profile import prepare as parser_prepare
 parser_prepare(STAGE,ROOT,HERE)
 shutil.copyfile(HERE/'element_factory.cpp',STAGE/'profile/ElementFactory.cpp')
 from fixture_server import prepare
 prepare(STAGE)
 from resource_loader_profile import prepare_loader
 prepare_loader(STAGE)
 print('PASS isolated native HTTPS preparation')
if __name__=='__main__':main()
