# Hardware recording preparation — 2026-12-01

User-supplied Classroom USB logs show DHT20=ok / sensor_demo=0, changing analog
light (including 1079..3869) and PIR false/true transitions. This is user-provided
physical sensor evidence, not an agent-operated bench measurement.

The session's ignored config.local.h now selects SENSOR_BENCH_MODE=0, real sensors,
ordinary D13 LED GPIO48 (OhStem pinout), ACTUATOR_DEMO=0 and a two-blink boot check.
Fan/RGB capabilities are disabled. The physical LED still requires visible confirmation
after upload; source mapping and compilation alone do not establish visible operation.
run_hardware_demo.ps1 selects physical USB on COM4 and a separate persistent demo DB;
MQTT is opt-in with -Cloud. Existing .env cloud edits are preserved.

Executed checks:
- build_firmware.ps1: bridge SUCCESS 9.19 s; classroom_node SUCCESS 17.77 s.
  Classroom RAM 42,824 bytes; application flash 943,709 bytes.
- pytest -q -p no:cacheprovider --basetemp .pytest-demo-recording-tmp:
  **74 passed in 11.40 s**, including the actual localhost HTTP runtime test.
- node --check web/static/app.js: exit 0.
- PowerShell AST parsing of scripts/run_hardware_demo.ps1: no errors.
- check_hardware_demo.py --help: exit 0; six readiness tests cover demo/missing/stale
  hardware, partial sensor failure, zero/false readings and optional MQTT checks.
- git diff --check: exit 0.

No firmware upload, live ESP-NOW/LED test or CoreIOT connection was performed by the
agent. User will upload and verify physical outputs/radio before recording. MQTT
regressions use mocks, not the live tenant. See DEMO_SCRIPT.md for recording commands.

# DHT20 / one-board sensor bench validation — 2026-12-01

Added DHT20 measurements with CRC/status checks, GPIO1/A0 analog light, GPIO6/D3
PIR and optional repeating USB diagnostics. The session's ignored config.local.h
enables real sensors and SENSOR_BENCH_MODE=1 (Classroom radio off for one-cable
testing). Defaults in Config.h/example remain opt-in. See SENSOR_BENCH.md.

Executed `./scripts/build_firmware.ps1 -PioExe ./.venv-firmware/Scripts/pio.exe`:
bridge SUCCESS (12.39 s), classroom_node SUCCESS (61.12 s), helper exit 0.
Classroom build evaluates compile-time checks for fixed DHT20 readings, negative
temperature, CRC, short/busy/uncalibrated/out-of-range frames and unchanged outputs
on rejection. Classroom RAM 42,816 bytes; application flash 943,273 bytes.
`git diff --check` passed. Gateway/Python code was not changed; its tests were not
rerun for this firmware change. No upload or physical sensor measurement was
performed by the agent; USB was disconnected. User bench readings were subsequently
provided in chat, as recorded in the newer entry above.

# PlatformIO firmware validation — 2026-12-01

Both independent projects now compile successfully with the Arduino framework and
the vendor yolo_uno board/variant. This supersedes the missing-toolchain blocker in
the earlier records below. No board was uploaded or physically tested.

| Executed check | Result |
|---|---|
| `pio run -d firmware/bridge -e bridge` | SUCCESS, 34.64 s after tool installation; ELF + firmware.bin |
| `pio run -d firmware/classroom_node -e classroom_node` | SUCCESS, 50.96 s; ELF + firmware.bin |
| `./smart-classroom-iot/scripts/build_firmware.ps1` from the parent workspace | Both builds SUCCESS (cached, 4.91 s / 5.58 s); helper exits 0 |
| `pio project config -d firmware/bridge --json-output` | Resolved yolo_uno, Arduino, shared vendor variant, both USB CDC flags, monitor 115200 |
| `pio project config -d firmware/classroom_node --json-output` | Same board/framework/USB settings, independent classroom_node environment |
| Vendor SHA-256 verification | Both files match firmware/board_sources.json |
| `.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp .pytest-platformio-tmp` | **68 passed in 11.75 s**; Gateway/dashboard/N06 regression unchanged |
| `git diff --check` | No whitespace errors |

