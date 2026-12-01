"""Two-board topology, mixed provenance, bounded wire format and T10/N06 contract."""
import json
import threading
import time
from dataclasses import replace
from types import SimpleNamespace
from unittest.mock import patch
import pytest
from test_gateway import system, fake_gateway, drain, publications
from smart_classroom.identity import CLASSROOM_ID, BRIDGE_ID
from smart_classroom.core import SmartRoom
from smart_classroom.protocol import decode, encode
from smart_classroom.webapp import create_app
from smart_classroom.main import build_runtime


def uplink(kind='heartbeat', seq=900, simulated=True, **extra):
    return dict(v=1, device=CLASSROOM_ID, type=kind, seq=seq, ts=seq,
                simulated=simulated, **extra)


def test_exactly_one_combined_child_and_bridge_infrastructure(system):
    room, sim, _ = system
    states = room.snapshot()
    assert list(states) == [CLASSROOM_ID]
    state = states[CLASSROOM_ID]
    assert state['type'] == 'combined'
    assert {'temperature', 'humidity', 'led', 'mode', 'rgb'} <= state['telemetry'].keys()
    assert all(state['capabilities'].values())
    status = room.status()
    assert status['bridge'] == dict(id=BRIDGE_ID, infrastructure=True, online=True, simulated=True)
    assert status['classroom_device'] == CLASSROOM_ID
    gateway, client = fake_gateway(room)
    gateway.on_connect(client, None, None, 0)
    drain(gateway)
    assert [p['device'] for t, p in publications(client) if t == 'v1/gateway/connect'] == ['SIM-' + CLASSROOM_ID]
    assert all(BRIDGE_ID not in json.dumps(p) for _, p in publications(client))


@pytest.mark.parametrize('device', [CLASSROOM_ID, 'Room-A', 'Room-B'])
def test_legacy_command_inputs_route_to_one_physical_device(system, device):
    room, sim, _ = system
    client = create_app(room).test_client()
    response = client.post('/api/command', json=dict(device=device, method='setLed', value=True))
    assert response.status_code == 202
    command = response.json['command']
    assert command['device'] == CLASSROOM_ID
    queued = sim.commands.queue[0]
    assert queued['target'] == CLASSROOM_ID
    sim.step()
    assert client.get('/api/commands/' + command['id']).json['status'] == 'success'
    assert list(client.get('/api/state').json) == [CLASSROOM_ID]


def test_bridge_failure_offline_reconnect_and_no_extra_child(system):
    room, sim, clock = system
    sim.configure(device=BRIDGE_ID, offline=True)
    assert not room.status()['bridge']['online']
    sim.step()
    clock.advance(6)
    room.check_offline()
    assert not room.snapshot()[CLASSROOM_ID]['online']
    assert len(room.store.list(kind='device_offline')) == 1
    sim.configure(device=BRIDGE_ID, offline=False)
    sim.step()
    assert room.snapshot()[CLASSROOM_ID]['online']
    assert len(room.store.list(kind='device_reconnected')) == 1
    assert room.store.list(kind='device_offline')[0]['resolved_at']
    assert list(room.snapshot()) == [CLASSROOM_ID]


@pytest.mark.parametrize('bad', [dict(telemetry={'temperature': 'broken'}), dict(telemetry=[]),
    dict(cap=True, demo=0), dict(cap=16), dict(cap=128, demo=0), dict(cap=16, demo=32),
    dict(cap=16, demo=16, simulated=False)])
def test_heartbeat_validates_optional_values_and_capabilities(system, bad):
    room, _, _ = system
    packet = uplink(**bad)
    with pytest.raises(ValueError):
        decode(encode(packet))
    assert not room.ingest(packet)


def test_physical_led_without_optional_sensors_or_fan(system):
    old, _, clock = system
    room = SmartRoom(old.store, old.settings, clock)
    sent = []
    room.command_sink = sent.append
    assert room.ingest(uplink(simulated=False, cap=16, demo=0))
    assert room.snapshot()[CLASSROOM_ID]['telemetry'] == {}
    assert not room.command(CLASSROOM_ID, 'setFan', True)[0]
    assert not room.command(CLASSROOM_ID, 'setRgb', [1, 2, 3])[0]
    ok, cmd = room.command(CLASSROOM_ID, 'setLed', True)
    assert ok and sent[0]['target'] == CLASSROOM_ID
    assert room.ingest(uplink('ack', seq=901, simulated=False, id=cmd['id'], status='success', telemetry={'led': True}))
    assert room.commands.items[cmd['id']]['status'] == 'success'
    assert not room.commands.items[cmd['id']]['simulated']
    assert not room.store.history(CLASSROOM_ID)[-1]['simulated']


