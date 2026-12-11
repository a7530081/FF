"""Port of the TC 7.3 client's GetWeatherForHour (MEASURED-STATIC 0xc85b50) + forecast helper. Reads weather_rates.json (same folder)."""
import json, sys, time, os
HERE = os.path.dirname(os.path.abspath(__file__))
RATES = json.load(open(os.path.join(HERE, 'weather_rates.json'), encoding='utf-8'))

def weather_value(unix_seconds):
    # client: ET seconds = server_ms*144/7/1000 (0xcca0a..0xcca49); ET hours = ET/3600; days = hours//24; h = hours%24
    et_hours = int(unix_seconds * 144 // 7) // 3600          # == unix//175
    days, h = divmod(et_hours, 24)
    inc = 8 if h < 8 else (16 if h < 16 else 0)
    base = (days * 100 + inc) & 0xFFFFFFFF
    s1 = ((base << 11) ^ base) & 0xFFFFFFFF
    s2 = ((s1 >> 8) ^ s1) & 0xFFFFFFFF
    return s2  # caller takes % sum(rates) (client: div r10d, r10 = sum of rates, normally 100)

def weather_for(territory, unix_seconds):
    t = RATES.get(str(territory))
    if not t or not t['entries']:
        return None
    total = t['entries'][-1][1]
    v = weather_value(unix_seconds) % total
    for wid, cum, name in t['entries']:
        if v < cum:
            return wid, name
    return None

def period_start(unix_seconds):
    return int(unix_seconds) - int(unix_seconds) % 1400

if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    now = time.time() if len(sys.argv) < 2 else float(sys.argv[1])
    for k in RATES:
        if k.startswith('_') or RATES[k] is None: continue
        print(k, weather_for(int(k), now), 'next change in', 1400 - int(now) % 1400, 's')