Tooling: separate .venv-firmware, PlatformIO Core 6.1.18, pioarduino release 51.03.07
(upstream platform manifest labels itself 51.3.6), Arduino core 3.0.7, matching IDF 5.1
libraries, Xtensa ESP32-S3 GCC 12.2.0, ArduinoJson 7.2.1. Board and variant were imported
unmodified from OhStem's linked example repository at commit
de3864343c048cdf53f035c10a20d2dd785860d4; exact source URLs/checksums are recorded.

| Default build | Static RAM | Application flash (partition limit) |
|---|---|---|
| bridge | 41,248 / 327,680 bytes (12.6%) | 911,053 / 3,342,336 bytes (27.3%) |
| classroom_node | 42,232 / 327,680 bytes (12.9%) | 909,805 / 3,342,336 bytes (27.2%) |

Builds use the existing default SENSOR_DEMO=1 / ACTUATOR_DEMO=1 configuration with
all application pins disabled. Optional physical driver branches and actual modules
are not claimed bench-tested. Source .ino/common firmware logic was preserved during
this build migration; only C++ entry points/dependency configuration were added.

Initial PlatformIO compilation exposed missing WiFi/Network include paths. The final
entry points explicitly expose framework libraries to the dependency finder and use
deep mode without SOC-guard preprocessing. Both projects then compiled and linked
without changing radio callbacks, heartbeat, command routing or ACK logic. Nonfatal
tool/core notices and the existing volatile-counter deprecation warning may appear;
the final builds return exit 0. Sandbox package-cache/network access required approved
execution permissions for tool installation and builds.

Artifacts (ignored by Git): firmware/<role>/.pio/build/<environment>/firmware.bin,
firmware.elf, bootloader.bin and partitions.bin. See PLATFORMIO_BUILD.md for build,
independent upload, COM discovery and monitor commands. No hardware was flashed,
and no live CoreIOT or recipient delivery was tested. Still verify actual board
revision/8 MB profile/PSRAM, USB enumeration, both STA MACs/channel, available sensor
and onboard LED mapping, visible outputs and real ESP-NOW ACK/offline/reconnect.

## Earlier two-node migration validation — 2026-12-01 (before PlatformIO)

Current topology: two boards (bridge + combined classroom); exactly one application
child. No boards or live CoreIOT credentials were used. Original results below are
historical and refer to the superseded three-role model.

| Executed command / check | Result | Scope |
|---|---|---|
| `.venv/Scripts/python.exe -B -m pytest -q -p no:cacheprovider --basetemp .pytest-two-node-tmp` | **68 passed in 8.85 s** | Protocol, routing, simulator, events/SQLite/Flask, Serial and MQTT mocks; actual localhost HTTP runtime |
| `.venv/Scripts/python.exe -B scripts/smoke_demo.py` | HTTP 200; 2 simulated boards; **1 child**; ACK success; 3 events; 6 history rows | In-process combined-node end-to-end software |
| `node --check web/static/app.js` | Exit 0 | JavaScript syntax; no browser visual/DOM result claimed |
| `.venv/Scripts/python.exe -B scripts/prepare_firmware.py` | bridge + classroom_node staged | Source packaging, not compilation |
| `./scripts/build_firmware.ps1` | Stopped with explicit Arduino CLI/core/library prerequisite error | **Firmware build blocked**, no successful compilation claimed |
| Tool discovery: arduino-cli, pio, platformio, g++, clang++, cl | None on PATH | Exact YoloUNO definition/toolchain and native C++ test unavailable |
| `git diff --check` | No whitespace errors | Patch hygiene |

