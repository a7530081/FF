"""E27 lane c5-sb-jobs: per-job Stormblood ability tables (read-only on the repo).
Usage: python -I -B -X utf8 build_abilities.py <repo root> <out root>
Reads (read-only): TC Action and Trait sheets (D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd via tools/job_audit/local_excel.py),
data/jobs/generated/<job>/{actions,traits}.json + index.json (derived from the same sheets; used for parsed potency text and unlock-quest links),
data/jobs/curated/<job>.json and <job>.kit.json (what src/Reimagined.Combat is configured to implement),
data/story/quests/quests/<id>.json (reward action link), data/story/jobquests/<JOB>.json.
Writes <out>/data/original-client/e27-sb-abilities/{index.json,<JOB>.json}."""
import json
import os
import re
import sys
from pathlib import Path

ROOT, OUT = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
DST = OUT / 'data' / 'original-client' / 'e27-sb-abilities'
sys.path.insert(0, str(ROOT / 'tools' / 'job_audit'))
from local_excel import read_sheet  # noqa: E402

import os  # noqa: E402
EXD = Path(os.environ.get('FFXIV_TC_EXD') or (ROOT.parent / 'FINAL FANTASY XIV TC' / '素材提取' / 'named_tables' / 'exd'))   # same install the other lanes read; override with FFXIV_TC_EXD
SCH = ROOT / 'tools' / 'job_audit' / 'schemas'
LO, HI = 61, 70                       # Stormblood level range (4.0 raised the cap 60 -> 70)
NEW_IN_SB = {'SAM': 1, 'RDM': 1}      # jobs introduced in Stormblood: the whole sheet range 1..70 is listed (rows below the job's starting level 50 are labelled startKit, as lane c5-hw-jobs does for MCH/DRK/AST)
JOBS = ['PLD', 'WAR', 'DRK', 'MNK', 'DRG', 'NIN', 'SAM', 'BRD', 'MCH', 'BLM', 'SMN', 'RDM', 'WHM', 'SCH', 'AST']
EXCLUDED = {'BLU': 'limited job: spells come from the Blue Magic spellbook, not from levels (isLimitedJob in data/jobs/generated/index.json)',
            'GNB': 'introduced in Shadowbringers (startingLevel 60 in ClassJob): its 61-70 abilities belong to the Shadowbringers lane',
            'DNC': 'introduced in Shadowbringers (startingLevel 60): its 61-70 abilities belong to the Shadowbringers lane',
            'RPR': 'introduced in Endwalker (startingLevel 70)', 'SGE': 'introduced in Endwalker (startingLevel 70)',
            'VPR': 'introduced in Dawntrail (startingLevel 80)', 'PCT': 'introduced in Dawntrail (startingLevel 80)'}


def load(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(o, p):
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1)
        f.write('\n')


index = load(ROOT / 'data/jobs/generated/index.json')
byabbr = {j['abbr']: j for j in index['jobs']}
action_sheet = read_sheet(EXD, 'Action', SCH)
trait_sheet = read_sheet(EXD, 'Trait', SCH)
A = action_sheet.rows
TR = trait_sheet.rows

# reward-action link: Quest reward column -> action, from the story projection of every Expansion-2 job quest
reward_of = {}
quest_exp2 = {}
quest_job = {}
for p in sorted((ROOT / 'data/story/jobquests').glob('*.json')):
    if p.name == 'index.json':
        continue
    for q in load(p)['chain']:
        r = load(ROOT / 'data/story/quests/quests' / ('%d.json' % q['id']))
        if r['expansion']['id'] == 2:
            quest_exp2[q['id']] = r['name']
            quest_job[q['id']] = p.stem
            a = r['rewards'].get('action')
            if a:
                reward_of.setdefault(a['id'], []).append(q['id'])


MANIFEST = load(ROOT / 'data/jobs/catalog-manifest.json')['files']
CATALOG = {}      # (job abbr) -> {source action id: catalog ability id}   ('Implemented' = present in the combat catalog)
for _f in MANIFEST:
    for _a in load(ROOT / 'data/jobs' / _f).get('abilities', []):
        for _j in _a.get('jobIds', []):
            for _i in _a.get('sourceActionIds') or []:
                CATALOG.setdefault(_j, {}).setdefault(_i, _a['id'])


