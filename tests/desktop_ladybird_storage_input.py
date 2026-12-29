"""Exercise real browser localStorage through the desktop lock lifecycle."""
import hashlib
import json
import re
import sys
import time
from pathlib import Path

from desktop_boot_ready import gpu_boot_state
from desktop_dock_geometry import item_center as dock_item_center
from desktop_trio_lock_input import Lifecycle, PASSWORD
from mobile_browser_utm import serial_marker

ROOT = Path(__file__).resolve().parents[1]


def storage_fixture_stage(candidates=None):
    """Return a prepared disposable HTTPS fixture stage for the storage E2E.

    Prefer the current native-sites stage so fixture ports and TLS certificates
    match the current Ladybird desktop binary, with cookie-js retained as a
    legacy fallback.
    """
    if candidates is None:
        candidates = (ROOT / "build/ladybird-native-sites",
                      ROOT / "build/ladybird-cookie-js")
    required = ("fixture.json", "test-fixture-tls/server.pem",
                "test-fixture-tls/server.key")
    for stage in candidates:
        stage = Path(stage)
        if all((stage / name).is_file() for name in required):
            return stage
    raise FileNotFoundError("no prepared disposable Ladybird HTTPS fixture stage")


def normalize_interleaved_console(output):
    """Join browser markers split by periodic diagnostics from other PDs."""
    for pattern in (
        r"SLINT SIMPLEX CHATS \d+\r?\n",
        r"SLINT MESSAGES SERVICE LOAD PASS LEN \d+\r?\n",
        r"SIMPLEXIPC\|MESSAGES_APP\|(?:RECEIVE_EMPTY|REQUEST_SENT)\r?\n",
        r"VAULT\|FILE_READ\|channel=Channel \{ index: \d+ \} file=\d+\r?\n",
        r"SIMPLEX_VAULT\|(?:REQ|REPLY)\|[0-9a-f|]+\r?\n",
    ):
        output = re.sub(pattern, "", output)
    return output


def browser_idle_pattern():
    marker = "SITE|IDLE|pending=0"
    # Concurrent worker startup can interrupt the browser write with several
    # complete lines. Keep both halves and require a worker or broker record
    # in the gap so an unrelated line cannot stand in for browser readiness.
    gap = r"(?=[^\n]*(?:-WORKER\||HTTPS\||HASKELL_TCP\|))[\s\S]{1,512}?\n"
    splits = [re.escape(marker[:split]) + gap + re.escape(marker[split:])
              for split in range(1, len(marker))]
    return r"(?:" + "|".join([re.escape(marker), *splits]) + r")(?:\r?\n)"


def validate_checks(output, labels):
    """Require successful upstream __httpsCheck results for every label."""
    output = normalize_interleaved_console(output)
    if "LADYBIRD|FAIL|" in output or "MON|ERROR" in output:
        raise AssertionError("browser runtime failed: " + output[-2500:])
    for label in labels:
        if re.search(r"NHTTPS\|CHECK\|" + re.escape(label) + r"\|ok=0", output):
            raise AssertionError(f"browser check failed: {label}: {output[-2500:]}")
        if not re.search(r"NHTTPS\|CHECK\|" + re.escape(label) + r"\|ok=1(?:\r?\n|$)", output):
            raise AssertionError(f"missing browser check: {label}: {output[-2500:]}")
    return tuple(labels)


def wait_checks(driver, start, labels, timeout=60):
    for label in labels:
        driver.wait(r"NHTTPS\|CHECK\|" + re.escape(label) + r"\|ok=[01]", start, timeout)
    output = driver.output()[start:]
    validate_checks(output, labels)
    return output


def navigate_checked(driver, path, labels, timeout=60):
    start = driver.address(path)
    wait_checks(driver, start, labels, timeout)
    driver.idle(start)
    validate_checks(driver.output()[start:], labels)
    return start


