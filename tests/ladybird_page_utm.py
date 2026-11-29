#!/usr/bin/env python3
"""Test native headless Page/platform events in an isolated diskless UTM VM."""
from pathlib import Path
from ladybird_web_utm import main
if __name__=='__main__':
    root=Path(__file__).resolve().parents[1]
    main(stage_root=root/'build/ladybird-native-page',extra_checks=(
        'generated-WebIDL-prototypes-brands-and-arguments','upstream-DOM-NodeList-and-IDL-conversion',
        'generated-binding-stale-receiver-child-and-conversion-denial',
        'upstream-headless-Page-client-and-service-boundary','upstream-event-loop-plugin-FIFO-and-GC',
        'upstream-platform-timers-repeat-restart-cancel-and-GC','nested-loop-quit-and-Page-GC-survival',
        'unrooted-Page-client-cycle-collected','checked-single-mutator-lock-policy'),
        fixture_name='NexatrodeOS Headless Page')
