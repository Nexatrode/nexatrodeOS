import unittest
from pathlib import Path
import sys
import tempfile
import json
import struct
import subprocess
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
import mobile_browser_utm
from mobile_browser_utm import boot_ready
from mobile_ladybird_input import fractional_grid_geometry_from_trace, form_control_screen_point, grid_areas_geometry_from_trace, grid_geometry_from_trace, latest_browser_scroll, media_api_from_trace, settled_full_viewport, successful_public_page, svg_image_probe_passed, validate_fetch_cancellation
import importlib.util
spec = importlib.util.spec_from_file_location("mobile_browser_builder", ROOT / "experiments/mobile-browser/build.py")
mobile_builder = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mobile_builder)


class MobileLadybirdRunnerContract(unittest.TestCase):
    def test_reused_disposable_boot_clears_only_its_uart_trace(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            trace = data / "trace.log"
            trace.write_text("stale browser marker\n")
            result = mobile_browser_utm.prepare_serial_log(data)
            self.assertEqual(result, trace.resolve())
            self.assertEqual(trace.read_bytes(), b"")

    def test_uart_trace_reset_refuses_symlink(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory)
            target = data / "important.log"
            target.write_text("preserve this\n")
            (data / "trace.log").symlink_to(target)
            with self.assertRaisesRegex(RuntimeError, "trace symlink"):
                mobile_browser_utm.prepare_serial_log(data)
            self.assertEqual(target.read_text(), "preserve this\n")

    def test_mobile_runner_recognizes_only_exact_qemu_uuid_after_utm_timeout(self):
        tag = "648046B4-6C13-47B5-B9D4-F381784055B6"
        matching = f"/UTM/qemu-aarch64-softmmu -uuid {tag}"
        other = "qemu-aarch64-softmmu -uuid 11111111-2222-3333-4444-555555555555"
        self.assertTrue(mobile_browser_utm.qemu_process_has_vm_uuid(tag, matching))
        self.assertFalse(mobile_browser_utm.qemu_process_has_vm_uuid(tag, other))
        self.assertFalse(mobile_browser_utm.qemu_process_has_vm_uuid(tag, f"helper {tag}"))

    def test_mobile_runner_uses_exact_qemu_process_when_utm_list_times_out(self):
        tag = "648046B4-6C13-47B5-B9D4-F381784055B6"
        error = subprocess.TimeoutExpired("utmctl list", 90)
        with patch.object(mobile_browser_utm, "ctl", side_effect=error), \
             patch.object(mobile_browser_utm, "qemu_process_listing",
                          return_value=f"qemu-aarch64-softmmu -uuid {tag}"):
            self.assertEqual(mobile_browser_utm.listed_status(tag), "running")

    def test_mobile_runner_overrides_stale_stopped_status_for_live_qemu(self):
        tag = "648046B4-6C13-47B5-B9D4-F381784055B6"
        result = subprocess.CompletedProcess(
            ["utmctl", "list"], 0,
            f"UUID Status Name\n{tag} stopped Disposable\\n", "")
        with patch.object(mobile_browser_utm, "ctl", return_value=result), \
             patch.object(mobile_browser_utm, "qemu_process_listing",
                          return_value=f"qemu-aarch64-softmmu -uuid {tag}"):
            self.assertEqual(mobile_browser_utm.listed_status(tag), "running")

    def test_mobile_runner_resumes_only_qmp_prelaunch_state(self):
        class Qmp:
            def __init__(self, status):
                self.status = status
                self.commands = []

            def send(self, command):
                self.commands.append(command)
                return {"return": {"status": self.status}}

        waiting = Qmp("prelaunch")
        self.assertEqual(mobile_browser_utm.resume_qmp_prelaunch(waiting), "running")
        self.assertEqual(waiting.commands, ["query-status", "cont"])
        active = Qmp("running")
        self.assertEqual(mobile_browser_utm.resume_qmp_prelaunch(active), "running")
        self.assertEqual(active.commands, ["query-status"])

    def test_mobile_runner_does_not_treat_unrelated_qemu_as_running(self):
        tag = "648046B4-6C13-47B5-B9D4-F381784055B6"
        error = subprocess.TimeoutExpired("utmctl list", 90)
        with patch.object(mobile_browser_utm, "ctl", side_effect=error), \
             patch.object(mobile_browser_utm, "qemu_process_listing",
                          return_value="qemu-aarch64-softmmu -uuid 11111111-2222-3333-4444-555555555555"):
            self.assertEqual(mobile_browser_utm.listed_status(tag), "stopped")

    def test_media_api_probe_parses_mobile_viewport_and_pixel_scale(self):
        trace = 'NHTTPS|VALUE|[360,780,false,true,"(min-width: 500px)","function","function",3,true]'
        self.assertEqual(media_api_from_trace(trace), [360, 780, False, True, "(min-width: 500px)", "function", "function", 3, True])

    def test_media_api_probe_ignores_interleaved_uart_value_records(self):
        trace = 'NHTTPS|VALUE|[360,78NHTTPS|VALUE|0,false,true,"(min-width: 500px)","function","function",3,true]\nNHTTPS|VALUE|[360,780,false,true,"(min-width: 500px)","function","function",3,true]'
        self.assertEqual(media_api_from_trace(trace)[7:], [3, True])

    def test_focused_ladybird_scenario_takes_priority_over_maps_in_combined_image(self):
        choose_suite = getattr(mobile_browser_utm, "choose_input_suite", lambda *_: None)
        manifest = {"ladybird": True, "maps": True}
        self.assertEqual(choose_suite(manifest, {"LADYBIRD_MOBILE_TABLE_ONLY": "1"}), "ladybird")
        self.assertEqual(choose_suite(manifest, {}), "maps")

    def test_table_scenario_expects_only_its_controlled_fixture_routes(self):
        expected_paths = getattr(mobile_browser_utm, "expected_fixture_paths", lambda *_: None)
        expected = expected_paths({"LADYBIRD_MOBILE_TABLE_ONLY": "1"}, {"native_fetch_candidate": True})
        self.assertEqual(expected, ("/table-layout.html", "/stylesheet-table-layout.html", "/table-layout.css"))

    def test_geometry_scenario_expects_only_its_controlled_fixture_route(self):
        expected_paths = getattr(mobile_browser_utm, "expected_fixture_paths", lambda *_: None)
        expected = expected_paths({"LADYBIRD_MOBILE_GEOMETRY_ONLY": "1"}, {"native_fetch_candidate": True})
        self.assertEqual(expected, ("/geometry.html", "/position-layout.html"))

    def test_mobile_history_api_scenario_is_focused_and_uses_its_fixture(self):
        choose_suite = getattr(mobile_browser_utm, "choose_input_suite", lambda *_: None)
        self.assertEqual(choose_suite({"ladybird": True, "maps": True}, {
            "LADYBIRD_MOBILE_HISTORY_API_ONLY": "1"
        }), "ladybird")
        expected_paths = getattr(mobile_browser_utm, "expected_fixture_paths", lambda *_: None)
        self.assertEqual(expected_paths({"LADYBIRD_MOBILE_HISTORY_API_ONLY": "1"}, {
            "native_fetch_candidate": True
        }), ("/history-api.html",))
        harness = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn('"history-api-present"', harness)
        self.assertIn('"history-popstate-back"', harness)
        self.assertIn('"history-popstate-forward"', harness)
        self.assertIn('"UPSTREAM HISTORY API PASSED"', harness)

    def test_geometry_scenario_checks_fixed_position_against_viewport(self):
        input_harness = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("position-fixed-viewport", input_harness)
        self.assertIn("position:fixed;top:10px;left:20px", fixture)
        self.assertIn('"position-fixed"', input_harness)

    def test_full_mobile_fetch_run_includes_the_urlencoded_post_form_round_trip(self):
        expected_paths = getattr(mobile_browser_utm, "expected_fixture_paths", lambda *_: None)
        expected = expected_paths({}, {"native_fetch_candidate": True})
        self.assertIn("/post-form.html", expected)
        self.assertIn("/post-result.html", expected)
        for status in (301, 302, 303, 307, 308):
            self.assertIn(f"/post-redirect-form-{status}.html", expected)
            self.assertIn(f"/post-redirect-{status}", expected)
        self.assertIn("/post-redirect-result.html", expected)
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("post[0]['body']=='secret=Ladybird+native'", runner)
        self.assertIn("final[0]['content_type']==(None if method=='GET' else 'application/x-www-form-urlencoded')", runner)
        input_harness = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn('tap_form_control("post-go")', input_harness)
        self.assertIn("POST redirects rewrite 301/302/303 to GET and preserve 307/308 methods and bodies", input_harness)

    def test_qmp_only_still_requires_an_awake_host_for_utm_startup(self):
        with self.assertRaisesRegex(RuntimeError, "Mac is locked"):
            mobile_browser_utm.require_unlocked_host(True)
        mobile_browser_utm.require_unlocked_host(False)

    def test_one_shot_run_can_reuse_a_stage_after_confirmed_fixture_deletion(self):
        with tempfile.TemporaryDirectory() as directory:
            guest = Path(directory)
            mobile_browser_utm.validate_previous_fixture_cleanup(guest)
            bundle = guest / "Mobile-Browser-12345678.utm"
            (guest / "session.json").write_text(json.dumps({
                "uuid": "12345678-1234-1234-1234-123456789ABC",
                "bundle": str(bundle),
                "disposable_fixture_deleted": True,
            }))
            mobile_browser_utm.validate_previous_fixture_cleanup(guest)

    def test_one_shot_run_refuses_unverified_or_still_present_previous_fixture(self):
        with tempfile.TemporaryDirectory() as directory:
            guest = Path(directory)
            bundle = guest / "Mobile-Browser-12345678.utm"
            session = guest / "session.json"
            state = {
                "uuid": "12345678-1234-1234-1234-123456789ABC",
                "bundle": str(bundle),
                "disposable_fixture_deleted": False,
            }
            session.write_text(json.dumps(state))
            with self.assertRaisesRegex(AssertionError, "not confirmed deleted"):
                mobile_browser_utm.validate_previous_fixture_cleanup(guest)
            state["disposable_fixture_deleted"] = True
            bundle.mkdir()
            session.write_text(json.dumps(state))
            with self.assertRaisesRegex(AssertionError, "bundle still exists"):
                mobile_browser_utm.validate_previous_fixture_cleanup(guest)

    def test_browser_tick_uses_a_one_shot_timer_instead_of_spinning(self):
        builder = (ROOT / "experiments/mobile-browser/build.py").read_text()
        tick = builder[builder.index("def attach_browser_tick"):builder.index("def validate_browser_tick")]
        self.assertIn("('browser_tick',1,'timer_driver',9,True)", builder)
        self.assertIn("priority='96'", tick)
        ticker = (ROOT / "experiments/ladybird-native-window/ticker.c").read_text()
        self.assertIn("microkit_mr_set(0, 10000000)", ticker)
        self.assertIn("microkit_ppcall(1, microkit_msginfo_new(1, 1))", ticker)
        self.assertNotIn("seL4_Yield", ticker)

    def test_mobile_fetch_abort_accepts_active_and_pre_dispatch_cancellation(self):
        active = "NHTTPS|CANCEL|active|ticket=5\nHTTPS|CANCEL|command_seq=9|job_seq=5\n"
        queued = "NHTTPS|CANCEL|queued|ticket=6\n"
        self.assertEqual(validate_fetch_cancellation(active), ("active", "5"))
        self.assertEqual(validate_fetch_cancellation(queued), ("queued", "6"))
        with self.assertRaisesRegex(AssertionError, r"missing(?: correlated)? cancellation"):
            validate_fetch_cancellation("NHTTPS|COMPLETE|seq=6|ok=1\n")

    def test_mobile_fetch_abort_recognizes_uart_interleaving(self):
        interleaved = (
            "NHUIINPUT|SCANOUT|TTPS|CANCEL|acUIINPUTtive|ticket=17\n"
            "HTUIINPUT|SCANOUT|TPS|CANCEL|command_seq=9|job_seq=17\n"
        )
        self.assertEqual(validate_fetch_cancellation(interleaved), ("active", "17"))

    def test_mobile_fetch_abort_correlates_worker_line_after_ticket(self):
        # The native component emits its ticket before the HTTPS worker emits
        # its cancellation record. The former 32-byte look-ahead truncated
        # job_seq from this ordinary trace shape.
        trace = (
            "NHTTPS|CANCEL|active|ticket=11\n"
            "HTTPS|CANCEL|command_seq=12|job_seq=11\n"
            "NHTTPS|COMPLETE|seq=11|ok=0|bytes=0\n"
        )
        self.assertEqual(validate_fetch_cancellation(trace), ("active", "11"))

    def test_mobile_fetch_abort_survives_interleaved_worker_ticket_bytes(self):
        # Concurrent UART output can split the worker job id across multiple
        # records. The native cancellation ticket and worker cancel still
        # identify this fixture's only active request; no completion is seen.
        trace = (
            "NHTTPS|CANCEL|active|ticket=11\n"
            "HTTPS|CANCEL|comNHTTPS|COMPLETE|seq=11|ok=0|bytes=0\n"
            "mand_seq=12|job_s.0.2.2:56529/fetch-api-slow.txt\n"
        )
        self.assertEqual(validate_fetch_cancellation(trace), ("active", "11"))

    def test_mobile_svg_probe_requires_successful_decode_js_value_and_stroke(self):
        url = "https://10.0.2.2:56529/vector.svg"
        interleaved = (
            "IMAGE|DECODE|mime=image/svg+xml|width=32|height=32|live=4096\n"
            "NHTTPS|VALUE|true,32,32," + url + "\n"
            "IMAGE|PATH-COVERAGE|paint=stroke|pixels=104\n"
        )
        self.assertTrue(svg_image_probe_passed(interleaved, url))
        self.assertFalse(svg_image_probe_passed(interleaved.replace("true,32,32", "false,0,0"), url))
        self.assertFalse(svg_image_probe_passed(interleaved, "https://wrong.invalid/vector.svg"))

    def test_mobile_frame_does_not_hash_the_entire_framebuffer(self):
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        mobile_start = painter.index("#ifdef LADYBIRD_MOBILE_WINDOW\n if(address_focused", painter.index("static uint64_t render"))
        desktop_start = painter.index("#else\n paint_begin()", mobile_start)
        mobile_render = painter[mobile_start:desktop_start]
        self.assertNotIn("paint_hash()", mobile_render)
        self.assertIn("return revision", mobile_render)

    def test_mobile_frame_tick_drains_queued_input_before_rendering(self):
        raster = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        frame_notify = raster[raster.index("if(channel==2){", raster.index("void notified")):]
        self.assertLess(frame_notify.index("mobile_input_pending()"), frame_notify.index("native_browser_frame()"))

    def test_mobile_pending_input_is_drained_on_every_browser_wakeup(self):
        raster = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        notified = raster[raster.index("void notified(microkit_channel channel){"):]
        mobile = notified[notified.index("#ifdef LADYBIRD_MOBILE_WINDOW"):]
        any_wakeup_drain = "if(mobile_input_pending())mobile_input_poll();"
        input_channel_poll = "if(channel==1)mobile_input_poll();"
        self.assertIn(any_wakeup_drain, mobile)
        self.assertLess(mobile.index(any_wakeup_drain), mobile.index(input_channel_poll))

    def test_disposable_ladybird_image_attests_required_cnode_size(self):
        valid = dict(ladybird=True, sdk_root_cnode_size_bits=18, sdk_max_num_nodes=4,
                     sdk_overlay_manifest_sha256="a" * 64)
        self.assertEqual(mobile_browser_utm.validate_cnode_manifest(valid), (18, 4))
        with self.assertRaisesRegex(AssertionError, "CNode-18"):
            mobile_browser_utm.validate_cnode_manifest(dict(valid, sdk_root_cnode_size_bits=17))
        with self.assertRaisesRegex(AssertionError, "CNode size provenance"):
            mobile_browser_utm.validate_cnode_manifest(dict(ladybird=True))
        with self.assertRaisesRegex(AssertionError, "four-core SDK"):
            mobile_browser_utm.validate_cnode_manifest(dict(valid, sdk_max_num_nodes=2))
        with self.assertRaisesRegex(AssertionError, "SDK overlay provenance"):
            mobile_browser_utm.validate_cnode_manifest(dict(valid, sdk_overlay_manifest_sha256=None))
        self.assertIsNone(mobile_browser_utm.validate_cnode_manifest(dict(ladybird=False)))

    def test_mobile_form_tap_includes_browser_frame_origin(self):
        x, y = form_control_screen_point(22, 648, 360, 36, 220)
        self.assertAlmostEqual(x * 2.6086957, 606)
        pointer_css_y = (y * 2.6086957 - 80 * 2.6086957) / 3
        document_y = pointer_css_y - 70 + 220
        self.assertAlmostEqual(document_y, 666)

    def test_mobile_address_tap_lands_inside_the_address_field_after_scale_conversion(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        enter = source[source.index("    def enter_address(value):"):source.index("\n    # Keep the boot trace")]
        screen_x = int(__import__("re").search(r"tap\((\d+),", enter).group(1))
        browser_css_x = screen_x * 2.6086957 / 3
        self.assertGreaterEqual(browser_css_x, 132)
        self.assertLess(browser_css_x, 303)

    def test_mobile_ladybird_publishes_current_scroll_position(self):
        raster = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        self.assertIn("state[2]=native_browser_mobile_scroll_position()", raster)
        self.assertIn('extern "C" unsigned native_browser_mobile_scroll_position(void)', painter)
        self.assertNotIn("state[2]=0", raster)

    def test_mobile_grid_geometry_requires_two_fixed_tracks_and_aligned_cells(self):
        trace = "\n".join((
            "GRID|BOX|id=grid-row|x=10.00|y=20.00|w=210.00|h=100.00",
            "GRID|BOX|id=cell-a|x=10.00|y=20.00|w=80.00|h=40.00",
            "GRID|BOX|id=cell-b|x=100.00|y=20.00|w=120.00|h=40.00",
        ))
        boxes = grid_geometry_from_trace(trace)
        self.assertEqual(boxes["cell-a"], (10.0, 20.0, 80.0, 40.0))
        self.assertEqual(boxes["cell-b"], (100.0, 20.0, 120.0, 40.0))
        with self.assertRaisesRegex(AssertionError, "grid track geometry"):
            grid_geometry_from_trace(trace.replace("w=80.00", "w=81.50"))

    def test_mobile_fractional_grid_geometry_matches_free_space_distribution(self):
        first = 280 / 3
        trace = "\n".join((
            "GRID|BOX|id=grid-fr-row|x=10.00|y=20.00|w=300.00|h=100.00",
            f"GRID|BOX|id=grid-fr-a|x=10.00|y=20.00|w={first:.2f}|h=40.00",
            f"GRID|BOX|id=grid-fr-b|x={10 + first + 20:.2f}|y=20.00|w={2 * first:.2f}|h=40.00",
        ))
        boxes = fractional_grid_geometry_from_trace(trace)
        self.assertAlmostEqual(boxes["grid-fr-a"][2], first, places=1)
        self.assertAlmostEqual(boxes["grid-fr-b"][2], 2 * first, places=1)
        with self.assertRaisesRegex(AssertionError, "fractional grid track geometry"):
            fractional_grid_geometry_from_trace(trace.replace(f"w={2 * first:.2f}", "w=100.00"))

    def test_mobile_named_grid_areas_require_spanning_hero_and_distinct_lower_cells(self):
        trace = "\n".join((
            "GRID|BOX|id=grid-areas-row|x=10.00|y=20.00|w=210.00|h=105.00",
            "GRID|BOX|id=cell-hero|x=10.00|y=20.00|w=210.00|h=40.00",
            "GRID|BOX|id=cell-side|x=10.00|y=65.00|w=100.00|h=60.00",
            "GRID|BOX|id=cell-main|x=120.00|y=65.00|w=100.00|h=60.00",
        ))
        boxes = grid_areas_geometry_from_trace(trace)
        self.assertEqual(boxes["cell-hero"][2:], (210.0, 40.0))
        with self.assertRaisesRegex(AssertionError, "named Grid area geometry"):
            grid_areas_geometry_from_trace(trace.replace("w=210.00|h=40.00", "w=100.00|h=40.00"))

    def test_mobile_table_geometry_checks_caption_colspan_and_rowspan(self):
        from mobile_ladybird_input import table_geometry_from_trace
        trace = "\n".join((
            "TABLE|BOX|id=table-root|x=10.00|y=20.00|w=300.00|h=100.00",
            "TABLE|BOX|id=table-span|x=10.00|y=40.00|w=300.00|h=24.00",
            "TABLE|BOX|id=table-rowspan|x=10.00|y=64.00|w=100.00|h=56.00",
            "TABLE|BOX|id=table-top|x=110.00|y=64.00|w=200.00|h=24.00",
            "TABLE|BOX|id=table-lower|x=110.00|y=88.00|w=200.00|h=24.00",
        ))
        boxes = table_geometry_from_trace(trace)
        self.assertEqual(boxes["table-root"][2], 300.0)
        with self.assertRaisesRegex(AssertionError, "rowspan"):
            table_geometry_from_trace(trace.replace("h=56.00", "h=24.00"))

    def test_mobile_grid_focused_mode_runs_both_inline_and_external_css_fixtures(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("LADYBIRD_MOBILE_GRID_ONLY", source)
        self.assertIn("/grid-layout.html", source)
        self.assertIn("/stylesheet-grid-layout.html", source)
        self.assertIn("grid_geometry_from_trace", source)

    def test_mobile_table_focused_mode_runs_inline_and_external_css_fixtures(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        maps = (ROOT / "tests/mobile_maps_input.py").read_text()
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("LADYBIRD_MOBILE_TABLE_ONLY", source)
        self.assertIn("/table-layout.html", source)
        self.assertIn("/stylesheet-table-layout.html", source)
        self.assertIn("fetch_fixture_origin=fetch_fixture_origin", maps)
        self.assertIn("manifest.get('ladybird') and manifest.get('maps')", runner)
        self.assertIn("/grid-layout.css", runner)
        self.assertIn("fractional_grid_geometry_from_trace", source)
        self.assertIn("grid_areas_geometry_from_trace", source)

    def test_mobile_geometry_focused_mode_checks_domrect_and_style_reflow(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("LADYBIRD_MOBILE_GEOMETRY_ONLY", source)
        self.assertIn("/geometry.html", source)
        self.assertIn("domrect-initial", source)
        self.assertIn("domrect-inline-text", source)
        self.assertIn("domrect-inline-display", source)
        self.assertIn("domrect-inline-fragments", source)
        self.assertIn("domrect-hidden-zero", source)
        self.assertIn("domrect-after-style-reflow", source)
        self.assertIn("LADYBIRD_MOBILE_GEOMETRY_ONLY", runner)
        self.assertIn("/grid-fr-layout.html", runner)
        self.assertIn("/stylesheet-grid-fr-layout.html", runner)
        self.assertIn("/grid-fr-layout.css", runner)
        self.assertIn("/grid-areas-layout.html", runner)
        self.assertIn("/stylesheet-grid-areas-layout.html", runner)
        self.assertIn("/grid-areas-layout.css", runner)

    def test_native_sites_worker_applies_resolved_address_policy_before_tcp_open(self):
        import subprocess
        worker_dir = ROOT / "experiments/ladybird-native-sites/https-worker/src"
        main = (worker_dir / "main.rs").read_text()
        self.assertIn("mod address_policy;", main)
        resolved = main.index("address_policy::allowed_destination")
        socket_open = main.index(".open(ip, job.url.port)")
        self.assertLess(resolved, socket_open)
        self.assertIn('"Destination address denied"', main)
        with tempfile.TemporaryDirectory() as directory:
            binary = Path(directory) / "address-policy-tests"
            subprocess.run([
                "rustc", "--edition=2024", "--test",
                str(worker_dir / "address_policy.rs"), "-o", str(binary),
            ], check=True)
            subprocess.run([str(binary)], check=True, capture_output=True, text=True)

    def test_mobile_worker_manifest_rejects_wrong_tcp_page_layout(self):
        manifest = {
            "mobile_https_worker": {
                "features": ["desktop-tcp", "test-fixtures"],
                "tcp_layout": "private-slot-4",
                "artifact": "https-worker-mobile.elf",
            },
            "artifacts": {"https-worker-mobile.elf": "a" * 64},
        }
        mobile_builder.validate_mobile_https_worker_manifest(
            manifest, "https-worker-mobile.elf", "a" * 64
        )
        manifest["mobile_https_worker"]["tcp_layout"] = "shared-slot-2"
        with self.assertRaisesRegex(AssertionError, "private-slot-4"):
            mobile_builder.validate_mobile_https_worker_manifest(
                manifest, "https-worker-mobile.elf", "a" * 64
            )

    def test_mobile_worker_manifest_requires_matching_private_slot_four_artifact(self):
        manifest = {
            "mobile_https_worker": {
                "features": ["desktop-tcp", "test-fixtures"],
                "tcp_layout": "private-slot-4",
                "artifact": "https-worker-mobile.elf",
            },
            "artifacts": {"https-worker-mobile.elf": "a" * 64},
        }
        with self.assertRaisesRegex(AssertionError, "desktop-tcp"):
            invalid = json.loads(json.dumps(manifest))
            invalid["mobile_https_worker"]["features"].remove("desktop-tcp")
            mobile_builder.validate_mobile_https_worker_manifest(
                invalid, "https-worker-mobile.elf", "a" * 64
            )
        with self.assertRaisesRegex(AssertionError, "artifact hash"):
            mobile_builder.validate_mobile_https_worker_manifest(
                manifest, "https-worker-mobile.elf", "b" * 64
            )

    def test_startup_uses_settled_full_viewport_not_provisional_size(self):
        self.assertIsNone(settled_full_viewport(1800))
        self.assertEqual(settled_full_viewport(2130), 2130)

    def test_public_page_acceptance_survives_interleaved_worker_console_records(self):
        trace = (
            "HTTPS|START|id=173|host=example.net\n"
            "HASKELL_DNS|query example.net via 10.0.2.3\n"
            "BROWSER_NET|DNS_START|slot=2|length=11|reply=0x430\n"
            "HASKELL_DNS|answer 172.66.175.59\n"
            "HASKELL_TCP|open slot=2 172.66.175.59:443\n"
            "HTTPS|TLS|id=173|utc=1796604894\n"
            "TTPS|DONE|id=173|host=example.net|status=200|bytes=577|ms=135\n"
            "NHTTPS|COMPLETE|seq=173|ok=1|bytes=577|url=https://example.net/\n"
            "NHTTPS|PAGE|url=https://example.net/|generation=156\n"
        )
        self.assertTrue(successful_public_page(trace, "https://example.net/"))
        self.assertFalse(successful_public_page(
            trace.replace("ok=1", "ok=0"), "https://example.net/"
        ))

    def test_public_page_acceptance_survives_uart_split_inside_completion_marker(self):
        # Reproduces the mobile compositor/worker interleave: the completion
        # marker itself is split, then the worker's correlated success fields
        # follow after unrelated UART output.
        trace = (
            "NHTTPS|COMPL"
            + "BROWSER|INPUT_RAW|button=1|x=540|y=100|" * 24
            + "ETE|seq=1|ok=1|bytes=577|url=https://example.com/\n"
            + "NHTTPS|PAGE|url=https://example.com/|generation=5\n"
        )
        self.assertTrue(successful_public_page(trace, "https://example.com/"))
        self.assertFalse(successful_public_page(
            trace.replace("url=https://example.com/", "url=https://example.net/", 1),
            "https://example.com/",
        ))
        self.assertFalse(successful_public_page(
            trace.replace("ok=1", "ok=0"), "https://example.com/"
        ))

    def test_ladybird_phone_requires_expanded_root_cnode(self):
        with tempfile.TemporaryDirectory() as directory:
            config = Path(directory) / "sdk/board/qemu_virt_aarch64_el1/smp-debug/include/kernel/gen_config.json"
            config.parent.mkdir(parents=True)
            config.write_text(json.dumps({"ROOT_CNODE_SIZE_BITS": "17", "MAX_NUM_NODES": "4"}))
            with self.assertRaisesRegex(AssertionError, "CNode-18"):
                mobile_builder.validate_ladybird_root_cnode(Path(directory))
            config.write_text(json.dumps({"ROOT_CNODE_SIZE_BITS": "18", "MAX_NUM_NODES": "2"}))
            with self.assertRaisesRegex(AssertionError, "four CPU cores"):
                mobile_builder.validate_ladybird_root_cnode(Path(directory))
            config.write_text(json.dumps({"ROOT_CNODE_SIZE_BITS": "18", "MAX_NUM_NODES": "4"}))
            self.assertEqual(mobile_builder.validate_ladybird_root_cnode(Path(directory)), (18, 4))

    def test_boot_readiness_survives_interleaved_first_frame_serial_record(self):
        manifest = dict(ladybird=True, maps=False, maps_os_unlock=False,
                        encrypted_browser_storage=False)
        trace = "SLINT UTM FRAME READY 1080x2340 STRIDE 3240 REV 4\nBROWSER|READY|interactive-local-forms\n"
        self.assertTrue(boot_ready(manifest, trace))

    def test_combined_maps_ladybird_boot_waits_for_frame_and_maps_not_unopened_browser(self):
        manifest = dict(ladybird=True, maps=True, maps_os_unlock=False,
                        encrypted_browser_storage=False)
        self.assertFalse(boot_ready(manifest, "SLINT UTM FRAME READY\n"))
        self.assertTrue(boot_ready(manifest,
            "SLINT UTM FRAME READY\nCOMAPS|READY|offline|no network\n"))

    def test_combined_maps_ladybird_can_use_stable_qmp_observations_when_uart_interleaves(self):
        manifest = dict(ladybird=True, maps=True, maps_os_unlock=False,
                        encrypted_browser_storage=False, native_fetch_candidate=True,
                        observation=True)
        self.assertFalse(boot_ready(manifest, "SLINT UTM FRAME READY\n"))
        self.assertTrue(boot_ready(manifest, "", observed=True))
        manifest["encrypted_browser_storage"] = True
        self.assertFalse(boot_ready(manifest, "", observed=True))

    def test_mobile_maps_observation_requires_stable_ui_and_published_map_frame(self):
        with tempfile.TemporaryDirectory() as directory:
            ui = struct.pack("<13Q", 0x4e584445534b3031, 0, *([0] * 11))
            values = [0] * 512
            values[0] = 2
            values[1] = 0x4e584d4150303031
            values[3] = 1
            map_state = struct.pack("<512Q", *values)

            class Qmp:
                def send(self, command, arguments):
                    self.assert_command = command
                    address = arguments["val"]
                    source = ui if address == 0x5fb92000 else map_state
                    Path(arguments["filename"]).write_bytes(source[:arguments["size"]])

            self.assertTrue(mobile_browser_utm.observed_mobile_maps_boot(Qmp(), Path(directory)))
            values[3] = 0
            map_state = struct.pack("<512Q", *values)
            self.assertFalse(mobile_browser_utm.observed_mobile_maps_boot(Qmp(), Path(directory)))

    def test_disposable_runner_accepts_mobile_ladybird_profile(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("mobile-ladybird", source)

    def test_qmp_only_runner_requires_unlocked_host_for_utm_startup(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("--qmp-only", source)
        self.assertIn("require_unlocked_host(host_locked())", source)
        self.assertNotIn("if not a.qmp_only:require_unlocked_host(host_locked())", source)

    def test_native_pointer_scenario_requests_its_controlled_fixture(self):
        expected_paths = getattr(mobile_browser_utm, "expected_fixture_paths", lambda *_: None)
        expected = expected_paths({"LADYBIRD_MOBILE_NATIVE_POINTER_ONLY": "1"}, {"native_fetch_candidate": True})
        self.assertEqual(expected, ("/native-pointer.html",))

    def test_new_one_shot_vm_is_removed_after_disposable_test(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("if registered and not a.reuse and not (a.leave_running and passed):", source)
        self.assertIn("deleted=ctl('delete',tag)", source)

    def test_runner_waits_for_native_ladybird_ready_record(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("BROWSER|READY|interactive-local-forms", source)

    def test_runner_selects_ladybird_input_suite(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("mobile_ladybird_input", source)

    def test_ladybird_mobile_input_harness_is_in_build_provenance(self):
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("tests/mobile_ladybird_input.py", source)

    def test_fetch_candidate_keeps_local_startup_then_uses_explicit_public_navigation(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        candidate = source[source.index("    if fetch_candidate:"):source.index("    assert browser()[4] == full_height")]
        self.assertIn('go_home()', candidate)
        self.assertIn('tap(300, 190)', candidate)
        self.assertIn('enter_address("https://example.com/")', candidate)
        self.assertIn('successful_public_page(trace()[https_start:], "https://example.com/")', candidate)
        self.assertIn('after-same-origin-fetch', source)
        self.assertIn('same-origin-body', source)
        self.assertIn('cross-origin-denied', source)

    def test_mobile_fetch_candidate_exercises_upstream_trusted_inner_html_and_csp(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn('trusted-inner-html.html', source)
        self.assertIn('if trusted_types_candidate:', source)
        for marker in (
            "trusted-types-factory-defined",
            "trusted-types-policy-created",
            "trusted-types-inner-html-accepted",
            "trusted-types-raw-string-blocked",
            "trusted-types-inner-html-round-trip",
        ):
            self.assertIn(marker, source)
        self.assertIn("trusted-inner-html.html", runner)
        self.assertIn("native_trusted_types_candidate", runner)

    def test_native_sites_manifest_uses_build_mode_for_candidate_provenance(self):
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        compose = (ROOT / "experiments/ladybird-native-sites/compose.py").read_text()
        self.assertIn("INNER_HTML_ENABLED=os.getenv('LADYBIRD_NATIVE_INNER_HTML_CANDIDATE','1')!='0'", build)
        self.assertIn("trusted_types_candidate=bool(INNER_HTML_ENABLED)", build)
        self.assertIn("build_mode.get('trusted_types_candidate',False)", compose)

    def test_runner_passes_fetch_options_only_to_ladybird_harness(self):
        calls = []
        def capture(*args, **kwargs):
            calls.append((args, kwargs))
        common = (capture, object(), object(), object())
        mobile_browser_utm.exercise_input(dict(ladybird=False), *common,
                                          fetch_fixture_origin="https://fixture.invalid")
        self.assertEqual(calls[-1][1], {})
        mobile_browser_utm.exercise_input(dict(ladybird=True,
            native_fetch_candidate=True, native_trusted_types_candidate=True),
            *common, fetch_fixture_origin="https://fixture.invalid")
        self.assertEqual(calls[-1][1], dict(fetch_candidate=True,
            fetch_https_probe_candidate=False,
            fetch_fixture_origin="https://fixture.invalid", svg_images_candidate=False,
            trusted_types_candidate=True))

    def test_maps_ladybird_profile_receives_fixture_for_browser_regression(self):
        calls = []
        def capture(*args, **kwargs):
            calls.append((args, kwargs))
        common = (capture, object(), object(), object())
        mobile_browser_utm.exercise_input(dict(ladybird=True, maps=True,
            native_fetch_candidate=True, native_trusted_types_candidate=True),
            *common, fetch_fixture_origin="https://fixture.invalid")
        self.assertEqual(calls[-1][1], dict(fetch_candidate=True,
            fetch_https_probe_candidate=False,
            fetch_fixture_origin="https://fixture.invalid", svg_images_candidate=False,
            trusted_types_candidate=True))

    def test_mobile_address_entry_waits_for_keyboard_viewport_before_typing(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        enter = source[source.index("    def enter_address(value):"):source.index("\n    # Keep the boot trace")]
        self.assertLess(enter.index("until(lambda: browser()[1] == 1)"),
                        enter.index("until(lambda: browser()[4] < 1800)"))
        self.assertLess(enter.index("until(lambda: browser()[4] < 1800)"),
                        enter.index("word(value)"))

    def test_mobile_history_saves_final_scroll_after_key_scroll_burst(self):
        trace = "BROWSER|SCROLL|y=35\nBROWSER|SCROLL|y=210\nBROWSER|SCROLL|y=700\n"
        self.assertEqual(latest_browser_scroll(trace), 700)

    def test_mobile_scroll_marker_survives_interleaved_uart_writers(self):
        trace = "BROWUIINPUT|SCANOUT\nGPU|COPY\nSER|SCROLL|y=220\n"
        self.assertEqual(latest_browser_scroll(trace), 220)

    def test_mobile_fetch_candidate_covers_abort_worker_cancel_and_recovery(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        for marker in ("fetch_fixture_origin", "fetch-cancel.html", "fetch-abort-rejected",
                       "fetch-after-abort", 'has_serial_marker("HTTPS|CANCEL", canceled_context)',
                       'has_serial_marker("HTTPS|DONE|id=" + ticket, canceled_context)', 'worker_canceled'):
            self.assertIn(marker, source)
        runner = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("fixture_server", runner)
        self.assertIn("fetch_fixture_origin=", runner)
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("setTimeout(()=>controller.abort(),2000)", fixture)
        self.assertIn("if path in ('/fetch-api-slow.txt','/xhr-native-slow.txt'):time.sleep(3)", fixture)

    def test_fetch_abort_fixture_reopens_ladybird_after_boot_probe(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        start = source.index("    if fetch_candidate:")
        end = source.index("    assert browser()[4] == full_height", start)
        branch = source[start:end]
        required = ("go_home()", "tap(300, 190)",
                    "until(lambda: ui()[1] == 18 and browser()[3] == 1)",
                    'enter_address("https://example.com/")', "if fetch_fixture_origin:",
                    "enter_address(cancel_url)")
        positions = [branch.index(token) for token in required]
        self.assertEqual(positions, sorted(positions))

    def test_native_browser_drives_upstream_animation_frames_from_software_ticks(self):
        source = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        tick_branch = source[source.index("if(channel==2){"):source.index("if(channel==3)")]
        self.assertIn("native_browser_frame()", tick_branch)
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        self.assertIn("native_browser_pump();", painter[painter.index('extern \"C\" void native_browser_frame()'):])

    def test_native_browser_reuses_composed_software_tick_channel(self):
        import subprocess
        contract_dir = ROOT / "experiments/ladybird-native-sites"
        system = subprocess.check_output(
            [sys.executable, "-c", "from contract import SYSTEM; print(SYSTEM)"],
            cwd=contract_dir, text=True)
        import xml.etree.ElementTree as ET
        root = ET.fromstring(system)
        channels = [
            {end.get("pd"): end for end in channel.findall("end")}
            for channel in root.findall("channel")
        ]
        self.assertTrue(any(
            channel.get("browser_tick", {}).get("id") == "0"
            and channel.get("ladybird_web", {}).get("id") == "2"
            for channel in channels
        ))
        source = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        self.assertNotIn("sddf/timer", source)

    def test_mobile_ladybird_uses_an_independent_browser_tick(self):
        import xml.etree.ElementTree as ET
        system = ET.Element("system")
        endpoint = mobile_builder.attach_browser_tick(system)
        tick = system.find("protection_domain[@name='browser_tick']")
        self.assertEqual(tick.get("priority"), "96")
        self.assertEqual(tick.get("budget"), "100")
        self.assertEqual(tick.get("period"), "10000")
        self.assertEqual(tick.find("program_image").get("path"), "ticker.elf")
        self.assertEqual(tick.findall("map"), [])
        self.assertEqual(endpoint, ("browser_tick", 0, False))
        self.assertEqual(system.findall("channel"), [])
        source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        self.assertIn("('native_browser',2,*browser_tick)", source)
        self.assertIn("tick_stage=ROOT/'build/ladybird-native-window'", source)
        channel = ET.SubElement(system, "channel")
        ET.SubElement(channel, "end", pd="native_browser", id="2")
        ET.SubElement(channel, "end", pd="browser_tick", id="0")
        timer_channel = ET.SubElement(system, "channel")
        ET.SubElement(timer_channel, "end", pd="browser_tick", id="1", pp="true")
        ET.SubElement(timer_channel, "end", pd="timer_driver", id="9")
        mobile_builder.validate_browser_tick(system)
        duplicate = ET.SubElement(system, "channel")
        ET.SubElement(duplicate, "end", pd="native_browser", id="2")
        ET.SubElement(duplicate, "end", pd="timer_driver", id="9")
        with self.assertRaises(AssertionError):
            mobile_builder.validate_browser_tick(system)

    def test_desktop_sites_and_mobile_use_the_source_built_browser_tick(self):
        for name in ("experiments/ladybird-native-sites/build.py", "experiments/ladybird-native-sites/compose.py"):
            source = (ROOT / name).read_text()
            self.assertIn("build/ladybird-native-window", source)
            self.assertIn("tick_manifest['artifacts']['ticker.elf']", source)

    def test_headless_event_loop_schedules_real_upstream_rendering_tasks(self):
        adapt = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        self.assertIn("'EventLoop::EventLoop(Type type)'", adapt)
        self.assertIn("'void EventLoop::queue_task_to_update_the_rendering()'", adapt)
        self.assertIn("void EventLoop::update_the_rendering()", adapt)
        self.assertIn("bool Navigable::has_a_rendering_opportunity() const", adapt)
        self.assertIn("relative_high_resolution_time(m_last_render_opportunity_time, relevant_global_object(*document))", adapt)
        self.assertIn("raf-time-origin", (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text())
        self.assertIn("auto active_window = navigable->active_window();", adapt)
        self.assertIn("('HTMLLoop',STAGE/'profile/HTMLLoop.cpp')", build)
        self.assertIn("build/ladybird-native-resources/HTMLLoop.o", build)

    def test_native_browser_uses_existing_software_tick_for_render_opportunities(self):
        source = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        self.assertIn("if(channel==2){", source)
        tick_branch = source[source.index("if(channel==2){"):source.index("if(channel==3)")]
        self.assertIn("native_browser_frame()", tick_branch)

    def test_native_browser_runs_upstream_animation_frames_on_software_ticks(self):
        raster = (ROOT / "experiments/ladybird-native-sites/raster.c").read_text()
        painter = (ROOT / "experiments/ladybird-native-sites/painter.cpp").read_text()
        tick_branch = raster[raster.index("if(channel==2){"):raster.index("if(channel==3)")]
        self.assertIn("native_browser_frame()", tick_branch)
        self.assertIn("queue_task_to_update_the_rendering()", painter)
        self.assertIn("extern \"C\" void native_browser_frame()", painter)
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("requestAnimationFrame", fixture)
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        self.assertIn("LADYBIRD_SITE_ANIMATION_FRAME_ONLY", exercise)
        self.assertIn("'DOMRectList'", (ROOT / "experiments/ladybird-native-sites/build.py").read_text())
        window_host = (ROOT / "experiments/ladybird-native-sites/window_host.cpp").read_text()
        prepare_source = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        self.assertIn('"requestAnimationFrame"_utf16_fly_string', window_host)
        self.assertIn('"cancelAnimationFrame"_utf16_fly_string', window_host)
        self.assertIn("current_window.request_animation_frame(callback)", window_host)
        self.assertIn("set_initial_visibility_state(HTML::VisibilityState::Visible)", window_host)
        self.assertIn("m_system_visibility_state = VisibilityState::Visible", prepare_source)
        self.assertIn("raf-visible", fixture)
        self.assertIn("readonly attribute boolean hidden;", prepare_source)
        self.assertIn("readonly attribute DOMString visibilityState;", prepare_source)
        self.assertIn("current_window.cancel_animation_frame(handle)", window_host)
        sites_prepare = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        self.assertIn("patch_upstream_function(window_profile,signature,body)", sites_prepare)
        sites_build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        self.assertIn("UpstreamWindowAnimationFrames", sites_build)
        self.assertIn("AnimationFrameCallbackDriver.cpp", sites_build)
        self.assertIn("HTML/Scripting/ExceptionReporter.cpp", sites_build)

    def test_native_browser_exposes_upstream_mutation_observer_microtasks(self):
        prepare = (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text()
        build = (ROOT / "experiments/ladybird-native-sites/build.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        exercise = (ROOT / "experiments/ladybird-native-sites/exercise.py").read_text()
        mobile = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn("DOM/MutationObserver", prepare)
        self.assertIn("DOM/MutationRecord", prepare)
        self.assertIn("attribute DOMString? oldValue", prepare)
        self.assertIn("'MutationObserver','MutationRecord'", build)
        self.assertIn("new MutationObserver", fixture)
        self.assertIn("LADYBIRD_SITE_MUTATION_OBSERVER_ONLY", exercise)
        self.assertIn("takeRecords()", fixture)
        self.assertIn('"MutationObserver"_utf16_fly_string', build)
        self.assertIn("mo-record-old-values", mobile)
        self.assertIn("LADYBIRD_MOBILE_MUTATION_OBSERVER_ONLY", mobile)
        self.assertIn("if not FETCH_API_ENABLED:site_bindings += ('AbortSignal','AbortController')", build)
        self.assertIn("if not FETCH_API_ENABLED:jobs += [('UpstreamAnimationFrameExceptionReporter'", build)
        self.assertIn("assert len(job_names)==len(set(job_names))", build)

    def test_mobile_resize_observer_profile_is_scoped_to_the_disposable_fixture(self):
        environment = {"LADYBIRD_MOBILE_RESIZE_OBSERVER_ONLY": "1"}
        manifest = {"ladybird": True, "maps": True, "native_fetch_candidate": True}
        self.assertEqual(mobile_browser_utm.choose_input_suite(manifest, environment), "ladybird")
        self.assertEqual(mobile_browser_utm.expected_fixture_paths(environment, manifest), ("/resize-observer.html",))
        harness = (ROOT / "tests/mobile_browser_utm.py").read_text()
        mobile = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        fixture = (ROOT / "experiments/ladybird-native-sites/fixture_server.py").read_text()
        self.assertIn("LADYBIRD_MOBILE_RESIZE_OBSERVER_ONLY", harness)
        self.assertIn("return ('/resize-observer.html',)", harness)
        self.assertIn("resize-observer-api", mobile)
        self.assertIn("resize-observer-authored-border", mobile)
        self.assertIn("resize-observer-initial", mobile)
        self.assertIn("resize-observer-updated", mobile)
        self.assertIn("resize-observer-disconnect", mobile)
        self.assertIn("resize-observer-loop-error", mobile)
        self.assertIn("borderBoxSize", fixture)
        self.assertIn("devicePixelContentBoxSize", fixture)
        self.assertIn("observer.observe(target,{box:'border-box'})", fixture)
        self.assertIn("expectedBorder=expected+12", fixture)
        self.assertIn("style.borderTopWidth==='2px'", fixture)
        self.assertIn("authoredBorderWidth==='2px'", fixture)
        self.assertIn("saved_data_used=False", mobile)
        self.assertIn("pixel_wifi_touched=False", mobile)
        self.assertIn("ResizeObserverEntry", fixture)
        self.assertIn("event instanceof ErrorEvent", fixture)
        self.assertIn("ResizeObserver loop completed with undelivered notifications.", fixture)
        self.assertIn("ErrorEvent::create(document->realm(), EventNames::error, event_init)", (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text())
        self.assertIn("resize_observer_delivery_was_bounded", (ROOT / "experiments/ladybird-native-sites/prepare.py").read_text())

    def test_mobile_ladybird_uses_the_dedicated_browser_tcp_worker(self):
        build_source = (ROOT / "experiments/mobile-browser/build.py").read_text()
        network_source = (ROOT / "experiments/ladybird-native-sites/network.py").read_text()
        self.assertIn("https-worker-mobile.elf", build_source)
        self.assertIn("desktop-tcp", network_source)

    def test_reused_fixture_cannot_switch_browser_engines(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("installed.get('ladybird',False)==m.get('ladybird',False)", source)

    def test_stage_manifest_names_the_selected_engine_consistently(self):
        source = (ROOT / "tests/mobile_browser_utm.py").read_text()
        self.assertIn("manifest.get('ladybird',False)==(manifest.get('browser_engine')=='Ladybird')", source)

    def test_mobile_form_smoke_covers_keyboard_edit_and_submit(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        forms = (ROOT / "experiments/ladybird-native-sites/forms.inc").read_text()
        for behavior in ("browser()[1] == 1", "FORMS|EDIT", '"Saved"', "GO / ENTER"):
            self.assertIn(behavior, source)
        self.assertIn('screen("ladybird-mobile-form-edit", ["Ada", "HIDE"])', source)
        self.assertIn("field.value='Ada'", forms)
        self.assertIn("Editing local form", forms)

    def test_local_and_https_forms_share_dom_derived_tab_order(self):
        forms = (ROOT / "experiments/ladybird-native-sites/forms.inc").read_text()
        start = forms.index("static void tab_focus(bool reverse){")
        end = forms.index("\nstatic bool mouse_event", start)
        tab_focus = forms[start:end]
        self.assertIn("control_tab_order.size()", tab_focus)
        self.assertIn("control_enabled(*next)", tab_focus)
        self.assertNotIn("if(https_document)", tab_focus)
        self.assertNotIn('static StringView const order[]={"name"sv', tab_focus)

    def test_local_form_probe_assertions_only_run_on_their_fixture_page(self):
        forms = (ROOT / "experiments/ladybird-native-sites/forms.inc").read_text()
        self.assertIn("if(!https_document && page_id==0)", forms)
        self.assertIn("if(page_id==0 && !https_document)", forms)

    def test_mobile_ladybird_smoke_checks_public_https(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn("https://example.com/", source)
        self.assertIn("https://example.net/", source)
        self.assertIn("outside the old fixed domain list", source)
        self.assertIn('successful_public_page(trace()[https_start:], "https://example.com/")', source)
        self.assertIn("This domain is for use in documentation examples", source)

    def test_phone_keyboard_resizes_the_browser_surface_and_restores_it(self):
        source = (ROOT / "tests/mobile_ladybird_input.py").read_text()
        self.assertIn("browser()[4] < full_height", source)
        self.assertIn("browser()[4] > reduced_height", source)
        self.assertIn("time.sleep(0.075)", source)
        self.assertIn("time.sleep(0.25)", source)

    def test_foreground_browser_notifications_poll_keyboard_and_viewport_state(self):
        source = (ROOT / "experiments/slint-notes/src/utm.rs").read_text()
        start = source.index('if channels.contains(Channel::new(17)) {')
        end = source.index('\n        }', start) + len('\n        }')
        branch = source[start:end]
        self.assertIn("self.mobile_browser.borrow_mut().poll(&self._ui)", branch)
        self.assertLess(branch.index("self.mobile_browser.borrow_mut().poll(&self._ui)"),
                        branch.index("if self._ui.get_page()==18"))


if __name__ == "__main__":
    unittest.main()
