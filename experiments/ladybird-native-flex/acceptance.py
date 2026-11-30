# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,re
from prepare import INLINE_SOURCE
spec=importlib.util.spec_from_file_location('flex_parent_evidence',INLINE_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
FLEX_KEYS=frozenset('row column row-reverse column-reverse grow shrink align order minmax border inline intrinsic percentage overlap_paint_and_click dom_tab_order wrap_rewrap nested replaced_image anonymous_text cssom native_controls depth_boundary depth_recovery unsupported_recovery history retired_gc'.split())
SCANOUT_KEYS=frozenset('flex-row flex-column flex-row-reverse flex-column-reverse flex-grow flex-shrink flex-align flex-order flex-minmax flex-border flex-inline flex-intrinsic flex-percentage flex-overlap flex-overlap-tie flex-wrap flex-rewrap flex-nested flex-image flex-text flex-cssom flex-controls flex-depth-8 flex-depth-9 flex-unsupported flex-history'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 values=boot.get('flex',{});assert isinstance(values,dict) and FLEX_KEYS<=set(values),FLEX_KEYS-set(values)
 assert all(value is True for value in values.values())
 images=boot.get('scanout_sha256',{});assert SCANOUT_KEYS<=set(images),SCANOUT_KEYS-set(images)
 assert all(re.fullmatch('[0-9a-f]{64}',value) for value in images.values())