def test_mixed_demo_temperature_cannot_drive_physical_led_fallback(system):
    room, sim, _ = system
    assert room.ingest(uplink(cap=31, demo=15))  # Demo sensor + real LED; no fan.
    room.devices[CLASSROOM_ID]['telemetry'].update(mode='AUTO', led=False)
    sim.emit(CLASSROOM_ID, 'telemetry', {'temperature': 40})
    assert sim.commands.empty()
    assert room.ingest(uplink(seq=901, cap=31, demo=31))  # All logical: safe to demonstrate.
    sim.emit(CLASSROOM_ID, 'telemetry', {'temperature': 40})
    assert sim.commands.queue[0]['method'] == 'setLed'
    assert sim.commands.queue[0]['value'] is True


def test_rgb_rpc_ack_and_state_under_same_identity(system):
    room, sim, _ = system
    gateway, client = fake_gateway(room)
    msg = SimpleNamespace(topic='v1/gateway/rpc', payload=json.dumps({
        'device': 'SIM-' + CLASSROOM_ID, 'data': {'id': 42, 'method': 'setRgb', 'params': [12, 34, 56]}}).encode())
    gateway.on_message(client, None, msg)
    assert gateway.jobs.empty()
    sim.step()
    drain(gateway)
    reply = next(p for t, p in publications(client) if t == 'v1/gateway/rpc')
    assert reply['device'] == 'SIM-' + CLASSROOM_ID and reply['id'] == 42
    assert reply['data']['success']
    assert room.snapshot()[CLASSROOM_ID]['telemetry']['rgb'] == [12, 34, 56]
    assert room.snapshot()[CLASSROOM_ID]['telemetry']['led']


def test_rgb_and_led_share_one_output_without_false_mismatch(system):
    room, sim, _ = system
    for method, value in [('setRgb', [0, 0, 0]), ('setLed', True), ('setRgb', [5, 6, 7]), ('setLed', False)]:
        ok, cmd = room.command(CLASSROOM_ID, method, value)
        assert ok
        sim.step()
        assert room.commands.items[cmd['id']]['status'] == 'success'
    assert not room.snapshot()[CLASSROOM_ID]['telemetry']['led']
    assert not any(e['resolved_at'] is None for e in room.store.list(kind='actuator_state_mismatch'))


@pytest.mark.parametrize('value', [[1, 2], [1, 2, 256], [True, 0, 0], 'red', [-1, 0, 0]])
def test_invalid_rgb_command_rejected(system, value):
    room, _, _ = system
    assert not room.command(CLASSROOM_ID, 'setRgb', value)[0]


def test_error_and_command_failure_events_keep_n06_filters(system):
    room, sim, _ = system
    assert room.ingest(uplink('error', code='sensor_unavailable'))
    _, cmd = room.command(CLASSROOM_ID, 'setLed', True)
    sim.emit(CLASSROOM_ID, 'ack', {'led': False}, id=cmd['id'], status='rejected')
    client = create_app(room).test_client()
    for kind in ('device_error', 'command_failed'):
        events = client.get('/api/events', query_string={'device': CLASSROOM_ID, 'kind': kind, 'severity': 'error'}).json
        assert len(events) == 1 and events[0]['snapshot']
        assert client.post(f"/api/events/{events[0]['id']}/ack").json['ok']


def test_heartbeat_does_not_refresh_sensor_freshness(system):
    room, sim, _ = system
    before = room.snapshot()[CLASSROOM_ID]
    with patch('smart_classroom.core.time.time', return_value=before['field_seen']['temperature'] + 10):
        sim.emit(CLASSROOM_ID, 'heartbeat', cap=112, demo=112)
        after = room.snapshot()[CLASSROOM_ID]
    assert after['online']
    assert after['field_seen']['temperature'] == before['field_seen']['temperature']
    assert 'temperature' in after['stale_fields']
    assert not after['capabilities']['temperature']


def test_mqtt_capability_attributes_update_and_failed_attribute_retry(system):
    room, _, _ = system
    gateway, client = fake_gateway(room)
    gateway.register(CLASSROOM_ID)
    assert room.ingest(uplink(cap=16, demo=16))
    gateway.telemetry(CLASSROOM_ID, {'online': True})
    drain(gateway)
    attrs = [p['SIM-' + CLASSROOM_ID] for t, p in publications(client) if t == 'v1/gateway/attributes']
    assert attrs[-1]['capabilities']['fan'] is False
    gateway.connected_names.clear()
    client.publish.return_value.is_published.side_effect = [True, False]
    with pytest.raises(RuntimeError):
        gateway.register(CLASSROOM_ID)
    assert not gateway.connected_names


