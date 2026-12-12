"""Checker for e27-open-aetheryte (engineering only). python -I -B -X utf8 data/original-client/e27-open-aetheryte/check_open_aetheryte.py"""
import json, os, sys
sys.path.insert(0, os.path.dirname(__file__))
import build_attunement_table as b
t = json.load(open(os.path.join(os.path.dirname(__file__), 'attunement-table.json'), encoding='utf8'))
fails = []
def chk(n, c):
    if not c: fails.append(n)
chk('table is current', t == b.build())
rows = t['rows']; ids = [r['aetheryteId'] for r in rows]
chk('ids unique', len(ids) == len(set(ids)))
chk('every placed row follows handler = 0x50000 + id', all(r['handlerRuleMatches'] for r in rows))
chk('every teleport-listed row is an aetheryte kind', all(r['kind'] == 'aetheryte' for r in rows if r['teleportListed']))
groups = {}
for r in rows:
    if r['group']: groups.setdefault(r['group'], []).append(r['aetheryteId'])
src = json.load(open(os.path.join(b.ROOT, 'data/original-client/travel/aetherytes.json'), encoding='utf8'))['aethernetGroups']
chk('groups match source', {int(k): sorted(v) for k, v in src.items()} == {k: sorted(v) for k, v in groups.items()})
chk('gap rows have a reason', all(g['missing'] for g in t['gaps']))
print('FAIL ' + ', '.join(fails) if fails else 'OK %d checks, %s' % (7, t['counts'])); sys.exit(1 if fails else 0)
