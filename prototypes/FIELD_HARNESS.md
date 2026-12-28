# Sophia Field Harness — integration cycle 1

Vehicle, not model: the runtime connects existing Trinity state and the
Dreamloom Python ResonanceBus to the recovered Field Console. It does not
claim consciousness or a biometric effect. All input is synthetic scalar data.

```text
localhost HTTP client -> validated signal -> Trinity step
                                |                |
                                +-- existing ResonanceBus --+
                                                             |
                                             versioned events + state -> Field Console
```

## Run from the repository root (Python 3.10+)

No pip packages, model keys, hardware, or VST SDK are needed for the Python run.

```bash
python prototypes/field_harness.py
python -m unittest discover -s prototypes -p 'test_*.py' -v
```

For the live interface, set a random session token and start the server:

```bash
export SOPHIA_FIELD_TOKEN="$(python -c 'import secrets; print(secrets.token_urlsafe(24))')"
python prototypes/field_harness.py --serve
```

PowerShell equivalent:

```powershell
$env:SOPHIA_FIELD_TOKEN = python -c "import secrets; print(secrets.token_urlsafe(24))"
python prototypes/field_harness.py --serve
```

Open http://127.0.0.1:8793/ to see the existing topology plus live state and
event summaries. In an HTTP client, send an authenticated JSON POST to
`/signals` with `Authorization: Bearer <session token>` and content type
`application/json`:

```json
{"source":"demo.sensor","role":"Perceptor","value":0.5}
```

Same-machine n8n can use these settings in an HTTP Request node; use an
environment-backed credential, not a committed token. A C++ client or
SyncWave adapter can use the same normalized JSON contract. A container's
loopback is separate from the host; don't assume Docker n8n can reach this
process until a private authenticated transport is established.

- GET `/health`, `/capabilities`: readiness and implemented capabilities.
- GET `/state`: current generation, nine role values and residue.
- GET `/events`: correlated observable Field Event 0.1.0 envelopes.
- POST `/signals`: accepted scalar advances exactly one generation,
  returning the nine existing deterministic numerical receipts.
- GET `/field-event.schema.json`, `/capability-manifest.json`: original console contracts.

Port 8793 avoids the existing Lux 8788 and Field Console 8765 conventions.
The server is loopback-only, requests are bounded, signal writes require a
token, and host headers are checked. The local console is read-only.
Do not forward or expose it publicly. No arbitrary actions, raw biometrics,
credentials, model requests, or recordings are accepted.

## Native communication bus

The existing C++ bus had a const-mutex compile error and an unlocked private
member access in its singleton accessor. Fixes preserve its public interface.
Run the standalone smoke test without the VST SDK:

```bash
g++ -std=c++17 -pthread -Wall -Wextra -Werror prototypes/test_resonance_bus_native.cpp cpp/vst3_neural_plugin/sophiael_platform/core/resonance_bus.cpp -o /tmp/sophia_bus_test
/tmp/sophia_bus_test
```

## Boundaries and next connectors

The numerical state and events are in-memory, bounded to 1,000 signals.
Export GET /events before restart if needed. Event IDs and timestamps differ
between runs; numerical receipts are deterministic for identical input order.
The two implementations of the resonance bus are not yet bound together.
The original Trinity adjacency is illustrative, not a verified canonical
topology. The console graph is still a design map; the live inspector is
separate from its architecture status labels.

- Dreamloom: existing code preserved; VST SDK build, real AutoGen provider,
  desktop actions and C++/Python bindings are not verified in this cycle.
- SyncWave: future adapter provides actual time synchronization and event
  ordering; not assumed from the HTTP clock.
- Prometheus: future C++ sensor/telemetry adapter normalizes input. Use
  simulated samples first, and explicit consent before real sensor collection.
- n8n: HTTP interface available; no live n8n workflow deployed.
- Lux/OPTE: next is durable receipt storage/replay with explicit lineage.
- Multi-device LAN: existing `feat/multidevice-lan-sandbox` is separate;
  add authenticated device registration and transport before cross-device use.

Sources: original Dreamloom branch 06defa20; Trinity branch 4eac3063;
existing local Field Console alpha (three generic source files recovered
from the authorized workstation, live inspector added in this cycle).
