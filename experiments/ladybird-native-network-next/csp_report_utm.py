#!/usr/bin/env python3
"""Exercise native CSP report-uri POST and redirect rejection in diskless UTM."""
import base64
import hashlib
import http.server
import json
import os
import shutil
import ssl
import subprocess
import sys
import threading
import time
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
STAGE = ROOT / "build/ladybird-cookie-js"
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-fragments"))
from runtime_utm import (ENGINE, FRAMEWORKS, QmpPipe, clean_bundle, command,
                         prepare_launcher, registry_has, validate_command)
sys.path.insert(0, str(ROOT / "experiments/ladybird-native-blocking-scripts"))
from driver import Driver


def start_fixture(stage):
    cfg = json.loads((stage / "fixture.json").read_text())
    records = []
    lock = threading.Lock()

    class Handler(http.server.BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *_args):
            pass

        def do_GET(self):
            listener = b"addEventListener('securitypolicyviolation',e=>__httpsCheck('csp-event-seen',true));"
            listener_hash = base64.b64encode(hashlib.sha256(listener).digest()).decode("ascii")
            listener_tag = b"<script>" + listener + b"</script>"
            if self.path.startswith("/csp-event-seen"):
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                with lock:
                    records.append({"method": "GET", "path": self.path})
                return
            if self.path == "/inline-ran":
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                with lock:
                    records.append({"method": "GET", "path": self.path})
                return
            if self.path == "/external-script-ran":
                self.send_response(204)
                self.send_header("Content-Length", "0")
                self.end_headers()
                with lock:
                    records.append({"method": "GET", "path": self.path})
                return
            if self.path in ("/blocked-style.css", "/blocked-image.png", "/dynamic-blocked-image.png"):
                with lock:
                    records.append({"method": "GET", "path": self.path})
                body = b"body{color:red}" if self.path.endswith(".css") else b"not-an-image"
                self.send_response(200)
                self.send_header("Content-Type", "text/css" if self.path.endswith(".css") else "image/png")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
                return
            if self.path == "/csp-listener.js":
                body = b"addEventListener('securitypolicyviolation',e=>__httpsCheck('csp-event-seen',true));"
                status, mime = 200, "text/javascript"
            elif self.path == "/csp-meta-driver.js":
                body = b"let l=document.createElement('link');l.rel='stylesheet';l.href='/blocked-style.css';l.addEventListener('error',()=>__httpsCheck('csp-meta-style-error',true));document.body.appendChild(l);let i=document.createElement('img');i.src='/blocked-image.png';i.addEventListener('error',()=>__httpsCheck('csp-meta-image-error',true));document.body.appendChild(i);"
                status, mime = 200, "text/javascript"
            elif self.path == "/csp-dynamic-meta-driver.js":
                body = b"let m=document.createElement('meta');m.setAttribute('http-equiv','Content-Security-Policy');m.content=\"script-src 'self'; img-src 'none'; report-uri /csp-dynamic-meta-report\";document.getElementById('meta-head').appendChild(m);let i=document.createElement('img');i.addEventListener('error',()=>__httpsCheck('csp-dynamic-meta-image-error',true));i.src='/dynamic-blocked-image.png';document.body.appendChild(i);"
                status, mime = 200, "text/javascript"
            elif self.path == "/blocked-script.js":
                body = b"fetch('/external-script-ran').catch(()=>{});"
                status, mime = 200, "text/javascript"
                with lock:
                    records.append({"method": "GET", "path": self.path})
            elif self.path == "/trusted-types-sink.js":
                body = b"try{document.getElementById('tt-sink').insertAdjacentHTML('beforeend','<img src=/trusted-types-ran>')}catch(e){}"
                status, mime = 200, "text/javascript"
            elif self.path in ("/csp-report.html", "/csp-report-redirect.html", "/csp-trusted-types.html", "/csp-external-script.html", "/csp-subresources.html", "/csp-meta-resources.html", "/csp-meta-dynamic.html", "/csp-fragment.html"):
                body = b"<!doctype html><html><head>" + listener_tag + b"</head><body><img id='inline-sink'><script>document.getElementById('inline-sink').setAttribute('src','/inline-ran')</script>CSP report fixture</body></html>"
                status, mime = 200, "text/html"
                if self.path == "/csp-trusted-types.html":
                    body = b"<!doctype html><html><head>" + listener_tag + b"</head><body><div id='tt-sink'></div><script async src='/trusted-types-sink.js'></script>Trusted Types fixture</body></html>"
                elif self.path == "/csp-external-script.html":
                    body = b"<!doctype html><html><head>" + listener_tag + b"</head><body><script async src='/blocked-script.js'></script>External CSP fixture</body></html>"
                elif self.path == "/csp-subresources.html":
                    script = b"let l=document.createElement('link');l.rel='stylesheet';l.href='/blocked-style.css';l.addEventListener('error',()=>__httpsCheck('csp-style-error',true));document.body.appendChild(l);let i=document.createElement('img');i.src='/blocked-image.png';i.addEventListener('error',()=>__httpsCheck('csp-image-error',true));document.body.appendChild(i);"
                    body = b"<!doctype html><html><head>" + listener_tag + b"</head><body><script>" + script + b"</script>Subresource CSP fixture</body></html>"
                elif self.path == "/csp-meta-resources.html":
                    meta_policy = "script-src 'self' 'sha256-" + listener_hash + "'; style-src 'none'; img-src 'none'; report-uri /csp-meta-report"
                    body = b"<!doctype html><html><head>" + listener_tag + b'<meta http-equiv="Content-Security-Policy" content="' + meta_policy.encode("ascii") + b'"></head><body><script async src="/csp-meta-driver.js"></script>Meta resource CSP fixture</body></html>'
                elif self.path == "/csp-meta-dynamic.html":
                    body = b"<!doctype html><html><head id='meta-head'><script>addEventListener('securitypolicyviolation',e=>__httpsCheck('csp-event-seen',true));</script></head><body><script async src='/csp-dynamic-meta-driver.js'></script>Dynamic meta CSP fixture</body></html>"
                elif self.path == "/csp-fragment.html":
                    body = b"<!doctype html><html><body><div id='target'></div><script>let target=document.getElementById('target');target.insertAdjacentHTML('beforeend','<span id=fragment-inserted>Inserted</span>');target.insertAdjacentHTML('beforeend','<script>globalThis.fragmentScriptRan=true</scr'+'ipt>');__httpsCheck('fragment-inserted',document.getElementById('fragment-inserted').textContent==='Inserted');__httpsCheck('fragment-script-inert',globalThis.fragmentScriptRan!==true);</script></body></html>"
            else:
                body, status, mime = b"not found", 404, "text/plain"
            self.send_response(status)
            self.send_header("Content-Type", mime)
            self.send_header("Content-Length", str(len(body)))
            if self.path in ("/csp-meta-resources.html", "/csp-meta-dynamic.html"):
                # This page must rely solely on its meta-delivered policy.
                policy = None
            elif self.path == "/csp-trusted-types.html":
                policy = "default-src 'none'; script-src 'self' 'sha256-" + listener_hash + "'; img-src 'self'; require-trusted-types-for 'script'; report-uri /csp-trusted-types-report"
            elif self.path == "/csp-subresources.html":
                script_hash = base64.b64encode(hashlib.sha256(script).digest()).decode("ascii")
                policy = "default-src 'none'; script-src 'self' 'sha256-" + listener_hash + "' 'sha256-" + script_hash + "'; style-src 'none'; img-src 'none'; report-uri /csp-resource-report"
            elif self.path == "/csp-fragment.html":
                policy = "default-src 'self'; script-src 'self' 'unsafe-inline'; img-src 'self'"
            else:
                script_sources = "'sha256-" + listener_hash + "'" if self.path == "/csp-external-script.html" else "'self' 'sha256-" + listener_hash + "'"
                report_path = "/csp-report-redirect" if self.path == "/csp-report-redirect.html" else "/csp-external-report" if self.path == "/csp-external-script.html" else "/csp-report"
                policy = "default-src 'none'; script-src " + script_sources + "; img-src 'self'; report-uri " + report_path
            if policy is not None:
                self.send_header("Content-Security-Policy", policy)
            self.send_header("Connection", "close")
            self.end_headers()
            self.wfile.write(body)

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length)
            record = {"method": "POST", "path": self.path,
                      "content_type": self.headers.get("Content-Type"),
                      "origin": self.headers.get("Origin"),
                      "cookie": self.headers.get("Cookie"), "body": body.decode("utf-8", "replace")}
            with lock:
                records.append(record)
            if self.path == "/csp-report-redirect":
                self.send_response(307)
                self.send_header("Location", "/csp-report-final")
                self.send_header("Content-Length", "0")
                self.end_headers()
                return
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.send_header("Connection", "close")
            self.end_headers()

    server = http.server.ThreadingHTTPServer(("127.0.0.1", cfg["good_port"]), Handler)
    server.daemon_threads = True
    tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    tls.load_cert_chain(stage / "test-fixture-tls/server.pem", stage / "test-fixture-tls/server.key")
    server.socket = tls.wrap_socket(server.socket, server_side=True)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return cfg, records, lock, server, thread