def open_browser(monitor, viewport=(2560, 1600), app_count=3):
    """Focus or relaunch the browser after the OS lock evicts its process."""
    w, h = viewport[0] // 2, viewport[1] // 2
    x, y = dock_item_center(viewport, app_count, 3)
    monitor.send("input-send-event", {"events": [
        {"type": "abs", "data": {"axis": "x", "value": round(x * 32767 / (w - 1))}},
        {"type": "abs", "data": {"axis": "y", "value": round(y * 32767 / (h - 1))}},
        {"type": "btn", "data": {"button": "left", "down": True}},
        {"type": "btn", "data": {"button": "left", "down": False}},
    ]})
    time.sleep(.2)


def make_driver(monitor, trace_path, stage, boot, life):
    if str(ROOT / "experiments/ladybird-native-fragments") not in sys.path:
        sys.path.insert(0, str(ROOT / "experiments/ladybird-native-fragments"))
    from driver import Driver
    from frame_sync import frame_pattern
    from input_keys import keys_for_character

    class AwakeDriver(Driver):
        def activity(self):
            life.activity()

        def idle(self, start):
            idle = self.wait(browser_idle_pattern(), start)
            self.wait(frame_pattern(), idle)

        def address(self, path):
            # Match LadybirdCase.url: do not gate keyboard navigation on the
            # ADDRESS-FOCUS serial marker. Other guest domains can split that
            # short line while writing concurrently, which made a successful
            # Ctrl+L look like lost input and caused the old test to time out.
            start = len(self.output())
            self.keys(["ctrl", "l"])
            time.sleep(.25)
            url = path if "://" in path else (
                "https://10.0.2.2:" + str(json.loads((self.stage / "fixture.json").read_text())["good_port"]) + path
            )
            for char in url:
                self.keys(keys_for_character(char))
                time.sleep(.06)
            time.sleep(.35)
            self.keys(["ret"])
            return start

        def wait(self, pattern, start=0, timeout=55):
            # Browser startup and storage calls can take longer than the test
            # image's one-minute idle-lock interval under UTM. Keep the device
            # active while waiting for guest progress; explicit lock checks
            # below still exercise the same eviction/recovery path.
            deadline = time.monotonic() + timeout
            while True:
                life.activity()
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    raise TimeoutError(f"{pattern}: {self.output()[-2500:]}")
                match = re.search(pattern, normalize_interleaved_console(self.output()[start:]))
                if match:
                    return start + match.end()
                time.sleep(min(0.04, remaining))

        def wait_worker_result(self, label, start):
            marker = f"|{label}|ok="
            deadline = time.monotonic() + 90
            while time.monotonic() < deadline:
                life.activity()
                output = normalize_interleaved_console(self.output()[start:])
                if marker + "0" in output:
                    return False
                if serial_marker(marker + "1", output):
                    return True
                time.sleep(.1)
            raise TimeoutError(f"worker check did not report: {label}")

    return AwakeDriver(monitor, trace_path, stage, boot, {"checks": [], "scanout_sha256": {}})


FIRST_PAGE_CHECKS = (
    "secure-context", "window-origin", "local-storage-api",
    "local-storage-write", "local-storage-remove-clear",
)
NEXT_CHECKS = ("local-storage-navigation-retained",)
COOKIE_FIRST_CHECKS = ("storage-cookie-first",)
COOKIE_RECOVERY_CHECKS = ("storage-cookie-second",)
SRI_CHECKS = ("module-script-sri",)
XHR_CHECKS = ("xhr-global", "xhr-get", "xhr-event-order", "xhr-post", "xhr-response-type-json", "xhr-abort", "xhr-after-abort", "xhr-timeout", "xhr-timeout-event-order")
TEXT_ENCODING_CHECKS = ("text-encoding-global", "text-encoder-utf8", "text-encoder-encodeinto", "text-decoder-utf8", "text-decoder-label", "text-decoder-fatal", "text-decoder-bom")
WORKER_CHECKS = ("native-worker-script-executed", "native-worker-message-roundtrip",
                 "native-worker-second-script-executed", "native-worker-second-message-roundtrip")
