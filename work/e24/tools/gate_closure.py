"""E24: prerequisite closure of the 57 quest-lock gate quests over data/original-client/quests/class-*.json (read-only)."""
import json, glob, sys, os
sys.stdout.reconfigure(encoding='utf-8')
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
Q = {}
for f in glob.glob(os.path.join(R, 'data/original-client/quests/class-*.json')):
    for q in json.load(open(f, encoding='utf-8'))['quests']:
        Q[q['questId']] = q
pl = {q['questId'] for q in json.load(open(os.path.join(R, 'data/original-client/quests/playable.json'), encoding='utf-8'))['quests']}
gates = json.load(open(os.path.join(R, 'evidence/jobs/quest-lock-interim.json'), encoding='utf-8'))['quests']
out = []
for g in gates:
    gid = g['questId']
    seen, order, missing = set(), [], []
    def walk(q):
        if q in seen: return
        seen.add(q)
        d = Q.get(q)
        if d is None:
            missing.append(q); return
        prev = [p['id'] for p in d['requirements'].get('previousQuests') or []]
        join = d['requirements'].get('previousQuestJoin')
        # 'any': follow the first one that is in the same family (start-class variant choice) - keep all for the step union
        for p in (prev[:1] if join == 'any' else prev):
            walk(p)
        order.append(q)
    walk(gid)
    types = {}
    for q in order:
        d = Q.get(q)
        if not d: continue
        for s in d['steps']:
            types.setdefault(s['type'], []).append(q)
    first_qb = next((q for q in order if Q.get(q) and any(s['type'] == 'quest-battle' for s in Q[q]['steps'])), None)
    out.append(dict(gate=gid, name=g.get('questName'), jobs=g['jobs'], chain=order, missing=missing, notPlayable=[q for q in order if q not in pl],
                    stepTypes=sorted(types), firstQuestBattle=first_qb, firstQuestBattleLevel=Q[first_qb]['level'] if first_qb else None))
for o in out:
    print(o['gate'], o['name'], o['jobs'], 'chain', len(o['chain']), 'missing', o['missing'], 'firstQB', o['firstQuestBattle'], o['firstQuestBattleLevel'], o['stepTypes'])
json.dump(out, open(os.path.join(R, 'work/e24/gate-closure.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
