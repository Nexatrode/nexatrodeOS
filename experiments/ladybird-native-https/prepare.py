#!/usr/bin/env python3
"""Immutable classic-script prerequisite; owned native image source profile."""
import sys
import hashlib,json,shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from stage_validation import sync_tree,validate_base_manifest
BASE=ROOT/'build/ladybird-native-images';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-https'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=validate_base_manifest(BASE)
 assert not any(m[k] for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'))
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 for name in ('source','generated','profile','assets','idl','licenses'):
  sync_tree(BASE/name,STAGE/name)
 for name in ('input_handoff.h','stb_image.h','binding-profile.json'):shutil.copyfile(BASE/name,STAGE/name)
 for name in ('Assets.cpp','assets-manifest.json'):shutil.copyfile(BASE/name,STAGE/name)
 from fixture_server import prepare
 prepare(STAGE)
 from resource_loader_profile import prepare_loader
 prepare_loader(STAGE)
 print('PASS isolated native HTTPS preparation')
if __name__=='__main__':main()
