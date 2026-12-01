import logging
import math
import queue
import threading
from copy import deepcopy
from .protocol import decode, encode
from .identity import CLASSROOM_ID, BRIDGE_ID, canonical_device

LOG = logging.getLogger(__name__)


class Simulator:
    """Deterministic demo through the same protocol and ACK path as physical nodes."""
    def __init__(self, room):
        self.room = room
        self.status = 'simulation'
        self.output = {'led': False, 'fan': False, 'mode': 'MANUAL', 'rgb': [0, 0, 0]}
        self.bridge_online = True
        self.cap = self.demo = 127
        self.offline = set()
        self.drop_ack = False
        self.commands = queue.Queue(32)
        self.done = {}
        self.sequence = {CLASSROOM_ID: 0}
        self.iteration = 0
        self.lock = threading.RLock()

    def emit(self, device, kind, values=None, **extra):
        self.sequence[device] = (self.sequence[device] + 1) & 0xffffffff
        packet = {'v': 1, 'device': device, 'type': kind, 'seq': self.sequence[device],
                  'ts': int(self.iteration * getattr(self.room.settings, 'heartbeat_interval_s', 2) * 1000) & 0xffffffff,
                  'simulated': True, **extra}
        if values is not None:
            packet['telemetry'] = values
        self.room.ingest(decode(encode(packet)))

    def step(self):
        with self.lock:
            if not self.bridge_online:
                self.iteration += 1
                return
            while not self.commands.empty():
                cmd = self.commands.get_nowait()
                if cmd['target'] in self.offline:
                    continue
                if cmd['id'] not in self.done:
                    key = {'setLed': 'led', 'setFan': 'fan', 'setMode': 'mode', 'setRgb': 'rgb'}[cmd['method']]
                    self.output[key] = cmd['value']
                    if key == 'rgb':
                        self.output['led'] = any(cmd['value'])
                    elif key == 'led' and cmd['value'] and not any(self.output['rgb']):
                        self.output['rgb'] = [16, 16, 16]
                    self.done[cmd['id']] = deepcopy(self.output)
                    if len(self.done) > 64:
                        del self.done[next(iter(self.done))]
                if not self.drop_ack:
                    key = {'setLed': 'led', 'setFan': 'fan', 'setMode': 'mode', 'setRgb': 'rgb'}[cmd['method']]
                    self.emit(CLASSROOM_ID, 'ack', {key: self.done[cmd['id']][key]}, id=cmd['id'], status='success')
            if CLASSROOM_ID not in self.offline:
                self.emit(CLASSROOM_ID, 'heartbeat', cap=self.cap, demo=self.demo)
                self.emit(CLASSROOM_ID, 'telemetry', {
                    'temperature': round(29 + 6 * math.sin(self.iteration / 5), 1),
                    'humidity': round(65 + 15 * math.sin(self.iteration / 7), 1),
                    'light': 100 + (self.iteration % 8) * 40,
                    'motion': self.iteration % 6 < 3})
                self.emit(CLASSROOM_ID, 'state', dict(self.output))
            self.iteration += 1

    def configure(self, device=None, offline=None, drop_ack=None):
        with self.lock:
            device = canonical_device(device)
            if device is not None:
                if device not in (CLASSROOM_ID, BRIDGE_ID) or type(offline) is not bool:
                    raise ValueError('Expected classroom-node-01/bridge-node-01 and offline boolean')
                if device == BRIDGE_ID:
                    self.bridge_online = not offline
                else:
                    self.offline.add(device) if offline else self.offline.discard(device)
            elif offline is not None:
                raise ValueError('offline requires device')
            if drop_ack is not None:
                if type(drop_ack) is not bool:
                    raise ValueError('drop_ack must be boolean')
                self.drop_ack = drop_ack

    def run(self, stop):
        while not stop.is_set():
            self.step()
            stop.wait(getattr(self.room.settings, 'heartbeat_interval_s', 2))
        self.status = 'stopped'

    def send(self, command):
        if command.get('target') != CLASSROOM_ID:
            raise ValueError('Unknown command target')
        if not self.bridge_online:
            raise RuntimeError('Simulated USB bridge disconnected')
        try:
            self.commands.put_nowait(command)
        except queue.Full as exc:
            raise RuntimeError('Simulator queue full') from exc


class SerialBridge:
    def __init__(self, room, port, baud):
        self.room, self.port, self.baud = room, port, baud
        self.serial = None
        self.status = 'disconnected'
        self.lock = threading.Lock()

    def detect_port(self):
        if self.port != 'auto':
            return self.port
        from serial.tools import list_ports
        ports = [p.device for p in list_ports.comports()
                 if p.vid in (0x303a, 0x10c4, 0x1a86, 0x0403)]
        if len(ports) != 1:
            raise OSError('Auto-detection requires one candidate USB board; set SERIAL_PORT explicitly')
        return ports[0]

    def handle_line(self, raw):
        try:
            return self.room.ingest(decode(raw))
        except (ValueError, TypeError, UnicodeError):
            LOG.debug('Rejected malformed serial message')
            return False

    def run(self, stop):
        import serial
        while not stop.is_set():
            try:
                with serial.Serial(self.detect_port(), self.baud, timeout=0.5, write_timeout=0.5) as connection:
                    with self.lock:
                        self.serial = connection
                        self.status = 'connected'
                    buffer = bytearray()
                    discard = False
                    while not stop.is_set():
                        chunk = connection.read(1)
                        if not chunk:
                            continue
                        if chunk == b'\n':
                            if not discard and buffer:
                                self.handle_line(bytes(buffer))
                            buffer.clear()
                            discard = False
                        elif chunk != b'\r' and not discard:
                            buffer.extend(chunk)
                            if len(buffer) > 250:
                                buffer.clear()
                                discard = True
            except (serial.SerialException, OSError) as exc:
                LOG.warning('Serial disconnected: %s', exc)
            finally:
                with self.lock:
                    self.serial = None
                    self.status = 'disconnected'
            stop.wait(3)

    def send(self, command):
        data = encode(command) + b'\n'
        with self.lock:
            if self.serial is None:
                raise RuntimeError('Serial bridge disconnected')
            if self.serial.write(data) != len(data):
                raise OSError('Incomplete serial write')
