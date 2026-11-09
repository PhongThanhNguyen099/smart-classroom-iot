import json
import sqlite3
from types import SimpleNamespace
from unittest.mock import Mock
import pytest
from smart_classroom.core import SmartRoom
from smart_classroom.settings import Settings
from smart_classroom.storage import EventStore
from smart_classroom.protocol import decode, encode
from smart_classroom.transports import Simulator, SerialBridge
from smart_classroom.webapp import create_app
from smart_classroom.mqtt_gateway import CoreIOTGateway


class Clock:
    def __init__(self):
        self.now = 100
    def __call__(self):
        return self.now
    def advance(self, seconds):
        self.now += seconds


@pytest.fixture
def system(tmp_path):
    clock = Clock()
    settings = Settings(database_path=str(tmp_path / 'events.db'), simulate=True,
                        mqtt_enabled=False, command_timeout_s=1, command_retries=1,
                        offline_timeout_s=5, heartbeat_interval_s=1, max_runtime_s=3)
    room = SmartRoom(EventStore(settings.database_path), settings, clock)
    sim = Simulator(room)
    room.transport = sim
    room.command_sink = sim.send
    sim.step()
    return room, sim, clock


def test_protocol_rejects_invalid():
    base = {'v': 1, 'device': 'Room-A', 'type': 'telemetry', 'seq': 1,
            'ts': 1, 'simulated': True, 'telemetry': {'temperature': 30}}
    assert decode(encode(base)) == base
    for change in ({'seq': True}, {'ts': -1}, {'simulated': 'false'}, {'device': '<script>'},
                   {'telemetry': {'temperature': float('nan')}},
                   {'telemetry': {'temperature': True}}, {'telemetry': {'humidity': 101}},
                   {'telemetry': {'led': 1}}, {'telemetry': {'unknown': 4}}):
        with pytest.raises(ValueError):
            decode(json.dumps({**base, **change}).encode())
    for raw in (b'[]', b'null', b'{', b'x' * 251, b'\xff'):
        with pytest.raises((ValueError, UnicodeError)):
            decode(raw)


def test_device_manager_history_heartbeat_and_reconnect(system):
    room, sim, clock = system
    assert room.snapshot()['Room-A']['simulated']
    clock.advance(6)
    room.check_offline()
    room.check_offline()
    assert not room.snapshot()['Room-A']['online']
    assert len(room.store.list(kind='device_offline')) == 2
    sim.step()
    assert room.snapshot()['Room-A']['online']
    assert len(room.store.list(kind='device_reconnected')) == 2
    assert all(e['resolved_at'] for e in room.store.list(kind='device_offline'))
    count = len(room.store.history('Room-A'))
    sim.emit('Room-A', 'heartbeat')
    assert len(room.store.history('Room-A')) == count


def test_threshold_hysteresis_and_event_ack(system):
    room, sim, _ = system
    for temp in (34, 35, 31.5):
        sim.emit('Room-A', 'telemetry', {'temperature': temp, 'humidity': 80})
    events = room.store.list(kind='temperature_high')
    assert len(events) == 1 and events[0]['resolved_at'] is None
    assert room.store.acknowledge(events[0]['id'])
    assert room.store.list(kind='temperature_high')[0]['acknowledged']
    sim.emit('Room-A', 'telemetry', {'temperature': 31, 'humidity': 71})
    assert room.store.list(kind='temperature_high')[0]['resolved_at']
    assert room.store.list(kind='humidity_high')[0]['resolved_at']
    sim.emit('Room-A', 'telemetry', {'temperature': 34})
    assert len(room.store.list(kind='temperature_high')) == 2


def test_command_pending_then_matching_ack_and_dedup(system):
    room, sim, _ = system
    ok, cmd = room.command('Room-B', 'setLed', True)
    assert ok and cmd['status'] == 'pending'
    sim.step()
    final = room.commands.items[cmd['id']]
    assert final['status'] == 'success' and sim.output['led']
    sim.send({'id': cmd['id'], 'target': 'Room-B', 'method': 'setLed', 'value': False})
    sim.step()
    assert sim.output['led']  # Cached ID cannot execute twice.
    assert room.store.commands()[0]['status'] == 'success'


@pytest.mark.parametrize('device,method,value', [('Room-A', 'setLed', True), ('x', 'setLed', True),
    ('Room-B', 'setLed', 'true'), ('Room-B', 'setMode', 'bad'), ('Room-B', [], True)])
def test_command_validation(system, device, method, value):
    room, _, _ = system
    assert not room.command(device, method, value)[0]


