# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,json,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
NEW=set('flex-direction flex-wrap flex-grow flex-shrink flex-basis align-items align-self align-content justify-content row-gap column-gap min-width min-height max-width max-height order box-sizing'.split())
TYPOGRAPHY=set('line-height text-align'.split())
VISUAL=set('opacity transform box-shadow'.split())
class Profiles(unittest.TestCase):
 def module(self):
  p=HERE/'flex_profile.py';self.assertTrue(p.exists(),'native flex overlay API missing')
  spec=importlib.util.spec_from_file_location('flex_under_test',p);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def test_actual_policy_expands_flex_sizing_typography_and_visual_properties(self):
  m=self.module();old=m.parent.active_properties();actual=m.properties()
  expected=set(old.values())|NEW|TYPOGRAPHY|VISUAL
  self.assertEqual(set(actual.values()),expected);self.assertEqual(len(actual),len(expected))
  metadata=json.loads(m.parent.PROPERTIES.read_text()) if hasattr(m.parent,'PROPERTIES') else json.loads((ROOT/'build/ladybird-native-sites/source/Libraries/LibWeb/CSS/Properties.json').read_text())
  self.assertTrue(set(actual.values())<=set(metadata))
 def test_complete_shorthand_expansion(self):
  m=self.module();short=m.parent.safe_shorthands(m.properties());self.assertTrue({'flex','flex-flow','gap','place-content'}<=set(short.values()));self.assertNotIn('border',short.values());self.assertNotIn('background',short.values())
 def test_upstream_typography_properties_are_admitted(self):
  self.assertTrue(TYPOGRAPHY<=set(self.module().properties().values()))
 def test_upstream_visual_properties_are_admitted(self):
  self.assertTrue(VISUAL<=set(self.module().properties().values()))
 def test_actual_providers_restore_upstream_flex(self):
  m=self.module();e=m.ELEMENT.read_text();f=m.FORMATTING.read_text();c=m.NATIVE_CSS.read_text();before=(e,f,c)
  a,b,d=m.overlays(e,f,c)
  self.assertIn('allocate<Layout::Box>',a);self.assertIn('make<FlexFormattingContext>',b);self.assertIn('display.is_flex_inside()',d);self.assertIn('NativeFlex::admit',d);self.assertIn('parent_element()',d)
  self.assertIn('layout-display-unprovided',a);self.assertIn('formatting-context-unprovided',b);self.assertIn('This CSS display mode is not supported yet',d)
  self.assertEqual((m.ELEMENT.read_text(),m.FORMATTING.read_text(),m.NATIVE_CSS.read_text()),before)
 def test_drift_is_rejected(self):
  m=self.module()
  with self.assertRaises(AssertionError):m.overlays(m.ELEMENT.read_text().replace('if(display.is_none())return {};',''),m.FORMATTING.read_text(),m.NATIVE_CSS.read_text())
 def test_real_component_guard_is_inherited(self):
  m=self.module();text=m.parent.parser((ROOT/'build/ladybird-native-paint/profile/CSSParser.cpp').read_text());self.assertEqual(text.count('NativeInline::DepthGuard guard'),2);self.assertIn('CSS nesting exceeds native limit',text)
 def test_flex_depth_bounds(self):
  header=HERE/'flex_limits.h';self.assertTrue(header.exists(),'flex stack limit missing')
  with tempfile.TemporaryDirectory(prefix='native-flex-policy-') as d:
   out=Path(d)/'test';subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(HERE/'flex_limits_test.cpp'),'-o',str(out)],check=True);subprocess.run([out],check=True)
 def test_stable_paint_and_shared_frontmost_order(self):
  self.assertTrue((HERE/'paint_order.h').exists(),'order-modified paint/hit policy missing')
  program='''#include "paint_order.h"
#include <vector>
#include <cassert>
struct Item{int order,id;};
int main(){Item a{0,0},b{1,1},c{0,2},d{-2,3};std::vector<Item*> items{&a,&b,&c,&d};
NativeFlex::stable_order(items,[](auto* x){return x->order;});
assert(items[0]->id==3&&items[1]->id==0&&items[2]->id==2&&items[3]->id==1);
struct Hit{int x,w;};std::vector<Hit> hits{{0,100},{40,100}};
assert(NativeFlex::frontmost_index(hits,[](auto h){return 60>=h.x&&60<h.x+h.w;})==1);
assert(NativeFlex::frontmost_index(hits,[](auto h){return 10>=h.x&&10<h.x+h.w;})==0);
assert(NativeFlex::frontmost_index(hits,[](auto h){return 200>=h.x&&200<h.x+h.w;})==hits.size());
std::vector<Item*> empty;NativeFlex::stable_order(empty,[](auto* x){return x->order;});}
'''
  with tempfile.TemporaryDirectory(prefix='native-flex-order-') as d:
   source=Path(d)/'test.cpp';source.write_text(program);out=Path(d)/'test'
   subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I',str(HERE),str(source),'-o',str(out)],check=True);subprocess.run([out],check=True)
if __name__=='__main__':unittest.main()
