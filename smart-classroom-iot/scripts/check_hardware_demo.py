"""Read-only readiness check against a running Gateway; never sends a device command."""
import argparse
import json
import math
from urllib.error import URLError
from urllib.request import ProxyHandler, build_opener

DEVICE = 'classroom-node-01'
SENSORS = ('temperature', 'humidity', 'light', 'motion')


def inspect_demo(status, states, require_cloud=False):
    problems = []
    if status.get('simulation') is not False:
        problems.append('Gateway is running laptop simulation; use run_hardware_demo.ps1.')
    if status.get('transport') != 'connected' or status.get('bridge', {}).get('online') is not True:
        problems.append('Bridge USB is disconnected; check its COM port and close Serial Monitor.')
    if require_cloud and status.get('mqtt') != 'connected':
        problems.append('MQTT is not connected; configure .env and start with -Cloud.')
    if set(states) != {DEVICE}:
        problems.append('Expected exactly one application node: classroom-node-01.')
    state = states.get(DEVICE)
    if not isinstance(state, dict):
        problems.append('No Classroom messages yet; power both boards and set SENSOR_BENCH_MODE=0.')
        return problems
    if state.get('online') is not True:
        problems.append('Classroom is offline; check its power, peer MACs and shared radio channel.')
    if state.get('simulated') is not False or state.get('demo_fields') != []:
        problems.append('Node contains demo functions; recording config requires SENSOR_DEMO=0 / ACTUATOR_DEMO=0.')
    capabilities = state.get('capabilities', {})
    missing = [key for key in (*SENSORS, 'led') if capabilities.get(key) is not True]
    if missing:
        problems.append('Unavailable functions: ' + ', '.join(missing))
    values = state.get('telemetry', {})
    for key in ('temperature', 'humidity', 'light'):
        value = values.get(key)
        if type(value) not in (int, float) or not math.isfinite(value):
            problems.append('Missing/invalid reading: ' + key)
    for key in ('motion', 'led'):
        if type(values.get(key)) is not bool:
            problems.append('Missing/invalid boolean state: ' + key)
    if values.get('mode') not in ('MANUAL', 'AUTO'):
        problems.append('Missing actuator mode.')
    stale = set(state.get('stale_fields', [])) & {*SENSORS, 'led', 'mode'}
    if stale:
        problems.append('Stale data: ' + ', '.join(sorted(stale)))
    return problems


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url', default='http://127.0.0.1:5000')
    parser.add_argument('--cloud', action='store_true', help='Also require a connected MQTT client')
    args = parser.parse_args()
    # Localhost checks should not accidentally traverse a configured HTTP proxy.
    opener = build_opener(ProxyHandler({}))
    try:
        results = []
        for path in ('/api/status', '/api/state'):
            with opener.open(args.url.rstrip('/') + path, timeout=5) as response:
                results.append(json.load(response))
        status, states = results
        if not isinstance(status, dict) or not isinstance(states, dict):
            raise ValueError('Expected Gateway JSON objects')
        problems = inspect_demo(status, states, args.cloud)
    except (URLError, OSError, ValueError) as exc:
        print(f'NOT READY: Cannot read Gateway: {exc}')
        return 1
    state = states.get(DEVICE)
    state = state if isinstance(state, dict) else {}
    print(json.dumps({'device': DEVICE, 'transport': status.get('transport'),
                      'mqtt': status.get('mqtt'), 'online': state.get('online'),
                      'simulated': state.get('simulated'), 'telemetry': state.get('telemetry', {}),
                      'thresholds': status.get('thresholds', {})}, indent=2, ensure_ascii=False))
    if problems:
        for problem in problems:
            print('NOT READY: ' + problem)
        return 1
    print('READY: Gateway reports fresh physical sensor data and LED capability.')
    print('Confirm visible LED on/off and matching ACK in the dashboard before recording.')
    if args.cloud:
        print('MQTT is connected; verify the child, RPC, RuleChain and notification on CoreIOT separately.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
