"""Shared device manager, event engine and command coordination."""
import logging
import math
import threading
import time
from collections import deque
from copy import deepcopy
from datetime import datetime, timezone
from .protocol import validate
from .command_service import CommandService, FINAL
from .event_engine import EventEngine
from .identity import CLASSROOM_ID, BRIDGE_ID, CAPABILITIES, canonical_device

LOG = logging.getLogger(__name__)


class SmartRoom:
    def __init__(self, store, settings, clock=time.monotonic):
        self.store, self.settings, self.clock = store, settings, clock
        self.lock = threading.RLock()
        self.devices = {}
        self.recent_packets = {}
        self.expected = {}
        self.running_since = {}
        self.publisher = None
        self.presence_publisher = None
        self.command_sink = None
        self.transport = None
        self.mqtt = None
        self.thresholds = {'temp_alert_c': settings.temp_alert_c,
                           'humidity_alert_pct': getattr(settings, 'humidity_alert_pct', 75),
                           'max_runtime_s': getattr(settings, 'max_runtime_s', 600)}
        self.thresholds.update(store.get_settings())
        self.events = EventEngine(store, self.thresholds)
        self.commands = CommandService(self)

    def ingest(self, payload):
        try:
            validate(payload)
        except (ValueError, TypeError):
            return False
        name, values = payload['device'], payload.get('telemetry', {})
        if name != CLASSROOM_ID:
            return False  # Bridge is infrastructure; never synthesize child devices.
        now = self.clock()
        with self.lock:
            old = self.devices.get(name)
            if old and old['simulated'] != payload['simulated']:
                LOG.warning('Rejected provenance change for %s', name)
                return False
            # Bounded duplicate window also catches delayed retransmissions.
            seen = self.recent_packets.setdefault(name, deque(maxlen=32))
            signature = (payload['seq'], payload['ts'])
            if signature in seen:
                return False
            seen.append(signature)
            online_transition = old is None or not old['online']
            kind = 'combined'
            state = old or {'telemetry': {}, 'type': kind, 'name': name,
                            'simulated': payload['simulated'], 'last_command': None,
                            'capabilities': {}, 'demo_fields': [], 'field_seen': {}}
            state.update(last_seen=time.time(), last_heartbeat=now, online=True,
                         seq=payload['seq'], uptime_ms=payload['ts'])
            state['telemetry'].update(values)
            if 'cap' in payload:
                state['capabilities'] = {k: bool(payload['cap'] & bit) for k, bit in CAPABILITIES.items()}
                state['demo_fields'] = [k for k, bit in CAPABILITIES.items() if payload['demo'] & bit]
            for key in values:
                state['field_seen'][key] = state['last_seen']
            self.devices[name] = state
            if online_transition:
                self.events.online(name, old is not None)
            if values:
                self.store.record_telemetry(name, values, state['simulated'])
                self.events.telemetry(name, values, state['simulated'])
                self._actuator_conditions(name, state)
            if payload['type'] == 'ack':
                self.commands.ack(payload)
            if payload['type'] == 'error':
                self.store.add(name, 'device_error', payload['code'], 'error', payload)
            if values and payload['type'] == 'telemetry':
                self._auto_control(values, state)
        # External publisher must be nonblocking; MQTT uses its bounded queue.
        if payload['type'] == 'telemetry' and not getattr(self.settings, 'simulate', True):
            LOG.info('RX device=%s seq=%s simulated=%s values=%s',
                     name, payload['seq'], state['simulated'], values)
        if self.presence_publisher and online_transition:
            self.presence_publisher(name, True)
        if self.publisher:
            self.publisher(name, {**values, 'online': True, 'simulated': state['simulated']})
        return True

    def _actuator_conditions(self, name, state):
        values, now = state['telemetry'], self.clock()
        for key in ('led', 'fan'):
            slot = (name, key)
            if values.get(key):
                self.running_since.setdefault(slot, now)
            else:
                self.running_since.pop(slot, None)
        active = any(now - start >= self.thresholds['max_runtime_s']
                     for (device, _), start in self.running_since.items() if device == name)
        self.store.condition(name, 'runtime_exceeded', active, 'Actuator running longer than configured', snapshot=values)
        if name in self.expected and values.get('mode', 'MANUAL') == 'MANUAL':
            mismatch = any(key in values and values[key] != value for key, value in self.expected[name].items())
            # The ACK is handled after telemetry; pending commands suppress stale comparisons.
            pending = any(c['device'] == name and c['status'] not in FINAL for c in self.commands.items.values())
            if not pending:
                self.store.condition(name, 'actuator_state_mismatch', mismatch,
                                     'Reported actuator state differs from last acknowledged command', 'error', values)

    def _auto_control(self, values, state):
        if not state.get('online') or state.get('telemetry', {}).get('mode') != 'AUTO' or 'temperature' not in values:
            return
        caps = state['capabilities']
        output = 'fan' if caps.get('fan') else 'led'
        if not caps.get(output):
            return
        if 'temperature' in state['demo_fields'] and output not in state['demo_fields']:
            return  # A mixed node must not drive real outputs from demo readings.
        if not caps.get('temperature'):
            return
        if values['temperature'] > self.thresholds['temp_alert_c']:
            desired = True
        elif values['temperature'] <= self.thresholds['temp_alert_c'] - 1:
            desired = False
        else:
            return
        if state['telemetry'].get(output) != desired:
            try:
                self.commands.submit(CLASSROOM_ID, 'setFan' if output == 'fan' else 'setLed', desired, 'automation')
            except ValueError:
                pass

    def check_offline(self):
        changed = []
        with self.lock:
            now = self.clock()
            for name, state in self.devices.items():
                if state['online'] and now - state['last_heartbeat'] > self.settings.offline_timeout_s:
                    state['online'] = False
                    self.events.offline(name, state)
                    changed.append(name)
                if state['online'] and state['type'] in ('actuator', 'combined'):
                    self._actuator_conditions(name, state)
            self.commands.tick()
        for name in changed:
            if self.publisher:
                self.publisher(name, {'online': False, 'simulated': self.devices[name]['simulated']})
            if self.presence_publisher:
                self.presence_publisher(name, False)

    def snapshot(self):
        with self.lock:
            data = deepcopy(self.devices)
        for state in data.values():
            state['last_seen_iso'] = datetime.fromtimestamp(state['last_seen'], timezone.utc).isoformat()
            state['stale_fields'] = [key for key, seen in state['field_seen'].items()
                                     if time.time() - seen > self.settings.offline_timeout_s]
        return data

    def command(self, device, method, value, origin='web'):
        with self.lock:
            try:
                return True, self.commands.submit(canonical_device(device), method, value, origin)
            except (ValueError, TypeError) as exc:
                return False, str(exc)

    def update_settings(self, values):
        if not isinstance(values, dict) or not values or set(values) - set(self.thresholds):
            raise ValueError('Invalid setting names')
        ranges = {'temp_alert_c': (-40, 125), 'humidity_alert_pct': (0, 100), 'max_runtime_s': (1, 86400)}
        for key, value in values.items():
            lo, hi = ranges[key]
            if type(value) not in (int, float) or not math.isfinite(value) or not lo <= value <= hi:
                raise ValueError(f'Invalid {key}')
        with self.lock:
            self.store.save_settings(values)
            self.thresholds.update(values)
            for name, state in self.devices.items():
                self.events.telemetry(name, state['telemetry'], state['simulated'])

    def status(self):
        return {'simulation': getattr(self.settings, 'simulate', True),
                'transport': getattr(self.transport, 'status', 'not_started'),
                'mqtt': getattr(self.mqtt, 'status', 'disabled'),
                'mqtt_dropped': getattr(self.mqtt, 'dropped', 0),
                'classroom_device': CLASSROOM_ID,
                'bridge': {'id': BRIDGE_ID, 'infrastructure': True,
                           'online': getattr(self.transport, 'bridge_online', getattr(self.transport, 'status', '') == 'connected'),
                           'simulated': getattr(self.settings, 'simulate', True)},
                'thresholds': deepcopy(self.thresholds)}
