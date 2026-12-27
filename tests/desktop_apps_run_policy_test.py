import unittest
import subprocess
from unittest.mock import patch
from desktop_apps_run_policy import hidden_mode_allowed, disposable_storage_reuse_allowed
import desktop_apps_run
from desktop_apps_input import (gpu_viewport_from_header, window_at_target,
                                window_for_owner)


class HiddenRunPolicyTest(unittest.TestCase):
    def test_window_position_accepts_only_bounded_top_clamp(self):
        self.assertTrue(window_at_target(340, 93, 340, 92, top_clamp=1))
        self.assertFalse(window_at_target(340, 95, 340, 92, top_clamp=1))
        self.assertFalse(window_at_target(341, 92, 340, 92, top_clamp=1))

    def test_four_app_window_state_reads_the_focused_app_record(self):
        state = [10, 4, 3, 0, 68, 126, 1, 1, 650, 110, 1, 1,
                 340, 92, 1, 1, 900, 80, 1, 1]
        self.assertEqual(window_for_owner(state, 3), (340, 92, 1, 1))
        with self.assertRaisesRegex(ValueError, 'outside'):
            window_for_owner(state, 5)

    def test_smoke_viewport_comes_from_a_valid_stable_frame_header(self):
        import struct
        header = struct.pack('<7I', 2, 1600, 1200, 4800, 1, 0, 1200)
        self.assertEqual(gpu_viewport_from_header(header), (1600, 1200))
        self.assertIsNone(gpu_viewport_from_header(
            struct.pack('<7I', 0, 1600, 1200, 4800, 1, 0, 1200)))
        self.assertIsNone(gpu_viewport_from_header(
            struct.pack('<7I', 2, 1600, 1200, 4799, 1, 0, 1200)))

    def test_existing_boot_and_storage_profiles_remain_allowed(self):
        self.assertTrue(hidden_mode_allowed({}, boot_only=True,
                                            ladybird_storage_e2e=False))
        self.assertTrue(hidden_mode_allowed({}, boot_only=False,
                                            ladybird_storage_e2e=True))

    def test_fresh_native_ladybird_profile_allows_automated_input(self):
        self.assertTrue(hidden_mode_allowed(
            {'ladybird': True, 'saved_data_used': False},
            boot_only=False, ladybird_storage_e2e=False))
        self.assertTrue(hidden_mode_allowed(
            {'ladybird': True, 'saved_data_used': False},
            boot_only=False, ladybird_storage_e2e=False,
            ladybird_smoke_only=True))

    def test_other_and_data_bearing_profiles_stay_blocked(self):
        for manifest in (
            {'ladybird': False, 'saved_data_used': False},
            {'ladybird': True, 'saved_data_used': True},
        ):
            self.assertFalse(hidden_mode_allowed(
                manifest, boot_only=False, ladybird_storage_e2e=False))

    def test_storage_e2e_reuses_only_an_unpassed_disposable_profile(self):
        session = {'saved_data_used': False, 'test_passed': False}
        manifest = {'saved_data_used': False, 'ladybird': True,
                    'ladybird_storage': True, 'wrapped_session': True}
        self.assertTrue(disposable_storage_reuse_allowed(session, manifest))
        self.assertFalse(disposable_storage_reuse_allowed(
            {**session, 'test_passed': True}, manifest))
        self.assertFalse(disposable_storage_reuse_allowed(
            {**session, 'saved_data_used': True}, manifest))
        self.assertFalse(disposable_storage_reuse_allowed(
            session, {**manifest, 'ladybird_storage': False}))

    def test_start_timeout_accepts_only_confirmed_running_vm(self):
        with patch.object(desktop_apps_run, 'ctl', side_effect=(
            subprocess.TimeoutExpired('utmctl', 30),
            subprocess.CompletedProcess(['utmctl'], 0, 'started\n', ''),
        )):
            desktop_apps_run.start_vm('fixture', True)

    def test_start_timeout_rejects_confirmed_stopped_vm(self):
        with patch.object(desktop_apps_run, 'ctl', side_effect=(
            subprocess.TimeoutExpired('utmctl', 30),
            subprocess.CompletedProcess(['utmctl'], 0, 'stopped\n', ''),
        )):
            with self.assertRaisesRegex(RuntimeError, 'VM is stopped'):
                desktop_apps_run.start_vm('fixture', True)

    def test_start_timeout_accepts_tagged_qemu_during_transitional_status(self):
        with patch.object(desktop_apps_run, 'ctl', side_effect=(
            subprocess.TimeoutExpired('utmctl', 30),
            subprocess.CompletedProcess(['utmctl'], 0, 'starting\n', ''),
        )), patch.object(desktop_apps_run, 'qemu_vm_started', return_value=True):
            desktop_apps_run.start_vm('fixture', True)

    def test_stop_timeout_uses_authoritative_state_before_restore(self):
        with patch.object(desktop_apps_run, 'ctl', side_effect=(
            subprocess.TimeoutExpired('utmctl', 30),
            subprocess.CompletedProcess(['utmctl'], 0, 'stopped\n', ''),
        )):
            self.assertTrue(desktop_apps_run.stop_vm('fixture'))


if __name__ == '__main__':
    unittest.main()