@pytest.mark.parametrize('packet', [
    uplink('ack', seq=0xffffffff, id='f'*16, status='success', telemetry={'rgb': [255, 255, 255]}),
    uplink('state', seq=0xffffffff, telemetry={'led': False, 'fan': False, 'mode': 'MANUAL', 'rgb': [255, 255, 255]}),
    uplink('telemetry', seq=0xffffffff, telemetry={'temperature': -40.0, 'humidity': 100.0, 'light': 1000000, 'motion': False}),
    uplink(seq=0xffffffff, cap=127, demo=127),
    uplink('error', seq=0xffffffff, code='sensor_unavailable'),
])
def test_all_two_node_wire_messages_fit_espnow(packet):
    packet['ts'] = 0xffffffff
    assert decode(encode(packet)) == packet


def test_build_stages_exactly_two_targets(tmp_path):
    import importlib.util
    from pathlib import Path
    script = Path(__file__).resolve().parents[1] / 'scripts' / 'prepare_firmware.py'
    spec = importlib.util.spec_from_file_location('prepare_firmware', script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    output = module.prepare(tmp_path / 'staged')
    assert {p.name for p in output.iterdir()} == {'bridge', 'classroom_node'}
    for target in module.TARGETS:
        assert '#include "Sensors.h"' in (output / 'classroom_node' / 'classroom_node.ino').read_text()
        assert (output / target / 'Protocol.h').is_file()


def test_hardware_mqtt_name_and_mixed_attributes(system):
    room, _, _ = system
    room.settings = replace(room.settings, simulate=False)
    gateway, client = fake_gateway(room)
    gateway.on_connect(client, None, None, 0)
    drain(gateway)
    assert [p['device'] for t, p in publications(client) if t == 'v1/gateway/connect'] == [CLASSROOM_ID]
    attrs = next(p[CLASSROOM_ID] for t, p in publications(client) if t == 'v1/gateway/attributes')
    assert attrs['role'] == 'combined' and attrs['simulated']
    assert attrs['demoFields']  # Serial connection must not erase demo provenance.
    for old in ('Room-A', 'Room-B', BRIDGE_ID):
        msg = SimpleNamespace(topic='v1/gateway/rpc', payload=json.dumps({
            'device': old, 'data': {'id': 1, 'method': 'setLed', 'params': True}}).encode())
        gateway.on_message(client, None, msg)
    assert room.transport.commands.empty()


def test_legacy_history_remains_queryable_without_fabricated_state(system):
    room, _, _ = system
    room.store.record_telemetry('Room-A', {'temperature': 25}, True)
    room.store.add('Room-B', 'command_timeout', 'Historical timeout', 'error')
    client = create_app(room).test_client()
    assert client.get('/api/history?device=Room-A').json[0]['values']['temperature'] == 25
    assert client.get('/api/events?device=Room-B&kind=command_timeout').json
    assert list(client.get('/api/state').json) == [CLASSROOM_ID]


def test_actual_http_runtime_simulates_two_boards_and_ack(system, tmp_path):
    from urllib.request import Request, urlopen
    from werkzeug.serving import make_server
    original, _, _ = system
    settings = replace(original.settings, database_path=str(tmp_path / 'http.db'), heartbeat_interval_s=0.05)
    room = build_runtime(settings)
    stop = threading.Event()
    server = make_server('127.0.0.1', 0, create_app(room))
    threads = [threading.Thread(target=room.transport.run, args=(stop,), daemon=True),
               threading.Thread(target=server.serve_forever, kwargs={'poll_interval': 0.02}, daemon=True)]
    for thread in threads:
        thread.start()
    base = f'http://127.0.0.1:{server.server_port}'
    def request(path, body=None):
        req = Request(base + path, data=None if body is None else json.dumps(body).encode(),
                      headers={} if body is None else {'Content-Type': 'application/json'})
        with urlopen(req, timeout=2) as response:
            return response.status, json.load(response)
    try:
        deadline = time.monotonic() + 2
        while not request('/api/state')[1] and time.monotonic() < deadline:
            time.sleep(0.01)
        assert list(request('/api/state')[1]) == [CLASSROOM_ID]
        assert request('/api/status')[1]['bridge']['online']
        code, result = request('/api/command', dict(device=CLASSROOM_ID, method='setLed', value=True))
        assert code == 202
        path = '/api/commands/' + result['command']['id']
        while request(path)[1]['status'] == 'pending' and time.monotonic() < deadline:
            time.sleep(0.01)
        assert request(path)[1]['status'] == 'success'
        assert request('/api/state')[1][CLASSROOM_ID]['telemetry']['led']
        assert {row['device'] for row in request('/api/history')[1]} == {CLASSROOM_ID}
    finally:
        stop.set()
        server.shutdown()
        server.server_close()
        for thread in threads:
            thread.join(timeout=2)
