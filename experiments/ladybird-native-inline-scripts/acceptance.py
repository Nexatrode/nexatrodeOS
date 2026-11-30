# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import GLOBALS_SOURCE
spec=importlib.util.spec_from_file_location('inline_scripts_globals_acceptance',GLOBALS_SOURCE/'acceptance.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
KEYS=frozenset('parser-current parser-record nested-current nested-record records-distinct dynamic-once nested-restore reinsert-once empty-later empty-once error-event error-restores ready tagged-immediate named-timer timer-done promise-record promise-done no-load named-click click-done before-external external-current external-named-timer external-named-click cross-record-call inert-types inert-cleared byte-boundary count-boundary inline-bytes-16385 inline-utf8-over inline-count-16 inline-recursive error-navigation retired-realms'.split())
SCANS=frozenset('inline-scripts inline-external inline-bytes-16385 inline-utf8-over inline-count-16 inline-recursive inline-error-navigation'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('inline_scripts')=={name:True for name in KEYS}
 assert SCANS<=set(boot['scanout_sha256'])
 assert boot.get('inline_review')=={name:True for name in ('bounded-copy','bounded-copy-exhausted','parser16-tail','parser17-budget','mixed-quotas','unicode-direct-text','expected-record-identity','error-filter','parser-active-navigation','review-realm-cleanup')}
 assert boot.get('parser_tail_pixels',0)>100
 assert set(boot.get('prepared_units',{}))=={'ordinary','-exhausted'}
 assert all(values and max(values)<=16384 for values in boot['prepared_units'].values())
