"""E27 lane c5-sys-weather-time offline checker / replay (no sockets, no game, no timers).
Packets used: InitZone 916 (u8 weather @0x10, flags @0x12: 0x80 instanced, 0x200 forced weather) and WeatherChange 233 (8 B: u8 weather, u8 flags,
f32 seconds @4), both in docs/original-client-travel-packets.md. Run from the repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_weather_time_check.py"""
import json, os, struct, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import weather_front as wf            # noqa: E402
import e27_weather_time_duty as e27wt  # noqa: E402
import duty_flow as dfl               # noqa: E402

DATA = os.path.join(ROOT, 'data', 'original-client', 'e27-sys-weather-time', 'duty-weather.json')
DOC = os.path.join(ROOT, 'docs', 'original-client-travel-packets.md')
n = 0


def ok(cond, what):
    global n
    if not cond:
        raise SystemExit('FAIL ' + what)
    n += 1


def main():
    doc = open(DOC, encoding='utf-8').read()
    ok('| 233 | 8 | WeatherChange |' in doc and '| 916 | 112 | InitZone |' in doc and '0x200 forced weather' in doc, 'packet doc rows 233/916')
    ev = json.load(open(DATA, encoding='utf-8'))
    tbl = wf.table()
    ok(ev['sharedTableMismatches'] == [], 'sheet rebuild equals weather-rates.json for every CFC territory')
    ok(all(c['matchesSheet'] for c in ev['codexSampleRecheck']), 'Codex sample rows equal the sheet')

    # 1 switch off: every CFC territory keeps the caller's fallback (today's bytes)
    os.environ.pop(e27wt.SWITCH, None)
    ok(all(e27wt.duty_weather(r['territory'], 2) == 2 for r in ev['rows']), 'off = fallback for all rows')

    # 2 switch on: single-entry rows -> that weather; multi-entry rows -> fallback
    os.environ[e27wt.SWITCH] = '1'
    logs = []
    for r in ev['rows']:
        got = e27wt.duty_weather(r['territory'], 2, logs.append, tbl)
        if r['single']:
            ok(got == r['entries'][0][0], 'single row cfc %d' % r['cfc'])
            ok(e27wt.resolve(r['territory'], tbl)[1] == r['entries'][0][2], 'TC name cfc %d' % r['cfc'])
            for t in (0, 1399, 1400, 86399, 1765500000, 1765501399):    # clock-independent inside the instance
                ok(wf.weather_for(r['territory'], t, tbl)[0] == got, 'clock-independent cfc %d t %d' % (r['cfc'], t))
        else:
            ok(got == 2, 'multi row keeps fallback cfc %d' % r['cfc'])
    ok(len(logs) == len(ev['rows']), 'one log line per call')
    ok(e27wt.duty_weather(999999, 7, None, tbl) == 7, 'unknown territory = fallback')

    # 3 replay of the hooked duty_enter_zone lines -> instanced InitZone bytes (duty_flow.instance_init_zone, as bridge_front uses it)
    expect = {11: (1042, 15), 27: (1062, 16), 32: (1063, 17), 56: (1045, 26), 79: (377, 35), 4: (1036, 2)}
    rows = {r['cfc']: r for r in ev['rows']}

    class A:
        weather = 2
    for cfc, (terr, wid) in expect.items():
        ok(rows[cfc]['territory'] == terr, 'cfc %d territory' % cfc)
        weather = getattr(A, 'weather', None) or 1                 # bridge_front.duty_enter_zone line (HEAD)
        weather = e27wt.duty_weather(terr, weather, None)          # HOOKS.md F2
        p = dfl.instance_init_zone(terr, cfc, 1, (0.0, 0.0, 0.0), weather)
        ok(len(p) == 112 and p[0x10] == wid, 'InitZone weather byte cfc %d' % cfc)
        flags = struct.unpack_from('<H', p, 0x12)[0]
        ok(flags & 0x80 and not flags & 0x200, 'instanced, forced-weather flag not set cfc %d' % cfc)
        ok(struct.unpack_from('<HHH', p, 2) == (terr, 1, cfc), 'territory/instance/cfc cfc %d' % cfc)
    os.environ.pop(e27wt.SWITCH, None)
    p = dfl.instance_init_zone(1042, 11, 1, (0.0, 0.0, 0.0), e27wt.duty_weather(1042, 2))
    ok(p[0x10] == 2, 'off: InitZone byte unchanged (2)')

    # 4 field weather replay (Codex README claim, re-run here on weather_front itself): period edges and relog
    for terr in (128, 130, 132):
        for start in (0, 1400, 1400 * 1261071):
            ok(wf.period_start(start + 1399) == start and wf.period_start(start + 1400) == start + 1400, 'period edges %d' % terr)
            ok(wf.weather_for(terr, start, tbl) == wf.weather_for(terr, start + 1399, tbl), 'same weather inside a period %d' % terr)
            w = wf.weather_for(terr, start + 1400, tbl)[0]
            relog, _src = wf.zone_weather(terr, 2, start + 1400)       # relog InitZone byte in the new period
            ok(relog == w, 'relog InitZone = 233 weather %d' % terr)
            pk = wf.p_weather_change(w)
            ok(len(pk) == 8 and pk[0] == w and pk[1] == 0 and struct.unpack_from('<f', pk, 4)[0] == wf.TRANSITION_S, '233 bytes %d' % terr)

    # 5 verify the installed hook
    src = open(os.path.join(HERE, 'bridge_front.py'), encoding='utf-8').read().splitlines()
    ok(sum(1 for l in src if l == 'import weather_front as wf') == 1, 'anchor F1')
    ok(sum(1 for l in src if l == "        weather = getattr(self.a, 'weather', None) or 1") == 1, 'anchor F2')
    ok(src.count('import e27_weather_time_duty as e27wt') == 1, 'installed weather module')
    i = src.index("        weather = getattr(self.a, 'weather', None) or 1")
    ok(src[i+1].strip() == 'weather = e27wt.duty_weather(terr, weather, self.L)', 'installed weather hook')
    print('e27_weather_time_check: %d checks passed (%d CFC rows, %d single-entry)' % (n, len(ev['rows']), ev['counts']['single']))


if __name__ == '__main__':
    main()
