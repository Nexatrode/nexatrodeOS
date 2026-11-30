# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import INLINE_SCRIPTS_SOURCE
spec=importlib.util.spec_from_file_location('parser_inline_acceptance',INLINE_SCRIPTS_SOURCE/'acceptance.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
KEYS=frozenset('line-runtime line-url line-done actual-controller normal-scripting-mode headless-inert-link recover-customized recover-svg recover-nodes retired-realms'.split())
SCANS=frozenset('parser-lines parser-recover-customized parser-recover-svg parser-recover-nodes'.split())
def require_evidence(boot):
 parent.require_evidence(boot)
 assert boot.get('parser')=={k:True for k in KEYS}
 assert SCANS<=set(boot['scanout_sha256'])
