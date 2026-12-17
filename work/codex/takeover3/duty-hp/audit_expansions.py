"""Read-only expansion proposal audit. No patch application or client execution."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[4]
DATA = ROOT / 'data/original-client'
TAGS = ('hw', 'sb', 'shb', 'ew', 'dt')


def read(path):
    return json.loads(path.read_bytes())


def proposals(tag, folder):
    """Read only complete new-file hunks referenced by the plan. Reject partial edits."""
    plan = (folder / 'apply-order.md').read_text(encoding='utf-8-sig')
    prefix = f'data/original-client/proposals/{tag}-duties/duties/'
    seen = set()
    for rel in re.findall(r'\]\(([^()\n]+\.patch)\)', plan):
        path = (folder / rel).resolve()
        if not path.is_relative_to(folder.resolve()):
            raise ValueError(f'outside plan: {rel}')
        for block in re.split('(?m)^diff --git ', path.read_text(encoding='utf-8-sig')):
            if not block.startswith('a/' + prefix):
                continue
            lines = block.splitlines()
            match = re.fullmatch(r'a/(\S+) b/\1', lines[0])
            if not match or '--- /dev/null' not in lines:
                raise ValueError(f'expected a new file: {rel}')
            file = match[1]
            header = lines.index('+++ b/' + file) + 1
            body = lines[header + 1:]
            if lines[header] != f'@@ -0,0 +1,{len(body)} @@' or not all(x.startswith('+') for x in body):
                raise ValueError(f'incomplete hunk: {file}')
            doc = json.loads('\n'.join(x[1:] for x in body))
            cfc = doc['duty']['cfc']
            if cfc in seen or file != prefix + f'cfc-{cfc}.json':
                raise ValueError(f'duplicate or inconsistent duty: {file}')
            seen.add(cfc)
            yield rel, doc
    if not seen:
        raise ValueError(f'empty plan: {tag}')


def describe(doc, ref, skills, indexed, spawns):
    duty = doc['duty']
    cfc, zone, players = duty['cfc'], duty['territoryType'], duty['totalPlayers']
    if not all(type(i) is int and i > 0 for i in (cfc, zone, players)) or not duty['bg']:
        raise ValueError(f'missing duty identity {cfc}')
    observations = doc['observedOnlyNames']
    pairs = {(o['bnpcNameId'], o['bnpcBase']) for o in observations}
    matches = sorted(n for n in {n for n, _ in pairs} if str(n) in skills)
    usable = sorted([n, b] for n, b in pairs if any(
        not a['isAuto'] and (not a.get('bases') or b in a['bases'])
        for a in skills.get(str(n), {}).get('actions', [])))
    boss = None
    if ref is not None:
        if (ref['cfc'], ref['territoryType'], ref['party']['total']) != (cfc, zone, players):
            raise ValueError(f'conflicting e27 reference {cfc}')
        body = ref['boss']['finalBody']
        name, base = body['bnpcNameId'], body['bnpcBase']
        boss = dict(nameId=name, baseId=base, verdict=ref['boss']['nameVerdict'],
                    pairObserved=(name, base) in pairs,
                    alternateBases=sorted(b for n, b in pairs if n == name and b != base))
    return dict(cfc=cfc, name=duty['tcName'], kind=duty['dutyClass'], players=players,
                territory=zone, bg=duty['bg'], inDefaultIndex=cfc in indexed,
                spawnFile=(spawns / f'{zone}.json').is_file(),
                layoutHpFile=(spawns / f'{zone}.hp.json').is_file(),
                groups=len(doc['monsterGroups']), mechanics=doc['counts']['bossMechanics'],
                observations=len(observations), skillNameIds=matches, nonAutoPairs=usable,
                finalCandidate=boss)


def summarize(rows):
    bosses = [x['finalCandidate'] for x in rows if x['finalCandidate']]
    return dict(duties=len(rows), types=Counter(x['kind'] for x in rows),
                partySizes=Counter(x['players'] for x in rows),
                zones=len({x['territory'] for x in rows}),
                indexed=sum(x['inDefaultIndex'] for x in rows),
                missingSpawns=sum(not x['spawnFile'] for x in rows),
                layoutHpFiles=sum(x['layoutHpFile'] for x in rows),
                groups=sum(x['groups'] for x in rows), mechanics=sum(x['mechanics'] for x in rows),
                observationRows=sum(x['observations'] for x in rows),
                skillNames=len({n for x in rows for n in x['skillNameIds']}),
                nonAutoPairs=len({tuple(p) for x in rows for p in x['nonAutoPairs']}),
                finalCandidates=len(bosses), observedFinalPairs=sum(x['pairObserved'] for x in bosses))


def audit():
    skills = read(DATA / 'monster-skills.json')['mobs']
    indexed = {d['cfc'] for d in read(DATA / 'duties/index.json')['duties']}
    rows = []
    for tag in TAGS:
        for patch, doc in proposals(tag, ROOT / f'work/codex/{tag}-base'):
            ref = DATA / f"duties/e27-{tag}/cfc-{doc['duty']['cfc']}.json"
            row = describe(doc, read(ref) if ref.is_file() else None, skills, indexed,
                           DATA / 'spawns/encounters')
            rows.append(dict(tag=tag, patch=patch, **row))
    return dict(summary={t: summarize([x for x in rows if x['tag'] == t]) for t in TAGS},
                total=summarize(rows), skillTableNames=len(skills), rows=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--json', action='store_true', help='include per-duty evidence')
    args = parser.parse_args()
    result = audit()
    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return
    print('tag   duties dungeon/trial partySizes zones missingSpawns hpFiles skillNames bossPairs/candidates indexed')
    for tag, s in [*result['summary'].items(), ('all', result['total'])]:
        party = ','.join(f'{k}p:{v}' for k, v in sorted(s['partySizes'].items()))
        print(tag, s['duties'], f"{s['types']['dungeon']}/{s['types']['trial']}", party,
              s['zones'], s['missingSpawns'], s['layoutHpFiles'], s['skillNames'],
              f"{s['observedFinalPairs']}/{s['finalCandidates']}", s['indexed'])
    print('Static only. Observation pairs do not establish a spawn, HP, skill use or a clear.')


if __name__ == '__main__':
    main()