def test_timeout_retries_use_same_id_and_do_not_claim_success(system):
    room, sim, clock = system
    sim.drop_ack = True
    _, cmd = room.command('Room-B', 'setFan', True)
    sim.step()
    assert room.commands.items[cmd['id']]['status'] == 'pending'
    clock.advance(1)
    room.check_offline()
    sim.step()
    assert room.commands.items[cmd['id']]['attempts'] == 2
    clock.advance(1)
    room.check_offline()
    assert room.commands.items[cmd['id']]['status'] == 'timeout'
    assert len(room.store.list(kind='command_timeout')) == 1
    assert sim.output['fan']  # Applied but execution was unconfirmed.


def test_wrong_device_ack_rejection_and_mismatch(system):
    room, sim, _ = system
    _, cmd = room.command('Room-B', 'setFan', True)
    sim.emit('Room-A', 'ack', {'fan': True}, id=cmd['id'], status='success')
    assert room.commands.items[cmd['id']]['status'] == 'pending'
    sim.emit('Room-B', 'ack', {'fan': False}, id=cmd['id'], status='success')
    assert room.commands.items[cmd['id']]['status'] == 'failed'
    assert room.store.list(kind='actuator_state_mismatch')


def test_ack_rejected(system):
    room, sim, _ = system
    _, cmd = room.command('Room-B', 'setLed', True)
    sim.emit('Room-B', 'ack', {'led': False}, id=cmd['id'], status='rejected')
    assert room.commands.items[cmd['id']]['status'] == 'rejected'


def test_runtime_and_auto_policy(system):
    room, sim, clock = system
    room.command('Room-B', 'setMode', 'AUTO')
    sim.step()
    sim.emit('Room-A', 'telemetry', {'temperature': 35})
    sim.step()
    assert sim.output['fan']
    clock.advance(4)
    room.check_offline()
    assert room.store.list(kind='runtime_exceeded')
    sim.emit('Room-A', 'telemetry', {'temperature': 28})
    sim.step()
    assert not sim.output['fan']
    assert room.store.list(kind='runtime_exceeded')[0]['resolved_at']


def test_database_migrates_starter_and_restart(tmp_path):
    path = tmp_path / 'old.db'
    with sqlite3.connect(path) as db:
        db.execute('CREATE TABLE events(id INTEGER PRIMARY KEY, timestamp TEXT, device TEXT, kind TEXT, message TEXT, severity TEXT)')
        db.execute("INSERT INTO events VALUES(1,'2026','Room-A','old','kept','info')")
    store = EventStore(str(path))
    store.condition('Room-A', 'temperature_high', True, snapshot={'temperature': 34})
    store.condition('Room-A', 'temperature_high', True)
    store.save_settings({'temp_alert_c': 33})
    store.save_command({'id': 'a' * 16, 'status': 'pending'})
    second = EventStore(str(path))
    assert len(second.list()) == 2
    room = SmartRoom(second, Settings(database_path=str(path), mqtt_enabled=False))
    assert room.thresholds['temp_alert_c'] == 33
    assert second.commands()[0]['status'] == 'interrupted'


def test_api_controls_history_settings_and_filters(system):
    room, sim, _ = system
    client = create_app(room).test_client()
    assert client.get('/').status_code == 200
    for url in ('/api/state', '/api/status', '/api/events', '/api/history', '/api/settings', '/api/commands'):
        assert client.get(url).status_code == 200
    response = client.post('/api/command', json={'device': 'Room-B', 'method': 'setLed', 'value': True})
    assert response.status_code == 202
    command_id = response.json['command']['id']
    assert client.get('/api/commands/' + command_id).json['status'] == 'pending'
    sim.step()
    assert client.get('/api/commands/' + command_id).json['status'] == 'success'
    assert client.post('/api/command', json=[]).status_code == 400
    assert client.get('/api/events?limit=no').status_code == 400
    assert client.post('/api/settings', json={'mqtt_token': 'secret'}).status_code == 400
    assert client.post('/api/settings', json={'temp_alert_c': 28}).status_code == 200
    assert client.post('/api/settings', json={'temp_alert_c': '28'}).status_code == 400
    assert client.get('/api/events?device=Room-A&kind=temperature_high&severity=warning').json
    event_id = client.get('/api/events').json[0]['id']
    assert client.post(f'/api/events/{event_id}/ack').json['ok']
    assert client.post('/api/events/99999/ack').status_code == 404
    assert client.post('/api/simulation', json={'device': 'Room-A', 'offline': True}).status_code == 200
    assert client.post('/api/settings', json={'temp_alert_c': 28}, headers={'Origin': 'https://foreign.test'}).status_code == 403
    assert 'mqtt_token' not in client.get('/api/status').text


def fake_gateway(room):
    client = Mock()
    client.is_connected.return_value = True
    info = Mock(rc=0)
    info.is_published.return_value = True
    client.publish.return_value = info
    gateway = CoreIOTGateway(room.settings, room, client)
    return gateway, client


def drain(gateway):
    while not gateway.jobs.empty():
        gateway.process(gateway.jobs.get_nowait())


