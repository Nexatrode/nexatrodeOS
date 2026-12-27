# SPDX-License-Identifier: BSD-2-Clause
"""Required acceptance evidence, independent of what a producer happens to emit."""
import re
INLINE_KEYS=frozenset('static_attribute initial_cascade_identity named important custom-property legacy_null_conversion putforwards removed_attribute hidden attribute_sink_guard replaced detached_declaration reattached_declaration exact_text_bound limit_4097 limit_css-text limit_value limit_name limit_storage history_after_mutation retired_gc box_model_routes shorthand_roundtrip depth_attribute depth_css_text depth_value depth_stylesheet depth_literals'.split())
HISTORY_KEYS=frozenset('first_web_navigation_replaces_native_start three_offsets reload_preserves_forward truncate_forward failed_push_keeps_branch back_cancels_pending_push stop_no_commit rapid_back reverse_pending_traversal failed_traversal_retry delayed_layout_restore manual_override packaged_scroll bounded_eviction redirect_single_entry safe_error_entry cleanup'.split())
FOCUS_KEYS=frozenset('fresh_reverse_tab first_duplicate_does_not_jump offscreen_idless_edit offscreen_duplicate_click reverse_tab same_control_wrap'.split())
SCANOUT_KEYS=frozenset('https-controls history-restored fresh-reverse-focus idless-focus duplicate-focus reverse-focus single-focus same-control-wrap inline-static inline-initial inline-named inline-important inline-custom-property inline-putforwards inline-hidden inline-replaced inline-detached inline-reattached inline-boundary inline-limit-4097 inline-limit-css-text inline-limit-value inline-limit-name inline-limit-storage inline-box-attribute inline-box-updated inline-box-css-text inline-roundtrip inline-depth-attribute inline-depth-css-text inline-depth-value inline-depth-stylesheet inline-depth-literals'.split())
def require_evidence(boot):
 assert boot.get('passed') is True and boot.get('development') is False
 assert len(boot.get('checks',[]))>=32
 for name,required in (('inline_style',INLINE_KEYS),('history',HISTORY_KEYS),('focus',FOCUS_KEYS)):
  values=boot.get(name,{});assert isinstance(values,dict) and required<=set(values),(name,required-set(values))
  assert all(value is True for value in values.values()),name
 images=boot.get('scanout_sha256',{});assert isinstance(images,dict) and SCANOUT_KEYS<=set(images),SCANOUT_KEYS-set(images)
 assert all(re.fullmatch('[0-9a-f]{64}',value) for value in images.values())
