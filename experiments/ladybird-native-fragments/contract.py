# SPDX-License-Identifier: BSD-2-Clause
import importlib.util
from prepare import ROOT
spec=importlib.util.spec_from_file_location('fragment_sites_contract',ROOT/'experiments/ladybird-native-sites/contract.py');parent=importlib.util.module_from_spec(spec);spec.loader.exec_module(parent)
validate=parent.validate
