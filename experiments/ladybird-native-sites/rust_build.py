# SPDX-License-Identifier: BSD-2-Clause
import json,os,subprocess,shutil
from pathlib import Path

def objects_to_append(objects,replacement_values,omit=()):
 replaced=set(replacement_values);omitted=set(omit)
 return [obj for obj in objects if obj not in replaced and obj not in omitted]

def unique_jobs(jobs):
 seen={};result=[]
 for name,source in jobs:
  source=Path(source);canonical=source.resolve()
  if name in seen:
   if seen[name]!=canonical:raise ValueError(f'build job {name} maps to multiple source files: {seen[name]} and {canonical}')
   continue
  seen[name]=canonical;result.append((name,source))
 return result

def restore_libweb_ffi_headers(target,generated):
 outputs=[path for path in target.glob('aarch64-nexatrode/release/build/libweb_rust/*/out')
  if (path/'RustFFI.h').is_file() and (path/'HTML/Parser/RustFFI.h').is_file()]
 if not outputs:raise RuntimeError('no LibWeb Rust FFI output directory was generated')
 # Cargo may build LibWeb Rust for more than one feature set, leaving multiple
 # build-script OUT_DIRs. Use the one emitted by the latest build invocation.
 outputs.sort(key=lambda path:(path/'RustFFI.h').stat().st_mtime_ns,reverse=True)
 generated.mkdir(parents=True,exist_ok=True)
 for relative in ('RustFFI.h','HTML/Parser/RustFFI.h'):
  destination=generated/relative;destination.parent.mkdir(parents=True,exist_ok=True)
  shutil.copyfile(outputs[0]/relative,destination)

def validate_ffi_headers(generated):
 parser_ffi=generated/'HTML/Parser/RustFFI.h'
 if not (generated/'RustFFI.h').is_file() or not parser_ffi.is_file():
  raise AssertionError('generated LibWeb Rust FFI headers are missing')
 assert 'rust_css_tokenize' in (generated/'RustFFI.h').read_text()
 assert 'rust_detect_encoding' in parser_ffi.read_text()

def enable_native_libweb_rust(stage):
 port=stage/'port'
 workspace=port/'Cargo.toml';workspace_text=workspace.read_text()
 marker='"Libraries/LibURL/Rust","native-fonts"'
 if '"Libraries/LibWeb/Rust"' not in workspace_text:
  assert workspace_text.count(marker)==1
  workspace_text=workspace_text.replace(marker,'"Libraries/LibURL/Rust","Libraries/LibWeb/Rust","native-fonts"')
  workspace.write_text(workspace_text)

 web_package=port/'Libraries/LibWeb/Rust/Cargo.toml';package_text=web_package.read_text()
 package_text=package_text.replace('crate-type = ["staticlib"]','crate-type = ["rlib"]')
 if 'std = { package="nexatrode-libjs-std"' not in package_text:
  marker='[dependencies]\n'
  assert package_text.count(marker)==1
  package_text=package_text.replace(marker,marker+'std = { package="nexatrode-libjs-std", path="../../../rust-compat" }\n')
 web_package.write_text(package_text)

 web_root=port/'Libraries/LibWeb/Rust/src/lib.rs';root_text=web_root.read_text()
 if not root_text.startswith('#![no_std]'):
  marker='/*\n * Copyright (c) 2026-present, the Ladybird developers.\n *\n * SPDX-License-Identifier: BSD-2-Clause\n */\n'
  assert root_text.startswith(marker)
  prelude='''#![no_std]
#[macro_use]
extern crate alloc;
#[macro_use]
extern crate std;
#[allow(unused_imports)]
use std::prelude::*;
'''
  root_text=prelude+root_text
 allocator='#[path = "../../../RustAllocator.rs"]\nmod rust_allocator;\n'
 root_text=root_text.replace(allocator,'')
 web_root.write_text(root_text)

 css=port/'Libraries/LibWeb/Rust/src/css_tokenizer.rs';css_text=css.read_text()
 css_text=css_text.replace('use std::char;','use core::char;')
 if 'use std::prelude::*;' not in css_text:
  marker='use core::char;\n'
  assert css_text.count(marker)==1
  css_text=css_text.replace(marker,marker+'#[allow(unused_imports)]\nuse std::prelude::*;\n')
 css.write_text(css_text)

 js_package=port/'Libraries/LibJS/Rust/Cargo.toml';js_package_text=js_package.read_text()
 tokenizer='libweb_html_tokenizer={path="../../LibWeb/HTML/Parser/Rust"}\n'
 if 'libweb_rust={path="../../LibWeb/Rust"}' not in js_package_text:
  assert js_package_text.count(tokenizer)==1
  js_package_text=js_package_text.replace(tokenizer,tokenizer+'libweb_rust={path="../../LibWeb/Rust"}\n')
  js_package.write_text(js_package_text)
 js_root=port/'Libraries/LibJS/Rust/src/lib.rs';js_root_text=js_root.read_text()
 if 'extern crate libweb_rust;' not in js_root_text:
  marker='extern crate libweb_html_tokenizer;\n'
  assert js_root_text.count(marker)==1
  js_root.write_text(js_root_text.replace(marker,marker+'extern crate libweb_rust;\n'))

