"""Failure-path regression tests for transport, persistence and RPC boundaries."""
import json
import threading
from types import SimpleNamespace
from unittest.mock import Mock, patch
import pytest
import serial
from test_gateway import system, fake_gateway, drain, publications
from smart_classroom.transports import SerialBridge
from smart_classroom.protocol import encode
from smart_classroom.settings import Settings


def test_serial_reconnect_discards_overlong_frame_and_recovers(system):
    room, _, _ = system
    stop = threading.Event()
    bridge = SerialBridge(room, 'COM_TEST', 115200)
    packet = {'v':1,'device':'classroom-node-01','type':'telemetry','seq':999,'ts':999,
              'simulated':True,'telemetry':{'temperature':30}}
    stream = iter(b'x' * 251 + b'\n' + encode(packet) + b'\n')
    connection = Mock()
    def read(_):
        try:
            return bytes([next(stream)])
        except StopIteration:
            stop.set()
            return b''
    connection.read.side_effect = read
    context = Mock()
    context.__enter__ = Mock(return_value=connection)
    context.__exit__ = Mock(return_value=False)
    # First open disconnects; second open recovers and ingests a valid frame.
    with patch('serial.Serial', side_effect=[serial.SerialException('unplugged'), context]) as opening:
        bridge.run(stop)
    assert opening.call_count == 2
    assert room.snapshot()['classroom-node-01']['telemetry']['temperature'] == 30
    assert bridge.serial is None and bridge.status == 'disconnected'


def test_serial_auto_port_refuses_ambiguity(system):
    room, _, _ = system
    bridge = SerialBridge(room, 'auto', 115200)
    with patch('serial.tools.list_ports.comports', return_value=[]):
        with pytest.raises(OSError):
            bridge.detect_port()
    ports = [SimpleNamespace(vid=0x303a,device='COM3'),SimpleNamespace(vid=0x303a,device='COM4')]
    with patch('serial.tools.list_ports.comports', return_value=ports):
        with pytest.raises(OSError):
            bridge.detect_port()
    with patch('serial.tools.list_ports.comports', return_value=ports[:1]):
        assert bridge.detect_port() == 'COM3'


def test_broken_transport_retries_then_times_out(system):
    room, sim, clock = system
    room.command_sink = Mock(side_effect=OSError('unplugged'))
    ok, command = room.command('classroom-node-01','setLed',True)
    assert ok and command['status'] == 'pending'
    for _ in range(2):
        clock.advance(1)
        room.check_offline()
    assert room.commands.items[command['id']]['status'] == 'timeout'
    sent = room.command_sink.call_args_list
    assert len(sent) == 2 and sent[0].args[0]['id'] == sent[1].args[0]['id']


def test_offline_command_is_rejected(system):
    room, _, clock = system
    clock.advance(6)
    room.check_offline()
    assert not room.command('classroom-node-01','setFan',True)[0]


def test_late_ack_and_inflight_command_limit(system):
    room, sim, clock = system
    sim.drop_ack = True
    _, command = room.command('classroom-node-01','setFan',True)
    assert not room.command('classroom-node-01','setLed',True)[0]
    for _ in range(2):
        clock.advance(1)
        room.check_offline()
    sim.drop_ack = False
    sim.step()
    assert room.commands.items[command['id']]['status'] == 'timeout'


def test_duplicate_uplink_and_provenance_change(system):
    room, _, _ = system
    packet = {'v':1,'device':'classroom-node-01','type':'telemetry','seq':990,'ts':990,
              'simulated':True,'telemetry':{'temperature':30}}
    assert room.ingest(packet)
    assert not room.ingest(packet)
    assert not room.ingest({**packet,'seq':991,'simulated':False})
    assert room.snapshot()['classroom-node-01']['simulated'] is True


def test_mqtt_queues_disconnect_and_puback_failures(system):
    room, _, _ = system
    gateway, client = fake_gateway(room)
    for _ in range(501):
        gateway.telemetry('classroom-node-01',{'temperature':30})
    assert gateway.jobs.qsize() == 500 and gateway.dropped == 1
    client.is_connected.return_value = False
    gateway.process(gateway.jobs.get_nowait())
    assert gateway.dropped == 2 and not client.publish.called
    client.is_connected.return_value = True
    client.publish.return_value.rc = 4
    with pytest.raises(RuntimeError):
        gateway.process(gateway.jobs.get_nowait())


def test_mqtt_rpc_invalid_method_and_echo(system):
    room, _, _ = system
    gateway, client = fake_gateway(room)
    packet = {'device':'SIM-classroom-node-01','data':{'id':0,'method':'unknown','params':True}}
    gateway.on_message(client,None,SimpleNamespace(topic='v1/gateway/rpc',payload=json.dumps(packet).encode()))
    drain(gateway)
    reply = publications(client)[0][1]
    assert reply['id'] == 0 and reply['data']['status'] == 'rejected'
    assert not reply['data']['success']
    gateway.on_message(client,None,SimpleNamespace(topic='v1/gateway/rpc',payload=json.dumps(reply).encode()))
    assert gateway.jobs.empty()


def test_hardware_mode_disables_simulation_api(system):
    from smart_classroom.webapp import create_app
    room, _, _ = system
    room.transport = SerialBridge(room, 'COM_TEST', 115200)
    assert create_app(room).test_client().post('/api/simulation',json={'drop_ack':True}).status_code == 404


def test_mqtt_simulation_requires_explicit_optin():
    with pytest.raises(ValueError,match='MQTT_ALLOW_SIMULATION'):
        Settings(simulate=True,mqtt_enabled=True,mqtt_host='test.invalid',mqtt_token='dummy',mqtt_simulation_allowed=False)


def test_wire_size_worst_case_state_and_ack():
    packet = {'v':1,'device':'classroom-node-01','type':'ack','seq':4294967295,'ts':4294967295,
              'simulated':True,'id':'f'*16,'status':'success',
              'telemetry':{'led':False,'fan':False,'mode':'MANUAL'}}
    assert len(encode(packet)) <= 250


def test_settings_persist_across_restart(system):
    from smart_classroom.core import SmartRoom
    room, _, clock = system
    room.update_settings({'humidity_alert_pct':70})
    restarted = SmartRoom(room.store,room.settings,clock)
    assert restarted.thresholds['humidity_alert_pct'] == 70


def test_simulated_temperature_cannot_automate_physical_actuator(system):
    room, sim, _ = system
    room.devices['classroom-node-01']['demo_fields'] = ['temperature', 'humidity', 'light', 'motion']
    room.devices['classroom-node-01']['telemetry']['mode'] = 'AUTO'
    sim.emit('classroom-node-01','telemetry',{'temperature':35})
    assert sim.commands.empty()


def test_newer_database_schema_is_not_downgraded(tmp_path):
    import sqlite3
    from smart_classroom.storage import EventStore
    path = tmp_path / 'future.db'
    with sqlite3.connect(path) as db:
        db.execute('PRAGMA user_version=2')
    with pytest.raises(ValueError,match='newer'):
        EventStore(str(path))
