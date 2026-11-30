# SPDX-License-Identifier: BSD-2-Clause
import importlib.util,math
from prepare import BLOCKING_SOURCE
spec=importlib.util.spec_from_file_location('completion_blocking_acceptance',BLOCKING_SOURCE/'acceptance.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
PHASES=('interactive','defer','dcl','complete','load','pageshow','defer-micro','dcl-micro')
KEYS=frozenset('dcl load event-identity order pageshow-observed state timing constructor clock retired-realms dcl-resource-wait pending-input-gc fixture-controls-scoped stylesheet-before-defer defer-before-dcl asap-before-load image-before-load phase-promise-order stop-held-completion held-back-scroll held-forward-scroll reload-held-completion'.split())|frozenset(action+'-callback-'+p for action in ('stop','navigate') for p in PHASES)
SCANS=frozenset('core ordinary-authority dcl-image-pending dcl-image-complete phases-pending phases-complete stopped back-pending back-restored forward-pending forward-restored reloaded'.split())|frozenset(action+'-'+p for action in ('stop','navigate') for p in PHASES)
KEYS=KEYS|frozenset('stop-history-identity stop-history-reload stop-history-back-forward ordered-stop-body ordered-stop-load ordered-stop-error'.split())
SCANS=SCANS|frozenset('review-history-reloaded review-history-back review-history-forward'.split())|frozenset('ordered-'+kind+'-'+state for kind in ('body','load','error') for state in ('pending','complete'))
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('completion')=={k:True for k in KEYS}
 assert {'completion-'+s for s in SCANS}<=set(boot['scanout_sha256'])
 value=boot.get('completion_input_ms')
 assert type(value) in (int,float) and math.isfinite(value) and value>0
