from copy import deepcopy
import importlib.util
from pathlib import Path

_spec = importlib.util.spec_from_file_location(
    'check_hardware_demo', Path(__file__).resolve().parents[1] / 'scripts/check_hardware_demo.py')
_module = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_module)
inspect_demo = _module.inspect_demo


def ready():
    status = {'simulation': False, 'transport': 'connected', 'bridge': {'online': True}, 'mqtt': 'disabled'}
    states = {'classroom-node-01': {
        'online': True, 'simulated': False, 'demo_fields': [], 'stale_fields': [],
        'capabilities': {key: True for key in ('temperature', 'humidity', 'light', 'motion', 'led')},
        'telemetry': {'temperature': 28.5, 'humidity': 68, 'light': 0,
                      'motion': False, 'led': False, 'mode': 'MANUAL'}}}
    return status, states


def test_ready_accepts_zero_adc_and_false_motion_without_cloud():
    assert inspect_demo(*ready()) == []


def test_missing_node_never_claims_radio_readiness():
    status, _ = ready()
    assert any('No Classroom' in message for message in inspect_demo(status, {}))


def test_simulator_or_mixed_node_is_not_physical_recording():
    status, states = ready()
    status['simulation'] = True
    states['classroom-node-01']['simulated'] = True
    states['classroom-node-01']['demo_fields'] = ['led']
    problems = inspect_demo(status, states)
    assert any('simulation' in message for message in problems)
    assert any('demo functions' in message for message in problems)


def test_dht_failure_is_not_hidden_by_working_light_and_pir():
    status, states = ready()
    state = states['classroom-node-01']
    state['capabilities']['temperature'] = False
    del state['telemetry']['temperature']
    problems = inspect_demo(status, states)
    assert any('Unavailable functions: temperature' in message for message in problems)
    assert any('Missing/invalid reading: temperature' in message for message in problems)


def test_offline_stale_or_disconnected_hardware_is_not_ready():
    status, states = ready()
    status['transport'] = 'disconnected'
    state = states['classroom-node-01']
    state['online'] = False
    state['stale_fields'] = ['temperature']
    problems = inspect_demo(status, states)
    assert any('USB is disconnected' in message for message in problems)
    assert any('Classroom is offline' in message for message in problems)
    assert any('Stale data: temperature' in message for message in problems)


def test_cloud_is_only_required_when_requested_and_check_does_not_mutate_state():
    status, states = ready()
    original = deepcopy((status, states))
    assert any('MQTT is not connected' in message for message in inspect_demo(status, states, True))
    assert (status, states) == original
    status['mqtt'] = 'connected'
    assert inspect_demo(status, states, True) == []
