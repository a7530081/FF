"""Join Aetheryte rows (travel/aetherytes.json) with ENpc/EObj placement (npcs/<territory>.json). Reads repo data only; writes attunement-table.json.
Run from repo root: python -I -B -X utf8 data/original-client/e27-open-aetheryte/build_attunement_table.py [--check]"""
import json, glob, os, sys
ROOT = os.environ.get('REPO_ROOT') or os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..'))
def J(p): return json.load(open(os.path.join(ROOT, p), encoding='utf8'))
def build():
    ae = J('data/original-client/travel/aetherytes.json')
    place = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/original-client/npcs/*.json'))):
        j = json.load(open(f, encoding='utf8')); t = j.get('territory')
        for a in j.get('aetherytes') or []:
            place.setdefault(a['aetheryteId'], []).append(dict(territory=t, handlerId=a['handlerId'], instanceId=a['instanceId'], layer=a['layer'], position=a['position']))
    rows = []
    for r in ae['aetherytes']:
        p = place.get(r['aetheryteId'], [])
        rows.append(dict(aetheryteId=r['aetheryteId'], name=r['name'], kind=r['kind'], aethernetName=r['aethernetName'], territory=r['territory'],
            group=r['aethernetGroup'], invisible=r['invisible'], teleportListed=r['teleportListed'], arrival=r['arrival'] is not None,
            placement=p, attuneByTalk=bool(p) and (r['arrival'] is not None or r['kind'] == 'aethernet-shard'),
            handlerRule=('0x50000 + aetheryteId = %d' % (0x50000 + r['aetheryteId'])), handlerRuleMatches=all(x['handlerId'] == 0x50000 + r['aetheryteId'] for x in p)))
    gaps = [dict(aetheryteId=x['aetheryteId'], name=x['name'], kind=x['kind'], territory=x['territory'],
                 missing=[m for m, bad in (('placement', not x['placement']), ('arrival', not x['arrival'])) if bad]) for x in rows if not x['placement'] or not x['arrival']]
    return dict(schema='e27-open-aetheryte/1', status='DATA ONLY; engineering join of existing repo data; nothing run in the client',
        label='MEASURED (join of travel/aetherytes.json rows and npcs/*.json aetherytes[]); semantics of attune ordering OPEN',
        counts=dict(rows=len(rows), withPlacement=sum(1 for x in rows if x['placement']), teleportListed=sum(1 for x in rows if x['teleportListed']),
                    shards=sum(1 for x in rows if x['kind'] == 'aethernet-shard'), gaps=len(gaps)),
        rows=rows, gaps=gaps)
if __name__ == '__main__':
    t = build(); out = os.path.join(os.path.dirname(__file__), 'attunement-table.json')
    if '--check' in sys.argv:
        old = json.load(open(out, encoding='utf8')); sys.exit(0 if old == t else 'attunement-table.json is stale')
    json.dump(t, open(out, 'w', encoding='utf8', newline='\n'), ensure_ascii=False, indent=1); print(t['counts'])
