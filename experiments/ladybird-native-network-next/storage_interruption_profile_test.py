#!/usr/bin/env python3
"""Checks phase-scoped recovery markers emitted by the disposable UTM runner."""
import unittest
from pathlib import Path
import tempfile

from storage_runtime_e2e import (
    DisposableUtmBundle,
    browser_extra_bank_first_block,
    browser_legacy_bank_first_block,
    browser_bootstrap_state,
    interruption_state,
    legacy_activation_state,
)


class BrowserStorageInterruptionProfileTest(unittest.TestCase):
    def test_disposable_bundle_is_retained_when_utm_cannot_unregister(self):
        with tempfile.TemporaryDirectory() as temporary:
            work = Path(temporary)
            with DisposableUtmBundle(work) as bundle:
                (bundle / "sentinel").write_text("keep")
            self.assertFalse(bundle.exists())
            retained = DisposableUtmBundle(work)
            with retained as bundle:
                (bundle / "sentinel").write_text("keep")
                retained.retain()
            self.assertTrue((bundle / "sentinel").is_file())

    def test_extra_bank_seed_maps_to_absolute_raw_block(self):
        self.assertEqual(browser_extra_bank_first_block(2048, 131038), 13817)

    def test_extra_bank_seed_rejects_unaligned_partition(self):
        with self.assertRaisesRegex(RuntimeError, "block aligned"):
            browser_extra_bank_first_block(2049, 131038)

    def test_legacy_bank_is_second_half_of_reserved_browser_extent(self):
        self.assertEqual(browser_legacy_bank_first_block(2048, 131038), 15097)

    def test_each_cow_phase_requires_interruption_old_snapshot_and_successful_retry(self):
        for phase in (1, 2, 3):
            trace = "\n".join((
                f"BROWSER_STORAGE|COW-INTERRUPTED|phase={phase}",
                f"BROWSER_STORAGE|COW-OLD-SNAPSHOT-RECOVERED|phase={phase}",
                f"BROWSER_STORAGE|COW-RETRY-RECOVERED|phase={phase}",
            ))
            self.assertEqual(
                interruption_state(trace, phase),
                ("interrupted", "old_snapshot", "retry_recovered"),
            )

    def test_missing_phase_marker_fails_closed(self):
        with self.assertRaisesRegex(RuntimeError, "phase=2"):
            interruption_state(
                "BROWSER_STORAGE|COW-INTERRUPTED|phase=1\n"
                "BROWSER_STORAGE|COW-OLD-SNAPSHOT-RECOVERED|phase=1\n"
                "BROWSER_STORAGE|COW-RETRY-RECOVERED|phase=1",
                2,
            )

    def test_legacy_clear_extent_requires_read_and_upgrade_markers(self):
        trace = "\n".join((
            "BROWSER_STORAGE|LEGACY-READ|ok=1",
            "BROWSER_STORAGE|LEGACY-UPGRADED|ok=1",
            "BROWSER_STORAGE|LEGACY-REOPENED|ok=1",
        ))
        self.assertEqual(legacy_activation_state(trace, "clear", fixture_seeded=True), "upgraded")

    def test_occupied_legacy_extra_extent_requires_denial_without_mutation(self):
        trace = "\n".join((
            "BROWSER_STORAGE|LEGACY-READ|ok=1",
            "BROWSER_STORAGE|LEGACY-WRITE-DENIED|ok=1",
            "BROWSER_STORAGE|LEGACY-DISK-UNCHANGED|ok=1",
        ))
        self.assertEqual(legacy_activation_state(trace, "occupied", fixture_seeded=True, disk_unchanged=True), "denied")

    def test_legacy_history_sequence_overlap_requires_denial_without_mutation(self):
        trace = "\n".join((
            "BROWSER_STORAGE|LEGACY-READ|ok=1",
            "BROWSER_STORAGE|LEGACY-WRITE-DENIED|ok=1",
        ))
        self.assertEqual(
            legacy_activation_state(
                trace, "history-occupied", fixture_seeded=True, disk_unchanged=True
            ),
            "denied",
        )

    def test_occupied_legacy_extent_rejects_any_write_success_marker(self):
        trace = "\n".join((
            "BROWSER_STORAGE|LEGACY-READ|ok=1",
            "BROWSER_STORAGE|LEGACY-WRITE-OK|ok=1",
            "BROWSER_STORAGE|LEGACY-DISK-UNCHANGED|ok=1",
        ))
        with self.assertRaisesRegex(RuntimeError, "legacy write unexpectedly succeeded"):
            legacy_activation_state(trace, "occupied", fixture_seeded=True, disk_unchanged=True)

    def test_legacy_activation_requires_host_seeded_fixture_and_disk_check(self):
        with self.assertRaisesRegex(RuntimeError, "fixture was not seeded"):
            legacy_activation_state("BROWSER_STORAGE|LEGACY-READ|ok=1", "clear")
        trace = "\n".join((
            "BROWSER_STORAGE|LEGACY-READ|ok=1",
            "BROWSER_STORAGE|LEGACY-WRITE-DENIED|ok=1",
        ))
        with self.assertRaisesRegex(RuntimeError, "changed on disk"):
            legacy_activation_state(trace, "occupied", fixture_seeded=True, disk_unchanged=False)

    def test_interrupted_bootstrap_requires_staged_fixture_and_cold_recovery(self):
        trace = "\n".join((
            "BROWSER_STORAGE|JS-STORED|localStorage",
            "BROWSER_STORAGE|JS-RECOVERED|localStorage",
        ))
        self.assertEqual(browser_bootstrap_state(trace, fixture_seeded=True), "recovered")
        with self.assertRaisesRegex(RuntimeError, "fixture was not seeded"):
            browser_bootstrap_state(trace, fixture_seeded=False)
        with self.assertRaisesRegex(RuntimeError, "cold recovery"):
            browser_bootstrap_state("BROWSER_STORAGE|JS-STORED|localStorage", fixture_seeded=True)


if __name__ == "__main__":
    unittest.main()
