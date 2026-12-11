import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import jsonedit as J, jsonrt
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
D = os.path.join(ROOT, 'data/jobs')
def sheet(job, a):
    r = {x['id']: x for x in json.load(open(os.path.join(D, 'generated', job, 'actions.json'), encoding='utf-8'))['actions']}[a]
    return r
def base(job, a, id, jobs, cat, tags, gp, quest=None):
    r = sheet(job, a); s = r['sheet']
    e = {'id': id}
    if quest: e['requiredQuestId'] = quest
    e.update({'name': r['name'], 'sourceActionIds': [a], 'sourceUnlockLevel': s['unlockLevel'], 'iconId': s['icon']['id'],
              'minPermanentLevel': s['unlockLevel'], 'category': cat, 'jobIds': jobs, 'tags': tags, 'gameplay': dict({'castSeconds': s['castSeconds']}, **gp)})
    return e
cd = lambda job, a: sheet(job, a)['sheet']['recastSeconds']

holmgang = base('war', 43, 'mrd.holmgang', ['MRD'], 'tactical', ['tank', 'defense', 'survival'],
    {'ogcd': True, 'cooldownSeconds': cd('war', 43), 'applyStatus': {'id': 'holmgang', 'name': '死鬥', 'target': 'self', 'seconds': 10, 'healthFloor': 1}})
thrill = base('war', 40, 'mrd.thrill_of_battle', ['MRD'], 'tactical', ['tank', 'defense', 'heal'],
    {'ogcd': True, 'cooldownSeconds': cd('war', 40), 'applyStatus': {'id': 'thrill_of_battle', 'name': '戰慄', 'target': 'self', 'seconds': 10, 'maxHealthMultiplier': 1.2, 'healFractionOfMax': 0.2}}, quest=65855)
onslaught = base('war', 7386, 'war.onslaught', ['WAR'], 'active', ['physical', 'melee', 'gap-closer'],
    {'ogcd': True, 'element': 'physical', 'potency': 150, 'rangeMeters': 20, 'maxCharges': 2, 'chargesByPermanentLevel': {'62': 2, '88': 3},
     'cooldownSeconds': cd('war', 7386), 'gapCloser': True, 'gapCloserStopMeters': 2})
onslaught['familyId'] = 'war.onslaught'
bulwark = base('pld', 22, 'pld.bulwark', ['PLD'], 'tactical', ['tank', 'defense'],
    {'ogcd': True, 'cooldownSeconds': cd('pld', 22), 'applyStatus': {'id': 'bulwark', 'name': '壁壘', 'target': 'self', 'seconds': 10, 'alwaysBlock': True, 'blockFraction': 0.15}})
thin_air = base('whm', 7430, 'whm.thin_air', ['WHM'], 'tactical', ['heal', 'mana'],
    {'ogcd': True, 'maxCharges': 2, 'cooldownSeconds': cd('whm', 7430), 'applyStatus': {'id': 'thin_air', 'name': '無中生有', 'target': 'self', 'seconds': 12, 'stacks': 1, 'freeNextSpell': True, 'consumedBy': 'spell'}})

M = os.path.join(D, 'marauder-starter.json'); P = os.path.join(D, 'job-promotions.json'); G = os.path.join(D, 'gladiator-starter.json')
J.append_ability(M, [holmgang, thrill])
J.add_ids(M, 'MRD', 'requiredRoleAbilityIds', ['mrd.holmgang', 'mrd.thrill_of_battle'])
J.add_ids(M, 'MRD', 'allowedSkillIds', ['mrd.holmgang', 'mrd.thrill_of_battle'])
J.append_ability(P, [onslaught, thin_air])
J.add_ids(P, 'WAR', 'requiredRoleAbilityIds', ['mrd.holmgang', 'mrd.thrill_of_battle'])
J.add_ids(P, 'WAR', 'allowedSkillIds', ['mrd.holmgang', 'mrd.thrill_of_battle', 'war.onslaught'])
J.add_ids(P, 'WHM', 'requiredRoleAbilityIds', ['whm.thin_air'])
J.append_ability_pretty(G, bulwark)
J.add_ids_pretty(G, 'PLD', 'requiredRoleAbilityIds', ['pld.bulwark'])
J.add_ids_pretty(G, 'PLD', 'allowedSkillIds', ['pld.bulwark'])

# data-only fixes of the stage A entries (single-line entries rewritten in place)
def rewrite_entry(path, id_, fn):
    raw = J.read(path); nl = chr(13)+chr(10) if chr(13)+chr(10) in raw else chr(10)
    lines = raw.split(nl); hit = [i for i, l in enumerate(lines) if l.lstrip().startswith('{"id": "%s"' % id_)]
    assert len(hit) == 1, (id_, hit)
    line = lines[hit[0]]; comma = line.rstrip().endswith(',')
    e = json.loads(line.strip().rstrip(','))
    fn(e)
    lines[hit[0]] = '    ' + json.dumps(e, ensure_ascii=False) + (',' if comma else '')
    J.write(path, nl.join(lines))
def assize(e):
    g = e['gameplay']; heal = g.pop('healPotency'); g.pop('healArea')
    e['gameplay'] = {'castSeconds': g['castSeconds'], 'ogcd': True, 'element': 'unaspected', 'potency': g['potency'], 'attackHealPotency': heal,
                     'attackRestoreManaFraction': 0.05, 'areaCenteredOnCaster': True, 'radiusMeters': g['radiusMeters'], 'cooldownSeconds': g['cooldownSeconds']}
def raw_intuition(e): e['gameplay']['mitigationTier'] = 'short'
rewrite_entry(P, 'whm.assize', assize)
rewrite_entry(P, 'war.raw_intuition', raw_intuition)

# ---- curated (dispositions, draft pool) ----
def tact(job, ids, names):
    p = os.path.join(D, 'curated', job + '.json'); d, nl, tr = jsonrt.load(p)
    for x in d['dispositions']:
        if x['actionId'] in ids:
            x['disposition'] = 'tactical'
            x['reason'] = 'Implemented as %s; a granted tactical tool used by the kit and the AI, not a draft card.' % names[x['actionId']]
    return p, d, nl, tr
for job in ('mrd', 'war'):
    p, d, nl, tr = tact(job, {43, 40}, {43: 'mrd.holmgang', 40: 'mrd.thrill_of_battle'})
    if job == 'war':
        for x in d['dispositions']:
            if x['actionId'] == 7386: x['reason'] = 'Kept for the job kit; implemented as war.onslaught and offered in the draft pool.'
        d['draftPool']['entries'].append({'actionId': 7386, 'reason': '猛攻 7386 is implemented by war.onslaught.', 'minPermanentLevel': 62, 'recommendedBuilds': []})
    jsonrt.save(p, d, nl, tr)
for job, ids, names in (('pld', {22}, {22: 'pld.bulwark'}), ('whm', {7430}, {7430: 'whm.thin_air'})):
    p, d, nl, tr = tact(job, ids, names); jsonrt.save(p, d, nl, tr)
print('stage B data applied')
