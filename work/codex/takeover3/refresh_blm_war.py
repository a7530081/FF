"""Recompute capability metadata only. Never change playable quests or battle bindings."""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[3]
DIR = ROOT / 'data/original-client/quests'


def capabilities():
    source = (ROOT / 'work/original-client-run/event_flow.py').read_text('utf-8')
    py = ast.literal_eval(re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*(\{[^}]+\})', source, re.M)[1])
    rules = (ROOT / 'src/Reimagined.Runs/ClientQuests.cs').read_text('utf-8')
    cs = set(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=[^{]+\{([^}]+)\}', rules)[1]))
    if not cs or py != cs:
        raise ValueError('capability declarations disagree')
    return cs


def refresh():
    caps = capabilities()
    changes = {}

    def load(path):
        changes[path] = json.loads(path.read_bytes())
        return changes[path]

    blm = DIR / 'e27-job-BLM'
    register = load(blm / 'register.json')
    if register['register']:
        raise ValueError('BLM registration changed')
    for row in register['closed']:
        doc = load(blm / f"{row['questId']}.json")
        audit = doc['e27']
        audit['frontServedCapabilities'] = sorted(caps)
        row['unservedCapabilities'] = audit['unservedCapabilities'] = sorted(set(doc['capabilities']) - caps)
        for b in audit['blockers']:
            if b['code'] == 'capability' and 'quest-battle' in caps:
                b['detail'] = b['detail'].replace(', quest-battle', '')
    war = DIR / 'e27-job-WAR'
    inv = load(war / 'inventory.json')
    reg = load(war / 'register.json')
    if reg['enabled'] or reg['playableAdds']:
        raise ValueError('WAR registration changed')
    inv['servedCapabilities'] = sorted(caps)
    waiting = {}
    for row in inv['quests']:
        qid = row['questId']
        doc = load(war / f'{qid}.json')
        audit = doc['e27JobWar']
        needed = set(doc['capabilities'])
        audit['capabilitiesServedNow'] = sorted(needed & caps)
        row['capabilitiesMissing'] = audit['capabilitiesMissing'] = sorted(needed - caps)
        blockers = [b for b in audit['blockers'] if b['kind'] != 'capability']
        if not blockers:
            raise ValueError(f'{qid}: review before removing last blocker')
        for c in sorted(needed - caps, reverse=True):
            waiting.setdefault(c, []).append(qid)
            blockers.insert(0, dict(kind='capability', id='cap:' + c,
                                    text=f'capability {c} absent from both capability lists',
                                    label='MEASURED ClientQuests.cs and event_flow.py'))
        audit['blockers'] = blockers
        row['blockerKinds'] = sorted({b['id'] for b in blockers})
        row['blockerCount'] = len(blockers)
    reg['waitingForCapability'] = {k: sorted(v) for k, v in sorted(waiting.items())}
    reg['needsNoCapabilityButHasBlockers'] = [q['questId'] for q in inv['quests'] if not q['capabilitiesMissing']]
    return changes


if __name__ == '__main__':
    import argparse
    parser = argparse.ArgumentParser()
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    for file, new in refresh().items():
        if json.loads(file.read_bytes()) != new:
            if not args.write:
                raise SystemExit('stale: ' + file.name)
            file.write_bytes((json.dumps(new, ensure_ascii=False, indent=1) + '\n').encode())
    print('BLM/WAR capability audit OK')
