"""Prepare 6B data only. Stage to a fresh private directory or verify an already copied tree."""
import argparse
from collections import Counter, defaultdict
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
BASE = Path('data/original-client/quests')
LANES = ROOT / 'work/e27/lanes'
SIZES = dict(hw=[35,35,34,34], sb=[41,41,40,40], shb=[40,39,39,39], ew=[39,39,39,38], dt=[42,42,41])
LABEL = dict(hw='heavensward', sb='stormblood', shb='shadowbringers', ew='endwalker', dt='dawntrail')
SEEDS = dict(hw=67116, sb=67982, shb=68815, ew=69893, dt=70396)
OWNERS = {67136:'hw-1',67886:'hw-4',67891:'hw-4',68498:'sb-4'}


def need(test, reason):
    if not test:
        raise ValueError(reason)


def read(p):
    return json.loads(p.read_text('utf-8-sig'))


def encode(obj):
    return (json.dumps(obj, ensure_ascii=False, indent=1, allow_nan=False) + '\n').encode('utf8')


def digest(b):
    return hashlib.sha256(b).hexdigest()


def source(lane):
    # Only decode JSON files newly added in this lane. Never execute or install a patch script.
    patch, = (LANES / ('xdef-' + lane)).glob('*.patch')
    raw = patch.read_bytes().replace(b'\r\n', b'\n')
    prefix = (BASE / ('e28-xdef-' + lane)).as_posix() + '/'
    result = {}
    for chunk in raw.decode('utf8').split('\ndiff --git '):
        m = re.search(r'^\+\+\+ b/(.+)$', chunk, re.M)
        if not m or m[1].endswith('.py'):
            continue
        name = m[1].removeprefix(prefix)
        need(m[1].startswith(prefix) and re.fullmatch(r'(register|(?:scenes/)?[0-9]{5})\.json', name), m[1])
        need('--- /dev/null\n' in chunk and name not in result, name)
        rows = chunk[m.end()+1:].splitlines()
        h = re.fullmatch(r'@@ -0,0 \+1(?:,(\d+))? @@.*', rows[0])
        need(h, name)
        n = int(h[1] or '1')
        need(len(rows) >= n+1 and all(r.startswith('+') for r in rows[1:n+1]), name)
        body = '\n'.join(r[1:] for r in rows[1:n+1])
        need(not re.search(r'(?i)[a-z]:[\\/](users|download)|/home/|nj4h96', body), name)
        result[name] = json.loads(body)
    return result, digest(raw)


def qid(row):
    return row.get('id', row.get('questId'))


def complete(obj):
    if 'definitionComplete' in obj:
        return obj['definitionComplete']
    if 'missing' in obj:
        return not obj['missing']
    return obj['definition']['complete']


def normalize(lane, docs, caps):
    reg = docs['register.json']
    # Preserve all source evidence. The older hw-2 schema lacks explicit register flags.
    for k in ('registered', 'enabled', 'live'):
        if lane == 'hw-2':
            reg.setdefault(k, False)
        need(reg.get(k) is False, (lane, k))
    if 'merge' in reg:
        reg['merge'] = ['Data only. Validate with work/codex/takeover3/xdef-audit/prepare.py --check. No runtime registration.']
    if 'rulesOnlyCapabilities' in reg:
        reg['rulesOnlyCapabilities'] = []
    if 'servedCapabilities' in reg:
        reg['servedCapabilities'] = sorted(caps)
    if lane.startswith('sb-'):
        sl = reg['slice']
        sl['sizes'] = SIZES['sb']
        sl.setdefault('knownProblems', {})['q68498'] = 'Position 123 is owned exclusively by xdef-sb-4.'
        if lane == 'sb-3':
            removed = docs.pop('68498.json')
            docs.pop('scenes/68498.json')
            need(complete(removed) and sl['ids'].pop() == 68498 and qid(reg['quests'].pop()) == 68498, lane)
            sl.update(lastPosition=122, nextSliceFirst=68498)
            reg['totals']['quests'] -= 1
            reg['totals']['definitionComplete'] -= 1
            for t in reg['territories']:
                t['quests'] = [q for q in t['quests'] if q != 68498]
            reg['territories'] = [t for t in reg['territories'] if t['quests']]
    for row in reg['quests']:
        d = docs[str(qid(row)) + '.json']
        if lane in ('shb-1', 'shb-2'):
            need(d['groups'] == ['msq:heavensward'], lane)
            d['groups'] = ['msq:shadowbringers']
        closed = sorted(set(d['capabilities']) - caps)
        for obj in (row, d, d.get('playGates', {})):
            if 'servedCapabilities' in obj:
                obj['servedCapabilities'] = sorted(caps)
            if 'closedCapabilities' in obj:
                obj['closedCapabilities'] = closed