WORKER_FAILURE_CHECKS = ("native-worker-missing", "native-worker-mime",
                         "native-worker-cross-origin", "native-worker-cross-redirect",
                         "native-worker-same-redirect", "native-worker-after-failure")
WORKER_BLOCKED_PATHS = {"/native-worker-cross-target.js", "/native-worker-redirect-target.js"}
WORKER_ROUNDTRIP_PASS = "/native-worker-roundtrip-pass.txt"
WORKER_RECOVERY_PASS = "/native-worker-recovery-pass.txt"
WORKER_PARALLEL_PASS = "/native-worker-parallel-pass.txt"
WORKER_MODULE_PAGE = "/native-worker-module/test.html"
WORKER_MODULE_PASS = "/native-worker-module/pass.txt"
WORKER_FETCH_CASES = (("test.html", "pass.txt"), ("blocked.html", "blocked-pass.txt"))
WORKER_TIMERS_BASE = "/native-worker-timers/"
WORKER_POOL_BASE = "/native-worker-pool/"
WORKER_FETCH_BASE = "/native-worker-fetch/"
WORKER_NAVIGATION_MODES = ("starting", "running")


def verify_worker_requests(stage, offset):
    rows = (stage / "requests.jsonl").read_bytes()[offset:].splitlines()
    requested = {json.loads(row)["path"].split("?", 1)[0] for row in rows}
    assert not requested & WORKER_BLOCKED_PATHS, "a denied worker request reached the fixture"
    expected = {"/native-worker-missing.js", "/native-worker-text.txt",
                "/native-worker-cross-redirect.js", "/native-worker-same-redirect.js",
                "/native-worker.js"}
    assert expected <= requested, f"worker transport checks missing: {expected - requested}"


def verify_browser_storage_initial(monitor, trace_path, stage, life, viewport=(2560, 1600), app_count=3):
    open_browser(monitor, viewport, app_count)
    browser = make_driver(monitor, trace_path, stage, 1, life)
    navigate_checked(browser, "/session-storage.html", FIRST_PAGE_CHECKS)
    navigate_checked(browser, "/session-storage-next.html", NEXT_CHECKS)
    fixture = json.loads((stage / "fixture.json").read_text())
    cross_url = f"https://10.0.2.2:{fixture['bad_port']}/session-storage-cross.html"
    navigate_checked(browser, cross_url, ("local-storage-origin-isolated",))
    navigate_checked(browser, "/session-storage-return.html", ("local-storage-origin-restored",))
    navigate_checked(browser, "/cookie-vault-persist-first.html", COOKIE_FIRST_CHECKS)
    navigate_checked(browser, "/module-sri.html", SRI_CHECKS)
    navigate_checked(browser, "/xhr-native.html", XHR_CHECKS)
    navigate_checked(browser, "/text-encoding.html", TEXT_ENCODING_CHECKS)


def verify_browser_storage_recovery(monitor, trace_path, stage, boot_num, life, viewport=(2560, 1600), app_count=3):
    open_browser(monitor, viewport, app_count)
    browser = make_driver(monitor, trace_path, stage, boot_num, life)
    navigate_checked(browser, "/session-storage-next.html", NEXT_CHECKS)
    navigate_checked(browser, "/cookie-vault-persist-second.html", COOKIE_RECOVERY_CHECKS)


def verify_browser_workers(monitor, trace_path, stage, boot_num, life, viewport, app_count):
    open_browser(monitor, viewport, app_count)
    browser = make_driver(monitor, trace_path, stage, boot_num, life)
    wait_worker_checks(browser, "/native-worker.html", WORKER_CHECKS)


