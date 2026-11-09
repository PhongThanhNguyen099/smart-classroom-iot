import logging
import threading
from .settings import load_settings
from .storage import EventStore
from .core import SmartRoom
from .transports import SerialBridge, Simulator
from .webapp import create_app


def build_runtime(settings):
    room = SmartRoom(EventStore(settings.database_path), settings)
    room.transport = Simulator(room) if settings.simulate else SerialBridge(room, settings.serial_port, settings.serial_baud)
    room.command_sink = room.transport.send
    if settings.mqtt_enabled:
        from .mqtt_gateway import CoreIOTGateway
        room.mqtt = CoreIOTGateway(settings, room)
        room.publisher = room.mqtt.telemetry
        room.presence_publisher = room.mqtt.presence
    return room


def main():
    logging.basicConfig(level=logging.INFO, format='%(asctime)s %(levelname)s %(message)s')
    settings = load_settings()
    room = build_runtime(settings)
    stop = threading.Event()
    if room.mqtt:
        room.mqtt.start()
    transport_thread = threading.Thread(target=room.transport.run, args=(stop,), daemon=True)
    transport_thread.start()

    def maintenance():
        while not stop.wait(0.25):
            try:
                room.check_offline()
            except Exception:
                logging.exception('Gateway maintenance failed')

    maintenance_thread = threading.Thread(target=maintenance, daemon=True)
    maintenance_thread.start()
    logging.info('Dashboard http://%s:%s | simulation=%s', settings.web_host, settings.web_port, settings.simulate)
    try:
        create_app(room).run(host=settings.web_host, port=settings.web_port, debug=False, use_reloader=False)
    finally:
        stop.set()
        transport_thread.join(timeout=4)
        maintenance_thread.join(timeout=2)
        if room.mqtt:
            room.mqtt.stop()


if __name__ == '__main__':
    main()
