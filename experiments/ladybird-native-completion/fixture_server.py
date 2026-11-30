# SPDX-License-Identifier: BSD-2-Clause
import contextlib, importlib.util
from prepare import BLOCKING_SOURCE
spec=importlib.util.spec_from_file_location('completion_blocking_server',BLOCKING_SOURCE/'fixture_server.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare;routes=parent.routes
@contextlib.contextmanager
def serving(stage):
 import gates
 gates.configure(stage)
 try:
  with parent.serving(stage) as cfg:yield cfg
 finally:gates.release_all()
