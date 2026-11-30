# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,re
from prepare import FLEX_SOURCE
spec=importlib.util.spec_from_file_location('controls_parent_evidence',FLEX_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
CONTROL_KEYS=frozenset('default_intrinsic default_value_visible default_button_surface native_typing native_button size_attributes size_api dynamic_size font_mutation author_box_model author_text_color value_clipped long_value_preserved disabled_readonly flex_controls font_bounds min_max_constraints raster_work_bounded unsupported_recovery huge_size hidden_controls navigation_cleanup'.split())
SCANOUT_KEYS=frozenset('controls-default controls-sizes controls-api controls-font-mutated controls-author controls-clip controls-disabled controls-flex controls-limits controls-work controls-font-4 controls-font-96 controls-font-0-error controls-font-3-error controls-font-97-error controls-font-1000-error controls-unsupported-error controls-huge controls-huge-reset controls-hidden'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 values=boot.get('controls',{});assert isinstance(values,dict) and CONTROL_KEYS<=set(values),CONTROL_KEYS-set(values)
 assert all(v is True for v in values.values())
 images=boot.get('scanout_sha256',{});assert SCANOUT_KEYS<=set(images),SCANOUT_KEYS-set(images)
 assert all(re.fullmatch('[0-9a-f]{64}',v) for v in images.values())
 work=boot.get('raster_work',{});assert set(('calls','culled','bitmaps','bitmap_pixels','pixels'))<=set(work)
 assert all(type(v) is int and v>=0 for v in work.values()) and work['calls']>0 and work['culled']<=work['calls']
 assert work['bitmaps']<=128 and work['bitmap_pixels']<=1000000 and work['pixels']<=100000
