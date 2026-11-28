#!/usr/bin/env python3
"""Audit both city-search runs against their exact installed disposable builds."""
import hashlib
import json
import plistlib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def audit(mode):
    stage = ROOT / 'build' / mode / 'maps-city-search'
    assert (stage / '.disposable-build').is_file()
    manifest = json.loads((stage / 'build.json').read_text())
    session = json.loads((stage / 'session.json').read_text())
    data = Path(session['bundle']).resolve() / 'Data'
    assert data.parent.parent == stage
    assert manifest['saved_data_used'] is session['saved_data_used'] is False
    assert not any((data / n).is_symlink() for n in ('blank.img', 'maps.img', 'loader.img'))
    cfg = plistlib.loads((data.parent / 'config.plist').read_bytes())
    assert cfg['Information']['UUID'] == session['uuid']
    assert cfg['System']['CPUCount'] == 4 and cfg['QEMU']['Hypervisor']
    assert [d['ImageName'] for d in cfg['Drive']] == ['blank.img', 'maps.img']
    installed = json.loads((data / 'build-manifest.json').read_text())
    assert installed == manifest
    assert sha(data / 'loader.img') == sha(stage / 'loader.img') == manifest['loader_sha256'] == session['loader_sha256']
    assert all(sha(ROOT / n) == h for n, h in manifest['sources'].items())
    assert all(sha(stage / n) == h for n, h in manifest['artifacts'].items())
    out = stage / 'city-search-verification'
    run = json.loads((out / 'validation.json').read_text())
    assert run['passed'] and run['uuid'] == session['uuid']
    assert run['loader_sha256'] == manifest['loader_sha256']
    assert run['records'] == 17064 and run['pages'] == 267 and run['installed_version'] == 2
    assert not run['saved_data_used'] and not run['pixel_wifi_touched']
    required = ('name, street/house number', 'native pan/zoom', 'OS lock evicts', 'cold restart restores')
    assert all(any(c.startswith(prefix) for c in run['checks']) for prefix in required)
    assert len(run['measurements']) >= 13
    assert all(len(x['names']) <= 8 and x['working_bytes'] == 49176 and x['pages'] <= 267 for x in run['measurements'])
    assert all(x['picker_erased'] and x['query_observation_erased'] and x['query_active_before_navigation'] for x in run['lock_observations'])
    assert len(run['lock_observations']) == 1
    assert sha(out / 'harness-used.py') == sha(ROOT / 'tests/maps_address_utm.py')
    # The successful version-2 import preceded the final rerun, which corrected
    # the fixture's expectation about lazy private Saved loading. Same binary.
    prior = stage / 'city-search-attempt3'
    assert json.loads((prior / 'build-manifest.json').read_text()) == manifest
    assert 'MAPBUNDLE|STAGED|all pages and search verified' in (prior / 'trace.log').read_text(errors='replace')
    frames = [int(x.split('\t')[1]) for x in (stage / 'maps-store.su').read_text().splitlines()]
    assert frames and max(frames) <= 8192
    result = dict(run, all_source_and_runtime_hashes_verified=True,
                  executed_harness_sha256=sha(out / 'harness-used.py'),
                  import_evidence='city-search-attempt3/trace.log; identical runtime; version 2 recovered in final run',
                  largest_store_stack_frame=max(frames), store_stack_bytes=16384,
                  artifacts=manifest['artifacts'])
    (out / 'audited-validation.json').write_text(json.dumps(result, indent=2) + '\n')
    session.update(maps_address_search_passed=True, address_search_validation=str(out / 'audited-validation.json'))
    (stage / 'session.json').write_text(json.dumps(session, indent=2) + '\n')
    return result


if __name__ == '__main__':
    runs = {mode: audit(mode) for mode in ('mobile-browser', 'desktop-apps')}
    host = json.loads((ROOT / 'build/maps-city-data/host-tests/validation.json').read_text())
    assert host['passed']
    report = dict(passed=True, date='2026-11-28', saved_data_used=False, pixel_wifi_touched=False,
                  timing_scope='Guest storage-worker elapsed time for the final query revision; includes I/O and preemption, excludes typing and presentation; concurrent disposable VMs, uncontrolled host load.',
                  memory_scope='49,176 bytes is active query directory/page/result working state, not whole-app RSS; legacy name storage, fixed import workspace and inactive validation directory are additional.',
                  fixes=['Move 30 KiB import directory out of 16 KiB worker stack; enforce compiler frame bound.',
                         'Match numeric terms at digit boundaries; 92 does not match 292 or 392.'],
                  host=host, runs=runs)
    (ROOT / 'docs/maps-address-search-verification.json').write_text(json.dumps(report, indent=2) + '\n')
    print('PASS exact desktop/mobile runtimes, city search, query erasure and recovery')
