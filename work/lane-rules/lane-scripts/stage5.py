import json, sys, os
sys.path.insert(0, os.path.dirname(__file__))
import jsonrt
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..'))
K = os.path.join(ROOT, 'data/jobs/curated')
def th(value, source): return {'value': value, 'source': source}
tank = {'thrillBelowFraction': th(0.6, 'project-data docs/auto-rotation-design.md 3.9.2 (Thrill of Battle below 0.60 HP); reading the predicted value as well is implementation_choice')}
healer = {
 'thinAirMinCost': th(1000, 'project-data docs/auto-rotation-design.md 3.6.5 (Thin Air when the raise or heal costs at least 1000 MP; WRA, BMR, RSR read)'),
 'partyMitigationWindowSeconds': th(5, 'project-data docs/auto-rotation-design.md 3.9.3 Tier W (area tools when a raidwide is telegraphed within 5 s; WRA read)'),
 'partyMitigationBelowFraction': th(0.6, 'implementation_choice (party mitigation when the predicted party average is at or below 0.60 without a raidwide)'),
 'assizeAverageFraction': th(0.85, 'project-data docs/auto-rotation-design.md 3.9.3 Tier W 3 (Assize when the party average is at most 0.85)')}
tank_note = ('Combo chains come from comboAfter, spenders from gaugeCost, buffs from comboApplyStatus. Holmgang (healthFloor), Thrill of Battle (maxHealthMultiplier), '
             'Onslaught (gapCloser), Bulwark (blockFraction) and mitigationTier "short" (Raw Intuition) are data-driven, see src/Reimagined.Combat/ActorStatusEffects.cs. %s')
heal_note = ('Actions are chosen by gameplay keys from the owned, level-legal kit. Asylum, Temperance, Assize, Tetragrammaton and Thin Air are data-driven (RoleRotation.PlanPartyWeave, '
             'PlanHealerWeave). Regen and Esuna are utilities (no GCD) in this engine, so they are woven.')
for job in ('mrd', 'war', 'gla', 'pld', 'whm', 'cnj'):
    p = os.path.join(K, job + '.kit.json'); d, nl, tr = jsonrt.load(p)
    a = d['autoRotation']
    if job in ('mrd', 'war', 'gla', 'pld'):
        a['thresholds'].update(tank)
        absent = {'mrd': 'Absent from this catalog: Reprisal (no MRD/WAR catalog ability).', 'war': 'Absent from this catalog: Reprisal (no MRD/WAR catalog ability).',
                  'gla': 'Absent from this catalog: Intervene (gap closer).', 'pld': 'Absent from this catalog: Intervene (gap closer).'}[job]
        a['note'] = tank_note % absent
    else:
        a['thresholds'].update(healer); a['note'] = heal_note
    jsonrt.save(p, d, nl, tr)
print('kit thresholds written')