def inspect_quest(d, row, scene, chain, exp, pos, caps):
    i = chain['id']
    need(qid(row) == d['questId'] == i, ('identity', i))
    for obj in (d, row):
        need(obj['name'] == chain['name'] and obj['level'] == chain['level'], ('name-level', i))
        need(obj.get('previous', obj.get('requirements', {}).get('previous')) == chain['prev'], ('prev', i))
        need(obj.get('position', obj.get('station', obj.get('chain', {}).get('position'))) == pos, ('position', i))
        need(sorted(obj['capabilities']) == sorted(d['capabilities']), ('caps', i))
        if 'closedCapabilities' in obj:
            need(obj['closedCapabilities'] == sorted(set(d['capabilities']) - caps), ('closed', i))
        for k in ('enabled','registered','live'):
            need(obj.get(k, False) is False and obj.get('e28', {}).get(k, False) is False, ('active', i))
    need(d.get('groups', ['msq:' + LABEL[exp]]) == ['msq:' + LABEL[exp]], ('groups', i))
    need(d.get('orderKey',d.get('chain', {}).get('orderKey')) == chain['orderKey'], ('order',i))
    for side, k in [('issuer','issuer'),('receiver','target')]:
        a = d[side]
        need(a.get('enpcBaseId', a.get('id')) == chain[k]['id'], (i,side))
    if 'definition' in d:
        definition = d['definition']
        need(definition['openCount'] == len(definition['open']) and definition['complete'] == (not definition['open']), ('open',i))
    if 'definitionComplete' in row:
        need(row['definitionComplete'] == complete(d), ('complete', i))
    script = read(ROOT / ('data/story/scenes/%s.json' % i))
    need(script['questId'] == i and script['nativeId'] == d['nativeId'], ('script',i))
    known = {v['scene'] for v in script['scenes']}
    if scene is None:
        need({int(k) for k in d['scenes']} == known, ('inline', i))
    else:
        need(scene['questId'] == i and scene['name'] == d['name'], ('map',i))
        for it in scene['interactions']:
            need(it.get('headScene') is None or it['headScene'] in known, ('head',i))
            need(all(x['scene'] in known for x in it.get('scenes', [])), ('interaction',i))
    return known


def territories(d):
    ts = d['territories']
    if isinstance(ts, dict):
        return sorted(set(ts['all']))
    return sorted({v['territoryType'] if isinstance(v,dict) else v for v in ts})


def check_duplicate(first, second):
    # build_msq.py emits the same target in both exports. Use the tracked MSQ record.
    quest = read(ROOT / 'data/story/msq/quests/68498.json')
    need(quest['id'] == first['questId'] == second['questId'] == 68498 and
         quest['nativeId'] == first['nativeId'] == second['nativeId'] and
         [p['id'] for p in quest['requirements']['previousQuests']] == [68089], '68498 MSQ identity')
    target = quest['target']
    for obj in (first, second):
        r = obj['receiver']
        need(complete(obj) and obj['name'] == first['name'] and obj['requirements']['previous'] == [68089], '68498')
        need(target['kind'] == r['kind'] == 'EObj' and r['enpcBaseId'] == target['id'] == 2009050, '68498 target')
        need(r['territoryId'] == target['placement']['territoryId'] == 635 and r['levelRow'] == target['placement']['levelId'] == 7074867, '68498 placement')
    need(any(e['eobjBaseId'] == 2009050 and e['instanceId'] == 7074867 for e in read(ROOT / 'data/original-client/npcs/635.json')['eobjs']), '68498 NPC table')
    need(read(ROOT / BASE / 'e27-x-sb-4/register.json')['slice']['ids'][0] == 68498, 'sb-4 owner')


def check_files(actual, expected):
    need(actual == expected, ('unexpected or missing files', sorted(actual ^ expected)[:3]))


