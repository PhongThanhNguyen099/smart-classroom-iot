"""One application device behind a USB bridge; legacy IDs are input aliases only."""
CLASSROOM_ID = 'classroom-node-01'
BRIDGE_ID = 'bridge-node-01'
LEGACY_IDS = ('Room-A', 'Room-B')
CAPABILITIES = {'temperature': 1, 'humidity': 2, 'light': 4, 'motion': 8,
                'led': 16, 'fan': 32, 'rgb': 64}


def canonical_device(device):
    return CLASSROOM_ID if device in LEGACY_IDS else device
