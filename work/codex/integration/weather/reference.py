"""Only the two existing pure forecast functions are called here, never a timer or a network entry point."""
import hashlib
from pathlib import Path
import sys

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root / 'work' / 'original-client-run'))
import weather_front as front
import e27_weather_time_duty as duty


def reference():
    table = front.table()
    times = range(0, 519 * 1400, 1400)
    for total in (90, 100):
        if {front.weather_value(t) % total for t in times} != set(range(total)):
            raise ValueError("Incomplete cumulative range")
    digest = hashlib.sha256()
    for zone in sorted(map(int, table['territories'])):
        digest.update(bytes(front.weather_for(zone, t, table)[0] for t in times))
        digest.update(bytes([duty.resolve(zone, table)[0] or 0]))
    return digest.hexdigest()


if __name__ == '__main__':
    print(reference())
