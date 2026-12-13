"""E27 lane c5-sb-jobs checker / offline replay (read-only on the repo, writes nothing).
Usage: python -I -B -X utf8 check_c5_sb_jobs.py [--root <repo root>] [--data <dir holding quests/e27-sb-jobs and e27-sb-abilities>] [--negative]
Default --data is <root>/data/original-client. Exit 0 = every check passes.
Quest side: the 150 definition files are re-derived from data/story/jobquests + the installed Quest/ENpcResident sheets (names, levels, previous quests, expansion),
the served capability set is re-read from src/Reimagined.Runs/ClientQuests.cs, register.json is re-derived (a quest may be listed in quests[] only with zero blockers).
Ability side: every row of the per-job tables is compared with the installed Action/Trait sheets (name, level, cast, recast, cost, owner) and the reverse scan
proves no player Action row of the job at the range is missing. --negative runs the checks on in-memory tampered copies and expects each to fail."""
import argparse
import copy
import glob
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / 'work/codex/takeover3/sb-audit'))
from sb_profile import STATIC, OPT_IN, defaults, exd_path


CRAFT = {'CRP', 'BSM', 'ARM', 'GSM', 'LTW', 'WVR', 'ALC', 'CUL', 'MIN', 'BTN', 'FSH'}
ap = argparse.ArgumentParser()
ap.add_argument('--root', default=str(Path(__file__).resolve().parents[4]))
ap.add_argument('--data', default=None)
ap.add_argument('--negative', action='store_true')
args = ap.parse_args()
ROOT = Path(args.root).resolve()
DATA = Path(args.data).resolve() if args.data else ROOT / 'data' / 'original-client'
QD, AD = DATA / 'quests' / 'e27-sb-jobs', DATA / 'e27-sb-abilities'
sys.path.insert(0, str(ROOT / 'work/quest-data'))
sys.path.insert(0, str(ROOT / 'tools/job_audit'))
import common as C  # noqa: E402
C.EXD = exd_path()
from local_excel import read_sheet  # noqa: E402

EXD = C.EXD
SCH = ROOT / 'tools' / 'job_audit' / 'schemas'


