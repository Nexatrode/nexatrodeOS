"""Deterministic synthetic assets only: no personal images or host file picker."""
import struct,zlib,json,subprocess,tempfile
from pathlib import Path
HERE=Path(__file__).resolve().parent
def chunk(t,p):return struct.pack('>I',len(p))+t+p+struct.pack('>I',zlib.crc32(t+p)&0xffffffff)
def png(w,h,rows):
 return b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,8,6,0,0,0))+chunk(b'IDAT',zlib.compress(rows,9))+chunk(b'IEND',b'')
def generate(stage):
 items={p.name:p.read_bytes() for p in sorted((HERE/'assets').iterdir()) if p.is_file()}
 # Generate exact byte-limit fixtures without committing whitespace padding.
 for name,size in (('exact-limit.js',65536),('over-limit.js',65537)):
  assert len(items[name])<=size;items[name]+=b' '*(size-len(items[name]))
 # Opaque red / green / blue bands plus an alpha checkerboard.
 w,h=96,48
 items['photo.png']=png(w,h,b''.join(b'\0'+b''.join(bytes(((224,51,72),(35,180,114),(43,97,220))[x//32]) +b'\xff' for x in range(w)) for y in range(h)))
 items['alpha.png']=png(w,h,b''.join(b'\0'+b''.join(bytes((220,53,155,128) if (x//12+y//12)%2 else (29,171,192,255)) for x in range(w)) for y in range(h)))
 items['corrupt.png']=b'\x89PNG\r\n\x1a\n'+b'not PNG data'
 items['oversize.png']=png(100000,100000,b'\0')
 with tempfile.TemporaryDirectory() as d:
  photo=Path(d)/'photo.jpg';subprocess.run(['magick','-size','96x48','xc:#e03348','-sampling-factor','1x1','-quality','95',str(photo)],check=True);items['photo.jpg']=photo.read_bytes()
 for n in range(18):items[f'burst-{n}.png']=png(1,1,b'\0\x11\x22\x33\xff')
 for n in range(8):items[f'large-{n}.png']=png(256,256,b''.join(b'\0'+bytes((20+n,90,140,255))*256 for y in range(256)))
 items['corrupt.jpg']=b'\xff\xd8truncated JPEG'
 # One exact-limit and one over-limit script are included alongside the
 # bounded image/stylesheet fixtures. Keep aggregate embedded test assets
 # bounded while testing the native 64 KiB per-resource cap.
 assert len(items)<=64 and sum(map(len,items.values()))<163840
 out=stage/'assets';out.mkdir(exist_ok=True)
 for name,data in items.items():(out/name).write_bytes(data)
 cpp=['// Generated from public synthetic fixture assets.\n#include "package_backend.h"\nnamespace NativePackage {\n']
 for i,(name,data) in enumerate(items.items()):cpp.append('static unsigned char const a%d[]={%s};\n'%(i,','.join(map(str,data))))
 cpp.append('Asset const assets[]={\n')
 for i,(name,data) in enumerate(items.items()):
  mime='text/css' if name.endswith('.css') else 'text/javascript' if name.endswith('.js') else 'image/jpeg' if name.endswith('.jpg') else 'image/png'
  cpp.append('{"resource://ladybird-demo/assets/%s"sv,"%s"sv,{a%d,sizeof(a%d)}},\n'%(name,mime,i,i))
 cpp.append('};\nsize_t const asset_count=sizeof(assets)/sizeof(assets[0]);\n}\n')
 (stage/'Assets.cpp').write_text(''.join(cpp))
 (stage/'assets-manifest.json').write_text(json.dumps({name:dict(size=len(data)) for name,data in items.items()},indent=2)+'\n')
