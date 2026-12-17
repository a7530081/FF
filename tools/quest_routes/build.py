"""Compile the eligible standalone conversation routes from the existing field evidence.
No save history, map activation, guessed predecessor or synthetic reward is produced.
Run with the repository Python and -I -S -B. With no argument this only checks output.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[2]
REVIEW = ROOT / 'work/codex/integration'
CLIENT = ROOT / 'data/original-client'
STORY = ROOT / 'data/story'
OUTPUT = CLIENT / 'quests/expansion-routes.json'
sys.path[:0] = [str(Path(__file__).resolve().parent), str(REVIEW / 'expansion-quest')]
import scene_audit
import verify_plans as planner

def read(path):
    if path.is_symlink() or not 0 < path.stat().st_size <= 2_000_000:
        raise ValueError('missing, linked or oversized route source')
    return path.read_bytes().removeprefix(b'\xef\xbb\xbf').replace(b'\r\n', b'\n')

def require(value, reason):
    if not value:
        raise ValueError(reason)

def compile_route(row, chain, items):
    q, lane = row['id'], row['lane']
    require(type(q) is int and 10000 <= q <= 99999 and re.fullmatch(r'(?:hw|sb|shb|ew|dt)-[1-9]',lane),
            'route identity')
    folder = CLIENT / 'quests' / ('e28-xdef-' + lane)
    name = f'{q}.json'
    sources = (read(folder/name), read(folder/'scenes'/name), read(STORY/'msq/quests'/name))
    x, dispatch, source = (json.loads(raw) for raw in sources)
    route = planner.candidate(q, lane)
    require(q not in planner.LANES and q == source['id'] == dispatch['questId'] == x['questId'], 'conflict')
    req = source['requirements']
    require(route['previous'] == chain[q] == row['previous'] and len(chain[q]) == 1 and
            chain[q][0] != q and not any(req.get(k) for k in ('acceptChecks','questLock','classJobRequired',
            'classJobLevel2','classJobCategory1','grandCompany','grandCompanyRank','startClassVariant')), 'requirements')
    require(not x['requirements'].get('acceptChecks') and not x['requirements'].get('questLock'), 'closed route')
    rewards = source['rewards']
    require(not any(rewards.get(k) for k in ('currency','emote','action','generalActions','systemReward',
        'otherReward','instanceContentUnlock','gcTypeReward','expAmount','unlocks')), 'special reward')
    for item in rewards['items'] + rewards['optionalItems']:
        require(item['itemId'] in items and item['count'] > 0 and
                (not item.get('hq') or items[item['itemId']]), 'item')
    require(sorted(set(s['territory'] for s in route['steps'])) == sorted(row['zones']), 'territories')
    review = scene_audit.audit(route)
    if not review['ok']:
        steps = scene_audit.reviewed_steps(route)
        if not steps:
            return None, review['risks']
        require(len(steps) == len(route['steps']), 'step count changed')
        changed = 0
        for prior, step in zip(route['steps'], steps):
            if step == prior:
                continue
            changed += 1
            require(step.get('original') == prior and
                    all(prior[k] == step[k] for k in ('seq','op','npc','instance','territory','position')),
                    'actor or stage changed')
            scene_ids = step['scenes']
            require(scene_ids and len(set(scene_ids)) == len(scene_ids)
                    and scene_ids == [p['scene'] for p in step['playPlan']]
                    and scene_ids == [s['scene'] for s in step['interaction']['scenes']]
                    and step['cutscenes'] == [s['scene'] for s in step['interaction']['scenes'] if s['isCutscene']]
                    and len(step['cutscenes']) == len(step['clipIds']), 'invalid sequence')
        require(changed > 0, 'missing reviewed sequence')
        route['steps'] = steps
        route['requiresSceneProof'] = True
    else:
        route['requiresSceneProof'] = False
        for step in route['steps']:
            if not step['cutscenes']:
                continue
            require(step['op'] == 'complete' and step['cutscenes'] == step['scenes'] and
                    len(step['cutscenes']) == 1, 'unsupported clip')
            step['clipIds'] = [clip for entry in review['clips'] if entry['scene'] == step['scenes'][0]
                               for clip in entry['clipIds']]
            require(step['clipIds'], 'missing clip')
    route['sourceSha256'] = hashlib.sha256(b'\0'.join(sources)).hexdigest()
    script = read(STORY/'scenes'/name)
    route['terminalFadeSites'] = scene_audit.terminal_fade_sites(route['steps'], json.loads(script))
    route['storySceneSha256'] = hashlib.sha256(script).hexdigest()
    return route, []

def build():
    require(__debug__, 'run without -O: the original definition verifier uses assertions')
    rows = json.loads(read(REVIEW/'expansion-gaps/quests.json'))['rows']
    chain = {row['id']:row['prev'] for row in json.loads(read(STORY/'msq/chain.json'))['quests']}
    items = {row['id']:row.get('canHq',False) for row in json.loads((CLIENT/'items/items.json').read_bytes())['rows']}
    out, held, seen = [], {}, set()
    for row in sorted(rows,key=lambda r:r['id']):
        q = row['id']
        require(q not in seen, 'duplicate quest')
        seen.add(q)
        if (row['status'] != 'unregistered' or row['route'] != 'shape-checked' or
            row['flags'] != ['zone']):
            continue
        route, issues = compile_route(row,chain,items)
        if route is None:
            held[q] = issues
        else:
            out.append(route)
    require(out, 'empty route selection')
    return dict(schema=1,quests=out), held

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true',help='regenerate the fixed repository manifest')
    options = parser.parse_args()
    doc, held = build()
    data = (json.dumps(doc,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    digest = hashlib.sha256(data).hexdigest()
    quests = doc['quests']
    print('route count',len(quests),'stages',sum(len(row['steps']) for row in quests),
          'overlay trials',sum(row['requiresSceneProof'] for row in quests),
          'terminal fades',sum(len(row['terminalFadeSites']) for row in quests),'digest',digest)
    print('eligible',','.join(str(row['questId']) for row in quests))
    print('held',held)
    if options.write:
        require(not OUTPUT.is_symlink() and (not OUTPUT.exists() or OUTPUT.is_file()), 'manifest path')
        require(OUTPUT.resolve() == OUTPUT, 'redirected manifest')
        OUTPUT.write_bytes(data)
    else:
        require(read(OUTPUT)==data,'rebuild and review the route manifest before publishing')

if __name__ == '__main__':
    main()
