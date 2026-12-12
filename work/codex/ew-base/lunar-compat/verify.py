"""Static compatibility generator. No build, patch application or registration."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
KEEP = 'ew-base/object-routes/lunarobject.patch'
OLD = 'ew-base/two-objects/lunarobject.patch'
OTHER = 'dt-base/six-returns/dawntrail.patch'
NEW = 'ew-base/lunar-compat/lunarpair.patch'
MAP = {
    'LunarObjectJourney': 'LunarPairJourney',
    'LunarObjectStep': 'LunarPairStep',
    'LunarObjectPath': 'LunarPairPath',
    'LunarObjectObservation': 'LunarPairObservation',
    'LunarObject': 'LunarPair',
    'ResolvedCast': 'LunarPairResolvedCast',
    'ObjectEvent': 'LunarPairObjectEvent',
    'lunarobjectHost': 'lunarPairHost',
    'castEvidence': 'lunarPairCastEvidence',
    'eventSource': 'lunarPairEventSource',
    'AttachLunarObject': 'AttachLunarPair',
    'LunarObjectVisit': 'LunarPairVisit',
    'AttachCastEvidence': 'AttachLunarPairCastEvidence',
    'AttachObjectEvent': 'AttachLunarPairObjectEvent',
}
TOKEN = re.compile(r'\b[A-Za-z_]\w*\b')
STRING = re.compile(r'"(?:[^"\\]|\\.)*"')


def check(ok, why):
    if not ok:
        raise ValueError(why)


def rename(text, names=MAP):
    return TOKEN.sub(lambda m: names.get(m[0], m[0]), text)


def read(name):
    return (ROOT / name).read_text(encoding='utf-8-sig')


def describe(text, stem):
    lines = text.splitlines()
    dest = 'src/Reimagined.Runs/' + stem + '.cs'
    check(lines[:5] == [f'diff --git a/{dest} b/{dest}', 'new file mode 100644',
                         '--- /dev/null', '+++ b/' + dest,
                         f'@@ -0,0 +1,{len(lines)-5} @@'], dest)
    check(all(s.startswith('+') for s in lines[5:]), 'not a file addition')
    body = '\n'.join(s[1:] for s in lines[5:])
    rows = re.findall(r'(?m)^ +(\d+)\s*=>\s*new\(\1,.*$', body)
    records = [' '.join(m.split()) for m in re.findall(r'public sealed record [^;]+;', body)]
    return dict(file=dest, sha256_lf=sha256(text.encode()).hexdigest(),
                ids=list(map(int, rows)), records=records,
                methods=[s.strip().split('=>')[0] for s in body.splitlines()
                         if s.startswith(('    public void ', '    public QuestOutcome '))])


def collect():
    keep, old, other = map(read, (KEEP, OLD, OTHER))
    new = rename(old)
    check(rename(new, {v:k for k,v in MAP.items()}) == old, 'lossy rename')
    check(STRING.findall(old) == STRING.findall(new), 'changed literals')
    symbols = set(TOKEN.findall(new))
    check(not symbols.intersection(MAP) and set(MAP.values()) <= symbols, 'incomplete mapping')
    conflicts = {}
    for name, src in [(KEEP, keep), (OTHER, other)]:
        words = set(TOKEN.findall(src))
        conflicts[name] = sorted(words.intersection(MAP))
        check(not words.intersection(MAP.values()), 'symbol conflict: ' + name)
    desc = {KEEP:describe(keep, 'LunarObjectJourney'), OLD:describe(old, 'LunarObjectJourney'),
            NEW:describe(new, 'LunarPairJourney')}
    deps = []
    for name, ids in [(KEEP,[69895,69944,69955,69993,70277]), (OLD,[70129,70211])]:
        folder = Path(name).parent
        manifest = json.loads(read(folder/'verified.json'))
        check(manifest['registered'] is False and manifest['live'] is False, 'registration')
        check(desc[name]['ids'] == ids == [p['Id'] for p in manifest['plans']], name)
        check(manifest['patches'][-1] == name, 'patch order')
        deps.append(manifest['patches'][:-1])
        template = read(folder/'LunarObjectJourney.cs.in').strip()
        body = '\n'.join(s[1:] for s in read(name).splitlines()[5:]).strip()
        before, after = template.split('__ROWS__')
        check(body.startswith(before) and body.endswith(after), 'template mismatch: ' + name)
    check(deps[0] == deps[1], 'different dependencies')
    check(desc[NEW]['ids'] == desc[OLD]['ids'], 'changed quests')
    for field in ('records','methods'):
        check(list(map(rename, desc[OLD][field])) == desc[NEW][field], field)
    report = dict(registered=False, live=False, static_only=True, patches=deps[0]+[KEEP,NEW],
                  original_conflicts=conflicts, mapping=MAP, contracts=desc)
    return {'lunarpair.patch':new, 'contracts.json':json.dumps(report, indent=2)+'\n'}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--generate', action='store_true')
    args = parser.parse_args()
    for name, data in collect().items():
        path = HERE / name
        check(path.resolve() == path and (not path.exists() or path.stat().st_nlink == 1), name)
        if args.generate:
            path.write_bytes(data.encode('utf-8'))
        check(read(path) == data, 'out of date: ' + name)
    print('STATIC OK: LunarObject + LunarPair, DawnTrail names isolated')
