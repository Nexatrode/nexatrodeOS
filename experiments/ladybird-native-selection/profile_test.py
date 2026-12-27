# SPDX-License-Identifier: BSD-2-Clause
"""Run the owned generator against actual pinned providers and reject drift."""
import importlib.util,subprocess,tempfile,unittest
from pathlib import Path
HERE=Path(__file__).resolve().parent
class Profiles(unittest.TestCase):
 def test_replacement_painter_owns_navigation_document_callback(self):
  painter=(HERE/'painter.cpp').read_text()
  declaration='extern "C" void native_browser_document_created(Web::DOM::Document* document)'
  self.assertEqual(painter.count(declaration),1)
  for operation in ('NativePage::clear();','NativeScripts::retire();','NativeResources::retire();','NativeScripts::begin(*document);','NativeResources::start(*document);','NativePaint::resources_loading=true;'):
   self.assertIn(operation,painter)
 def api(self):
  path=HERE/'selection_profile.py';self.assertTrue(path.exists(),'native selection overlay missing')
  spec=importlib.util.spec_from_file_location('selection_under_test',path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
 def test_genuine_upstream_range_algorithms_and_preserved_providers(self):
  m=self.api();original=m.ASSOCIATED.read_text();upstream=m.UPSTREAM_ASSOCIATED.read_text();actual=m.associated_overlay(original)
  for signature in m.RANGE_METHODS:self.assertEqual(m.extract(actual,signature),m.extract(upstream,signature),signature)
  for signature in ('bool FormAssociatedElement::enabled() const',):
   self.assertEqual(m.extract(actual,signature),m.extract(original,signature))
  self.assertEqual(m.ASSOCIATED.read_text(),original)
 def test_input_keeps_intrinsic_control_and_restores_type_applicability(self):
  m=self.api();original=m.INPUT.read_text();actual=m.input_overlay(original);upstream=m.UPSTREAM_INPUT.read_text()
  for signature in m.INPUT_METHODS:self.assertEqual(m.extract(actual,signature),m.extract(upstream,signature),signature)
  for signature in ('WebIDL::UnsignedLong HTMLInputElement::size() const','GC::Ptr<Layout::Node> HTMLInputElement::create_layout_node('):
   self.assertEqual(m.extract(actual,signature),m.extract(original,signature))
  self.assertEqual(m.INPUT.read_text(),original)
 def test_value_selection_and_repaint_are_not_shadow_dependent(self):
  m=self.api();actual=m.input_overlay(m.INPUT.read_text());value=m.extract(actual,'WebIDL::ExceptionOr<void> HTMLInputElement::set_value(')
  self.assertIn('set_the_selection_range(m_value.length_in_code_units(),m_value.length_in_code_units());',value)
  self.assertNotIn('set_the_selection_range(m_text_node->length()',value)
  shadow=m.extract(actual,'void HTMLInputElement::update_shadow_tree()')
  self.assertIn('!m_text_node && !shadow_root()',shadow);self.assertIn('NativeSelection::changed(*this)',shadow)
  attribute=m.extract(actual,'void HTMLInputElement::form_associated_element_attribute_changed(')
  self.assertIn('relevant_value_was_changed()',attribute);self.assertIn('update_shadow_tree()',attribute)
  reset=m.extract(actual,'void HTMLInputElement::reset_algorithm()');self.assertIn('relevant_value_was_changed()',reset);self.assertIn('update_shadow_tree()',reset)
 def test_selection_uses_real_task_queue_and_native_repaint_boundary(self):
  m=self.api();actual=m.associated_overlay(m.ASSOCIATED.read_text());change=m.extract(actual,'void FormAssociatedTextControlElement::selection_was_changed(')
  self.assertIn('schedule_a_selectionchange_event',change);self.assertIn('NativeSelection::changed(element)',change)
  self.assertNotIn('VERIFY_NOT_REACHED',change);self.assertNotIn('text_paintable',change)
 def test_value_shrink_clamps_both_collapsed_endpoints(self):
  m=self.api();body=m.extract(m.associated_overlay(m.ASSOCIATED.read_text()),'void FormAssociatedTextControlElement::relevant_value_was_changed()')
  source='''#include <cstdint>
#include <cstddef>
#include <cassert>
struct Value {size_t length;size_t length_in_code_units()const{return length;}};
struct FormAssociatedTextControlElement {uint32_t m_selection_start,m_selection_end;Value value;Value relevant_value()const{return value;}void relevant_value_was_changed();};
'''+body+'''
int main(){
 FormAssociatedTextControlElement a{6,6,{5}};a.relevant_value_was_changed();assert(a.m_selection_start==5 && a.m_selection_end==5);
 FormAssociatedTextControlElement b{1,8,{4}};b.relevant_value_was_changed();assert(b.m_selection_start==1 && b.m_selection_end==4);
 FormAssociatedTextControlElement c{8,2,{3}};c.relevant_value_was_changed();assert(c.m_selection_start==3 && c.m_selection_end==2);
 FormAssociatedTextControlElement d{4,6,{0}};d.relevant_value_was_changed();assert(d.m_selection_start==0 && d.m_selection_end==0);
 FormAssociatedTextControlElement e{2,2,{5}};e.relevant_value_was_changed();assert(e.m_selection_start==2 && e.m_selection_end==2);
}'''
  with tempfile.TemporaryDirectory(prefix='native-selection-clamp-') as directory:
   path=Path(directory)/'test.cpp';path.write_text(source);binary=Path(directory)/'test'
   subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(path),'-o',str(binary)],check=True)
   result=subprocess.run([str(binary)],capture_output=True,text=True);self.assertEqual(result.returncode,0,result.stderr)
 def test_provider_drift_rejected_before_output(self):
  m=self.api()
  with self.assertRaises(AssertionError):m.associated_overlay(m.ASSOCIATED.read_text().replace('FormAssociatedTextControlElement::select()','FormAssociatedTextControlElement::renamed()'))
  with self.assertRaises(AssertionError):m.input_overlay(m.INPUT.read_text().replace('set_the_selection_range(m_text_node->length(), m_text_node->length());','provider changed'))
 def test_event_dispatch_preserves_queue_and_does_not_add_primary_paste(self):
  m=self.api();self.assertTrue(hasattr(m,'dispatch_overlay'),'native selection task boundary missing');original=m.DISPATCH.read_text();actual=m.dispatch_overlay(original)
  signature='void schedule_a_selectionchange_event(T& target, Document& document)'
  self.assertEqual(m.extract(actual,signature),m.extract(original,signature))
  signature='void fire_a_selectionchange_event(T& target, Document& document)';body=m.extract(actual,signature)
  self.assertIn('target.set_scheduled_selectionchange_event(false)',body);self.assertIn('target.dispatch_event(event)',body)
  self.assertNotIn('page_did_update_primary_selection',body);self.assertNotIn('selected_text()',body)
 def test_native_programmatic_focus_is_a_checked_backend_boundary(self):
  m=self.api();self.assertTrue(hasattr(m,'focus_overlay'),'native focus adapter missing')
  original=m.FOCUS.read_text();actual=m.focus_overlay(original)
  for name in ('focus','blur'):
   signature='void HTMLOrSVGOrMathMLElement<ElementBase>::'+name+'()'
   body=m.extract(actual,signature);self.assertIn('NativeFocus::request',body)
  self.assertIn('document().allow_focus()',m.extract(actual,'void HTMLOrSVGOrMathMLElement<ElementBase>::focus()'))
  signature='void HTMLOrSVGOrMathMLElement<ElementBase>::visit_edges('
  self.assertEqual(m.extract(actual,signature),m.extract(original,signature))
  with self.assertRaises(AssertionError):m.focus_overlay(original.replace('run_focusing_steps(static_cast<ElementBase*>(this), nullptr, FocusTrigger::Script);','drift'))
 def test_idl_comes_from_actual_interface(self):
  m=self.api();body=m.selection_idl();self.assertIn('attribute unsigned long? selectionStart;',body);self.assertIn('setRangeText(Utf16DOMString replacement);',body);self.assertIn('optional SelectionMode selectionMode = "preserve"',body);self.assertIn('setSelectionRange(unsigned long start, unsigned long end',body)
if __name__=='__main__':unittest.main()
