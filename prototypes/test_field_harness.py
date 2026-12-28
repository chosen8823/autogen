"""Field spine compatibility and integration tests."""
import json
import threading
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from field_harness import FieldHarness, make_server


class FieldHarnessTests(unittest.TestCase):
    def test_bus_receipts_and_lineage(self):
        harness = FieldHarness()
        result = harness.signal({"source": "test.sensor", "role": "Perceptor", "value": 0.5})
        events = harness.events()
        self.assertEqual([event["event_type"] for event in events],
                         ["signal.received", "state.changed"])
        self.assertEqual(events[0]["correlation_id"], events[1]["correlation_id"])
        self.assertEqual(events[1]["provenance"]["parent_event_ids"], [events[0]["event_id"]])
        self.assertEqual(result["generation"], 1)
        self.assertAlmostEqual(result["state"]["Perceptor"], 0.35)
        self.assertEqual(len(result["receipts"]), 9)
        self.assertEqual(harness.bus.get_message_count(), 2)

    def test_replay_and_validation(self):
        a, b = FieldHarness(), FieldHarness()
        for value in (0.5, -0.2, 0.8):
            signal = {"source": "test", "role": "Perceptor", "value": value}
            self.assertEqual(a.signal(signal), b.signal(signal))
        for invalid in (float("nan"), float("inf"), True, 1.01, "0.2"):
            with self.assertRaises(ValueError):
                a.signal({"source": "test", "role": "Perceptor", "value": invalid})
        self.assertEqual(a.substrate.generation, 3)
        self.assertEqual(len(a.events()), 6)

    def test_real_http(self):
        server = make_server(FieldHarness(), port=0, token="test-token-0123456789")
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            def get(path):
                with urlopen(base + path, timeout=3) as response:
                    return json.load(response)

            def post(token=None):
                headers = {"Content-Type": "application/json"}
                if token:
                    headers["Authorization"] = "Bearer " + token
                req = Request(base + "/signals", data=json.dumps({
                    "source": "n8n.test", "role": "Symbol", "value": 0.5,
                }).encode(), headers=headers, method="POST")
                with urlopen(req, timeout=3) as response:
                    return json.load(response)

            self.assertTrue(get("/health")["ok"])
            with urlopen(base + "/", timeout=3) as response:
                self.assertIn(b"Live bridge", response.read())
            self.assertEqual(get("/field-event.schema.json")["properties"]["schema_version"]["const"], "0.1.0")
            self.assertEqual(get("/capability-manifest.json")["schema_version"], "0.1.0")
            with self.assertRaises(HTTPError) as bad_host:
                urlopen(Request(base + "/health", headers={"Host": "untrusted.example"}), timeout=3)
            self.assertEqual(bad_host.exception.code, 403)
            self.assertEqual(get("/events")["events"], [])
            with self.assertRaises(HTTPError) as exc:
                post()
            self.assertEqual(exc.exception.code, 401)
            self.assertEqual(post("test-token-0123456789")["generation"], 1)
            self.assertEqual(len(get("/events")["events"]), 2)
            self.assertEqual(get("/state")["generation"], 1)
        finally:
            server.shutdown()
            server.server_close()
            thread.join(timeout=3)


if __name__ == "__main__":
    unittest.main()
