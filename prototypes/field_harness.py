"""Local-only, typed bridge between Trinity and the Dreamloom resonance bus."""
from __future__ import annotations

import argparse
from copy import deepcopy
from dataclasses import asdict
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer
import json
import math
import os
from pathlib import Path
import re
import secrets
import sys
from uuid import uuid4

from trinity_residue_substrate import RecursiveSubstrate, ROLES

PLUGIN = Path(__file__).resolve().parents[1] / "cpp" / "vst3_neural_plugin"
sys.path.insert(0, str(PLUGIN))
from sophiael_platform.core.resonance_bus import ResonanceBus

SCHEMA_VERSION = "0.1.0"
MAX_SIGNALS = 1000
MAX_BODY = 4096
CHANNEL = "field.events"
CONSOLE = Path(__file__).resolve().parent / "field_console"


class FieldHarness:
    """Single-writer runtime; one accepted scalar input commits one generation."""

    def __init__(self):
        self.substrate = RecursiveSubstrate()
        self.bus = ResonanceBus()
        self.bus.initialize()
        self._events = []
        self.bus.subscribe(CHANNEL, "field-console", self._capture)

    def _capture(self, message):
        self._events.append(deepcopy(message.payload))

    def events(self):
        return deepcopy(self._events)

    def snapshot(self):
        return {
            "generation": self.substrate.generation,
            "state": dict(self.substrate.state.values),
            "residue": dict(self.substrate.residue),
            "evidence": "simulated_numeric_model",
        }

    def _event(self, kind, correlation, source, destination, summary, parent=None):
        event = {
            "schema_version": SCHEMA_VERSION,
            "event_id": str(uuid4()),
            "correlation_id": correlation,
            "occurred_at": datetime.now(timezone.utc).isoformat(),
            "participant": {"id": source, "role": "service"},
            "channel": "sensor" if parent is None else "memory",
            "modality": "structured_data",
            "direction": "input" if parent is None else "internal",
            "source": source,
            "destination": destination,
            "event_type": kind,
            "summary": summary,
            "permission": {"status": "not_required", "scope": "synthetic scalar simulation"},
            "provenance": {
                "origin": "field-harness:simulated_numeric_model",
                "parent_event_ids": [parent] if parent else [],
                "transformations": ["trinity.phi"] if parent else [],
            },
            "outcome": "observed",
        }
        self.bus.publish(CHANNEL, source, event)
        return event["event_id"]

    def signal(self, signal):
        if not isinstance(signal, dict) or set(signal) != {"source", "role", "value"}:
            raise ValueError("expected source, role, value")
        source, role, value = signal["source"], signal["role"], signal["value"]
        if not isinstance(source, str) or not re.fullmatch(r"[a-zA-Z0-9_.:-]{1,64}", source):
            raise ValueError("source must be a short capability identifier")
        if role not in ROLES:
            raise ValueError("unknown Trinity role")
        if type(value) not in (float, int) or not -1 <= value <= 1 or not math.isfinite(value):
            raise ValueError("value must be finite and in [-1, 1]")
        if self.substrate.generation >= MAX_SIGNALS:
            raise OverflowError("session limit reached; export events and restart")

        correlation = str(uuid4())
        parent = self._event("signal.received", correlation, source, "trinity",
                             f"{role}: {value}")
        # A signal changes one field coordinate; other coordinates retain their last value.
        self.substrate.state.field[role] = float(value)
        self.substrate.step()
        self._event("state.changed", correlation, "trinity", "field-console",
                    f"Generation {self.substrate.generation} committed (simulated)", parent)
        return {**self.snapshot(),
                "receipts": [asdict(r) for r in self.substrate.receipts[-len(ROLES):]]}


def make_server(harness, port=8793, token=None):
    """HTTP transport for local n8n, C++ telemetry adapters and other clients."""
    if not isinstance(token, str) or len(token) < 16:
        raise ValueError("set SOPHIA_FIELD_TOKEN to a random token of at least 16 characters")

    class Handler(BaseHTTPRequestHandler):
        def setup(self):
            self.request.settimeout(5)
            super().setup()

        def log_message(self, *_):
            pass

        def reply(self, code, payload):
            self.send_bytes(code, json.dumps(payload, allow_nan=False).encode(), "application/json")

        def send_bytes(self, code, body, content_type):
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Cache-Control", "no-store")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def local_host(self):
            allowed = {f"127.0.0.1:{self.server.server_port}",
                       f"localhost:{self.server.server_port}"}
            if self.headers.get("Host") not in allowed:
                self.reply(403, {"error": "local host required"})
                return False
            return True

        def do_GET(self):
            if not self.local_host():
                return
            if self.path == "/":
                self.send_bytes(200, (CONSOLE / "index.html").read_bytes(), "text/html; charset=utf-8")
            elif self.path in ("/field-event.schema.json", "/capability-manifest.json"):
                self.send_bytes(200, (CONSOLE / self.path[1:]).read_bytes(), "application/json")
            elif self.path == "/health":
                self.reply(200, {"ok": True, "mode": "local_simulation",
                                 "schema_version": SCHEMA_VERSION})
            elif self.path == "/capabilities":
                self.reply(200, {"transport": "loopback_http", "bus": CHANNEL,
                                 "roles": ROLES, "input": "synthetic_scalar",
                                 "hardware_actuation": False, "model_provider": None})
            elif self.path == "/events":
                self.reply(200, {"events": harness.events()})
            elif self.path == "/state":
                self.reply(200, harness.snapshot())
            else:
                self.reply(404, {"error": "unknown route"})

        def do_POST(self):
            if not self.local_host():
                return
            if self.path != "/signals":
                self.reply(404, {"error": "unknown route"})
                return
            supplied = self.headers.get("Authorization", "")
            if not secrets.compare_digest(supplied.encode(), ("Bearer " + token).encode()):
                self.reply(401, {"error": "authorization required"})
                return
            if self.headers.get_content_type() != "application/json":
                self.reply(415, {"error": "application/json required"})
                return
            try:
                size = int(self.headers.get("Content-Length", "0"))
                if not 0 < size <= MAX_BODY:
                    self.reply(413, {"error": "invalid body size"})
                    return
                signal = json.loads(self.rfile.read(size))
                result = harness.signal(signal)
            except (ValueError, UnicodeError, RecursionError):
                self.reply(400, {"error": "invalid signal"})
                return
            except OverflowError:
                self.reply(409, {"error": "session limit reached"})
                return
            self.reply(200, result)

    return HTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve", action="store_true", help="start loopback HTTP bridge")
    parser.add_argument("--port", type=int, default=8793)
    args = parser.parse_args()
    harness = FieldHarness()
    if args.serve:
        server = make_server(harness, args.port, os.environ.get("SOPHIA_FIELD_TOKEN"))
        print(f"Field harness listening on http://127.0.0.1:{server.server_port}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            server.server_close()
    else:
        for value in (0.5, 0.8, -0.2):
            harness.signal({"source": "demo.sensor", "role": "Perceptor", "value": value})
        print(json.dumps({"snapshot": harness.snapshot(), "events": harness.events()}, indent=2))


if __name__ == "__main__":
    main()