def curated(abbr, parent):
    """(dispositions by actionId, kit levelBinding action ids) from the job's and its base class's curated files."""
    disp, bound, files = {}, {}, []
    for ab in filter(None, [parent, abbr]):
        fp = ROOT / 'data/jobs/curated' / ('%s.json' % ab.lower())
        kp = ROOT / 'data/jobs/curated' / ('%s.kit.json' % ab.lower())
        if fp.is_file():
            files.append('data/jobs/curated/%s.json' % ab.lower())
            for d in load(fp)['dispositions']:
                disp[d['actionId']] = d
        if kp.is_file():
            files.append('data/jobs/curated/%s.kit.json' % ab.lower())
            kit = load(kp)
            for b in kit.get('levelBindings', []):
                if 'actionId' in b:
                    bound[b['actionId']] = b.get('abilityId')
    return disp, bound, files


def best_bracket(a, level):
    for b in a.get('parsed', {}).get('levelBrackets', []):
        if b['fromLevel'] <= level <= b['toLevel']:
            return b
    return None


def potency_of(a, level):
    b = best_bracket(a, level)
    if not b:
        return None
    vals = {k: v['value'] for k, v in b['values'].items() if k.split('.')[0] in ('potency', 'comboPotency', 'positionalPotency', 'comboPositionalPotency', 'dotPotency', 'healPotency', 'hotPotency', 'conditionalPotency', 'perStackPotency', 'conditionalHealPotency')}
    return dict(bracket=[b['fromLevel'], b['toLevel']], values=vals, basis='parsed from the TC Action description text in this bracket (7.3 text); confidence ' + ','.join(sorted({v['confidence'] for k, v in b['values'].items() if k in vals})) if vals else 'no potency clause in the bracket text')


