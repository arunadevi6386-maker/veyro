#!/usr/bin/env python3
"""Veyro's provider-safe HTTP load harness.

Run this only against an isolated environment.  Its normal mode requires the
target application to have the deterministic provider explicitly enabled; it
never enables that application switch itself and never sends live AI traffic.
"""

from __future__ import annotations

import argparse
import base64
import json
import os
import secrets
import statistics
import sys
import threading
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path

import requests


OUTCOMES = (("success", 200), ("timeout", 503), ("429", 429), ("5xx", 503))
TINY_PNG = base64.b64decode(
    "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYGAAAAAEAAH2FzhVAAAAAElFTkSuQmCC"
)


def percentile(values, fraction):
    if not values:
        return None
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, round((len(ordered) - 1) * fraction))]


def route_metric_key(route):
    """Group resource IDs so endpoint latency stays useful across VUs."""
    path = route.split("?", 1)[0]
    if path.startswith("/conversation/"):
        return "/conversation/:id"
    if path.startswith("/message-attachments/"):
        return "/message-attachments/:id"
    return path


class Results:
    def __init__(self):
        self._lock = threading.Lock()
        self.latencies = []
        self.route_latencies = defaultdict(list)
        self.statuses = Counter()
        self.routes = Counter()
        self.failure_count = 0
        self.provider_outcomes = Counter()
        self.auth_session_failures = 0
        self.database_failures = 0
        self.transport_failures = 0
        self.failure_samples = []

    def record(self, route, response, expected, provider_outcome=None):
        latency_ms = round(response.elapsed.total_seconds() * 1000)
        matched = response.status_code == expected
        with self._lock:
            self.latencies.append(latency_ms)
            self.route_latencies[route_metric_key(route)].append(latency_ms)
            self.statuses[str(response.status_code)] += 1
            self.routes[route] += 1
            if provider_outcome:
                self.provider_outcomes[provider_outcome] += int(matched)
            if response.status_code in {401, 403}:
                self.auth_session_failures += 1
            if response.headers.get("X-Veyro-Error-Class") == "database":
                self.database_failures += 1
            if not matched:
                self.failure_count += 1
                if len(self.failure_samples) < 20:
                    self.failure_samples.append({"route": route, "status": response.status_code, "expected": expected})

    def transport_failure(self, route, error):
        with self._lock:
            self.failure_count += 1
            self.transport_failures += 1
            self.database_failures += 1 if "database" in type(error).__name__.lower() else 0
            if len(self.failure_samples) < 20:
                self.failure_samples.append({"route": route, "transport": type(error).__name__})

    def snapshot(self, elapsed):
        with self._lock:
            total = sum(self.routes.values()) + self.transport_failures
            route_latency_ms = {
                route: {
                    "count": len(values),
                    "p50": percentile(values, .50),
                    "p95": percentile(values, .95),
                    "p99": percentile(values, .99),
                }
                for route, values in sorted(self.route_latencies.items())
            }
            return {
                "total_requests": total,
                "success_count": max(0, total - self.failure_count),
                "failure_count": self.failure_count,
                "requests_per_second": round(total / elapsed, 2) if elapsed else 0,
                "latency_ms": {"p50": percentile(self.latencies, .50), "p95": percentile(self.latencies, .95), "p99": percentile(self.latencies, .99)},
                "http_4xx": sum(count for code, count in self.statuses.items() if 400 <= int(code) < 500),
                "http_5xx": sum(count for code, count in self.statuses.items() if int(code) >= 500),
                "provider_timeout_count": self.provider_outcomes["timeout"],
                "provider_429_count": self.provider_outcomes["429"],
                "provider_5xx_count": self.provider_outcomes["5xx"],
                "database_failure_count": self.database_failures,
                "auth_session_failure_count": self.auth_session_failures,
                "status_counts": dict(sorted(self.statuses.items())),
                "route_counts": dict(self.routes),
                "route_latency_ms": route_latency_ms,
                "failure_samples": list(self.failure_samples),
            }


