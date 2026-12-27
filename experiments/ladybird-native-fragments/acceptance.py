# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragments_completion_acceptance',COMPLETION_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
KEYS=frozenset('location links hash-event hash-order no-reload same-hash-noop hash-empty top missing unicode initial back-scroll forward-scroll state-preserved reload-replacement capacity bounds delayed-layout user-scroll-cancel reentrant retired-realms hidden-target mutated-target stop-held reload-history-identity retired-hashchange history-initial-state history-reject-atomic history-undefined-state history-push-state history-replace-state history-push-two-state history-popstate-event history-popstate-order history-hash-order'.split())
KEYS=KEYS|{'review-'+k for k in 'pending-main click-cancel click-rewrite clean-scroll sync-target parser-focus activation packaged fragment-free redirect transport-fragment address-overflow address-focus named-anchor'.split()}
SCANS=frozenset('hash-two back forward missing unicode reentrant initial reload links delayed-pending delayed-complete user-canceled hidden mutated stop-held reload-back history-state-traversal review-target review-packaged'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('fragments')=={k:True for k in KEYS}
 assert {'fragment-'+s for s in SCANS}<=set(boot['scanout_sha256'])
