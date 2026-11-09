"""Stage independent Arduino sketches with shared headers beside each .ino."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TARGETS = ('bridge', 'sensor_node', 'actuator_node')


def prepare(output=None):
    output = Path(output) if output else ROOT / 'build' / 'arduino'
    for target in TARGETS:
        destination = output / target
        destination.mkdir(parents=True, exist_ok=True)
        source = ROOT / 'firmware' / target / f'{target}.ino'
        (destination / source.name).write_text(
            source.read_text(encoding='utf-8').replace('../common/', ''), encoding='utf-8')
        for header in (ROOT / 'firmware' / 'common').glob('*.h'):
            (destination / header.name).write_bytes(header.read_bytes())
        print(destination)
    return output


if __name__ == '__main__':
    prepare()
