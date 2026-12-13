"""E27 c5-sys-collections: sightseeing-log (Adventure) rules, pure functions, default off (OF_COLLECTIONS=1).
No caller exists; nothing is registered. Orchestrion rolls are NOT handled here: the store lane (StoreRules.Use, ACS 919) owns them.
Data: data/original-client/e27-sys-collections/sightseeing.json (TC sheets Adventure/Level/Emote/PlaceName)."""
import json, os, math
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / 'data/original-client/e27-sys-collections/sightseeing.json'


def on():
    return os.environ.get('OF_COLLECTIONS') == '1'


def _need():
    if not on():
        raise PermissionError('OF_COLLECTIONS is off')


def load(path=DATA):
    return {r['row']: r for r in json.loads(Path(path).read_text(encoding='utf8'))['rows']}


def in_window(hhmm, lo, hi):
    """Eorzea clock window; lo > hi crosses midnight (21 rows do). Inclusive both ends (MEASURED boundary rows from sheet; inclusive INFERRED)."""
    if not (0 <= hhmm < 2400 and hhmm % 100 < 60):
        raise ValueError('ET clock')
    return lo <= hhmm <= hi if lo <= hi else hhmm >= lo or hhmm <= hi


class SightLog:
    def __init__(self, table):
        self.table, self.done = table, set()

    def try_log(self, row, territory, pos, emote, hhmm, level, weather_ok):
        """Returns 'logged' | reason string. weather_ok is the host's verdict (weather conditions are not in the local sheets: OPEN)."""
        _need()
        e = self.table.get(row)
        if e is None:
            return 'unknown-row'
        if row in self.done:
            return 'already'
        if level < e['min_level']:
            return 'level'
        if territory != e['territory']:
            return 'territory'
        if emote != e['emote']:
            return 'emote'
        if not in_window(hhmm, e['min_time'], e['max_time']):
            return 'time'
        if not isinstance(pos, (list, tuple)) or len(pos) != 3 or not all(type(v) in (int, float) and math.isfinite(v) for v in pos):
            return 'position'
        d = sum((a - b) ** 2 for a, b in zip(pos, e['pos'])) ** 0.5
        if d > max(e['radius'] or 0, 0.0):  # radius meaning INFERRED (Level.Radius); live measurement required
            return 'position'
        if weather_ok is not True:
            return 'weather'
        self.done.add(row)
        return 'logged'
