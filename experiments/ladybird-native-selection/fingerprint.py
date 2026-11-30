# SPDX-License-Identifier: BSD-2-Clause
"""Keep predecessor checks intact and attest this stage's actual Rust graph."""
import importlib.util
from pathlib import Path
HERE=Path(__file__).resolve().parent;ROOT=HERE.parents[1]
spec=importlib.util.spec_from_file_location('selection_parent_fingerprint',ROOT/'experiments/ladybird-native-history/fingerprint.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
sha=parent.sha;hashes=parent.hashes;inventory=parent.inventory;begin=parent.begin;dependencies=parent.dependencies;finish=parent.finish

def validate(here,stage):
 result=parent.validate(here,stage)
 if Path(here).resolve()==HERE:
  from rust_inputs import validate as validate_rust
  validate_rust(stage/'rust-dependencies.json')
 return result
