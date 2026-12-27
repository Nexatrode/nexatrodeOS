#!/usr/bin/env python3
"""Isolate upstream HTMLLinkElement lifecycle with a bounded package transport."""
import sys
import hashlib,json,shutil,sys,importlib.util,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
sys.path.append(str(ROOT/'experiments/ladybird-native-layout'))
from stage_validation import sync_tree,validate_base_manifest
BASE=ROOT/'build/ladybird-native-stylesheets';LAYOUT=ROOT/'build/ladybird-native-layout';STAGE=ROOT/'build/ladybird-native-scripts'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def validate_base():
 m=validate_base_manifest(BASE)
 for k in ('saved_data_used','network','storage','regular_vm_touched','pixel_wifi_touched'):assert not m[k]
 return m
def main():
 validate_base();assert not STAGE.exists() or (STAGE/'.disposable-build').exists()
 STAGE.mkdir(exist_ok=True);(STAGE/'.disposable-build').touch()
 for name in ('source','generated','profile','assets','idl','licenses'):
  sync_tree(BASE/name,STAGE/name)
 for name in ('input_handoff.h','stb_image.h','binding-profile.json'):shutil.copyfile(BASE/name,STAGE/name)
 from scripts_profile import prepare_scripts
 prepare_scripts(STAGE,ROOT,HERE,BASE,LAYOUT)
 from assets import generate
 generate(STAGE)
 print('PASS isolated upstream classic-script preparation')
if __name__=='__main__':main()