def wait_for(predicate, timeout=20):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(.05)
    raise TimeoutError("CSP report fixture did not reach expected state")


def main():
    assert (STAGE / "loader.img").is_file(), "build the native CSP report candidate first"
    stage = ROOT / "build/ladybird-csp-report-utm"
    stage.mkdir(parents=True, exist_ok=True)
    # Never let a previous run's request capture satisfy this live fixture.
    (stage / "requests.json").unlink(missing_ok=True)
    tag = str(uuid.uuid4()).upper()
    assert not registry_has(tag)
    bundle = stage / ("Runtime-" + tag)
    bundle.mkdir()
    data = bundle / "boot-1"
    data.mkdir()
    for suffix in (".in", ".out"):
        os.mkfifo(str(data / "monitor") + suffix, 0o600)
    shutil.copyfile(STAGE / "loader.img", bundle / "loader.img")
    launcher = prepare_launcher(stage)
    args = command(launcher, ENGINE, bundle, tag, 1)
    validate_command(args, launcher, ENGINE, bundle, tag, 1)
    cfg, records, lock, server, thread = start_fixture(STAGE)
    process = None
    q = None
    result = {"passed": False, "disposable": True, "saved_data_used": False,
              "regular_vm_touched": False, "pixel_wifi_touched": False}
    try:
        with (stage / "runtime.log").open("w") as log:
            process = subprocess.Popen(args, env=dict(os.environ, DYLD_FRAMEWORK_PATH=str(FRAMEWORKS)), stdout=log, stderr=subprocess.STDOUT)
            q = QmpPipe(data / "monitor")
            q.connect()
            driver = Driver(q, data / "trace.log", STAGE, 1, {"checks": [], "scanout_sha256": {}})
            driver.wait(r"BROWSER\|READY\|interactive-local-forms", 0, 120)
            first = driver.load("/csp-report.html")
            wait_for(lambda: any(r.get("method") == "POST" and r.get("path") == "/csp-report" for r in records))
            driver.wait(r"NHTTPS\|CHECK\|csp-event-seen\|ok=1", first, 30)
            with lock:
                success_report = next(r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-report")
                assert not any(r.get("method") == "GET" and r.get("path") == "/inline-ran" for r in records)
            assert success_report["content_type"] == "application/csp-report"
            assert success_report["origin"] is None and success_report["cookie"] is None
            assert len(success_report["body"].encode()) <= 16 * 1024
            parsed = json.loads(success_report["body"])
            assert "csp-report" in parsed
            assert "NHTTPS|COMPLETE" in driver.output()[first:]

            second = driver.load("/csp-report-redirect.html")
            driver.wait(r"NHTTPS\|REPORT-REDIRECT-DENIED", second, 30)
            with lock:
                assert not any(r.get("path") == "/csp-report-final" for r in records)
                redirected = [r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-report-redirect"]
            assert redirected
            third = driver.load("/csp-trusted-types.html")
            wait_for(lambda: any(r.get("method") == "POST" and r.get("path") == "/csp-trusted-types-report" for r in records))
            driver.wait(r"NHTTPS\|CHECK\|csp-event-seen\|ok=1", third, 30)
            with lock:
                tt_report = next(r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-trusted-types-report")
                assert not any(r.get("method") == "GET" and r.get("path") == "/trusted-types-ran" for r in records)
            assert tt_report["content_type"] == "application/csp-report"
            assert tt_report["origin"] is None and tt_report["cookie"] is None
            tt_json = json.loads(tt_report["body"])
            assert "csp-report" in tt_json
            assert tt_json["csp-report"]["effective-directive"] == "require-trusted-types-for", tt_json
            fourth = driver.load("/csp-external-script.html")
            wait_for(lambda: any(r.get("method") == "POST" and r.get("path") == "/csp-external-report" for r in records))
            driver.wait(r"CSP\|REQUEST\|SCRIPT\|BLOCKED", fourth, 30)
            with lock:
                assert not any(r.get("method") == "GET" and r.get("path") == "/blocked-script.js" for r in records)
                assert not any(r.get("method") == "GET" and r.get("path") == "/external-script-ran" for r in records)
                external_report = next(r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-external-report")
            external_json = json.loads(external_report["body"])
            assert external_json["csp-report"]["effective-directive"] == "script-src-elem", external_json
            fifth = driver.load("/csp-subresources.html")
            wait_for(lambda: len([r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-resource-report"]) >= 2)
            for marker in ("csp-style-error", "csp-image-error"):
                driver.wait(r"NHTTPS\|CHECK\|" + marker + r"\|ok=1", fifth, 30)
            wait_for(lambda: driver.output()[fifth:].count("NHTTPS|CHECK|csp-event-seen|ok=1") >= 2)
            with lock:
                assert not any(r.get("method") == "GET" and r.get("path") in ("/blocked-style.css", "/blocked-image.png") for r in records)
                resource_reports = [r for r in records if r.get("method") == "POST" and r.get("path") == "/csp-resource-report"]
            directives = {json.loads(r["body"])["csp-report"]["effective-directive"] for r in resource_reports}
            assert directives == {"style-src-elem", "img-src"}, directives
            sixth = driver.load("/csp-meta-resources.html")
            for marker in ("csp-meta-style-error", "csp-meta-image-error"):
                driver.wait(r"NHTTPS\|CHECK\|" + marker + r"\|ok=1", sixth, 30)
            wait_for(lambda: driver.output()[sixth:].count("NHTTPS|CHECK|csp-event-seen|ok=1") >= 2)
            with lock:
                assert not any(r.get("method") == "GET" and r.get("path") in ("/blocked-style.css", "/blocked-image.png") for r in records)
                assert not any(r.get("method") == "POST" and r.get("path") == "/csp-meta-report" for r in records)
            seventh = driver.load("/csp-meta-dynamic.html")
            driver.wait(r"NHTTPS\|CHECK\|csp-dynamic-meta-image-error\|ok=1", seventh, 30)
            driver.wait(r"NHTTPS\|CHECK\|csp-event-seen\|ok=1", seventh, 30)
            with lock:
                assert not any(r.get("method") == "GET" and r.get("path") == "/dynamic-blocked-image.png" for r in records)
                assert not any(r.get("method") == "POST" and r.get("path") == "/csp-dynamic-meta-report" for r in records)
            eighth = driver.load("/csp-fragment.html")
            driver.wait(r"NHTTPS\|CHECK\|fragment-inserted\|ok=1", eighth, 30)
            driver.wait(r"NHTTPS\|CHECK\|fragment-script-inert\|ok=1", eighth, 30)
            result.update(passed=True, checks=["blocked inline script produced no resource side effect", "CSP violation event fired and delivered bounded HTTPS report POST", "report POST omitted Origin/Cookie and serialized csp-report JSON", "307 report endpoint was rejected without following Location", "Trusted Types innerHTML sink stayed blocked and emitted a CSP report", "external script request was denied before network dispatch and reported", "external stylesheet request was denied before ResourceLoader dispatch and failed through link error events", "image request was denied before ResourceLoader dispatch and failed through image error events", "style-src-elem and img-src reports were serialized", "CSP-only HTMLMetaElement adapter applied the upstream meta policy insertion algorithm before stylesheet and image requests", "meta policy violation events fired and report-uri remained disabled per the meta CSP algorithm", "DOM-inserted HTMLMetaElement applied its CSP before a later image request and stripped report-uri", "upstream fragment parser inserted HTML under the native CSP candidate", "inserted fragment script remained inert under an inline-permitting policy"], reports=len([r for r in records if r.get("method") == "POST"]))
            (stage / "requests.json").write_text(json.dumps(records, indent=2) + "\n")
            (stage / "trace.log").write_text(driver.output())
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2)
        if process and process.poll() is None:
            if q:
                try:
                    q.send("quit")
                except Exception:
                    pass
            try:
                process.wait(timeout=15)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
        if q:
            q.close()
        if (data / "trace.log").exists():
            shutil.copyfile(data / "trace.log", stage / "trace.log")
        clean_bundle(stage, bundle, tag, [process] if process else [])
        result["disposable_fixture_deleted"] = not bundle.exists()
        (stage / "validation.json").write_text(json.dumps(result, indent=2) + "\n")
    assert result["passed"]
    print("PASS native CSP report-uri UTM fixture")


if __name__ == "__main__":
    main()
