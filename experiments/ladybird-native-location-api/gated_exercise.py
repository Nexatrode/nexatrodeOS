# SPDX-License-Identifier: BSD-2-Clause
"""Keep both immutable ancestor gated suites under their shared import name."""
import importlib.util
from prepare import COMPLETION_SOURCE
spec=importlib.util.spec_from_file_location('fragments_completion_gated',COMPLETION_SOURCE/'gated_exercise.py')
parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
exercise=parent.exercise
completion=parent.completion
