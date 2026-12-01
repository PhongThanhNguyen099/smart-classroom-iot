import logging
import secrets
from copy import deepcopy
from .protocol import command_value
from .storage import utcnow

LOG = logging.getLogger(__name__)
FINAL = {'success', 'rejected', 'timeout', 'failed', 'interrupted'}


class CommandService:
    """All methods run under SmartRoom.lock. Retries reuse the exact same ID."""
    def __init__(self, room):
        self.room = room
        self.items = {}
        self.listeners = []
        for item in room.store.commands(500):
            if item['status'] not in FINAL:
                item.update(status='interrupted', detail='Gateway restarted before ACK', finished_at=utcnow())
                room.store.save_command(item)
            self.items[item['id']] = item

    def submit(self, device, method, value, origin='web'):
        command_value(method, value)
        state = self.room.devices.get(device)
        if not state or state['type'] not in ('actuator', 'combined'):
            raise ValueError('Unknown actuator target')
        output = {'setLed': 'led', 'setFan': 'fan', 'setRgb': 'rgb'}.get(method)
        if output and not state.get('capabilities', {}).get(output):
            raise ValueError(f'Output unavailable: {output}')
        if not state['online']:
            raise ValueError('Target is offline')
        if not self.room.command_sink:
            raise ValueError('Transport unavailable')
        if any(c['device'] == device and c['status'] not in FINAL for c in self.items.values()):
            raise ValueError('Target already has a pending command')
        item = dict(id=secrets.token_hex(8), device=device, method=method, value=value,
                    origin=origin, status='pending', attempts=0, created_at=utcnow(),
                    simulated=state['simulated'], detail='Awaiting node ACK')
        self.items[item['id']] = item
        # Keep terminal memory bounded; the database remains the full audit log.
        if len(self.items) > 500:
            for key in list(self.items):
                if self.items[key]['status'] in FINAL:
                    del self.items[key]
                    break
        self._send(item)
        return deepcopy(item)

    def _send(self, item):
        item['attempts'] += 1
        item['deadline'] = self.room.clock() + getattr(self.room.settings, 'command_timeout_s', 2)
        self.room.devices[item['device']]['last_command'] = deepcopy(item)
        self.room.store.save_command(item)
        packet = {'v': 1, 'type': 'command', 'id': item['id'], 'target': item['device'],
                  'method': item['method'], 'value': item['value']}
        LOG.info('TX command=%s device=%s method=%s value=%s attempt=%s origin=%s',
                 item['id'], item['device'], item['method'], item['value'], item['attempts'], item['origin'])
        try:
            self.room.command_sink(packet)
        except (OSError, RuntimeError, ValueError) as exc:
            LOG.warning('Command transport failed: %s', exc)
            item['detail'] = 'Transport unavailable; waiting to retry'
            self.room.store.save_command(item)

    def finish(self, item, status, detail):
        if item['status'] in FINAL:
            return
        item.update(status=status, detail=detail, finished_at=utcnow())
        self.room.devices.get(item['device'], {})['last_command'] = deepcopy(item)
        self.room.store.save_command(item)
        LOG.info('RESULT command=%s device=%s status=%s detail=%s',
                 item['id'], item['device'], status, detail)
        if status == 'timeout':
            self.room.store.add(item['device'], 'command_timeout', 'No node ACK after retries', 'error', item)
        elif status in ('failed', 'rejected'):
            self.room.store.add(item['device'], 'command_failed', detail, 'error', item)
        for listener in self.listeners:
            try:
                listener(deepcopy(item))
            except Exception:
                LOG.exception('Command result listener failed')

    def ack(self, packet):
        item = self.items.get(packet['id'])
        if not item or item['device'] != packet['device'] or item['status'] in FINAL:
            return False
        if packet['simulated'] != item['simulated']:
            return False
        key = {'setLed': 'led', 'setFan': 'fan', 'setMode': 'mode', 'setRgb': 'rgb'}[item['method']]
        if packet['status'] == 'success' and packet['telemetry'].get(key) != item['value']:
            self.room.store.condition(item['device'], 'actuator_state_mismatch', True,
                                      'ACK does not match requested state', 'error', packet)
            self.finish(item, 'failed', 'ACK state mismatch')
        else:
            self.finish(item, packet['status'], 'Node ACK received')
            if item['status'] == 'success':
                self.room.store.condition(item['device'], 'actuator_state_mismatch', False)
                expected = self.room.expected.setdefault(item['device'], {})
                if key in ('led', 'rgb'):
                    expected.pop('rgb' if key == 'led' else 'led', None)
                expected[key] = item['value']
        return True

    def tick(self):
        now = self.room.clock()
        for item in list(self.items.values()):
            if item['status'] in FINAL or now < item['deadline']:
                continue
            if item['attempts'] <= getattr(self.room.settings, 'command_retries', 2):
                self._send(item)
            else:
                self.finish(item, 'timeout', 'Execution unconfirmed; target may have applied the command')
