"""E27 open-aetheryte: join Aetheryte rows (data/original-client/travel/aetherytes.json) with ENpc/EObj placement (data/original-client/npcs/<territory>.json).

Engineering data only; nothing was run in the client. Reads repo data read-only; writes only the table file.
Usage (repo root):  python -I -B -X utf8 tools/e27_open_aetheryte/build_attunement_table.py [--out <file>] [--check]
Env REPO_ROOT overrides the repo that is read (default: the repo that contains this file).
"""
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.environ.get('REPO_ROOT') or os.path.abspath(os.path.join(HERE, '..', '..'))
DEFAULT_OUT = os.path.join(HERE, '..', '..', 'data', 'original-client', 'e27-open-aetheryte', 'attunement-table.json')


def J(p):
    with open(os.path.join(ROOT, p), encoding='utf8') as f:
        return json.load(f)


def build():
    ae = J('data/original-client/travel/aetherytes.json')
    place = {}
    for f in sorted(glob.glob(os.path.join(ROOT, 'data/original-client/npcs/*.json'))):
        with open(f, encoding='utf8') as fh:
            j = json.load(fh)
        t = j.get('territory')
        for a in j.get('aetherytes') or []:
            place.setdefault(a['aetheryteId'], []).append(dict(territory=t, handlerId=a['handlerId'], instanceId=a['instanceId'], layer=a['layer'],
                                                               position=a['position']))
    rows = []
    for r in ae['aetherytes']:
        p = place.get(r['aetheryteId'], [])
        rows.append(dict(aetheryteId=r['aetheryteId'], name=r['name'], kind=r['kind'], aethernetName=r['aethernetName'], territory=r['territory'],
                         group=r['aethernetGroup'], invisible=r['invisible'], teleportListed=r['teleportListed'], arrival=r['arrival'] is not None,
                         placement=p, attuneByTalk=bool(p) and (r['arrival'] is not None or r['kind'] == 'aethernet-shard'),
                         handlerRule=('0x50000 + aetheryteId = %d' % (0x50000 + r['aetheryteId'])),
                         handlerRuleMatches=all(x['handlerId'] == 0x50000 + r['aetheryteId'] for x in p)))
    gaps = [dict(aetheryteId=x['aetheryteId'], name=x['name'], kind=x['kind'], territory=x['territory'],
                 missing=[m for m, bad in (('placement', not x['placement']), ('arrival', not x['arrival'])) if bad])
            for x in rows if not x['placement'] or not x['arrival']]
    return dict(schema='e27-open-aetheryte/1', status='DATA ONLY; engineering join of existing repo data; nothing run in the client',
                label='MEASURED (join of travel/aetherytes.json rows and npcs/*.json aetherytes[]); semantics of attune ordering OPEN',
                counts=dict(rows=len(rows), withPlacement=sum(1 for x in rows if x['placement']), teleportListed=sum(1 for x in rows if x['teleportListed']),
                            shards=sum(1 for x in rows if x['kind'] == 'aethernet-shard'), gaps=len(gaps)),
                rows=rows, gaps=gaps)


def dump(obj, path):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, 'w', encoding='utf8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def main(argv):
    out = DEFAULT_OUT
    if '--out' in argv:
        out = argv[argv.index('--out') + 1]
    t = build()
    if '--check' in argv:
        with open(out, encoding='utf8') as f:
            old = json.load(f)
        return 0 if old == t else 'attunement-table.json is stale'
    dump(t, out)
    print(t['counts'])
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
