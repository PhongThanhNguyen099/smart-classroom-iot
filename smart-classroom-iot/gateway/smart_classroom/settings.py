"""Runtime environment configuration; legacy starter variable names are accepted."""
import math
import os
from dataclasses import dataclass, field
from dotenv import load_dotenv


def env(name, default, legacy=None):
    return os.getenv(name, os.getenv(legacy, default) if legacy else default)


def flag(name, default=False, legacy=None):
    value = str(env(name, str(default), legacy)).lower().strip()
    if value not in ('true', 'false', 'yes', 'no', '1', '0', 'on', 'off'):
        raise ValueError(f'{name}: expected boolean')
    return value in ('true', 'yes', '1', 'on')


@dataclass(frozen=True)
class Settings:
    simulate: bool = field(default_factory=lambda: flag('SIMULATION_MODE', True, 'SIMULATE'))
    serial_port: str = field(default_factory=lambda: env('SERIAL_PORT', 'auto'))
    serial_baud: int = field(default_factory=lambda: int(env('SERIAL_BAUDRATE', '115200', 'SERIAL_BAUD')))
    mqtt_enabled: bool = field(default_factory=lambda: flag('MQTT_ENABLED'))
    mqtt_host: str = field(default_factory=lambda: env('MQTT_HOST', ''))
    mqtt_port: int = field(default_factory=lambda: int(env('MQTT_PORT', '8883')))
    mqtt_tls: bool = field(default_factory=lambda: flag('MQTT_TLS_ENABLED', True, 'MQTT_TLS'))
    mqtt_token: str = field(default_factory=lambda: env('MQTT_GATEWAY_TOKEN', ''))
    mqtt_simulation_allowed: bool = field(default_factory=lambda: flag('MQTT_ALLOW_SIMULATION'))
    mqtt_client_id: str = field(default_factory=lambda: env('MQTT_CLIENT_ID', 'smart-classroom-gateway'))
    web_host: str = field(default_factory=lambda: env('FLASK_HOST', '127.0.0.1', 'WEB_HOST'))
    web_port: int = field(default_factory=lambda: int(env('FLASK_PORT', '5000', 'WEB_PORT')))
    temp_alert_c: float = field(default_factory=lambda: float(env('TEMP_ALERT_C', '32')))
    humidity_alert_pct: float = field(default_factory=lambda: float(env('HUMIDITY_ALERT_PCT', '75')))
    offline_timeout_s: float = field(default_factory=lambda: float(env('OFFLINE_TIMEOUT_S', '15')))
    heartbeat_interval_s: float = field(default_factory=lambda: float(env('HEARTBEAT_INTERVAL_S', '2')))
    command_timeout_s: float = field(default_factory=lambda: float(env('COMMAND_TIMEOUT_S', '2')))
    command_retries: int = field(default_factory=lambda: int(env('COMMAND_RETRIES', '2')))
    max_runtime_s: float = field(default_factory=lambda: float(env('MAX_RUNTIME_S', '600')))
    database_path: str = field(default_factory=lambda: env('DATABASE_PATH', 'data/events.sqlite3'))

    def __post_init__(self):
        for name in ('temp_alert_c', 'humidity_alert_pct', 'offline_timeout_s',
                     'heartbeat_interval_s', 'command_timeout_s', 'max_runtime_s'):
            if not math.isfinite(getattr(self, name)):
                raise ValueError(f'{name} must be finite')
        if not -40 <= self.temp_alert_c <= 125 or not 0 <= self.humidity_alert_pct <= 100:
            raise ValueError('Invalid thresholds')
        if min(self.heartbeat_interval_s, self.command_timeout_s, self.max_runtime_s) <= 0:
            raise ValueError('Intervals must be positive')
        if self.offline_timeout_s <= self.heartbeat_interval_s or not 0 <= self.command_retries <= 5:
            raise ValueError('Invalid offline timeout/retries')
        if not 1 <= self.web_port <= 65535 or not 1 <= self.mqtt_port <= 65535 or self.serial_baud <= 0:
            raise ValueError('Invalid port or baudrate')
        if self.mqtt_enabled:
            if not self.mqtt_host or self.mqtt_host == 'YOUR_COREIOT_HOST' or self.mqtt_token in ('', 'REPLACE_ME'):
                raise ValueError('Configure MQTT_HOST and MQTT_GATEWAY_TOKEN')
            if self.simulate and not self.mqtt_simulation_allowed:
                raise ValueError('Set MQTT_ALLOW_SIMULATION=true to publish labeled demo devices')


def load_settings():
    load_dotenv()
    return Settings()
