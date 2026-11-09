from pathlib import Path
from flask import Flask, jsonify, render_template, request
from .transports import Simulator


def create_app(room):
    root = Path(__file__).resolve().parents[2]
    app = Flask(__name__, template_folder=str(root / 'web/templates'), static_folder=str(root / 'web/static'))
    app.config['MAX_CONTENT_LENGTH'] = 4096

    @app.before_request
    def same_origin_writes():
        if request.method in ('POST', 'PUT', 'DELETE'):
            origin = request.headers.get('Origin')
            if origin and origin != request.host_url.rstrip('/'):
                return jsonify(error='Cross-origin writes are disabled'), 403

    @app.errorhandler(ValueError)
    def invalid(exc):
        return jsonify(ok=False, message=str(exc)), 400

    @app.after_request
    def headers(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Content-Security-Policy'] = "default-src 'self'; script-src 'self'; style-src 'self'; object-src 'none'; frame-ancestors 'none'"
        return response

    @app.get('/')
    def home():
        return render_template('index.html')

    @app.get('/api/state')
    def state():
        return jsonify(room.snapshot())

    @app.get('/api/status')
    def status():
        return jsonify(room.status())

    @app.get('/api/events')
    def events():
        return jsonify(room.store.list(limit=int(request.args.get('limit', 100)),
            device=request.args.get('device'), kind=request.args.get('kind'), severity=request.args.get('severity')))

    @app.post('/api/events/<int:event_id>/ack')
    def acknowledge(event_id):
        ok = room.store.acknowledge(event_id)
        return jsonify(ok=ok), 200 if ok else 404

    @app.get('/api/history')
    def history():
        return jsonify(room.store.history(request.args.get('device'), int(request.args.get('limit', 300)), request.args.get('since')))

    @app.post('/api/command')
    def command():
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            raise ValueError('Expected JSON object')
        ok, result = room.command(payload.get('device'), payload.get('method'), payload.get('value'))
        if not ok:
            return jsonify(ok=False, message=result), 400
        return jsonify(ok=True, command=result, message='Accepted; inspect command status for execution result'), 202

    @app.get('/api/commands')
    def commands():
        return jsonify(room.store.commands())

    @app.get('/api/commands/<command_id>')
    def command_status(command_id):
        with room.lock:
            item = room.commands.items.get(command_id)
            return (jsonify(item), 200) if item else (jsonify(error='Command not found'), 404)

    @app.route('/api/settings', methods=['GET', 'POST'])
    def settings():
        if request.method == 'POST':
            room.update_settings(request.get_json(silent=True))
        return jsonify(room.status()['thresholds'])

    @app.post('/api/simulation')
    def simulation():
        if not isinstance(room.transport, Simulator):
            return jsonify(error='Simulation is disabled'), 404
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict) or not payload or set(payload) - {'device', 'offline', 'drop_ack'}:
            raise ValueError('Invalid simulation controls')
        room.transport.configure(**payload)
        return jsonify(ok=True)

    return app