class ProcessMonitor:
    def __init__(self, pid):
        self.pid = pid
        self.samples = []
        self.stop_event = threading.Event()
        self.thread = None

    def start(self):
        if not self.pid:
            return
        try:
            import psutil
            self.process = psutil.Process(self.pid)
            self._prime_processes()
        except (ImportError, OSError):
            self.process = None
            return
        self.thread = threading.Thread(target=self._run, daemon=True)
        self.thread.start()

    def _processes(self):
        try:
            return [self.process, *self.process.children(recursive=True)]
        except Exception:
            return [self.process]

    def _prime_processes(self):
        for process in self._processes():
            try:
                process.cpu_percent(None)
            except Exception:
                continue

    def _run(self):
        while not self.stop_event.wait(1):
            try:
                processes = self._processes()
                cpu_percent = 0.0
                ram_bytes = 0
                for process in processes:
                    try:
                        cpu_percent += process.cpu_percent(None)
                        ram_bytes += process.memory_info().rss
                    except Exception:
                        continue
                self.samples.append((cpu_percent, ram_bytes, len(processes)))
            except Exception:
                return

    def finish(self):
        self.stop_event.set()
        if self.thread:
            self.thread.join(timeout=2)
        if not self.samples:
            return {"available": False, "note": "Pass --server-pid with psutil installed to collect local process CPU/RAM."}
        return {
            "available": True,
            "cpu_percent_average": round(statistics.fmean(sample[0] for sample in self.samples), 2),
            "cpu_percent_peak": round(max(sample[0] for sample in self.samples), 2),
            "ram_bytes_peak": max(sample[1] for sample in self.samples),
            "process_count_peak": max(sample[2] for sample in self.samples),
            "note": "Local Gunicorn master-and-worker aggregate only; it is not Railway telemetry.",
        }


class VirtualUser:
    def __init__(self, base_url, run_id, index, timeout, results):
        self.base_url = base_url.rstrip("/")
        self.index = index
        self.timeout = timeout
        self.results = results
        self.session = requests.Session()
        # Keep every phase in a distinct RFC 2544 documentation-range client
        # cohort. Reusing index-only addresses carried registration limits from
        # an earlier phase into later ones and made concurrency results invalid.
        ip_seed = int(run_id[:6], 16) % (250 * 254)
        address = ip_seed + index
        self.session.headers.update({
            "X-Forwarded-For": f"198.18.{(address // 254) % 250}.{address % 254 + 1}"
        })
        self.email = f"load-{run_id}-{index}@example.test"
        self.password = "Load-test-pass-123!"
        self.conversation_id = None

    def request(self, route, method, expected=200, provider_outcome=None, **kwargs):
        try:
            response = self.session.request(method, self.base_url + route, timeout=self.timeout, **kwargs)
            self.results.record(route, response, expected, provider_outcome)
            return response
        except requests.RequestException as error:
            self.results.transport_failure(route, error)
            return None

    def bootstrap(self, include_attachment=True):
        registration = self.request("/register", "POST", data={
            "username": f"load{self.index}", "email": self.email,
            "password": self.password, "terms_consent": "true",
        })
        if not registration or registration.status_code != 200 or not registration.json().get("success"):
            return False
        login = self.request("/login", "POST", data={"email": self.email, "password": self.password})
        if not login or login.status_code != 200 or not login.json().get("success"):
            return False
        if not self.request("/new_chat", "POST"):
            return False
        # Empty "New Chat" conversations are deliberately absent from the
        # sidebar response.  Prime through the deterministic provider so the
        # real persistence/title path makes this user's conversation visible
        # before the harness needs its owner-scoped identifier.
        primed = self.request(
            "/ask", "POST", provider_outcome="success",
            data={"message": "Load bootstrap [VEYRO_LOAD_PROVIDER_OUTCOME:success]"},
        )
        if not primed or primed.status_code != 200:
            return False
        conversations = self.request("/conversations", "GET")
        if not conversations or conversations.status_code != 200:
            return False
        rows = conversations.json()
        self.conversation_id = rows[0]["id"] if rows else None
        if not self.conversation_id:
            return False
        self.request("/api/tasks", "POST", expected=201, json={"title": "Load harness task"})
        # A deterministic image request creates a private attachment and then
        # reads it through the owner-scoped route.  The app's explicit mock
        # mode prevents any vision provider traffic.
        if include_attachment:
            attachment = self.request("/ask", "POST", data={"message": "attachment read"}, files={
                "attachments": ("load.png", TINY_PNG, "image/png"),
            })
            if attachment and attachment.status_code == 200:
                items = attachment.json().get("attachments") or []
                if items and items[0].get("id"):
                    self.request(f"/message-attachments/{items[0]['id']}", "GET")
        return True

    def scenario(self, iteration):
        self.request(f"/conversation/{self.conversation_id}", "GET")
        self.request("/api/settings", "GET")
        self.request("/api/conversations/history?limit=20", "GET")
        self.request("/conversations", "GET")
        self.request("/api/reminders", "GET")
        self.request("/api/tasks", "GET")
        self.request("/api/utilities/current-datetime?timezone=UTC", "GET")
        self.request("/api/utilities/calculate", "POST", json={"expression": "21*2"})
        outcome, expected = OUTCOMES[iteration % len(OUTCOMES)]
        marker = f" [VEYRO_LOAD_PROVIDER_OUTCOME:{outcome}]"
        self.request("/ask", "POST", expected=expected, provider_outcome=outcome, data={
            "message": "Load harness normal text request" + marker,
        })
        self.request(f"/conversation/{self.conversation_id}", "GET")


