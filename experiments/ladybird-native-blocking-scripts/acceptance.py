# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,math
from prepare import PARSER_SOURCE
spec=importlib.util.spec_from_file_location('blocking_parser_acceptance',PARSER_SOURCE/'acceptance.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
KEYS=frozenset('core-order before-tail current-script paused-resumed retired-realms ordered-blockers microtask-before-tail named-record-timer responsive-pending-input pending-forced-gc eof-styles stylesheet-inline-wait head-before-body failed-blockers-resume stop-pending-parser reload-pending-parser navigation-pending-parser reentrant-error-navigation node-quota-across-resume byte-quota-across-resume packaged-blocking-eof packaged-stop-relayout'.split())
SCANS=frozenset('core ordered-pending ordered-complete style-pending style-complete head-pending head-complete resource-errors stopped reloaded reentrant-navigation node-quota byte-quota packaged-complete packaged-stopped'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('blocking')=={k:True for k in KEYS}
 assert {'blocking-'+s for s in SCANS}<=set(boot['scanout_sha256'])
 assert type(boot.get('blocking_input_ms')) in (int,float) and math.isfinite(boot['blocking_input_ms']) and boot['blocking_input_ms']>0
 assert type(boot.get('blocking_eof_style_pixels')) is int and boot['blocking_eof_style_pixels']>1000
