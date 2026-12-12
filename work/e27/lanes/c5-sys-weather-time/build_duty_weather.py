"""c5-sys-weather-time builder: ContentFinderCondition -> TerritoryType.WeatherRate -> WeatherRate -> Weather name, read from the installed TC sheets.
Writes the evidence table data/original-client/e27-sys-weather-time/duty-weather.json into the directory given as argv[1] (a scratch copy root).
Also re-checks Codex's solo-round1/weather/sample.json rows against the sheet and the shared table data/original-client/weather/weather-rates.json.
Run: python -I -B -X utf8 build_duty_weather.py <out-root>   (reads the main tree read-only; writes only under <out-root>)."""
import json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet  # noqa: E402

EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')


def txt(row, name):
    raw = row.get(name + 'RawHex')
    return bytes.fromhex(raw).decode('utf-8', 'replace') if raw is not None else row.get(name)


def main(out_root):
    cfc = read_sheet(EXD, 'ContentFinderCondition', None)
    tt = read_sheet(EXD, 'TerritoryType', None)
    wr = read_sheet(EXD, 'WeatherRate', None)
    we = read_sheet(EXD, 'Weather', None)
    ccol = {c['sourceColumn']: c['name'] for c in cfc.columns}
    tcol = {c['sourceColumn']: c['name'] for c in tt.columns}
    wcol = {c['sourceColumn']: c['name'] for c in wr.columns}
    shared = json.loads((ROOT / 'data/original-client/weather/weather-rates.json').read_text('utf-8'))['territories']
    rows, mism = [], []
    for cid, r in sorted(cfc.rows.items()):
        terr = r[ccol[1]]
        code = txt(r, ccol[0])
        name = txt(r, ccol[43]) or ''
        if not terr or terr not in tt.rows or not code:
            continue
        t = tt.rows[terr]
        rate = t[tcol[12]]
        if rate is None or rate not in wr.rows:
            continue
        ent = []
        for k in range(8):
            w, p = wr.rows[rate][wcol[2 * k]], wr.rows[rate][wcol[2 * k + 1]]
            if p:
                ent.append([w, p, txt(we.rows[w], we.columns[0]['name']) if w in we.rows else None])
        s = shared.get(str(terr))
        if s is None or [e[0] for e in s['entries']] != [e[0] for e in ent] or s['weatherRate'] != rate:
            mism.append(cid)
        rows.append({'cfc': cid, 'cfcShortCode': code, 'cfcName': name, 'territory': terr, 'territoryName': txt(t, tcol[0]), 'weatherRate': rate,
                     'entries': ent, 'single': len(ent) == 1})
    # Codex sample re-check (WeatherRate rows 1..3)
    sample = json.loads((ROOT / 'work/codex/systems/solo-round1/weather/sample.json').read_text('utf-8'))
    codex = []
    for ex in sample['examples']:
        row = wr.rows[ex['id']]
        ok = all(row[wcol[2 * k]] == ex['Weather[%d]' % k] and row[wcol[2 * k + 1]] == ex['Rate[%d]' % k] for k in range(8))
        codex.append({'weatherRate': ex['id'], 'matchesSheet': ok})
    doc = {'schema': 'e27 c5-sys-weather-time duty weather v1',
           'status': 'engineering data; sheet rows MEASURED; that retail sends this weather in the instance InitZone is INFERRED; nothing verified in the client',
           'source': {'ContentFinderCondition': cfc.sources, 'TerritoryType': tt.sources, 'WeatherRate': wr.sources, 'Weather': we.sources,
                      'columns': 'CFC source column 0 = cfcShortCode (internal code), 1 = TerritoryType, 43 = cfcName (TC display name, may be empty); TerritoryType source column 12 = WeatherRate; WeatherRate even = Weather, odd = Rate; Weather column 0 = TC name',
                      'builder': 'work/e27/lanes/c5-sys-weather-time/build_duty_weather.py'},
           'sharedTableMismatches': mism,
           'codexSampleRecheck': codex,
           'counts': {'cfcRows': len(rows), 'single': sum(r['single'] for r in rows), 'multi': sum(not r['single'] for r in rows)},
           'rows': rows}
    out = Path(out_root) / 'data/original-client/e27-sys-weather-time/duty-weather.json'
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes((json.dumps(doc, ensure_ascii=False, indent=0) + '\n').encode('utf-8'))  # LF, trailing newline
    print('rows', doc['counts'], 'shared mismatches', len(mism), 'codex', codex, '->', out)


if __name__ == '__main__':
    main(sys.argv[1])
