# Architecture

```mermaid
flowchart TD
    C[CoreIOT child devices / Dashboard / RuleChain / Notifications]
    M[Gateway MQTT API worker]
    G[Python SmartRoom: device manager + commands + event engine]
    W[Flask dashboard / REST]
    DB[(SQLite events / telemetry / commands / settings)]
    S[USB Serial bounded NDJSON]
    B[YoloUNO bridge]
    N[Room-A sensor]
    A[Room-B actuator]
    X[Deterministic simulator]
    C <--> M
    M <--> G
    W <--> G
    G <--> DB
    G <--> S
    S <--> B
    B <-->|ESP-NOW unicast| N
    B <-->|ESP-NOW command / ACK| A
    X <-->|same protocol| G
```

`core.py` retains the starter SmartRoom interface and coordinates state under RLock.
`command_service.py` owns execution state, `event_engine.py` owns conditions;
`storage.py` adds tables/columns without dropping starter events. `transports.py`
contains interchangeable Simulator and SerialBridge. MQTT callbacks parse RPC and
dispatch quickly; a bounded worker waits for MQTT PUBACK, never the network callback.
Flask handlers accept commands and return immediately; the maintenance thread retries
and times out commands at 250 ms intervals. Simulator runs at a configurable interval.

Uptime is not wall time. Gateway uses UTC receive timestamps for SQLite/cloud and
monotonic time for offline/deadlines. Device last telemetry is merged, heartbeats
do not clear sensor readings. Web shows last-seen time and offline stale-data labels.

Provenance has two dimensions: transport mode (`simulation` / `connected` Serial)
and per-node `simulated`. A USB-connected ESP32 can still send demo values. Cloud
simulation uses separate SIM-prefixed child names. Use separate DB files for demo
and hardware runs. Never infer physical connection from simulated online status.

Reboot: pending commands become `interrupted`; prior conditions/history/settings
remain. Devices must send fresh heartbeats to reappear in RAM. Firmware duplicate
cache is volatile and bounded (32 IDs); commands are idempotent set operations.
Single Gateway process only; no multiworker Flask server with independent device state.
