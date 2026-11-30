# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import SELECTION_SOURCE
from exercise import INLINE_KEYS,MIXED_KEYS,ERROR_KEYS
spec=importlib.util.spec_from_file_location('globals_selection_acceptance',SELECTION_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('globals')==dict(inline=True,mixed_classics=True,error_unwind=True,fresh_navigation=True,retired_realms_collected=True)
 assert set(boot.get('globals_checks',{}))=={'globals-0','globals-1','globals-2','globals-3'}
 for label,expected in (('globals-0',INLINE_KEYS),('globals-1',MIXED_KEYS),('globals-2',ERROR_KEYS),('globals-3',INLINE_KEYS)):
  assert set(boot['globals_checks'][label])==expected,(label,expected-set(boot['globals_checks'][label]))
 assert {'globals-0','globals-1','globals-2','globals-3'}<=set(boot['scanout_sha256'])