def publications(client):
    return [(call.args[0], json.loads(call.args[1])) for call in client.publish.call_args_list]


def test_mqtt_registration_puback_telemetry_attributes_reconnect(system):
    room, _, _ = system
    gateway, client = fake_gateway(room)
    gateway.on_connect(client, None, None, 0)
    drain(gateway)
    data = publications(client)
    assert data[0] == ('v1/gateway/connect', {'device': 'SIM-Room-A', 'type': 'SmartClassroomNode'})
    assert data[1][0] == 'v1/gateway/attributes'
    assert data[1][1]['SIM-Room-A']['simulated']
    assert any(t == 'v1/gateway/telemetry' and 'SIM-Room-B' in p for t, p in data)
    client.publish.return_value.wait_for_publish.assert_called()
    gateway.on_disconnect(client, None, None, 1)
    assert gateway.status == 'disconnected'
    client.reset_mock()
    gateway.on_connect(client, None, None, 0)
    drain(gateway)
    assert sum(t == 'v1/gateway/connect' for t, _ in publications(client)) == 2
    gateway.telemetry('Room-A', {'online': False})
    gateway.presence('Room-A', False)
    drain(gateway)
    assert publications(client)[-1][0] == 'v1/gateway/disconnect'


def test_mqtt_does_not_send_data_before_connect_puback(system):
    room, _, _ = system
    gateway, client = fake_gateway(room)
    client.publish.return_value.is_published.return_value = False
    with pytest.raises(RuntimeError):
        gateway.process(('telemetry', 'Room-A', {'values': {'temperature': 34}}))
    assert len(client.publish.call_args_list) == 1
    assert not gateway.connected_names


def test_mqtt_rpc_full_mocked_flow_and_duplicate(system):
    room, sim, _ = system
    gateway, client = fake_gateway(room)
    room.publisher, room.presence_publisher = gateway.telemetry, gateway.presence
    packet = {'device': 'SIM-Room-B', 'data': {'id': 5, 'method': 'setLed', 'params': {'value': True}}}
    msg = SimpleNamespace(topic='v1/gateway/rpc', payload=json.dumps(packet).encode())
    gateway.on_message(client, None, msg)
    gateway.on_message(client, None, msg)
    assert sim.commands.qsize() == 1
    assert gateway.jobs.empty()  # No premature execution reply.
    sim.step()
    drain(gateway)
    replies = [p for topic, p in publications(client) if topic == 'v1/gateway/rpc']
    assert replies[0]['id'] == 5 and replies[0]['data']['success'] is True
    assert replies[0]['data']['simulated'] is True
    gateway.on_message(client, None, SimpleNamespace(topic='v1/gateway/rpc', payload=json.dumps(replies[0]).encode()))
    assert gateway.jobs.empty()
    gateway.on_message(client, None, msg)
    assert sim.commands.empty()
    drain(gateway)
    for raw in (b'null', b'[]', b'{}', b'{"device":"SIM-Room-B","data":[]}', b'x' * 5000):
        gateway.on_message(client, None, SimpleNamespace(topic='v1/gateway/rpc', payload=raw))


def test_mqtt_rpc_timeout_result(system):
    room, sim, clock = system
    gateway, client = fake_gateway(room)
    sim.drop_ack = True
    packet = {'device': 'SIM-Room-B', 'data': {'id': 9, 'method': 'setFan', 'params': True}}
    gateway.on_message(client, None, SimpleNamespace(topic='v1/gateway/rpc', payload=json.dumps(packet).encode()))
    for _ in range(2):
        sim.step()
        clock.advance(1)
        room.check_offline()
    drain(gateway)
    reply = publications(client)[-1][1]
    assert reply['data']['success'] is False and reply['data']['status'] == 'timeout'


def test_serial_malformed_and_send(system):
    room, _, _ = system
    bridge = SerialBridge(room, 'COM_TEST', 115200)
    for raw in (b'boot log', b'{"device":"Room-A"}', b'x' * 300):
        assert not bridge.handle_line(raw)
    with pytest.raises(RuntimeError):
        bridge.send({'type': 'command'})
    bridge.serial = Mock()
    bridge.serial.write.side_effect = lambda data: len(data)
    bridge.send({'v': 1, 'type': 'command', 'id': 'a' * 16})
    assert bridge.serial.write.call_args.args[0].endswith(b'\n')


def test_runtime_environment_and_aliases(monkeypatch):
    monkeypatch.setenv('SIMULATE', 'false')
    monkeypatch.delenv('SIMULATION_MODE', raising=False)
    assert not Settings().simulate
    monkeypatch.setenv('SIMULATION_MODE', 'true')
    assert Settings().simulate
    monkeypatch.setenv('MQTT_ENABLED', 'false')
    monkeypatch.setenv('TEMP_ALERT_C', 'NaN')
    with pytest.raises(ValueError):
        Settings()
