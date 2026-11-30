#!/usr/bin/env python3
"""Execute the same bounded C decoder used by the guest, with synthetic bytes."""
import ctypes, subprocess, tempfile, unittest, struct, zlib
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Decoder(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.tmp=tempfile.TemporaryDirectory();cls.work=Path(cls.tmp.name)
  source=HERE/'image.c'
  if not source.exists():source=ROOT/'experiments/ladybird-native-resources/image.c'
  (cls.work/'tracker.h').write_text('#include <stddef.h>\nvoid* watch_malloc(size_t);void* watch_realloc(void*,size_t);void watch_free(void*);\n')
  (cls.work/'tracker.c').write_text(r"""
#include <stdlib.h>
#include <stddef.h>
typedef union { size_t n; long double alignment; } Header;
static size_t live,peak,largest;
void* watch_malloc(size_t n){if(n>largest)largest=n;if(n>2097152 || live+n>2097152)return NULL;Header* h=malloc(sizeof(Header)+n);if(!h)return NULL;h->n=n;live+=n;if(live>peak)peak=live;return h+1;}
void watch_free(void* p){if(!p)return;Header* h=(Header*)p-1;live-=h->n;free(h);}
void* watch_realloc(void* p,size_t n){if(!p)return watch_malloc(n);if(n>largest)largest=n;Header* h=(Header*)p-1;size_t old=h->n;if(n>2097152 || live-old+n>2097152)return NULL;Header* q=realloc(h,sizeof(Header)+n);if(!q)return NULL;q->n=n;live=live-old+n;if(live>peak)peak=live;return q+1;}
size_t watch_peak(void){return peak;}size_t watch_largest(void){return largest;}size_t watch_live(void){return live;}void watch_reset(void){peak=live;largest=0;}
""")
  subprocess.run(['cc','-c','-fPIC','-O1','-include',str(cls.work/'tracker.h'),'-Dmalloc=watch_malloc','-Drealloc=watch_realloc','-Dfree=watch_free','-I',str(ROOT/'build/ladybird-native-scripts'),str(source),'-o',str(cls.work/'decoder.o')],check=True)
  subprocess.run(['cc','-shared','-fPIC',str(cls.work/'decoder.o'),str(cls.work/'tracker.c'),'-o',str(cls.work/'decoder.so')],check=True)
  cls.lib=ctypes.CDLL(str(cls.work/'decoder.so'));cls.decode=cls.lib.package_decode_png
  cls.decode.restype=ctypes.c_void_p;cls.decode.argtypes=[ctypes.c_void_p,ctypes.c_size_t,ctypes.POINTER(ctypes.c_int),ctypes.POINTER(ctypes.c_int)]
  cls.lib.package_free_png.argtypes=[ctypes.c_void_p]
  cls.lib.package_decode_work_peak.restype=ctypes.c_size_t
  for name in ('watch_peak','watch_largest','watch_live'):getattr(cls.lib,name).restype=ctypes.c_size_t
  subprocess.run(['magick','-size','96x48','xc:#e03348','-sampling-factor','1x1','-quality','95',str(cls.work/'photo.jpg')],check=True)
 def decode_bytes(self,b):
  w=ctypes.c_int();h=ctypes.c_int();p=self.decode(b,len(b),ctypes.byref(w),ctypes.byref(h))
  pixels=ctypes.string_at(p,w.value*h.value*4) if p else None
  if p:self.lib.package_free_png(p)
  return (w.value,h.value,pixels)
 def test_jpeg_pixels_and_dimensions(self):
  w,h,p=self.decode_bytes((self.work/'photo.jpg').read_bytes());self.assertIsNotNone(p,'JPEG support missing');self.assertEqual((w,h),(96,48));self.assertTrue(abs(p[0]-224)<5 and abs(p[1]-51)<5 and abs(p[2]-72)<5);self.assertEqual(p[3],255)
 def test_png_and_alpha(self):
  from assets import png
  w,h,p=self.decode_bytes(png(1,1,b'\0\x12\x34\x56\x80'));self.assertEqual((w,h,p),(1,1,b'\x12\x34\x56\x80'))
 def test_corrupt_and_limits(self):
  from assets import png
  for b in (b'',b'bad jpeg',b'\xff\xd8truncated',png(100000,100000,b'\0'),png(513,1,b'\0'),png(512,129,b'\0'),b'x'*65537):self.assertIsNone(self.decode_bytes(b)[2])
 def test_working_allocations_are_bounded(self):
  from assets import png
  declared=png(1,1,b'\0\x11\x22\x33\xff')[:33]+struct.pack('>I',1<<30)+b'IDAT'+b'\0'*4
  bomb=png(1,1,b'\0'*(8*1024*1024))
  for data in (declared,bomb):
   self.lib.watch_reset();self.assertIsNone(self.decode_bytes(data)[2]);self.assertLessEqual(self.lib.watch_largest(),2097152,'Codec attempted allocation above working budget');self.assertLessEqual(self.lib.watch_peak(),2097152);self.assertEqual(self.lib.watch_live(),0);self.assertLessEqual(self.lib.package_decode_work_peak(),2097152)
if __name__=='__main__':unittest.main()