def run_phase(base_url, users, duration, ramp_seconds, timeout, server_pid):
    run_id = secrets.token_hex(6)
    results = Results()
    monitor = ProcessMonitor(server_pid)
    started = time.monotonic()
    monitor.start()
    vus = [VirtualUser(base_url, run_id, index, timeout, results) for index in range(users)]
    with ThreadPoolExecutor(max_workers=users) as pool:
        bootstrap = list(pool.map(lambda user: user.bootstrap(), vus))
        ready = [user for user, ok in zip(vus, bootstrap) if ok]
        if not ready:
            raise RuntimeError("No virtual users could register and authenticate; see report failure samples.")
        deadline = time.monotonic() + duration
        counters = Counter()
        while time.monotonic() < deadline:
            futures = []
            for user in ready:
                counters[user.index] += 1
                futures.append(pool.submit(user.scenario, counters[user.index]))
                if ramp_seconds:
                    time.sleep(ramp_seconds / max(1, len(ready)))
            for future in as_completed(futures):
                future.result()
    elapsed = time.monotonic() - started
    report = results.snapshot(elapsed)
    report.update({
        "phase_virtual_users": users,
        "ready_virtual_users": len(ready),
        "duration_seconds": duration,
        "elapsed_seconds": round(elapsed, 2),
        "provider_mode": "deterministic_mock_required",
        "live_provider_calls": False,
        "local_process": monitor.finish(),
    })
    return report


def render_markdown(report):
    latency = report["latency_ms"]
    return "\n".join([
        "# Veyro load-test result", "",
        f"- Virtual users: {report['phase_virtual_users']} (ready: {report['ready_virtual_users']})",
        f"- Duration: {report['duration_seconds']} s; elapsed: {report['elapsed_seconds']} s",
        f"- Provider mode: {report['provider_mode']}; live calls: {report['live_provider_calls']}",
        f"- Requests: {report['total_requests']}; success: {report['success_count']}; failure: {report['failure_count']}",
        f"- RPS: {report['requests_per_second']}; p50/p95/p99 ms: {latency['p50']}/{latency['p95']}/{latency['p99']}",
        f"- HTTP 4xx/5xx: {report['http_4xx']}/{report['http_5xx']}",
        f"- Provider timeout/429/5xx: {report['provider_timeout_count']}/{report['provider_429_count']}/{report['provider_5xx_count']}",
        f"- Database/auth-session failures: {report['database_failure_count']}/{report['auth_session_failure_count']}",
        "",
        "The JSON file is the machine-readable source of record. Local CPU/RAM, when present, is not Railway telemetry.",
    ]) + "\n"


