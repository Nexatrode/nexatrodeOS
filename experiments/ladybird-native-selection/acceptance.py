# SPDX-License-Identifier: BSD-2-Clause
"""Independent normative evidence, including every predecessor acceptance gate."""
import importlib.util,re
from prepare import CONTROLS_SOURCE
spec=importlib.util.spec_from_file_location('selection_controls_evidence',CONTROLS_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
API_KEYS=frozenset('api_present value_collapses_end backward start_adjusts_end end_adjusts_start nullable clamp_direction reversed select_all replace_selected mode_select mode_start mode_end mode_preserve invalid_range receiver utf16_range split_dom_preserved long_range_replace reset_clamp queued_not_inline queued_events'.split())
EDIT_KEYS=frozenset('edit_'+key for key in 'left right home end shift_left shift_right select_all replace erase_selected erase_next erase_pair erase_combining erase_zwj erase_split replace_at_limit reject_growth replace_long readonly_move readonly_edit cancel_key cancel_edit reentrant_range reentrant_readonly reentrant_focus readonly_all'.split())
SELECTION_KEYS=API_KEYS|EDIT_KEYS|frozenset('rejected_state_presented activation_readmission focus_readmission pointer_readmission programmatic_scroll_policy active_style_follow native_unicode_boundaries pointer_caret visible_caret_follow visible_selection_clip font_width_follow duplicate_identity offscreen_focus long_window_follow long_window_home detached_beforeinput bounded_view_ownership repeat_keyup reentrant_navigation too_long_recovery huge_cluster_recovery surrogate_preserved prefix_pair_preserved navigation_cleanup fresh_tab'.split())
SCANOUT_KEYS=frozenset('selection-activation-detached selection-pointer-hidden selection-dom-end selection-dom-home selection-active-style selection-api selection-editing selection-end-caret selection-highlight selection-font-width selection-offscreen-focus selection-long-end selection-long-home selection-too-long-error selection-huge-cluster-error selection-surrogate selection-split'.split())
PIXEL_KEYS=frozenset('selection-active-style selection-end-caret selection-highlight selection-font-width selection-long-end selection-long-home'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('development') is False,'focused/development evidence cannot publish acceptance'
 values=boot.get('selection',{});assert isinstance(values,dict) and SELECTION_KEYS<=set(values),SELECTION_KEYS-set(values)
 assert all(value is True for value in values.values())
 rejected=boot.get('rejection_pixels',{});assert type(rejected.get('activation_focus_pixels')) is int and rejected['activation_focus_pixels']==0 and rejected.get('pointer_background')=='f7f9fd'
 images=boot.get('scanout_sha256',{});assert SCANOUT_KEYS<=set(images),SCANOUT_KEYS-set(images)
 assert all(re.fullmatch('[0-9a-f]{64}',value) for value in images.values())
 pixels=boot.get('selection_pixels',{});assert isinstance(pixels,dict) and PIXEL_KEYS<=set(pixels)
 for name in PIXEL_KEYS:
  sample=pixels[name];assert isinstance(sample,dict) and {'087783','b5edf2','772211','escaped'}<=set(sample)
  assert all(type(value) is int and value>=0 for value in sample.values())
  assert sample['escaped']==0 and sample['772211']>10
  assert sample['b5edf2' if name=='selection-highlight' else '087783']>20

