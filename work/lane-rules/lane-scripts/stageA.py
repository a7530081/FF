import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import jsonedit as J
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = os.path.join(ROOT, 'data/jobs')
pend = json.load(open(os.path.join(ROOT, 'work/engine_jobs/pending/legacy-blocked-additions.json'), encoding='utf-8'))
abil = {e['ability']['id']: e['ability'] for e in pend['expressible']}
# Sheet unlock quests (data/jobs/generated/*/actions.json sheet.unlockQuest). Only quests present in job-quests.json can gate an ability.
quests = {int(q['questId']) for q in json.load(open(os.path.join(D, 'job-quests.json'), encoding='utf-8'))['jobQuests']}
sheet_quest = {'war.equilibrium': 66134, 'war.raw_intuition': 66132, 'whm.tetragrammaton': 67261, 'whm.asylum': 67256, 'whm.assize': 67258}
out = []
for id_, a in abil.items():
    q = sheet_quest.get(id_)
    if q and q in quests:
        a = {'id': a['id'], 'requiredQuestId': q, **{k: v for k, v in a.items() if k != 'id'}}
    out.append(a)
J.append_ability(os.path.join(D, 'job-promotions.json'), out)
P = os.path.join(D, 'job-promotions.json')
J.add_ids(P, 'WAR', 'requiredRoleAbilityIds', ['war.equilibrium', 'war.raw_intuition'])
J.add_ids(P, 'WAR', 'allowedSkillIds', ['war.equilibrium', 'war.raw_intuition', 'war.upheaval'])
J.add_ids(P, 'WHM', 'requiredRoleAbilityIds', ['whm.tetragrammaton', 'whm.asylum', 'whm.temperance', 'whm.assize'])
print('added', [a['id'] for a in out], 'gated:', [a['id'] for a in out if 'requiredQuestId' in a])

# ---- curated dispositions / pool (kit-side declarations the loader validates) ----
import jsonrt
def tactical(path, ids, ability_of):
    d, nl, tr = jsonrt.load(path)
    for x in d['dispositions']:
        if x['actionId'] in ids:
            x['disposition'] = 'tactical'
            x['reason'] = 'Implemented as %s; a granted tactical tool used by the kit and the AI, not a draft card.' % ability_of[x['actionId']]
    return d, nl, tr
cw = os.path.join(D, 'curated/war.json')
d, nl, tr = tactical(cw, {3552, 3551}, {3552: 'war.equilibrium', 3551: 'war.raw_intuition'})
for x in d['dispositions']:
    if x['actionId'] == 7387: x['reason'] = 'Kept for the job kit; implemented as war.upheaval and offered in the draft pool.'
d['draftPool']['entries'].append({'actionId': 7387, 'reason': '動亂 7387 is implemented by war.upheaval.', 'minPermanentLevel': 64, 'recommendedBuilds': []})
jsonrt.save(cw, d, nl, tr)
cwh = os.path.join(D, 'curated/whm.json')
d, nl, tr = tactical(cwh, {3570, 3569, 16536, 3571}, {3570: 'whm.tetragrammaton', 3569: 'whm.asylum', 16536: 'whm.temperance', 3571: 'whm.assize'})
jsonrt.save(cwh, d, nl, tr)
