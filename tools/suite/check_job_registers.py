"""Verify the group 2 capability snapshots and registration boundary without loading a save."""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / 'data/original-client/quests'
LANES = {'class': 'ACN ARC CNJ GLA LNC MRD PGL THM',
         'job': 'BLM BRD DRG MNK PLD SCH SMN WAR WHM',
         'doh': 'ALC ARM BSM BTN CRP CUL FSH GSM LTW MIN WVR'}
CANDIDATES = {'FSH': {66670, 66643}, 'MIN': {65728, 66133}, 'WVR': {65725, 66070}}


def require(condition, label):
    if not condition:
        raise ValueError(label)


def read(path):
    return json.loads(path.read_bytes())


def capabilities():
    front = (ROOT / 'work/original-client-run/event_flow.py').read_text('utf8')
    cs = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf8')
    served = ast.literal_eval(re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]*\})', front, re.M)[1])
    rules = set(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=[^{]+\{([^}]+)\}', cs)[1]))
    require(served and served == rules, 'capabilities disagree')
    return served


def check_lane(job, doc, served):
    for field in ('servedCapabilities', 'servedCapabilitiesRulesSide', 'frontServedCapabilities', 'frontServed'):
        if field not in doc:
            continue
        value = doc[field]
        snapshots = [v for v in value.values() if isinstance(v, list)] if isinstance(value, dict) else [value]
        require(snapshots and all(sorted(v) == sorted(served) for v in snapshots), job + ' stale ' + field)
    if job == 'CRP':
        require(set(doc['front']['served']) == served, 'CRP capabilities')
    if job == 'BTN':
        require(doc['defaultOff'] and all(q['registerNow'] is False for q in doc['quests']), 'BTN enabled')
        return
    key = ('servable' if job in ('FSH', 'MIN') else 'registered' if job in ('LNC', 'CUL')
           else 'quests' if job in ('ACN', 'ARC', 'LTW', 'WHM') else 'playableAdds' if job == 'WAR' else 'register')
    ids = [q['questId'] if isinstance(q, dict) else q for q in doc[key]]
    require(sorted(ids) == sorted(CANDIDATES.get(job, set())), job + ' unexpected registration')
    require(not doc.get('enabled'), job + ' enabled')


def main():
    served = capabilities()
    playable = {q['questId'] for q in read(DATA / 'playable.json')['quests']}
    trial = {int(p.stem) for p in (DATA / 'trial').glob('*.json') if p.stem.isdigit()}
    require(not set.union(*CANDIDATES.values()).intersection(playable | trial), 'trade candidate leaked')
    count = 0
    for kind, jobs in LANES.items():
        for job in jobs.split():
            folder = DATA / f'e27-{kind}-{job}'
            check_lane(job, read(folder / 'register.json'), served)
            count += 1
    side = set()
    for region, expected in (('lanoscea', 39), ('north', 21), ('shroud', 24), ('thanalan', 40)):
        doc = read(DATA / ('e27-side-' + region) / 'register.json')
        require(doc['register'] == [] and not any(doc.get(k) for k in
                ('registered', 'enabled', 'quests', 'registerSceneFiles')), region + ' enabled')
        require(set(doc['servedCapabilities']) == served, region + ' capability drift')
        proposals = doc['proposedRegister']
        require(all(not q.get('registerNow') for q in proposals), region + ' immediate registration')
        ids = {q['questId'] for q in proposals}
        require(len(ids) == len(proposals) == expected, region + ' count or duplicate')
        require(not ids.intersection(playable | trial | side), region + ' proposal overlap')
        side.update(ids)
    print(f'PASS {len(side)} side proposals held, no duplicate or active ids')
    for q in read(DATA / 'quest-vars.json')['quests']:
        require(not re.search(r'/e27-(class|job|doh|gap-unlock|side)-', q.get('definitionSource') or '', re.I),
                f"held source for {q['questId']}")
    print(f'PASS {count} lane registers, {len(served)} shared capabilities, 6 isolated candidates')


if __name__ == '__main__':
    main()
