# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import CONTROLS_SOURCE
spec=importlib.util.spec_from_file_location('selection_controls_fixture',CONTROLS_SOURCE/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
prepare=parent.prepare
routes=parent.routes
serving=parent.serving