def enable_native_svg_raster(stage):
 root=Path(__file__).resolve().parents[2]
 crate=stage/'port/Libraries/LibJS/Rust'
 package=crate/'Cargo.toml';package_text=package.read_text()
 dependency='tiny-skia = { version="=0.11.4", default-features=false, features=["no-std-float"] }'
 if dependency not in package_text:
  marker='[dependencies]\n'
  assert package_text.count(marker)==1
  package.write_text(package_text.replace(marker,marker+dependency+'\n'))
 source=crate/'src/lib.rs';source_text=source.read_text()
 include='include!("svg_raster_native.rs");'
 if include not in source_text:source.write_text(source_text+'\n'+include+'\n')
 shutil.copyfile(root/'experiments/ladybird-native-network-next/svg_raster_native.rs',crate/'src/svg_raster_native.rs')
 package_text=package.read_text()
 arc_dependency='nexatrode-svg-arc = { path="../../../native-svg-arc" }'
 if arc_dependency not in package_text:
  package.write_text(package_text.replace('[dependencies]\n','[dependencies]\n'+arc_dependency+'\n',1))
 arc_root=stage/'port/native-svg-arc'
 if arc_root.exists():shutil.rmtree(arc_root)
 shutil.copytree(root/'experiments/ladybird-native-network-next/arc-conversion',arc_root,ignore=shutil.ignore_patterns('target'))
 source=crate/'src/lib.rs';source_text=source.read_text()
 include='include!("svg_arc_bridge.rs");'
 if include not in source_text:source.write_text(source_text+'\n'+include+'\n')
 shutil.copyfile(root/'experiments/ladybird-native-network-next/svg_arc_bridge.rs',crate/'src/svg_arc_bridge.rs')

def build(stage):
 enable_native_libweb_rust(stage)
 crate=stage/'port/Libraries/LibJS/Rust'
 package=crate/'Cargo.toml'
 dependency='dlmalloc = { version = "=0.2.14", default-features = false }'
 package_text=package.read_text()
 if dependency not in package_text:
  package.write_text(package_text.replace('[dependencies]\n','[dependencies]\n'+dependency+'\n',1))
 root=Path(__file__).resolve().parents[2]
 source=crate/'src/lib.rs'
 source_text=source.read_text()
 if 'mod native_allocator;' not in source_text:
  source.write_text(source_text+'\nmod native_allocator;\n')
 shutil.copyfile(root/'experiments/ladybird-native-sites/native_allocator.rs',crate/'src/native_allocator.rs')
 if os.getenv('LADYBIRD_NATIVE_SVG_IMAGES_CANDIDATE','1')!='0':
  enable_native_svg_raster(stage)
 if os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0':
  root=Path(__file__).resolve().parents[2]
  package=stage/'port/Libraries/LibJS/Rust/Cargo.toml'
  package_text='\n'.join(line for line in package.read_text().splitlines() if not line.startswith(('sha1 = ','sha2 = ')))+'\n'
  marker='foldhash = { version="0.1", default-features=false }'
  assert package_text.count(marker)==1
  package.write_text(package_text.replace(marker,marker+'\nsha1 = { version = "=0.10.7", default-features = false }\nsha2 = { version = "=0.10.9", default-features = false }'))
  source=stage/'port/Libraries/LibJS/Rust/src/lib.rs'
  source_text='\n'.join(line for line in source.read_text().splitlines() if line!='mod nexatrode_native_crypto;')+'\n';marker='pub mod fast_hash;'
  assert source_text.count(marker)==1
  source.write_text(source_text.replace(marker,'mod nexatrode_native_crypto;\n'+marker))
  shutil.copyfile(root/'experiments/ladybird-native-crypto/native_crypto.rs',stage/'port/Libraries/LibJS/Rust/src/nexatrode_native_crypto.rs')
  lock=['cargo','+nightly-2026-09-25','generate-lockfile','--offline','--manifest-path',str(stage/'port/Cargo.toml')]
  with (stage/'native-crypto-lock.log').open('w') as out:subprocess.run(lock,check=True,stdout=out,stderr=subprocess.STDOUT)
 cmd=['cargo','+nightly-2026-09-25','build','--offline','--locked','--release','-Zjson-target-spec','-Zbuild-std=core,alloc,compiler_builtins','-Zbuild-std-features=compiler-builtins-mem','--manifest-path',str(stage/'port/Cargo.toml'),'--target',str(stage/'aarch64-nexatrode.json'),'-p','libjs_rust']
 lock=['cargo','+nightly-2026-09-25','generate-lockfile','--offline','--manifest-path',str(stage/'port/Cargo.toml')]
 with (stage/'libweb-rust-lock.log').open('w') as out:subprocess.run(lock,check=True,stdout=out,stderr=subprocess.STDOUT)
 (stage/'rust-command.json').write_text(json.dumps(cmd,indent=2)+'\n')
 with (stage/'rust-build.log').open('w') as out:
  result=subprocess.run(cmd,env=dict(os.environ,CARGO_TARGET_DIR=str(stage/'rust-target'),FFI_OUTPUT_DIR=str(stage/'generated/LibWeb')),stdout=out,stderr=subprocess.STDOUT)
 if result.returncode:raise RuntimeError((stage/'rust-build.log').read_text()[-5000:])
 restore_libweb_ffi_headers(stage/'rust-target',stage/'generated/LibWeb')
 validate_ffi_headers(stage/'generated/LibWeb')
