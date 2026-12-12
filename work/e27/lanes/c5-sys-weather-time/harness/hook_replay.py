# c5-sys-weather-time harness: inserts the two HOOKS.md lines into a SCRATCH copy of bridge_front.py (argv[1] = that copy's work/original-client-run dir),
# then calls BridgeConn.duty_enter_zone with the switch off and on. Never run it on the main tree.
import os, sys
d = sys.argv[1]; sys.path.insert(0, d)
p = os.path.join(d, 'bridge_front.py'); s = open(p, encoding='utf-8').read().splitlines(True)
a1 = 'import weather_front as wf\n'; a2 = "        weather = getattr(self.a, 'weather', None) or 1\n"
assert s.count(a1) == 1 and s.count(a2) == 1
i = s.index(a1); s.insert(i + 1, 'import e27_weather_time_duty as e27wt  # noqa: E402  (E27 c5-sys-weather-time: inert unless OF_E27_WEATHER_DUTY=1)\n')
i = s.index(a2); s.insert(i + 1, "        weather = e27wt.duty_weather(terr, weather, self.L)   # E27 c5-sys-weather-time: duty WeatherRate (OF_E27_WEATHER_DUTY=1 only)\n")
open(p, 'w', encoding='utf-8').write(''.join(s))
import bridge_front as bf
cls = next(v for v in vars(bf).values() if isinstance(v, type) and 'duty_enter_zone' in vars(v))
class Fake: pass
f = Fake(); f.a = type('A', (), {'weather': 2})(); logs = []; f.L = logs.append
for sw in ('0', '1'):
    os.environ['OF_E27_WEATHER_DUTY'] = sw
    m = cls.duty_enter_zone(f, {'territory': 1042, 'cfc': 11, 'x': 1, 'y': 2, 'z': 3})
    print(sw, cls.__name__, m['_initZone'][0x10], m['_duty'], logs[-1:] )
