"""Condition transitions are persisted, so sustained faults do not spam events."""
class EventEngine:
    def __init__(self, store, thresholds):
        self.store = store
        self.thresholds = thresholds

    def telemetry(self, device, values, simulated):
        snapshot = {**values, 'simulated': simulated}
        for field, threshold, hysteresis in (
                ('temperature', self.thresholds['temp_alert_c'], 1),
                ('humidity', self.thresholds['humidity_alert_pct'], 3)):
            if field not in values:
                continue
            value = values[field]
            if value > threshold:
                self.store.condition(device, field + '_high', True,
                                     f'{field} {value} > {threshold}', snapshot=snapshot)
            elif value <= threshold - hysteresis:
                self.store.condition(device, field + '_high', False)

    def offline(self, device, state):
        self.store.condition(device, 'device_offline', True, 'Heartbeat timed out', snapshot=state)

    def online(self, device, reconnected):
        self.store.condition(device, 'device_offline', False)
        self.store.add(device, 'device_reconnected' if reconnected else 'device_online',
                       'Device reconnected' if reconnected else 'Device discovered')
