"""ThingsBoard Gateway MQTT API; network work never blocks Flask or MQTT callbacks."""
import json
import logging
import queue
import threading
import time
from .command_service import FINAL
from .identity import CLASSROOM_ID

LOG = logging.getLogger(__name__)


class CoreIOTGateway:
    def __init__(self, settings, room, client=None):
        import paho.mqtt.client as mqtt
        self.settings, self.room = settings, room
        self.client = client or mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id=settings.mqtt_client_id)
        self.client.username_pw_set(settings.mqtt_token)
        if settings.mqtt_tls:
            self.client.tls_set()
        self.client.reconnect_delay_set(min_delay=1, max_delay=30)
        self.client.max_queued_messages_set(500)
        self.client.on_connect = self.on_connect
        self.client.on_disconnect = self.on_disconnect
        self.client.on_message = self.on_message
        self.connected_names = set()
        self.child_attributes = {}
        self.status = 'disconnected'
        self.dropped = 0
        self.jobs = queue.Queue(500)
        self.stop_event = threading.Event()
        self.worker = None
        self.rpc_requests = {}
        self.rpc_commands = {}
        self.lock = threading.RLock()
        room.commands.listeners.append(self.command_result)

    def name(self, device):
        return 'SIM-' + device if self.settings.simulate else device

    def local_name(self, name):
        if self.settings.simulate:
            if not isinstance(name, str) or not name.startswith('SIM-'):
                raise ValueError('Simulated child names require SIM- prefix')
            name = name[4:]
        if name != CLASSROOM_ID:
            raise ValueError('Unknown classroom child')
        return name

    def enqueue(self, job):
        try:
            self.jobs.put_nowait(job)
        except queue.Full:
            self.dropped += 1
            LOG.warning('MQTT queue full; dropped job (no offline cloud replay)')

    def start(self):
        self.worker = threading.Thread(target=self.run, daemon=True, name='mqtt-publisher')
        self.worker.start()
        self.client.connect_async(self.settings.mqtt_host, self.settings.mqtt_port, 60)
        self.client.loop_start()

    def stop(self):
        self.stop_event.set()
        self.client.disconnect()
        self.client.loop_stop()
        if self.worker:
            self.worker.join(timeout=6)

    def run(self):
        while not self.stop_event.is_set():
            try:
                job = self.jobs.get(timeout=0.2)
            except queue.Empty:
                continue
            try:
                self.process(job)
            except (OSError, RuntimeError, ValueError):
                self.dropped += 1
                LOG.warning('MQTT publish failed; latest local data remains in SQLite')

    def publish(self, topic, payload):
        info = self.client.publish(topic, json.dumps(payload, allow_nan=False), qos=1)
        if info.rc != 0:
            raise RuntimeError('MQTT publish rejected')
        info.wait_for_publish(timeout=5)
        if not info.is_published():
            raise RuntimeError('MQTT PUBACK timeout')

    def register(self, device):
        name = self.name(device)
        if name in self.connected_names:
            return
        # Called only by the publishing worker, never inside paho's network callback.
        self.publish('v1/gateway/connect', {'device': name, 'type': 'SmartClassroomNode'})
        state = self.room.snapshot().get(device, {})
        self.publish('v1/gateway/attributes', {name: {
            'simulated': state.get('simulated', self.settings.simulate),
            'transport': 'simulation' if self.settings.simulate else 'esp-now-serial',
            'role': state.get('type', 'unknown'), 'protocolVersion': 1,
            'capabilities': state.get('capabilities', {}), 'demoFields': state.get('demo_fields', [])}})
        self.child_attributes[name] = (state.get('capabilities', {}), state.get('demo_fields', []))
        self.connected_names.add(name)

    def process(self, job):
        if not self.client.is_connected():
            self.dropped += 1
            return
        kind, device, values = job
        if kind == 'rpc':
            self.publish('v1/gateway/rpc', values)
            return
        self.register(device)
        if kind == 'telemetry':
            fields = values.get('values', {})
            attributes = (fields.get('capabilities', {}), fields.get('demoFields', []))
            if self.child_attributes.get(self.name(device)) != attributes:
                self.publish('v1/gateway/attributes', {self.name(device): {
                    'capabilities': attributes[0], 'demoFields': attributes[1]}})
                self.child_attributes[self.name(device)] = attributes
            self.publish('v1/gateway/telemetry', {self.name(device): [values]})
        elif kind == 'presence' and not values:
            self.publish('v1/gateway/disconnect', {'device': self.name(device)})
            self.connected_names.discard(self.name(device))

    def on_connect(self, client, userdata, flags, reason_code, properties=None):
        if reason_code != 0:
            self.status = 'connection_failed'
            return
        self.status = 'connected'
        self.connected_names.clear()
        self.child_attributes.clear()
        client.subscribe('v1/gateway/rpc', qos=1)
        for name, state in self.room.snapshot().items():
            if state['online']:
                self.presence(name, True)
                self.telemetry(name, {**state['telemetry'], 'online': True, 'simulated': state['simulated']})

    def on_disconnect(self, client, userdata, disconnect_flags, reason_code, properties=None):
        self.status = 'disconnected'
        self.connected_names.clear()
        self.child_attributes.clear()

    def telemetry(self, device, values):
        state = self.room.snapshot().get(device, {})
        self.enqueue(('telemetry', device, {'ts': int(time.time() * 1000), 'values': {
            **values, 'capabilities': state.get('capabilities', {}),
            'demoFields': state.get('demo_fields', [])}}))

    def presence(self, device, online):
        self.enqueue(('presence', device, online))

    def reply(self, device, request_id, result):
        self.enqueue(('rpc', device, {'device': self.name(device), 'id': request_id, 'data': result}))

    def command_result(self, command):
        with self.lock:
            request = self.rpc_commands.pop(command['id'], None)
            if request is None:
                return
            device, request_id = request
            result = {'success': command['status'] == 'success', 'status': command['status'],
                      'commandId': command['id'], 'simulated': command['simulated'], 'message': command['detail']}
            self.rpc_requests[(device, request_id)] = result
            self.reply(device, request_id, result)

    def on_message(self, client, userdata, message):
        if message.topic != 'v1/gateway/rpc' or len(message.payload) > 4096:
            return
        try:
            packet = json.loads(message.payload)
            # Our own response can be delivered on the subscribed topic; ignore it.
            if not isinstance(packet, dict) or 'id' in packet:
                return
            data = packet['data']
            device = self.local_name(packet['device'])
            request_id = data['id']
            if type(request_id) is not int or request_id < 0:
                raise ValueError('Invalid RPC ID')
            params = data.get('params')
            value = params.get('value') if isinstance(params, dict) else params
            # Lock order matches ACK: room then MQTT lock.
            with self.room.lock, self.lock:
                key = (device, request_id)
                if key in self.rpc_requests:
                    if self.rpc_requests[key] is not None:
                        self.reply(device, request_id, self.rpc_requests[key])
                    return
                if len(self.rpc_requests) >= 500:
                    completed = next((k for k, v in self.rpc_requests.items() if v is not None), None)
                    if completed is not None:
                        self.rpc_requests.pop(completed)
                    else:
                        raise ValueError('Too many pending RPCs')
                self.rpc_requests[key] = None
                ok, result = self.room.command(device, data.get('method'), value, 'mqtt')
                if not ok:
                    reply = {'success': False, 'status': 'rejected', 'message': result}
                    self.rpc_requests[key] = reply
                    self.reply(device, request_id, reply)
                else:
                    self.rpc_commands[result['id']] = key
                    if result['status'] in FINAL:
                        self.command_result(result)
        except (KeyError, ValueError, TypeError, AttributeError):
            LOG.warning('Rejected malformed gateway RPC')