The full suite includes 35 migrated existing cases and 33 additional cases for the
combined topology: no extra cloud children, legacy local command aliases, one physical
target, capabilities, missing optional sensors/fan, malformed heartbeat, sensor
freshness, RGB ACK/state and shared LED behavior, physical/simulated MQTT names,
mixed provenance guard, error/failure N06 filters, old-history preservation and
worst-case packet sizes. A real localhost HTTP server plus simulator thread verifies
202 acceptance, ACK completion, updated state and one-child history; it is still
software simulation, not physical USB/radio or a remote MQTT broker.

Windows sandbox access to default temporary directories caused permission errors
during initial smoke/pytest discovery. Successful validation used approved execution
permissions and an explicit workspace pytest basetemp. pytest.ini scopes collection
to tests so unrelated temporary/cache directories are not scanned. No failing
application assertion was reclassified as a pass.

Still required: compile both sketches with core 3.0.7/ArduinoJson 7.2.1 and the verified
YoloUNO profile; verify actual onboard LED/pixel pins and driver; record both MACs;
bench-test ESP-NOW, sensor availability, visible LED/RGB, ACK/retry/offline/reconnect;
perform browser visual/mobile QA; verify one real CoreIOT child, RPC, RuleChain and
actual recipient notification delivery. No hardware/cloud score is claimed.

## Historical software validation — 2026-11-09 (before migration)

Environment: Windows PowerShell, Python 3.14.7 (64-bit), isolated `.venv`.
Installed requirements-dev successfully after sandbox elevation was granted.
Resolved packages: Flask 3.1.3, paho-mqtt 2.2.0, pyserial 3.5,
python-dotenv 1.2.4, pytest 9.2.0. See requirements-tested.txt for the complete set.

| Executed command / check | Observed result | Scope |
|---|---|---|
| `.venv/Scripts/python.exe -m pytest -q --tb=short` | 35 passed, 7.71 seconds (final run) | Protocol/state/commands/events/SQLite/Flask/Serial/MQTT mocks |
| `.venv/Scripts/python.exe scripts/smoke_demo.py` | HTTP 200, 2 simulated devices, ACK success, 4 events, 6 history rows | In-process end-to-end software only |
| `.venv/Scripts/python.exe scripts/prepare_firmware.py` | Three Arduino sketch directories staged | Source packaging only |
| `node --check web/static/app.js` | Exit 0 | Syntax only, no DOM/browser test |
| Start `python -m smart_classroom.main` with simulation and MQTT disabled | Flask listening at 127.0.0.1:5000 | Actual startup succeeded |
| HTTP request to running `/` and `/api/status` | HTTP 200, simulation=true, transport=simulation, mqtt=disabled | Actual localhost server, not just Flask test client |
| Actual HTTP POST `/api/command` then GET command status | 202 accepted, then success, 1 attempt, simulated=true | Actual server + simulator worker ACK path |

The first sandbox test run failed to create pytest temporary/cache directories
(WinError 5), before 19 test fixtures could run. Re-running with approved permissions
resolved it; the expanded suite passed. No application failure was hidden as a pass.

Browser visual QA was attempted but the computer-use tool stopped because it could
not confidently identify Chrome's URL. No screenshot, responsive visual inspection,
or browser interaction result is claimed. Complete the manual checklist in TEST_PLAN.md.

Unavailable/external: Arduino CLI, PlatformIO and host C++ compiler were not found;
neither ESP32 targets nor the supplied native C++ rules test were compiled/executed.
No boards, verified GPIO/module mapping or CoreIOT credentials were provided. No
physical radio/sensor/actuator/cloud RuleChain/notification delivery results exist.
MQTT tests exercise actual parser/serializer/client orchestration against a fake
client, not a remote broker. No real latency, packet-loss or rubric score is reported.

Software interfaces and simulation are ready for the documented integration steps;
full hardware readiness remains conditional on compilation and bench validation.
The temporary Flask verification process was stopped after the HTTP checks. Start
it again with the README command to review the dashboard.