def verify_browser_worker_failures(monitor, trace_path, stage, boot_num, life, viewport, app_count):
    open_browser(monitor, viewport, app_count)
    browser = make_driver(monitor, trace_path, stage, boot_num, life)
    offset = fixture_log_offset(stage)
    # The fixture only runs the final successful worker if all preceding
    # cases pass. Checking that marker avoids depending on six serial lines
    # surviving simultaneous service output.
    wait_worker_checks(browser, "/native-worker-failures.html", WORKER_FAILURE_CHECKS[-1:])
    verify_worker_requests(stage, offset)


def verify_worker_navigation_trace(output, mode, *, delayed_script_requested=False):
    output = normalize_interleaved_console(output)
    assert "LADYBIRD|FAIL|" not in output
    assert serial_marker("|SERVICE|TERMINATE|agent=", output), "outgoing worker did not terminate"
    assert serial_marker("|SERVICE|SLOT-RECLAIMED", output), "worker slot did not become reusable"
    assert serial_marker("/native-worker-navigation-result.html", output)
    if mode == "starting":
        assert delayed_script_requested, "delayed script never reached the HTTPS fixture"
        # Match a service marker with one bounded UART interruption. Keep
        # part of CANCEL-FETCH on both sides so an unrelated count=1 record
        # cannot complete it.
        service_prefix = "|SERVICE|CANCEL-FETCH"
        service_canceled = any(re.search(
            re.escape(service_prefix[:split]) + r"[\s\S]{0,192}?" +
            re.escape(service_prefix[split:]) + r"\|count=1(?:\r?\n|$)", output,
        ) for split in range(len("|SERVICE|CA"), len(service_prefix) - 1))
        # The broker offers independent evidence when its line is intact.
        # Client zero belongs to the page and job zero means nothing was pending.
        broker_canceled = re.search(
            r"HTTPS\|CANCEL\|client=[12]\|command_seq=\d+\|job_seq=[1-9]\d*(?:\r?\n|$)", output,
        )
        assert service_canceled or broker_canceled, \
            "in-flight worker fetch was not canceled"


def fixture_log_offset(stage):
    log = stage / "requests.jsonl"
    return log.stat().st_size if log.is_file() else 0


def worker_fixture_passed(stage, offset, path):
    request_log = stage / "requests.jsonl"
    if not request_log.is_file():
        return False
    with request_log.open("rb") as log:
        log.seek(offset)
        # The page reports after the checks finish. Guest UART can split a
        # pass marker across more than one intervening component's output.
        return any(json.loads(row)["path"] == path
                   for row in log if row.endswith(b"\n"))


def verify_browser_resource_queue(monitor, trace_path, stage, life, viewport, app_count):
    from resource_queue_check import exercise_resource_queue

    open_browser(monitor, viewport, app_count)
    browser = make_driver(monitor, trace_path, stage, 1, life)
    exercise_resource_queue(
        stage, browser.address, lambda: browser.keys(["esc"]), browser.output,
        lambda check, seconds: life.until(check, timeout=seconds, awake=True),
        serial_marker, dialog_keys=lambda key: browser.keys([key]),
    )


def verify_worker_module_requests(stage, offset):
    with (stage / "requests.jsonl").open("rb") as log:
        log.seek(offset)
        requested = [json.loads(row)["path"] for row in log if row.endswith(b"\n")]
    base = "/native-worker-module/"
    assert all(base + path not in requested for path in (
        "cross-entry.js", "cross-dep.js", "blocked/csp.js", "blocked/data.json", "blocked/redirect.js"
    )), "a denied module worker URL reached the server"
    assert requested.count(base + "shared.js") == 2, "shared dependency must load once per worker realm"
    for path in ("real/main.js", "real/left.js", "real/right.js", "data.json"):
        assert requested.count(base + path) == 2, f"fresh worker did not reload {path}"
    for path in ("missing-dep.js", "text.txt", "redirect-dep.js", "oversized.js", "missing-first.js"):
        assert base + path in requested, f"missing module worker error case: {path}"


