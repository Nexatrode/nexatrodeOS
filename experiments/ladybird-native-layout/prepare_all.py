#!/usr/bin/env python3
"""Prepare only this experiment, using fingerprint-verified preceding stages."""
import prepare,generate,viewport_adapt,layout_adapt,geometry_adapt,dependencies_adapt,prepare_shaping,event_handler_adapter

if __name__=='__main__':
    for module in (prepare,generate,viewport_adapt,layout_adapt,geometry_adapt,dependencies_adapt,prepare_shaping,event_handler_adapter):
        module.main()
