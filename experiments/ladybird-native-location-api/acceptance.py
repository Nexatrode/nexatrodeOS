# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import PREDECESSOR_SOURCE
spec=importlib.util.spec_from_file_location('location_fragment_acceptance',PREDECESSOR_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
KEYS=parent.KEYS|frozenset('location-assign location-bounds location-components location-denied location-href location-reload location-replace'.split())
SCANS=parent.SCANS|frozenset('location-api location-reload'.split())
def require_evidence(boot):
 inherited=dict(boot)
 inherited['fragments']={key:boot.get('fragments',{}).get(key,False) for key in parent.KEYS}
 parent.require_evidence(inherited)
 assert boot.get('fragments')=={k:True for k in KEYS}
 assert {'fragment-'+s for s in SCANS}<=set(boot['scanout_sha256'])
