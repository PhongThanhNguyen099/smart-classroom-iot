"""Version 1 NDJSON / ESP-NOW protocol with explicit data provenance."""
import json
import math
import re

MAX_PACKET_BYTES = 250
DEVICE = re.compile(r'^[A-Za-z0-9_-]{1,32}$')
COMMAND_ID = re.compile(r'^[a-f0-9]{16}$')
FIELDS = {'temperature', 'humidity', 'light', 'motion', 'led', 'fan', 'mode'}


def validate_values(values):
    if not isinstance(values, dict) or not values or set(values) - FIELDS:
        raise ValueError('Invalid telemetry fields')
    for key, value in values.items():
        if key in ('motion', 'led', 'fan'):
            valid = type(value) is bool
        elif key == 'mode':
            valid = isinstance(value, str) and value in ('AUTO', 'MANUAL')
        else:
            valid = type(value) in (int, float) and math.isfinite(value)
            if valid:
                lo, hi = {'temperature': (-40, 125), 'humidity': (0, 100), 'light': (0, 1000000)}[key]
                valid = lo <= value <= hi
        if not valid:
            raise ValueError(f'Invalid value: {key}')
    return values


def validate(packet):
    if not isinstance(packet, dict) or packet.get('v') != 1 or type(packet.get('v')) is not int:
        raise ValueError('Expected protocol v=1 object')
    if not isinstance(packet.get('device'), str) or not DEVICE.fullmatch(packet['device']):
        raise ValueError('Invalid device ID')
    if packet.get('type') not in ('telemetry', 'heartbeat', 'state', 'ack'):
        raise ValueError('Invalid message type')
    for field in ('seq', 'ts'):
        if type(packet.get(field)) is not int or not 0 <= packet[field] <= 0xffffffff:
            raise ValueError(f'Invalid {field}')
    if type(packet.get('simulated')) is not bool:
        raise ValueError('Explicit simulated flag required')
    if packet['type'] in ('telemetry', 'state'):
        validate_values(packet.get('telemetry'))
    if packet['type'] == 'ack':
        if not isinstance(packet.get('id'), str) or not COMMAND_ID.fullmatch(packet['id']):
            raise ValueError('Invalid ACK ID')
        if packet.get('status') not in ('success', 'rejected'):
            raise ValueError('Invalid ACK status')
        validate_values(packet.get('telemetry'))
    return packet


def decode(raw):
    if len(raw) > MAX_PACKET_BYTES:
        raise ValueError('Packet exceeds 250 bytes')
    return validate(json.loads(raw))


def encode(packet):
    raw = json.dumps(packet, separators=(',', ':'), allow_nan=False).encode('utf-8')
    if len(raw) > MAX_PACKET_BYTES:
        raise ValueError('Packet exceeds 250 bytes')
    return raw


def command_value(method, value):
    if method in ('setLed', 'setFan') and type(value) is bool:
        return
    if method == 'setMode' and isinstance(value, str) and value in ('AUTO', 'MANUAL'):
        return
    raise ValueError('Use setLed/setFan boolean or setMode AUTO/MANUAL')