def run_live_canary(args):
    if not args.allow_live_providers or os.getenv("LIVE_PROVIDER_CALLS") != "1":
        raise SystemExit("Live canary requires --allow-live-providers and LIVE_PROVIDER_CALLS=1 in this shell.")
    results = Results()
    user = VirtualUser(args.base_url, secrets.token_hex(6), 1, args.timeout, results)
    started = time.monotonic()
    if not user.bootstrap(include_attachment=False):
        raise RuntimeError("Live canary could not register and authenticate.")
    user.request("/ask", "POST", data={"message": "Reply with exactly: VEYRO_OK"})
    report = results.snapshot(time.monotonic() - started)
    report.update({
        "phase_virtual_users": 1, "ready_virtual_users": 1,
        "duration_seconds": 0, "elapsed_seconds": round(time.monotonic() - started, 2),
        "provider_mode": "single_live_canary", "live_provider_calls": True,
        "local_process": {"available": False, "note": "No process sample collected for the canary."},
        "note": "Disable VEYRO_LOAD_TEST_MODE on the target before this one-request canary.",
    })
    return report


def main():
    parser = argparse.ArgumentParser(description="Provider-safe Veyro HTTP load harness")
    parser.add_argument("--base-url", default="http://127.0.0.1:8000")
    parser.add_argument("--phases", default="10,25,50,75,100", help="Comma-separated virtual-user phases")
    parser.add_argument("--duration", type=int, default=60, help="Seconds per phase")
    parser.add_argument("--ramp-seconds", type=float, default=0, help="Ramp each scenario batch over this many seconds")
    parser.add_argument("--timeout", type=float, default=15)
    parser.add_argument("--server-pid", type=int, help="Optional local target process PID for CPU/RAM sampling")
    parser.add_argument("--results-dir", default="load_results")
    parser.add_argument("--live-provider-canary", action="store_true")
    parser.add_argument("--allow-live-providers", action="store_true")
    args = parser.parse_args()
    if args.duration < 1 or args.timeout <= 0 or args.ramp_seconds < 0:
        raise SystemExit("Duration must be >= 1; timeout must be > 0; ramp seconds cannot be negative.")
    phases = [int(value.strip()) for value in args.phases.split(",") if value.strip()]
    if not phases or any(value < 1 or value > 500 for value in phases):
        raise SystemExit("Phases must contain virtual-user values from 1 through 500.")
    if args.live_provider_canary:
        reports = [run_live_canary(args)]
    else:
        reports = [run_phase(args.base_url, users, args.duration, args.ramp_seconds, args.timeout, args.server_pid) for users in phases]
    payload = {
        "schema_version": "1.0",
        "started_at": datetime.now(timezone.utc).isoformat(),
        "base_url": args.base_url,
        "reports": reports,
        "actual_50_user_capacity": "NOT_MEASURED_UNTIL_SQL_TRACK_READY",
    }
    directory = Path(args.results_dir)
    directory.mkdir(parents=True, exist_ok=True)
    stem = "veyro-load-" + datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    json_path = directory / f"{stem}.json"
    markdown_path = directory / f"{stem}.md"
    json_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    markdown_path.write_text("\n".join(render_markdown(report) for report in reports), encoding="utf-8")
    print(json_path)
    print(markdown_path)


if __name__ == "__main__":
    main()