def exercise_worker_module_https(browser, stage):
    offset = fixture_log_offset(stage)
    browser.address(WORKER_MODULE_PAGE)
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        if worker_fixture_passed(stage, offset, WORKER_MODULE_PASS):
            verify_worker_module_requests(stage, offset)
            return
        browser.activity()
        time.sleep(.1)
    raise TimeoutError("module worker graph verification did not complete")


def exercise_worker_parallel_https(browser, stage):
    offset = fixture_log_offset(stage)
    browser.address("/native-worker-parallel.html")
    deadline = time.monotonic() + 90
    while time.monotonic() < deadline:
        if worker_fixture_passed(stage, offset, WORKER_PARALLEL_PASS):
            return
        time.sleep(.1)
    raise TimeoutError("page and worker HTTPS verification did not complete")


def verify_worker_fetch_requests(stage, offset):
    with (stage / "requests.jsonl").open("rb") as log:
        log.seek(offset)
        requests = [json.loads(row) for row in log if row.endswith(b"\n")]
    observed = [row for row in requests if row["path"].startswith(WORKER_FETCH_BASE)]
    methods = {(row["method"], row["path"].removeprefix(WORKER_FETCH_BASE)) for row in observed}
    assert {("HEAD", "resource.json"), ("POST", "echo.txt"), ("GET", "large.txt"), ("GET", "slow.txt"),
            ("GET", "after-abort.txt"), ("GET", "cors.txt"), ("GET", "no-cors.txt")} <= methods
    assert not any(row["path"].endswith(("blocked-target.txt", "?auth")) for row in observed)
    assert all(not row.get("authorization") for row in observed)
    post = next(row for row in observed if row["method"] == "POST")
    assert post["body"] == "worker body" and not post.get("cookie")


def exercise_worker_fetch(browser, stage):
    offset = fixture_log_offset(stage)
    for page, result in WORKER_FETCH_CASES:
        start = browser.address(WORKER_FETCH_BASE + page)
        deadline = time.monotonic() + 120
        while not worker_fixture_passed(stage, offset, WORKER_FETCH_BASE + result):
            if time.monotonic() >= deadline:
                raise TimeoutError(browser.output()[start:][-4500:])
            browser.activity()
            time.sleep(.1)
    verify_worker_fetch_requests(stage, offset)


def verify_worker_timer_requests(stage, offset):
    assert worker_fixture_passed(stage, offset, WORKER_TIMERS_BASE + "replacement.js")
    assert not worker_fixture_passed(stage, offset, WORKER_TIMERS_BASE + "retired.txt"), \
        "terminated worker's timer fired in the next realm"


def exercise_worker_timers(browser, stage):
    offset = fixture_log_offset(stage)
    start = browser.address(WORKER_TIMERS_BASE + "test.html")
    deadline = time.monotonic() + 120
    while not worker_fixture_passed(stage, offset, WORKER_TIMERS_BASE + "pass.txt"):
        if time.monotonic() >= deadline:
            raise TimeoutError(browser.output()[start:][-4500:])
        browser.activity()
        time.sleep(.1)
    verify_worker_timer_requests(stage, offset)


def verify_worker_pool_requests(stage, offset):
    with (stage / "requests.jsonl").open("rb") as log:
        log.seek(offset)
        paths = [json.loads(row)["path"] for row in log if row.endswith(b"\n")]
    paths = [path.removeprefix(WORKER_POOL_BASE) for path in paths if path.startswith(WORKER_POOL_BASE)]
    assert {"held.txt", "fetch.txt", "release.txt", "after.txt", "replacement.js", "still.txt", "pass.txt"} <= set(paths)
    assert paths.index("fetch.txt") < paths.index("replacement.js") < paths.index("release.txt") < paths.index("still.txt")
    assert not ({"excess.js", "stale.txt"} & set(paths)), paths


