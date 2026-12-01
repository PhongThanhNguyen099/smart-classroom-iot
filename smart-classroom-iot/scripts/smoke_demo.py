"""Reproducible end-to-end software smoke test, no boards or network required."""
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'gateway'))
from smart_classroom.settings import Settings
from smart_classroom.main import build_runtime
from smart_classroom.webapp import create_app


def main():
    with tempfile.TemporaryDirectory(prefix='smart-classroom-') as directory:
        settings = Settings(simulate=True, mqtt_enabled=False, database_path=str(Path(directory) / 'smoke.db'))
        room = build_runtime(settings)
        room.transport.step()
        client = create_app(room).test_client()
        assert client.get('/').status_code == 200
        assert list(client.get('/api/state').json) == ['classroom-node-01']
        assert client.get('/api/status').json['bridge']['id'] == 'bridge-node-01'
        response = client.post('/api/command', json={'device': 'classroom-node-01', 'method': 'setLed', 'value': True})
        assert response.status_code == 202
        command_id = response.json['command']['id']
        assert client.get('/api/commands/' + command_id).json['status'] == 'pending'
        room.transport.step()
        assert client.get('/api/commands/' + command_id).json['status'] == 'success'
        room.transport.emit('classroom-node-01', 'telemetry', {'temperature': 35, 'humidity': 80})
        assert client.get('/api/events?kind=temperature_high').json
        assert client.get('/api/history?device=classroom-node-01').json
        print(json.dumps({'dashboard': 'HTTP 200', 'simulated_children': 1, 'simulated_boards': 2, 'command': 'ACK success',
                          'events': len(room.store.list()), 'history': len(room.store.history()),
                          'hardware_validated': False, 'coreiot_validated': False}, indent=2))


if __name__ == '__main__':
    main()
