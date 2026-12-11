# E19 world task 1: per-territory weather for the original-client front (InitZone weather byte + WeatherChange 233 at every period boundary).
#
# Evidence (work/e19/re-world/findings.json "weather", tags as there):
#   MEASURED-STATIC  InitZone 916 u8 weather @0x10 (0x820157) -> WeatherManager 0xc85260; WeatherChange 233 (8 B, handler 0xa84ed0 -> 0xc85610):
#                    u8 weather @0, u8 flags @1 (bit0 clears forced weather), f32 transition seconds @4 (travel_packets.p_weather_change).
#   MEASURED-STATIC  the client's own forecast 0xc85b50 (GetWeatherForHour) = the community algorithm below; the client only uses it for its forecast
#                    UI, so the SERVER picks the weather and must send it (InitZone at zone-in, 233 at each 1400 s boundary).
#   local TC sheets  TerritoryType.WeatherRate (u8 @+0x32, source column 12), WeatherRate (8 x {i32 Weather, u8 Rate}), Weather name column 0;
#                    copied with provenance into data/original-client/weather/weather-rates.json by `python -B weather_front.py --build`.
#   Eorzea time: the IPC header u32 @+0xc is the client's clock base (zone receive loop 0x1bcbdde, MEASURED-STATIC); lobby_b.build_ipc writes
#                int(time.time()) there for every zone IPC, so client ET = unix*144/7 and both sides compute the same period (checked by
#                test_weather_front.py; one in-game clock reading against unix/175 is still the open live check).
#   implementation_choice: transition 20.0 s (travel_packets.p_weather_change default; the retail value is not measured), flags 0.
# Default ON; OF_WEATHER=0 restores the old fixed `--weather` byte (2) and no 233 timer. A territory missing from the table keeps `--weather`.
import json, os, struct, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
DATA = os.path.join(ROOT, 'data', 'original-client', 'weather', 'weather-rates.json')
PERIOD_S = 1400                 # 8 Eorzean hours = 8 * 175 s (MEASURED-STATIC algorithm; REF community)
TRANSITION_S = 20.0             # implementation_choice (see header)
OP_WEATHER_CHANGE = 233

clock = time.time               # injectable for tests


def on():
    return os.environ.get('OF_WEATHER', '1') != '0'


_table = None


def table(path=None):
    global _table
    if path is not None:
        with open(path, encoding='utf-8') as f:
            return json.load(f)
    if _table is None:
        with open(DATA, encoding='utf-8') as f:
            _table = json.load(f)
    return _table