def exercise_worker_pool(browser, stage):
    offset = fixture_log_offset(stage)
    start = browser.address(WORKER_POOL_BASE + "test.html")
    deadline = time.monotonic() + 150
    while not worker_fixture_passed(stage, offset, WORKER_POOL_BASE + "pass.txt"):
        if time.monotonic() >= deadline:
            raise TimeoutError(browser.output()[start:][-6000:])
        browser.activity()
        time.sleep(.1)
    verify_worker_pool_requests(stage, offset)


WORKER_DYNAMIC_BASE = "/native-worker-dynamic/"


def verify_worker_dynamic_requests(stage, offset):
    with (stage / "requests.jsonl").open("rb") as log:
        log.seek(offset)
        paths = [json.loads(row)["path"] for row in log if row.endswith(b"\n")]
    paths = [path.removeprefix(WORKER_DYNAMIC_BASE) for path in paths if path.startswith(WORKER_DYNAMIC_BASE)]
    assert {"value.json", "mime.js", "missing.js", "cross-redirect.js", "delayed.js", "module.js", "pass.txt"} <= set(paths)
    assert paths.count("nested.js") == paths.count("nested-value.js") == 2, paths
    assert {f"quota-{i}.js" for i in range(29)} <= set(paths)
    assert paths.index("delayed.js") < paths.index("module.js") < paths.index("release-delay.txt")
    assert not {"stale.txt", "quota-29.js", "bad-type.css", "denied.js"} & set(paths), paths


def exercise_worker_dynamic_imports(browser, stage):
    offset = fixture_log_offset(stage)
    start = browser.address(WORKER_DYNAMIC_BASE + "test.html")
    deadline = time.monotonic() + 210
    while not worker_fixture_passed(stage, offset, WORKER_DYNAMIC_BASE + "pass.txt"):
        output = browser.output()[start:]
        if "NHTTPS|CHECK|native-worker-dynamic|ok=0" in output or time.monotonic() >= deadline:
            raise RuntimeError(output[-6000:])
        browser.activity()
        time.sleep(.1)
    verify_worker_dynamic_requests(stage, offset)


def exercise_worker_navigation(browser):
    for mode in WORKER_NAVIGATION_MODES:
        offset = fixture_log_offset(browser.stage)
        start = browser.address(f"/native-worker-navigation-{mode}.html")
        deadline = time.monotonic() + 90
        while not worker_fixture_passed(browser.stage, offset, WORKER_ROUNDTRIP_PASS):
            if time.monotonic() >= deadline:
                raise TimeoutError(f"worker did not recover after navigation during {mode}")
            browser.activity()
            time.sleep(.1)
        verify_worker_navigation_trace(
            browser.output()[start:], mode,
            delayed_script_requested=mode == "starting" and
            worker_fixture_passed(browser.stage, offset, "/native-worker-delayed.js"),
        )


def wait_worker_checks(browser, path, labels):
    start = browser.address(path)
    # A worker's serial output can split even the check label. Match only the
    # expected marker, allowing bounded intervening service output.
    for label in labels:
        if not browser.wait_worker_result(label, start):
            raise AssertionError(f"browser worker check failed: {label}")
    browser.idle(start)
    output = normalize_interleaved_console(browser.output()[start:])
    if "LADYBIRD|FAIL|" in output or "MON|ERROR" in output:
        raise AssertionError("browser runtime failed: " + output[-2500:])


