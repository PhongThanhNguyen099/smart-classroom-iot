import logging
import math
import queue
import threading
from .protocol import decode, encode

LOG = logging.getLogger(__name__)


class Simulator:
    """Deterministic demo through the same protocol and ACK path as physical nodes."""
    def __init__(self, room):
        self.room = room
        self.status = 'simulation'
        self.output = {'led': False, 'fan': False, 'mode': 'MANUAL'}
        self.offline = set()
        self.drop_ack = False
        self.commands = queue.Queue(32)
        self.done = {}
        self.sequence = {'Room-A': 0, 'Room-B': 0}
        self.iteration = 0
        self.lock = threading.RLock()

    def emit(self, device, kind, values=None, **extra):
        self.sequence[device] += 1
        packet = {'v': 1, 'device': device, 'type': kind, 'seq': self.sequence[device],
                  'ts': self.iteration * 2000, 'simulated': True, **extra}
        if values is not None:
            packet['telemetry'] = values
        self.room.ingest(decode(encode(packet)))

    def step(self):
        with self.lock:
            while not self.commands.empty():
                cmd = self.commands.get_nowait()
                if cmd['target'] in self.offline:
                    continue
                if cmd['id'] not in self.done:
                    key = {'setLed': 'led', 'setFan': 'fan', 'setMode': 'mode'}[cmd['method']]
                    self.output[key] = cmd['value']
                    self.done[cmd['id']] = dict(self.output)
                    if len(self.done) > 64:
                        del self.done[next(iter(self.done))]
                if not self.drop_ack:
                    self.emit('Room-B', 'ack', self.done[cmd['id']], id=cmd['id'], status='success')
            if 'Room-A' not in self.offline:
                self.emit('Room-A', 'telemetry', {
                    'temperature': round(29 + 6 * math.sin(self.iteration / 5), 1),
                    'humidity': round(65 + 15 * math.sin(self.iteration / 7), 1),
                    'light': 100 + (self.iteration % 8) * 40,
                    'motion': self.iteration % 6 < 3})
            if 'Room-B' not in self.offline:
                self.emit('Room-B', 'state', dict(self.output))
            self.iteration += 1

    def configure(self, device=None, offline=None, drop_ack=None):
        with self.lock:
            if device is not None:
                if device not in self.sequence or type(offline) is not bool:
                    raise ValueError('Expected Room-A/Room-B and offline boolean')
                self.offline.add(device) if offline else self.offline.discard(device)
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
