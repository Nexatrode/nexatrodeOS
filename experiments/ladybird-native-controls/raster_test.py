# SPDX-License-Identifier: BSD-2-Clause
"""Run the real pinned-font rasterizer under sanitizers and count hidden work."""
import subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
class Raster(unittest.TestCase):
 def test_clipped_glyphs_do_not_rasterize_hidden_pixels(self):
  self.assertTrue((HERE/'raster.c').exists(),'owned clipped rasterizer missing')
  with tempfile.TemporaryDirectory(prefix='native-glyph-work-') as d:
   temp=Path(d);data=(ROOT/'build/ladybird-native-layout/assets/Roboto-Regular.ttf').read_bytes();(temp/'font_bytes.h').write_text('const unsigned char native_roboto_start[]={'+','.join(map(str,data))+'};\n')
   (temp/'microkit.h').write_text('''#include <stdint.h>
typedef unsigned microkit_channel;
typedef struct {unsigned label,count;} microkit_msginfo;
static inline microkit_msginfo microkit_msginfo_new(unsigned label,unsigned count){return (microkit_msginfo){label,count};}
static inline unsigned microkit_msginfo_get_label(microkit_msginfo m){return m.label;}
static inline unsigned microkit_msginfo_get_count(microkit_msginfo m){return m.count;}
static inline microkit_msginfo microkit_ppcall(unsigned c,microkit_msginfo m){(void)c;return m;}
static inline unsigned long microkit_mr_get(unsigned n){(void)n;return 0;}
static inline void microkit_notify(unsigned n){(void)n;}
''')
   out=temp/'test';subprocess.run(['cc','-std=c17','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(temp),'-I',str(HERE),'-I',str(ROOT/'build/ladybird-native-paint'),'-I',str(ROOT/'experiments/ladybird-native-images'),str(HERE/'raster_test.c'),'-o',str(out)],check=True);subprocess.run([out],check=True,timeout=30)
if __name__=='__main__':unittest.main()
