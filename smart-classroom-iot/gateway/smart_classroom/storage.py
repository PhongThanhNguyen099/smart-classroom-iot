"""SQLite persistence; additive migration preserves starter events."""
import json
import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path


def utcnow():
    return datetime.now(timezone.utc).isoformat()


class EventStore:
    def __init__(self, path):
        self.path = str(path)
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as db:
            if db.execute('PRAGMA user_version').fetchone()[0] > 1:
                raise ValueError('Database schema is newer than this Gateway; use a matching version')
            db.execute('PRAGMA journal_mode=WAL')
            db.execute('''CREATE TABLE IF NOT EXISTS events (
                id INTEGER PRIMARY KEY AUTOINCREMENT, timestamp TEXT NOT NULL,
                device TEXT NOT NULL, kind TEXT NOT NULL, message TEXT NOT NULL,
                severity TEXT NOT NULL)''')
            columns = {row['name'] for row in db.execute('PRAGMA table_info(events)')}
            for name, declaration in {'snapshot': "TEXT NOT NULL DEFAULT '{}'",
                                      'acknowledged': 'INTEGER NOT NULL DEFAULT 0',
                                      'resolved_at': 'TEXT'}.items():
                if name not in columns:
                    db.execute(f'ALTER TABLE events ADD COLUMN {name} {declaration}')
            db.executescript('''
                CREATE TABLE IF NOT EXISTS telemetry (
                    id INTEGER PRIMARY KEY, device TEXT NOT NULL, timestamp TEXT NOT NULL,
                    values_json TEXT NOT NULL, simulated INTEGER NOT NULL);
                CREATE INDEX IF NOT EXISTS telemetry_device ON telemetry(device,id);
                CREATE INDEX IF NOT EXISTS event_conditions ON events(device,kind,resolved_at);
                CREATE TABLE IF NOT EXISTS commands (id TEXT PRIMARY KEY, data TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS settings (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                PRAGMA user_version=1;
            ''')

    @contextmanager
    def connect(self):
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:
                yield db
        finally:
            db.close()

    def add(self, device, kind, message, severity='info', snapshot=None):
        with self.connect() as db:
            cursor = db.execute('''INSERT INTO events
                (timestamp,device,kind,message,severity,snapshot) VALUES (?,?,?,?,?,?)''',
                (utcnow(), device, kind, message, severity, json.dumps(snapshot or {}, allow_nan=False)))
            return cursor.lastrowid

    def condition(self, device, kind, active, message='', severity='warning', snapshot=None):
        with self.connect() as db:
            db.execute('BEGIN IMMEDIATE')
            row = db.execute('SELECT id FROM events WHERE device=? AND kind=? AND resolved_at IS NULL',
                             (device, kind)).fetchone()
            if active and row is None:
                db.execute('''INSERT INTO events
                    (timestamp,device,kind,message,severity,snapshot) VALUES (?,?,?,?,?,?)''',
                    (utcnow(), device, kind, message, severity, json.dumps(snapshot or {})))
                return True
            if not active and row:
                db.execute('UPDATE events SET resolved_at=? WHERE device=? AND kind=? AND resolved_at IS NULL',
                           (utcnow(), device, kind))
            return False

    def list(self, limit=100, device=None, kind=None, severity=None):
        terms, args = [], []
        for key, value in (('device', device), ('kind', kind), ('severity', severity)):
            if value:
                terms.append(f'{key}=?')
                args.append(value)
        where = ' WHERE ' + ' AND '.join(terms) if terms else ''
        with self.connect() as db:
            rows = db.execute('SELECT * FROM events' + where + ' ORDER BY id DESC LIMIT ?',
                              (*args, max(1, min(limit, 500))))
            return [{**dict(r), 'snapshot': json.loads(r['snapshot']),
                     'acknowledged': bool(r['acknowledged'])} for r in rows]

    def acknowledge(self, event_id):
        with self.connect() as db:
            return db.execute('UPDATE events SET acknowledged=1 WHERE id=?', (event_id,)).rowcount > 0

    def record_telemetry(self, device, values, simulated):
        with self.connect() as db:
            db.execute('INSERT INTO telemetry(device,timestamp,values_json,simulated) VALUES (?,?,?,?)',
                       (device, utcnow(), json.dumps(values, allow_nan=False), simulated))

    def history(self, device=None, limit=300, since=None):
        terms, args = [], []
        if device:
            terms.append('device=?')
            args.append(device)
        if since:
            terms.append('timestamp>=?')
            args.append(since)
        where = ' WHERE ' + ' AND '.join(terms) if terms else ''
        with self.connect() as db:
            rows = db.execute('SELECT * FROM telemetry' + where + ' ORDER BY id DESC LIMIT ?',
                              (*args, max(1, min(limit, 2000)))).fetchall()
            return [{**dict(r), 'values': json.loads(r['values_json']), 'simulated': bool(r['simulated'])}
                    for r in reversed(rows)]

    def save_command(self, command):
        with self.connect() as db:
            db.execute('INSERT OR REPLACE INTO commands VALUES (?,?)',
                       (command['id'], json.dumps(command, allow_nan=False)))

    def commands(self, limit=100):
        with self.connect() as db:
            return [json.loads(r['data']) for r in db.execute(
                'SELECT data FROM commands ORDER BY rowid DESC LIMIT ?', (max(1, min(limit, 500)),))]

    def get_settings(self):
        with self.connect() as db:
            return {r['key']: json.loads(r['value']) for r in db.execute('SELECT * FROM settings')}

    def save_settings(self, values):
        with self.connect() as db:
            db.executemany('INSERT OR REPLACE INTO settings VALUES (?,?)',
                           [(k, json.dumps(v)) for k, v in values.items()])
