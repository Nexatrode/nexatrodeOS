# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import INLINE_SOURCE
spec=importlib.util.spec_from_file_location('flex_inline_fixtures',INLINE_SOURCE/'fixture_server.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
parent.HERE=INLINE_SOURCE
prepare=parent.prepare
inherited_routes=parent.routes
def routes(port=443):
 from fixtures import add
 return add(inherited_routes(port))
parent.history.parent.routes=routes
serving=parent.serving