def weather_value(unix_seconds):
    """Port of 0xc85b50: ET hours = unix*144/7/3600 (= unix // 175); days, hour; inc 8/16/0; xorshift; caller takes % sum(rates)."""
    et_hours = int(unix_seconds * 144 // 7) // 3600
    days, h = divmod(et_hours, 24)
    inc = 8 if h < 8 else (16 if h < 16 else 0)
    base = (days * 100 + inc) & 0xFFFFFFFF
    s1 = ((base << 11) ^ base) & 0xFFFFFFFF
    s2 = ((s1 >> 8) ^ s1) & 0xFFFFFFFF
    return s2


def weather_for(territory, unix_seconds, tbl=None):
    """(weather id, TC Weather name) for a territory at a time, or None when the territory has no WeatherRate entry in the table."""
    t = (tbl or table()).get('territories', {}).get(str(int(territory)))
    if not t or not t.get('entries'):
        return None
    total = t['entries'][-1][1]
    if total <= 0:
        return None
    v = weather_value(unix_seconds) % total
    for wid, cum, name in t['entries']:
        if v < cum:
            return wid, name
    return None


def period_start(unix_seconds):
    return int(unix_seconds) - int(unix_seconds) % PERIOD_S


def next_boundary(unix_seconds):
    return period_start(unix_seconds) + PERIOD_S


def zone_weather(territory, fallback, unix_seconds=None):
    """The InitZone weather byte: (weather id, source label). OF_WEATHER=0 or no table entry -> the fallback (zone_c --weather)."""
    if not on():
        return fallback, 'fixed --weather (OF_WEATHER=0)'
    try:
        w = weather_for(territory, clock() if unix_seconds is None else unix_seconds)
    except (OSError, ValueError, KeyError):
        w = None
    if w is None:
        return fallback, 'fixed --weather (territory %s has no WeatherRate in the table)' % territory
    return w[0], 'WeatherRate %s (%s)' % (w[0], w[1])


def p_weather_change(weather, seconds=TRANSITION_S, clear_forced=False):
    """233, 8 B (same bytes as travel_packets.p_weather_change)."""
    return struct.pack('<BBxxf', weather & 0xFF, 1 if clear_forced else 0, seconds)


class Timer:
    """One daemon threading.Timer per connection, re-armed at every period boundary; generation token so a cancelled timer never fires into a new zone."""

    def __init__(self, fire, log=print, margin=1.0):
        self.fire, self.log, self.margin = fire, log, margin
        self.gen = 0; self.t = None; self.lock = threading.Lock()

    def arm(self, why=''):
        with self.lock:
            self.gen += 1
            if self.t is not None:
                self.t.cancel()
            now = clock()
            delay = max(0.5, next_boundary(now) - now + self.margin)      # a little after the boundary so both sides are in the new period
            t = threading.Timer(delay, self._run, args=(self.gen,)); t.daemon = True
            self.t = t; t.start()
            return delay

    def cancel(self):
        with self.lock:
            self.gen += 1
            if self.t is not None:
                self.t.cancel(); self.t = None

    def _run(self, gen):
        with self.lock:
            if gen != self.gen:
                return
            self.t = None
        try:
            again = self.fire()
        except Exception as e:      # a weather send must never kill the connection thread
            self.log('WEATHER timer error %r' % e); again = True
        if again:
            with self.lock:
                if gen != self.gen:
                    return
            self.arm('next period')


# ------------------------------------------------------------------ data build (TC sheets -> data/original-client/weather/weather-rates.json)
def build(out=DATA):
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'job_audit'))
    from pathlib import Path
    from local_excel import read_sheet, fingerprint
    exd = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
    tt = read_sheet(exd, 'TerritoryType', None)
    col = {c['sourceColumn']: c['name'] for c in tt.columns}
    wr = read_sheet(exd, 'WeatherRate', None)
    wcol = {c['sourceColumn']: c['name'] for c in wr.columns}
    we = read_sheet(exd, 'Weather', None)

    def text(row, name):
        raw = row.get(name + 'RawHex')
        return bytes.fromhex(raw).decode('utf-8', 'replace') if raw is not None else row.get(name)

    def wname(i):
        r = we.rows.get(i)
        return bytes.fromhex(r['Column0RawHex']).decode('utf-8', 'replace') if r and r.get('Column0RawHex') is not None else None   # as build_weather.py

    terr = {}
    for tid, r in sorted(tt.rows.items()):
        rate = r[col[12]]
        if rate is None or rate not in wr.rows:          # WeatherRate row 0 (晴朗 100) is a real row: kept, as the e19 table has it for 182
            continue
        row = wr.rows[rate]; cum = 0; ent = []
        for k in range(8):
            w, p = row[wcol[2 * k]], row[wcol[2 * k + 1]]
            if p == 0:
                continue
            cum += p
            ent.append([w, cum, wname(w)])
        if ent:
            terr[str(tid)] = {'name': text(r, col[0]), 'weatherRate': rate, 'entries': ent}
    doc = {'schema': 'original-client weather v1',
           'source': {'TerritoryType': tt.sources, 'WeatherRate': wr.sources, 'Weather': we.sources,
                      'columns': 'TerritoryType source column 12 = WeatherRate (u8 @+0x32, MEASURED-STATIC 0xc85b50 reads it); WeatherRate even source columns = '
                                 'Weather (i32), odd = Rate (u8); Weather column 0 = TC name',
                      'origin': 'same build as work/e19/re-world/build_weather.py (19 territories there), extended to every TerritoryType row with a WeatherRate',
                      'builder': 'work/original-client-run/weather_front.py --build'},
           'algorithm': 'value = weather_front.weather_value(unix) % total; first entry with value < cumulative (client 0xc85b50, MEASURED-STATIC); '
                        'periods of 1400 s (8 ET hours)',
           'territories': terr}
    with open(out, 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=0)
    return len(terr)


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    if '--build' in sys.argv:
        print('weather table: %d territories -> %s' % (build(), DATA))
    else:
        now = clock() if len(sys.argv) < 2 else float(sys.argv[1])
        for k in ('128', '129', '130', '131', '132', '133', '140', '141', '145', '146', '147', '148', '152', '153', '154', '155', '156', '180'):
            print(k, weather_for(int(k), now), 'next change in', next_boundary(now) - int(now), 's')