summary, problems = [], []
for abbr in JOBS:
    j = byabbr[abbr]
    lo = NEW_IN_SB.get(abbr, LO)
    gen = load(ROOT / 'data/jobs/generated' / abbr.lower() / 'actions.json')
    gtr = load(ROOT / 'data/jobs/generated' / abbr.lower() / 'traits.json')
    parent = j['parentAbbr']
    pid = byabbr[parent]['id'] if parent else None
    disp, bound, cfiles = curated(abbr, parent)
    rows, listed = [], set()
    for a in gen['actions']:
        s = a['sheet']
        lv = s['unlockLevel']
        # a quest-granted follow-up that the sheet does not flag as a player action (ClassJob 0, IsPlayerAction false, e.g. 赤神聖 7526 granted by 68123)
        # is kept when its UnlockLink is a Stormblood quest of this very job
        granted = quest_job.get(a['sheet']['unlockLink']) == abbr
        if not (lo <= lv <= HI) or not (a['flags']['isPlayerAction'] or granted):
            continue
        o = a['owner']
        if not (o['ownedByThisJob'] or o['ownedByBaseClass'] or a['flags']['roleAction'] or granted):
            continue
        r = A.get(a['id'])
        assert r is not None, a['id']
        chk = dict(name=r['Name'] == a['name'], level=r['ClassJobLevel'] == lv, cast=abs(r['Cast100ms'] / 10 - s['castSeconds']) < 1e-6,
                   recast=abs(r['Recast100ms'] / 10 - s['recastSeconds']) < 1e-6, classJobOwner=(r['ClassJob'] in (j['id'], pid)) or bool(r['IsRoleAction']) or granted,
                   isPlayerAction=bool(r['IsPlayerAction']) or granted, notPvP=not r['IsPvP'])
        if not all(chk.values()):
            problems.append((abbr, a['id'], chk))
        listed.add(a['id'])
        d = disp.get(a['id'])
        cat_id = (CATALOG.get(abbr, {}).get(a['id']) or (CATALOG.get(parent, {}).get(a['id']) if parent else None))
        kit_id = bound.get(a['id']) if a['id'] in bound else None
        impl = cat_id or kit_id
        ct, cv = r['PrimaryCostType'], r['PrimaryCostValue']
        uq = s['unlockQuest']
        rows.append(dict(
            level=lv, actionId=a['id'], name=r['Name'], roleAction=bool(r['IsRoleAction']), playerAction=bool(r['IsPlayerAction']), questGrantedFollowUp=granted and not r['IsPlayerAction'], category=dict(id=r['ActionCategory'], name=s['actionCategory']['name']),
            gcd=s['gcd'], castSeconds=r['Cast100ms'] / 10, recastSeconds=r['Recast100ms'] / 10, cooldownGroup=r['CooldownGroup'], maxCharges=r['MaxCharges'],
            rangeMeters=r['Range'], cost=dict(type=ct, value=cv, mp=(cv * 100 if ct == 3 else None), note='PrimaryCostType 3 = MP, value x 100 (tools/job_audit/check_kit_action_sheet.py docstring, client cost function MEASURED there); other types left raw'),
            potency=potency_of(a, lv),
            unlock=dict(unlockLink=r['UnlockLink'] or None, quest=(dict(id=uq['id'], name=uq['name']) if uq else None),
                        rewardOfQuestInThisLane=sorted(reward_of.get(a['id'], [])), questIsStormbloodJobQuest=bool(uq and uq['id'] in quest_exp2)),
            startKit=lv < j['startingLevel'],
            combat=dict(implemented=bool(impl), implementedAs=impl, inCatalog=bool(cat_id), inKitLevelBindings=a['id'] in bound,
                        status='implemented' if impl else 'not in catalog or kit levelBindings',
                        curatedDisposition=(d['disposition'] if d else None), curatedReason=(d['reason'][:160] if d else None)),
            sheetCheck=chk))
    # reverse check: every player Action row of this job (or base class) at the level range is listed
    for aid, r in A.items():
        if r['ClassJob'] in (j['id'], pid) and lo <= r['ClassJobLevel'] <= HI and r['IsPlayerAction'] and not r['IsPvP'] and aid not in listed:
            problems.append((abbr, aid, 'sheet row missing from generated list: ' + r['Name']))
    rows.sort(key=lambda x: (x['level'], x['actionId']))
    traits = []
    for t in gtr['traits']:
        ts = t['sheet']
        if lo <= ts['level'] <= HI:
            r = TR.get(t['id'])
            ok = r is not None and r['Name'] == t['name'] and r['Level'] == ts['level'] and r['ClassJob'] in (j['id'], pid)
            if not ok:
                problems.append((abbr, 'trait', t['id']))
            traits.append(dict(level=ts['level'], traitId=t['id'], name=t['name'], quest=ts['quest'] or None,
                               description=t['description'].split('\n')[0], sheetCheck=dict(name=bool(r) and r['Name'] == t['name'], level=bool(r) and r['Level'] == ts['level'])))
    traits.sort(key=lambda x: (x['level'], x['traitId']))
    doc = dict(schema='e27-sb-abilities/1', job=abbr, classJobId=j['id'], nameTC=j['name'], parent=parent, startingLevel=j['startingLevel'],
               levelRange=[lo, HI], newInStormblood=abbr in NEW_IN_SB, unlockQuestId=j['unlockQuestId'],
               basis='TC Action and Trait sheets (installed build 2026.11.05.0000.0000 = 7.3). The sheet carries the CURRENT unlock level and values; the 4.0 level a skill was first gained at, and its 4.0 potency, are NOT in local data (OPEN).',
               evidence=dict(sheetRead='tools/job_audit/local_excel.read_sheet Action/Trait, full-sheet cross-check of name, level, cast, recast, owner, IsPlayerAction, IsPvP and the reverse completeness scan',
                             generatedFrom='data/jobs/generated/%s/actions.json (for the parsed potency text and unlock-quest link)' % abbr.lower(), curatedFiles=cfiles,
                             implementedMeaning='combat.implemented = the action id is a sourceActionIds entry of a catalog ability of this job (or its base class) in a data/jobs/catalog-manifest.json file, or an actionId in a data/jobs/curated/<job>.kit.json levelBindings entry (same join as tools/job_audit/check_kit_action_sheet.py). This is data presence, not a measured rule or a played result (INFERRED)'),
               actions=rows, traits=traits,
               counts=dict(actions=len(rows), implemented=sum(1 for x in rows if x['combat']['implemented']), traits=len(traits), roleActions=sum(1 for x in rows if x['roleAction']),
                           questGated=sum(1 for x in rows if x['unlock']['unlockLink'])))
    dump(doc, DST / ('%s.json' % abbr))
    summary.append(dict(job=abbr, classJobId=j['id'], levelRange=[lo, HI], **doc['counts'], file='%s.json' % abbr))
dump(dict(schema='e27-sb-abilities-index/1', range=[LO, HI], jobs=summary, excluded=EXCLUDED, problems=[list(map(str, p)) for p in problems]), DST / 'index.json')
print(json.dumps(summary, ensure_ascii=False))
print('problems', len(problems), problems[:10])