def exercise(monitor, trace_path, data, evidence):
    trace_path, data, evidence = Path(trace_path), Path(data), Path(evidence)
    life = Lifecycle(monitor, data, evidence)
    # This test verifies browser checks and lock-state memory erasure directly;
    # VirGL screenshot readback is not part of its acceptance criteria.
    life.screenshot = lambda _name: None
    life.enroll()
    stage = storage_fixture_stage()
    boot = gpu_boot_state(monitor, data)
    viewport = tuple(boot["gpu"][9:11]) if boot.get("gpu") else (2560, 1600)
    manifest_path = data / "build-manifest.json"
    app_count = len(json.loads(manifest_path.read_text()).get("apps", [])) if manifest_path.is_file() else 3
    verify_browser_storage_initial(monitor, trace_path, stage, life, viewport, app_count or 3)

    disk = data / "blank.img"
    ciphertext = disk.read_bytes()
    for cleartext in (b"local-origin", b"cross-origin", b"vaultpersistent", PASSWORD.encode()):
        if cleartext in ciphertext:
            raise AssertionError(f"browser data unexpectedly appears in cleartext disk data: {cleartext!r}")

    status = life.status()
    epoch, generation = status[2], status[8]
    life.key("f9")
    life.until(lambda: life.locked(epoch + 1), timeout=90)
    locked = gpu_boot_state(monitor, data, True)
    if not locked["ready"] or not locked["locked"]:
        raise AssertionError("desktop did not reach the locked GPU state")

    # A successful authentication advances the trusted generation exactly
    # once; the pre-lock value must not be mistaken for the post-unlock value.
    life.unlock(epoch + 1, generation + 1)
    verify_browser_storage_recovery(monitor, trace_path, stage, 2, life, viewport, app_count or 3)

    status = life.status()
    life.key("f9")
    life.until(lambda: life.locked(status[2] + 1), timeout=90)
    monitor.send("system_reset")
    life.until(lambda: "LOCK_AUTH|RESTORED_LOCKED" in trace_path.read_text(errors="replace") and life.locked(1), timeout=150)
    life.unlock(1, 1)
    verify_browser_storage_recovery(monitor, trace_path, stage, 3, life, viewport, app_count or 3)

    if PASSWORD in trace_path.read_text(errors="replace"):
        raise AssertionError("disposable test passphrase leaked into guest diagnostics")
    report = {
        "passed": True,
        "checks": [
            "real upstream HTTPS page exercised localStorage APIs, persistent/HttpOnly/session cookies, and same-origin navigation retention",
            "separate HTTPS port received an isolated origin store; original origin restored its value",
            "matching SHA-384 external module executed and mismatched-integrity module was blocked before evaluation",
            "upstream XMLHttpRequest is exposed on Window; same-origin HTTPS GET verifies readyState, status, responseText, response headers, and POST sends the exact request body",
            "upstream TextEncoder and TextDecoder round-trip UTF-8 and exercise encodeInto boundaries, Windows-1252 labels, fatal decoding, and BOM handling",
            "OS lock evicted the managed browser and session cookies; same-origin localStorage and persistent cookies remained after unlock",
            "cold reboot returned to locked state; localStorage and persistent cookies returned only after passphrase unlock while session cookies stayed evicted",
            "browser values and disposable passphrase were absent from raw vault disk and guest diagnostics",
        ],
        # navigate_checked validates the live trace before it returns its
        # offset; keep the evidence report as the names of those verified checks.
        "first_page": list(FIRST_PAGE_CHECKS) + list(COOKIE_FIRST_CHECKS) + list(SRI_CHECKS) + list(XHR_CHECKS) + list(TEXT_ENCODING_CHECKS),
        "lock_recovery": list(NEXT_CHECKS) + list(COOKIE_RECOVERY_CHECKS),
        "cold_boot_recovery": list(NEXT_CHECKS) + list(COOKIE_RECOVERY_CHECKS),
        "saved_data_used": False,
        "pixel_wifi_touched": False,
        "vault_sha256": hashlib.sha256(ciphertext).hexdigest(),
        "scope": "disposable wrapped vault; real HTTPS and upstream JS; QMP OS lock; software passphrase wrapping",
    }
    (evidence / "ladybird-storage-lock-validation.json").write_text(json.dumps(report, indent=2) + "\n")
    print("PASS Ladybird localStorage and persistent cookies survive OS lock and cold boot after unlock", flush=True)
