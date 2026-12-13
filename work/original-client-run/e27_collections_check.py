"""Offline replay for e27_collections_rules (no client, no packets). Run: python -I -B -X utf8 work/original-client-run/e27_collections_check.py"""
import os, sys, json
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import e27_collections_rules as R

root = Path(__file__).resolve().parents[2]

def from_sheets(root, exd):
    # Physical column order in the TC EXH (see Adventure.yml; Adventure.Level selects the position).
    sys.path.insert(0, str(root / 'tools/job_audit'))
    from local_excel import read_sheet
    def rows(name, ids=None):
        return read_sheet(exd, name, None, row_ids=ids).rows

    adventure = rows('Adventure')
    levels = rows('Level', {a['Column3'] for a in adventure.values()})
    emotes = rows('Emote', {a['Column9'] for a in adventure.values()})
    places = rows('PlaceName', {a['Column5'] for a in adventure.values()})
    rebuilt, mismatches = [], {}
    for i, a in sorted(adventure.items()):
        level = levels[a['Column3']]
        if level['Column6'] != i:
            mismatches[i] = level['Column6']
        rebuilt.append(dict(row=i, name=a['Column0'], place=places[a['Column5']]['Column0'],
                            level_row=a['Column3'], pos=[round(level['Column%d' % k], 3) for k in range(3)],
                            radius=level['Column4'], territory=level['Column8'], emote=a['Column9'],
                            emote_name=emotes[a['Column9']]['Column0'], min_time=a['Column10'], max_time=a['Column11'],
                            min_level=a['Column4'], is_initial=a['Column13']))
    if mismatches:
        print('OPEN Level.Object reverse links: zero', list(mismatches.values()).count(0),
              'other rows', {k: v for k, v in mismatches.items() if v})
    return rebuilt

if not __debug__:
    raise SystemExit('Checks require Python assertions')
os.environ.pop('OF_COLLECTIONS', None)
t = R.load()
if '--rebuild' in sys.argv:
    exd = Path(os.environ.get('TC_EXD') or os.environ.get('E27_EXD') or
               Path(os.environ.get('E27_TC') or root.parent / 'FINAL FANTASY XIV TC') / '\u7d20\u6750\u63d0\u53d6/named_tables/exd')
    if not exd.is_dir():
        raise SystemExit('OPEN: --rebuild requires TC_EXD')
    assert from_sheets(root, exd) == json.loads(R.DATA.read_text(encoding='utf8'))['rows'], 'TC rebuild mismatch'
    print('Adventure, Level, Emote and PlaceName rebuild: 340 rows')

assert len(t) == 340 and all(r['pos'] and r['emote_name'] and r['territory'] for r in t.values())
assert sum(1 for r in t.values() if r['min_time'] > r['max_time']) == 21
try:
    R.SightLog(t).try_log(2162689, 129, t[2162689]['pos'], 22, 1800, 20, True); raise SystemExit('FAIL: off switch')
except PermissionError:
    pass
for flag in ('0', 'true', ' 1', '2'):
    os.environ['OF_COLLECTIONS'] = flag
    assert not R.on()
os.environ['OF_COLLECTIONS'] = '1'
e = t[2162689]; assert e['name'] == '阿斯塔利西亞號海盜船' and e['emote'] == 22 and e['level_row'] == 4876859
for hh, want in [(1759, 'time'), (1800, 'logged'), (2359, 'logged'), (0, 'logged'), (459, 'logged'), (500, 'time')]:
    got = R.SightLog(t).try_log(2162689, 129, e['pos'], 22, hh, 90, True); assert got == want, (hh, got)
s = R.SightLog(t)
for invalid in ([], e['pos'][:2], [float('nan'), 0, 0], None):
    assert s.try_log(2162689, 129, invalid, 22, 1800, 90, True) == 'position'
assert s.try_log(2162689, 129, e['pos'], 22, 1800, 90, 'false') == 'weather'
assert s.try_log(2162689, 129, e['pos'], 1, 1800, 90, True) == 'emote'
assert s.try_log(2162689, 130, e['pos'], 22, 1800, 90, True) == 'territory'
assert s.try_log(2162689, 129, [0, 0, 0], 22, 1800, 90, True) == 'position'
assert s.try_log(2162689, 129, e['pos'], 22, 1800, 90, False) == 'weather'
assert s.try_log(2162689, 129, e['pos'], 22, 1800, 90, True) == 'logged' and s.try_log(2162689, 129, e['pos'], 22, 1800, 90, True) == 'already'
assert s.try_log(1, 129, e['pos'], 22, 1800, 90, True) == 'unknown-row'
try: R.in_window(2360, 0, 1); raise SystemExit('FAIL clock')
except ValueError: pass
# orchestrion: coverage by the store lane's data, not re-implemented here
u = json.loads((root / 'data/original-client/store/unlock-items.json').read_text(encoding='utf8'))
orch = {k: v for k, v in u['items'].items() if isinstance(v, dict) and v.get('kind') == 'orchestrion'}
assert len(orch) > 0, 'store lane data has no orchestrion rolls'
if '36374' in orch:  # spot value from the store lane at the time of writing (item 36374 -> orchestrion row 502, ACS 919)
    assert orch['36374']['row'] == 502 and orch['36374']['acs'] == 919 and orch['36374']['args'] == [502, 1, 36374]
print('PASS e27_collections: 340 sightseeing rows (21 overnight), gates, switch; %d orchestrion rolls covered by store data' % len(orch))
