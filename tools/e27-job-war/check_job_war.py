# Checker for lane job-WAR (data only; reads the repo, writes nothing). Run from the repo root:
#   python -I -B -X utf8 tools/e27-job-war/check_job_war.py [--repo .]
import json, re, sys, pathlib, argparse
ap = argparse.ArgumentParser(); ap.add_argument('--repo', default='.'); ap.add_argument('--lane-dir', default=None); a = ap.parse_args()
R = pathlib.Path(a.repo); Q = R / 'data/original-client/quests'; L = pathlib.Path(a.lane_dir) if a.lane_dir else Q / 'e27-job-WAR'
fails = []
def check(ok, msg):
    if not ok: fails.append(msg)
def J(p): return json.load(open(p, encoding='utf8'))
inv = J(L / 'inventory.json'); reg = J(L / 'register.json')
cls = {q['questId']: q for q in J(Q / 'class-MRD-WAR.json')['quests']}
defs = {q['questId']: q for q in J(Q / 'definitions-e25d.json')['quests']}
playable = {q['questId'] for q in J(Q / 'playable.json')['quests']}
prog = J(R / 'data/original-client/progression/MRD.json')
cs = (R / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf8')
served = sorted(re.findall(r'"([^"]+)"', re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>[^{]*\{([^}]*)\}', cs).group(1)))
# chain == every WAR/MRD class-file quest with level >= 20 that belongs to the chain, minus the externally registered 66049
chain = inv['chainOrder']
want = sorted(q for q, c in cls.items() if c['level'] >= 20 and q != 66049 and any(m['group'] == 'class' for m in c['memberships']))
check(sorted(chain) == want, 'chain %s != class-MRD-WAR.json level>=20 set %s' % (sorted(chain), want))
check(inv['servedCapabilities'] == served, 'served capabilities in inventory %s != ClientQuests.cs %s (lane data is stale)' % (inv['servedCapabilities'], served))
gated = {g['unlockLink']: g for g in prog['clientGates']['questGated']}
rows = {r['questId']: r for r in inv['quests']}
check(sorted(rows) == want and len(rows) == len(inv['quests']), 'inventory mismatch')
waiting = {}
seen_actions = set()
for qid in chain:
    f = L / f'{qid}.json'; check(f.exists(), f'missing {f}')
    d = J(f); c = cls[qid]; e = d['e27JobWar']
    check(d['name'] == c['name'] and d['level'] == c['level'] and d['nativeId'] == c['nativeId'], f'{qid} name/level/nativeId differs from class-MRD-WAR.json')
    check(d['requirements']['previous'] == [p['id'] for p in c['requirements']['previousQuests']], f'{qid} previous differs')
    check(d['requirements']['previous'] == defs[qid]['requirements']['previous'], f'{qid} previous differs from definitions-e25d')
    check(e['closed'] is True and e['blockers'], f'{qid} must be closed with blockers (a blocker-free quest needs a live session first)')
    check(qid not in playable, f'{qid} already in playable.json (lane must not shadow it)')
    ca = c['rewards'].get('action'); da = d['rewards'].get('action')
    check((ca or None) == (da or None), f'{qid} reward action {da} != class json {ca}')
    if ca:
        seen_actions.add(qid); check(qid in gated and gated[qid]['actionId'] == ca['id'] and gated[qid]['name'] == ca['name'], f'{qid} action {ca} not in progression questGated')
    check((c['rewards'].get('otherReward') or None) == (d['rewards'].get('otherReward') or None), f'{qid} otherReward differs')
    for s in d['steps']:
        for k in s['kills']:
            if k.get('name'): check(isinstance(k['name'], str) and k['name'] == k['name'].strip(), f'{qid} kill name not verbatim')
    for b in e['blockers']: check(b.get('label') and b.get('text'), f'{qid} blocker without label/text')
    miss = sorted(set(d.get('capabilities') or []) - set(served)); check(miss == e['capabilitiesMissing'], f'{qid} capabilitiesMissing stale')
    row = rows[qid]
    check(row['capabilitiesMissing'] == miss, f'{qid} inventory missing capabilities stale')
    check(row['blockerCount'] == len(e['blockers']) and row['blockerKinds'] == sorted({b['id'] for b in e['blockers']}), f'{qid} stale blocker summary')
    check(sorted(b['id'] for b in e['blockers'] if b['kind'] == 'capability') == ['cap:' + c for c in miss], f'{qid} stale capability blocker')
    for cap in miss:
        waiting.setdefault(cap, []).append(qid)
    for b in e['questBattleSummaries']:
        check(b['enemyNameLabel'].startswith('REFERENCE'), f'{qid} battle enemy names must stay reference-labelled')
check(seen_actions == set(gated) & set(chain), 'quest-granted actions in chain %s != progression questGated in chain %s' % (sorted(seen_actions), sorted(set(gated) & set(chain))))
# register: inert, consistent
check(reg['enabled'] is False, 'register must ship disabled')
exp = [q['questId'] for q in inv['quests'] if not q['capabilitiesMissing'] and q['blockerCount'] == 0]
check(reg['playableAdds'] == exp, 'register playableAdds %s != computed %s' % (reg['playableAdds'], exp))
for qid in reg['playableAdds']: check(qid not in playable, f'{qid} would duplicate playable.json')
# job unlock quest
j = J(L / '66585.json')['rewards']
check(j.get('otherReward', {}).get('id') == 12 and j['otherReward']['name'] == '戰士之證', '66585 job unlock reward (OtherReward 12 戰士之證) missing')
check(any(p['instruction'] == 'UNLOCK_IMAGE_JOBCHANGE' for p in j.get('unlockParams', [])), '66585 UNLOCK_IMAGE_JOBCHANGE missing')
# prerequisites of 66585 resolve
for p in J(L / '66585.json')['requirements']['previous']: check(p in chain or p in playable, f'66585 prerequisite {p} neither in lane nor playable')
check(reg['waitingForCapability'] == {k: sorted(v) for k,v in waiting.items()}, 'stale waiting index')
check(reg['playableAdds'] == [] and reg['onlyServedCapabilitiesNow'] == [], 'WAR must remain held')
if fails:
    print('FAIL (%d)' % len(fails)); [print(' -', x) for x in fails]; sys.exit(1)
print('OK job-WAR: %d quests, served=%s, playableAdds=%s, actions=%s' % (len(chain), served, reg['playableAdds'], sorted(seen_actions)))
