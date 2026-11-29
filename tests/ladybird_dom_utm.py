#!/usr/bin/env python3
"""Diskless UTM test for the first upstream DOM/bindings migration profile."""
from pathlib import Path
from ladybird_web_utm import main

if __name__ == '__main__':
    root = Path(__file__).resolve().parents[1]
    main(stage_root=root / 'build/ladybird-native-dom',
         extra_checks=('generated-WebIDL-prototypes-brands-and-arguments',
                       'upstream-DOM-NodeList-and-IDL-conversion',
                       'generated-binding-stale-receiver-child-and-conversion-denial'),
         fixture_name='NexatrodeOS Native WebIDL')