def jl(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


# ---- shared references (re-read, never trusted from the lane files) ---------------------------------------------------------------------
ALL = {}
for p in sorted((ROOT / 'data/story/jobquests').glob('*.json')):
    if p.name == 'index.json':
        continue
    for q in jl(p)['chain']:
        if jl(ROOT / 'data/story/quests/quests' / ('%d.json' % q['id']))['expansion']['id'] == 2:
            ALL.setdefault(q['id'], p.stem)
LIMITED = {'BLU'}
IDS = {q: j for q, j in ALL.items() if j not in CRAFT and j not in LIMITED}      # the quests that get a definition file
qsheet = C.rd('Quest', want={'Name', 'ClassJobLevel[0]', 'PreviousQuest[0]', 'PreviousQuest[1]', 'PreviousQuest[2]', 'Expansion'})
enpc = C.rd('ENpcResident', want={'Singular'})
cs = open(ROOT / 'src/Reimagined.Runs/ClientQuests.cs', encoding='utf-8-sig').read()
CLASSJOB_IDS = set(re.findall(r'\["([A-Z]{3})"\] = \d+', re.search(r'CombatClassIds = new Dictionary<string, int>(.*?)\};', cs, re.S).group(1)))
CATEGORY_JOBS = {m.group(1): re.findall(r'"([A-Z]{3})"', m.group(2)) for m in re.finditer(r'\["([^"]+)"\] = \[([^\]]*)\]', re.search(r'CombatCategories = new Dictionary<string, string\[\]>.*?\{(.*?)\};', cs, re.S).group(1))}
MAX_LEVEL = int(re.search(r'^MAX_LEVEL = (\d+)', open(ROOT / 'work/e25d/tools/build_playable_e25d.py', encoding='utf-8').read(), re.M).group(1))
STRUCTURAL = {'capability', 'territory', 'quest-battle-data', 'data-open', 'duty-data', 'kill-binding', 'job-not-modelled', 'category-unrestricted', 'job-grant-not-modelled', 'untyped-step', 'npc-placement'}
SERVED = set(re.findall(r'"([a-z-]+)"', re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', cs).group(1)))
served_terr = sorted(defaults(ROOT))
SERVED = SERVED - OPT_IN
playable = {q['questId'] for q in jl(ROOT / 'data/original-client/quests/playable.json')['quests']}
A = read_sheet(EXD, 'Action', SCH).rows
TR = read_sheet(EXD, 'Trait', SCH).rows
gen_index = {j['abbr']: j for j in jl(ROOT / 'data/jobs/generated/index.json')['jobs']}
CATALOG_IDS = {}
for _f in jl(ROOT / 'data/jobs/catalog-manifest.json')['files']:
    for _a in jl(ROOT / 'data/jobs' / _f).get('abilities', []):
        for _j in _a.get('jobIds', []):
            CATALOG_IDS.setdefault(_j, set()).update(_a.get('sourceActionIds') or [])


def load_all():
    defs = {int(Path(f).stem): jl(f) for f in glob.glob(str(QD / '[0-9]*.json'))}
    return defs, jl(QD / 'register.json'), jl(QD / 'inventory.json'), {Path(f).stem: jl(f) for f in glob.glob(str(AD / '*.json'))}


def check_quests(defs, reg, inv):
    errs = []

    def bad(m):
        errs.append(m)
    if set(defs) != set(IDS):
        bad('definition id set differs from the Expansion-2 job chains: missing %s extra %s' % (sorted(set(IDS) - set(defs))[:5], sorted(set(defs) - set(IDS))[:5]))
    if {x['questId'] for x in inv['quests']} != set(IDS):
        bad('inventory ids differ')
    for q, d in defs.items():
        s = qsheet.get(q)
        if not s:
            bad('%d: no Quest sheet row' % q)
            continue
        if not (d['name'] == s['Name'] and d['level'] == s['ClassJobLevel[0]'] and s['Expansion'] == 2):
            bad('%d: name/level/expansion differ from the Quest sheet' % q)
        if d['requirements']['previous'] != [p for p in (s['PreviousQuest[0]'], s['PreviousQuest[1]'], s['PreviousQuest[2]']) if p]:
            bad('%d: previous quests differ from the Quest sheet' % q)
        if d['job'] != IDS.get(q):
            bad('%d: job %s != chain %s' % (q, d['job'], IDS.get(q)))
        for who in ('issuer', 'receiver'):
            e = enpc.get(d[who]['enpcBaseId'])
            if e is None:      # a non-ENpc target (placeholder location such as 啟程之地 / 指定地點): not a sheet NPC name, only the id is recorded
                continue
            if e['Singular'] != d[who]['name']:
                bad('%d: %s name %r not the ENpcResident row' % (q, who, d[who]['name']))
        for st in d['steps']:
            for t in st['targets']:
                if t['kind'] == 'ENpcResident' and t.get('name') and enpc.get(t['id'], {}).get('Singular') != t['name']:
                    bad('%d: step %s target %r not the ENpcResident row' % (q, st['seq'], t['name']))
            for k in st.get('kills', []):
                if k.get('bnpcName') is not None or k.get('displayName') != 'OPEN':
                    bad('%d: kill %s claims a bound BNpcName without kill-binding evidence' % (q, k))
        caps = set(d['capabilities'])
        details = ' '.join(b.get('detail', '') for b in d['e27']['blockers'] if b['kind'] == 'capability')
        for c in caps - SERVED:
            if c not in details:
                bad('%d: closed capability %s has no blocker' % (q, c))
        for b in d['e27']['blockers']:
            if b['kind'] == 'capability' and b['detail'] in SERVED:
                bad('%d: blocker names a served capability %s' % (q, b['detail']))
        terr = {b['territoryId'] for b in d['e27']['blockers'] if b['kind'] == 'territory'}
        if any(t in served_terr for t in terr):
            bad('%d: territory blocker on a served territory' % q)
        if d['e27']['registered'] or d['e27']['enabled']:
            bad('%d: definition claims registered/enabled' % q)
        if q in playable:
            bad('%d: shadows a playable.json entry' % q)
        if d['e27']['decision'] == '接' and d['e27']['blockers']:
            bad('%d: decision 接 with blockers' % q)
        kinds = {b['kind'] for b in d['e27']['blockers']}
        if set(d['e27']['blockerKinds']) != kinds:
            bad('%d: blockerKinds differ from blockers' % q)
        if (d['job'] not in CLASSJOB_IDS) != ('job-not-modelled' in kinds):
            bad('%d: job-not-modelled blocker disagrees with ClassJobIds' % q)
        cat = d['requirements']['categoryName']
        if (d['job'] not in CATEGORY_JOBS.get(cat, [])) != ('category-unrestricted' in kinds):
            bad('%d: category-unrestricted blocker disagrees with CategoryJobs' % q)
        grant = bool(d['rewards'].get('unlockParams')) and any(u['instruction'] in ('HOW_TO_JOB', 'UNLOCK_IMAGE_JOBCHANGE', 'UNLOCK_IMAGE_CLASS', 'HOW_TO_CLASS_CHANGE') for u in d['rewards']['unlockParams']) and any(i['name'].endswith('之證') for i in d['rewards']['items'])
        if grant != ('job-grant-not-modelled' in kinds):
            bad('%d: job-grant blocker disagrees with the reward' % q)
        if bool(d['rewards'].get('action')) != ('quest-gated-action' in kinds):
            bad('%d: quest-gated-action blocker disagrees with the reward action' % q)
        if (d['level'] > MAX_LEVEL) != ('level-above-list-cap' in kinds):
            bad('%d: level-above-list-cap blocker' % q)
        dec = d['e27']['decision']
        if dec == '要改' and (kinds & STRUCTURAL):
            bad('%d: decision 要改 with structural blockers %s' % (q, sorted(kinds & STRUCTURAL)))
        if dec == '先留' and not (kinds & STRUCTURAL):
            bad('%d: decision 先留 without a structural blocker' % q)
        if 'nearest' in d['e27']['decisionReason'] and (kinds & STRUCTURAL or grant):
            bad('%d: claims nearest-to-registrable with job/structural blockers' % q)
        prev = d['requirements']['previous']
        if prev and any(p not in playable for p in prev) and not any(b['kind'] == 'prerequisite' for b in d['e27']['blockers']) and d['requirements']['previousJoin'] != 'any':
            bad('%d: prerequisite not in playable.json but no prerequisite blocker' % q)
        if d['level'] > 60 and not any(b['kind'] == 'quest-exp-table' for b in d['e27']['blockers']):
            bad('%d: Lv>60 without the quest-exp-table blocker' % q)
    want = sorted(q for q, d in defs.items() if not d['e27']['blockers'])
    if reg['quests'] != want:
        bad('register.quests %s != zero-blocker quests %s' % (reg['quests'], want))
    for q in reg['quests']:
        d = defs[q]
        if set(d['capabilities']) - SERVED or d['questBattles'] or d['instances']:
            bad('%d registered with a closed capability' % q)
    if sorted(x['questId'] for x in reg['heldNoDefinition']) != sorted(set(ALL) - set(IDS)):
        bad('heldNoDefinition does not partition the crafter/gatherer + BLU quests')
    if any(x['job'] not in CRAFT and x['job'] not in LIMITED for x in reg['heldNoDefinition']):
        bad('heldNoDefinition holds a combat job quest')
    if {x['questId'] for x in reg['notRegistered']} != set(defs) - set(reg['quests']):
        bad('register.notRegistered does not cover the rest')
    if set(reg['served']['capabilities']) != STATIC:
        bad('register served capabilities differ from ClientQuests.cs')
    sc = reg['scope']
    if sc['total'] != len(ALL) or sc['combatJobs'] != len(IDS) or sc['combatJobs'] + sc['crafterGatherer'] + sc['limited'] != sc['total']:
        bad('scope counts inconsistent')
    if sc['crafterGatherer'] != sum(1 for q in ALL if ALL[q] in CRAFT):
        bad('crafterGatherer count')
    return errs


def check_abilities(tabs):
    errs = []

    def bad(m):
        errs.append(m)
    idx = tabs.get('index')
    if not idx:
        return ['no index.json']
    jobs = [j['job'] for j in idx['jobs']]
    if sorted(jobs) != sorted(t for t in tabs if t != 'index'):
        bad('index jobs differ from files')
    if idx['problems']:
        bad('builder recorded problems: %s' % idx['problems'][:3])
    for ab in jobs:
        t = tabs.get(ab)
        if not t:
            bad('%s: missing file' % ab)
            continue
        g = gen_index[ab]
        pid = gen_index[g['parentAbbr']]['id'] if g['parentAbbr'] else None
        lo, hi = t['levelRange']
        listed = set()
        for a in t['actions']:
            r = A.get(a['actionId'])
            listed.add(a['actionId'])
            if not r:
                bad('%s %d: no Action row' % (ab, a['actionId']))
                continue
            ok = (r['Name'] == a['name'] and r['ClassJobLevel'] == a['level'] and abs(r['Cast100ms'] / 10 - a['castSeconds']) < 1e-6 and abs(r['Recast100ms'] / 10 - a['recastSeconds']) < 1e-6
                  and r['PrimaryCostType'] == a['cost']['type'] and r['PrimaryCostValue'] == a['cost']['value'] and r['Range'] == a['rangeMeters'] and r['CooldownGroup'] == a['cooldownGroup']
                  and not r['IsPvP'] and lo <= r['ClassJobLevel'] <= hi
                  and ((r['IsPlayerAction'] and (r['ClassJob'] in (g['id'], pid) or r['IsRoleAction'])) or (not r['IsPlayerAction'] and a['questGrantedFollowUp'] and ALL.get(r['UnlockLink']) == ab)))
            if not ok:
                bad('%s %d %s: differs from the Action sheet row' % (ab, a['actionId'], a['name']))
            if a['cost']['type'] == 3 and a['cost']['mp'] != a['cost']['value'] * 100:
                bad('%s %d: mp derivation' % (ab, a['actionId']))
            if r['UnlockLink'] and (a['unlock']['unlockLink'] != r['UnlockLink']):
                bad('%s %d: unlock link differs' % (ab, a['actionId']))
            for q in a['unlock']['rewardOfQuestInThisLane']:
                qq = qsheet.get(q)
                if q not in IDS or not qq:
                    bad('%s %d: reward quest %d is not an Expansion-2 job quest' % (ab, a['actionId'], q))
            if a['combat']['implemented'] != (a['combat']['status'] == 'implemented') or a['combat']['implemented'] != (a['combat']['inCatalog'] or a['combat']['inKitLevelBindings']):
                bad('%s %d: implemented/status disagree' % (ab, a['actionId']))
            if a['combat']['inCatalog'] != (a['actionId'] in CATALOG_IDS.get(ab, set()) or a['actionId'] in CATALOG_IDS.get(g['parentAbbr'] or '', set())):
                bad('%s %d: inCatalog differs from the catalog manifest join' % (ab, a['actionId']))
            if a['startKit'] != (a['level'] < g['startingLevel']):
                bad('%s %d: startKit label' % (ab, a['actionId']))
        for aid, r in A.items():
            if r['ClassJob'] in (g['id'], pid) and lo <= r['ClassJobLevel'] <= hi and r['IsPlayerAction'] and not r['IsPvP'] and aid not in listed:
                bad('%s: sheet row %d %s missing from the table' % (ab, aid, r['Name']))
        for tr in t['traits']:
            r = TR.get(tr['traitId'])
            if not r or r['Name'] != tr['name'] or r['Level'] != tr['level'] or r['ClassJob'] not in (g['id'], pid):
                bad('%s trait %d: differs from the Trait sheet' % (ab, tr['traitId']))
        c = t['counts']
        if c['actions'] != len(t['actions']) or c['implemented'] != sum(1 for a in t['actions'] if a['combat']['implemented']) or c['traits'] != len(t['traits']):
            bad('%s: counts' % ab)
    return errs


def check_links(defs, tabs):
    """Every Quest reward action of a combat job quest sits in that job's table (and the table points back at the quest)."""
    errs = []
    for q, d in defs.items():
        a = d['rewards'].get('action')
        if not a or d['job'] not in tabs:
            continue
        row = next((x for x in tabs[d['job']]['actions'] if x['actionId'] == a['id']), None)
        if row is None:
            errs.append('%d %s: reward action %d %s is not in the %s table' % (q, d['name'], a['id'], a['name'], d['job']))
        elif q not in row['unlock']['rewardOfQuestInThisLane'] or row['name'] != a['name']:
            errs.append('%d: table row for action %d does not point back at the quest or names it differently' % (q, a['id']))
    return errs


defs, reg, inv, tabs = load_all()
errs = check_quests(defs, reg, inv) + check_abilities(tabs) + check_links(defs, tabs)
print('quests: %d definitions, register.quests=%s, notRegistered=%d, servedCapabilityOnly=%d' % (len(defs), reg['quests'], len(reg['notRegistered']), len(reg['servedCapabilityOnly'])))
print('abilities: %d jobs, %d action rows, %d trait rows, implemented %d' % (len(tabs) - 1, sum(len(t['actions']) for k, t in tabs.items() if k != 'index'),
                                                                          sum(len(t['traits']) for k, t in tabs.items() if k != 'index'),
                                                                          sum(t['counts']['implemented'] for k, t in tabs.items() if k != 'index')))
for e in errs[:40]:
    print('FAIL', e)
rc = 1 if errs else 0
if args.negative and not errs:
    cases = []
    d2 = copy.deepcopy(defs); d2[68095]['name'] += 'x'; cases.append(('quest name tampered', check_quests(d2, reg, inv)))
    d2 = copy.deepcopy(defs); d2[68095]['e27']['blockers'] = []; r2 = copy.deepcopy(reg); cases.append(('blockers dropped without register change', check_quests(d2, r2, inv)))
    d2 = copy.deepcopy(defs); q0 = next(q for q in d2 if d2[q]['capabilities'] and set(d2[q]['capabilities']) - SERVED); d2[q0]['e27']['blockers'] = [b for b in d2[q0]['e27']['blockers'] if b['kind'] != 'capability']
    cases.append(('closed capability blocker removed', check_quests(d2, reg, inv)))
    d2 = copy.deepcopy(defs); d2[68095]['e27']['blockers'] = [b for b in d2[68095]['e27']['blockers'] if b['kind'] != 'job-grant-not-modelled']; d2[68095]['e27']['blockerKinds'] = sorted({b['kind'] for b in d2[68095]['e27']['blockers']}); cases.append(('job-grant blocker removed', check_quests(d2, reg, inv)))
    d2 = copy.deepcopy(defs); d2[68095]['e27']['decision'] = '要改'; d2[68095]['e27']['decisionReason'] = 'nearest to registrable'; cases.append(('job-gated quest claimed nearest', check_quests(d2, reg, inv)))
    d2 = copy.deepcopy(defs); d2[68111]['e27']['blockers'] = [b for b in d2[68111]['e27']['blockers'] if b['kind'] != 'quest-gated-action']; d2[68111]['e27']['blockerKinds'] = sorted({b['kind'] for b in d2[68111]['e27']['blockers']}); cases.append(('quest-gated-action blocker removed', check_quests(d2, reg, inv)))
    t3 = copy.deepcopy(tabs); t3['BLM']['actions'][0]['combat']['inCatalog'] = False; cases.append(('implemented flag tampered', check_abilities(t3)))
    d2 = copy.deepcopy(defs); d2[68095]['steps'][0]['targets'][0]['name'] = 'x'; cases.append(('NPC name tampered', check_quests(d2, reg, inv)))
    t2 = copy.deepcopy(tabs); t2['PLD']['actions'].pop(); cases.append(('ability row dropped', check_abilities(t2)))
    t2 = copy.deepcopy(tabs); t2['BLM']['actions'][0]['recastSeconds'] += 1; cases.append(('recast tampered', check_abilities(t2)))
    t2 = copy.deepcopy(tabs); t2['SAM']['traits'][0]['name'] += 'x'; cases.append(('trait name tampered', check_abilities(t2)))
    t2 = copy.deepcopy(tabs); t2['SAM']['actions'] = [x for x in t2['SAM']['actions'] if x['actionId'] != 7497]; cases.append(('reward action missing from table', check_links(defs, t2)))
    for name, e in cases:
        print('negative %-45s %s' % (name, 'FAILS as intended (%d)' % len(e) if e else 'DID NOT FAIL'))
        if not e:
            rc = 1
print('RESULT', 'PASS' if rc == 0 else 'FAIL')
sys.exit(rc)