def mutations(docs, reg, caps, index):
    from copy import deepcopy
    from operator import setitem
    row = reg['quests'][0]
    i = qid(row)
    file = str(i) + '.json'
    exp = reg['lane'].split('-')[-2]
    scene = docs['scenes/' + file]
    d = docs[file]
    pos = row['position']
    cases = [
        ('quest ID', lambda d,r,s: setitem(d, 'questId', 0)),
        ('level', lambda d,r,s: setitem(r, 'level', -1)),
        ('previous', lambda d,r,s: setitem(d['requirements'], 'previous', [-1])),
        ('order', lambda d,r,s: setitem(d['chain'], 'orderKey', -1)),
        ('group', lambda d,r,s: setitem(d, 'groups', ['msq:other'])),
        ('capability', lambda d,r,s: setitem(d, 'closedCapabilities', ['invalid'])),
        ('enable', lambda d,r,s: setitem(d, 'enabled', True)),
        ('register', lambda d,r,s: setitem(d['e28'], 'registered', True)),
        ('actor', lambda d,r,s: setitem(d['issuer'], 'enpcBaseId', -1)),
        ('open', lambda d,r,s: setitem(d['definition'], 'openCount', -1)),
        ('scene identity', lambda d,r,s: setitem(s, 'questId', -1)),
        ('scene mapping', lambda d,r,s: s['interactions'].append(dict(headScene=-1))),
    ]
    inspect_quest(d,row,scene,index[i],exp,pos,caps)
    for name, change in cases:
        args = deepcopy((d,row,scene))
        change(*args)
        try:
            inspect_quest(*args,index[i],exp,pos,caps)
        except ValueError:
            continue
        raise ValueError('mutation escaped: ' + name)
    for field in ('enabled','registered','live'):
        bad = deepcopy(reg)
        bad[field] = True
        try:
            normalize('dt-3', {'register.json': bad}, caps)
        except ValueError:
            continue
        raise ValueError('register mutation escaped: ' + field)
    try:
        check_files(set(docs) | {'extra.json'}, set(docs))
    except ValueError:
        print('OK 16 mutations rejected')
        return
    raise ValueError('surplus file accepted')


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--check', action='store_true', help='compare installed candidate JSON against a clean in-memory rebuild')
    parser.add_argument('--selftest', action='store_true')
    args = parser.parse_args()
    sys.path.insert(0, str(ROOT / 'tools/story'))
    from e27_defaults import snapshot
    caps, visible = snapshot(ROOT)
    need(len(caps) == 7, 'capabilities drift')
    chain = read(ROOT / 'data/story/msq/chain.json')
    index = {q['id']:q for q in chain['quests']}
    staged = {}  # only paths constructed below are ever written
    audit = dict(build=chain['installedBuild'], defaultOff=True, capabilities=sorted(caps), sources={}, counts={}, owners={}, quests=[])
    seen = set()
    duplicate = None
    for exp, sizes in SIZES.items():
        order = [q for q in chain['quests'] if q['expansion'] == index[SEEDS[exp]]['expansion']]
        need(len(order) == sum(sizes), exp)
        for part, count in enumerate(sizes, 1):
            lane = exp + '-' + str(part)
            folder = BASE / ('e28-xdef-' + lane)
            docs, sha = source(lane)
            audit['sources'][lane] = sha
            if lane == 'sb-3':
                duplicate = docs['68498.json']
            if lane == 'sb-4':
                check_duplicate(duplicate, docs['68498.json'])
            normalize(lane, docs, caps)
            reg = docs['register.json']
            expected = {'register.json'}
            start = sum(sizes[:part-1])
            slice_ids = [q['id'] for q in order[start:start+count]]
            need([qid(r) for r in reg['quests']] == slice_ids, ('slice', lane))
            need(reg['slice']['sizes'] == sizes, ('sizes', lane))
            if 'ids' in reg['slice']:
                need(reg['slice']['ids'] == slice_ids, ('slice ids', lane))
            totals = Counter()
            for pos, row in enumerate(reg['quests'], start+1):
                i = qid(row)
                need(i not in seen, ('duplicate',i))
                seen.add(i)
                if i in OWNERS:
                    need(OWNERS[i] == lane, ('owner',i))
                    audit['owners'][i] = lane
                file = str(i) + '.json'
                expected.add(file)
                d = docs[file]
                scene = None
                if lane != 'hw-3':
                    expected.add('scenes/' + file)
                    scene = docs['scenes/' + file]
                inspect_quest(d, row, scene, index[i], exp, pos, caps)
                totals['definitions'] += 1
                totals['complete'] += int(complete(d))
                ts = territories(d)
                audit['quests'].append(dict(id=i,lane=lane,position=pos,complete=complete(d),registered=False,
                    closedCapabilities=sorted(set(d['capabilities']) - caps), questBattleReview='quest-battle' in d['capabilities'],
                    unavailableDefault=sorted(set(ts)-visible), npcFileAbsent=[t for t in ts if not (ROOT/'data/original-client/npcs'/f'{t}.json').is_file()]))
            check_files(set(docs),expected)
            if 'totals' in reg:
                need(reg['totals']['quests'] == count and reg['totals']['definitionComplete'] == totals['complete'], ('totals', lane))
            audit['counts'][lane] = dict(totals)
            for filename, obj in docs.items():
                staged[folder / filename] = encode(obj)
            if args.check:
                check_files({p.relative_to(ROOT / folder).as_posix() for p in (ROOT / folder).rglob('*.json')}, expected)
    need(len(seen) == 737 and audit['owners'] == OWNERS and len(staged) == 1459, 'global coverage')
    need(sum(v['complete'] for v in audit['counts'].values()) == 126, 'definition completeness drift')
    if args.selftest:
        mutations(docs, reg, caps, index)
    if args.check:
        for p, b in staged.items():
            need((ROOT / p).read_bytes().replace(b'\r\n', b'\n') == b, ('content mismatch',p))
        print('OK installed candidates')
    else:
        out = Path(tempfile.mkdtemp(prefix='xdef-', dir=ROOT/'work/e27/suite/tmp'))
        for p,b in staged.items():
            dest = out / p
            dest.parent.mkdir(exist_ok=True, parents=True)
            with dest.open('xb') as f:
                f.write(b)
            need(dest.read_bytes() == b, ('readback',p))
        audit['files'] = {p.as_posix():digest(b) for p,b in staged.items()}
        (out/'audit.json').write_bytes(encode(audit))
        print(out)
    print('OK 737 definitions, 703 external scene maps, 34 inline, 126 definition-complete, 0 registered')


if __name__ == '__main__':
    main()
