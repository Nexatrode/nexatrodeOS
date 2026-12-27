#!/usr/bin/env python3
"""Add pinned no-std tiny-skia to an explicitly copied experimental Rust port."""
import os,shutil,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2]
PORT=ROOT/'build/ladybird-tokenizer-candidate/port'
assert PORT.is_dir()
crate=PORT/'Libraries/LibJS/Rust'
cargo=crate/'Cargo.toml';s=cargo.read_text();line='tiny-skia = { version="=0.11.4", default-features=false, features=["no-std-float"] }'
if line not in s:
 assert s.count('[dependencies]')==1;s=s.replace('[dependencies]','[dependencies]\n'+line);cargo.write_text(s)
source=crate/'src/lib.rs';s=source.read_text();include='include!("svg_raster_native.rs");'
if include not in s:source.write_text(s+'\n'+include+'\n')
shutil.copyfile(Path(__file__).with_name('svg_raster_native.rs'),crate/'src/svg_raster_native.rs')
if os.getenv('LADYBIRD_SVG_ARC_CANDIDATE'):
 arc=Path(__file__).with_name('arc-conversion');dest=PORT/'native-svg-arc'
 if dest.exists():shutil.rmtree(dest)
 shutil.copytree(arc,dest,ignore=shutil.ignore_patterns('target'))
 s=cargo.read_text();line='nexatrode-svg-arc = { path="../../../native-svg-arc" }'
 if line not in s:cargo.write_text(s.replace('[dependencies]','[dependencies]\n'+line))
 source=crate/'src/lib.rs';s=source.read_text();include='include!("svg_arc_bridge.rs");'
 if include not in s:source.write_text(s+'\n'+include+'\n')
 shutil.copyfile(Path(__file__).with_name('svg_arc_bridge.rs'),crate/'src/svg_arc_bridge.rs')
 lock=Path(__file__).with_name('svg-raster-arc-Cargo.lock')
 if lock.exists():shutil.copyfile(lock,PORT/'Cargo.lock')
else:
 s=cargo.read_text();cargo.write_text(s.replace('nexatrode-svg-arc = { path="../../../native-svg-arc" }\n',''))
 s=source.read_text();source.write_text(s.replace('include!("svg_arc_bridge.rs");\n',''))
 shutil.copyfile(Path(__file__).with_name('svg-raster-Cargo.lock'),PORT/'Cargo.lock')
print('Prepared isolated no-std tiny-skia candidate')
