# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragment_completion_contract',COMPLETION_SOURCE/'contract.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
validate=parent.validate
