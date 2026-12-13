"""E27 lane gap-unlock-2: facts + closed definitions for the 'unlock quests' group (slice index % 2 == 1) of the 2.0 quest status list.

Selection (INFERRED rule, the status file has no group field): work/codex/arr-base/quest-status.json entries whose `reason` contains
"not an MSQ or class/job quest", sorted by questId, index % 2 == 1 -> 20 quests (IDS below; the checker re-derives this list).

Reads only (read-only): the installed TC sheets (Quest, InstanceContent, ContentFinderCondition, Item, EventItem, LogMessage, ENpcResident, Level),
data/original-client/quests/{definitions-e25d,playable}.json, data/story/scenes/<id>.json (decoded scripts), the lane register files of other
lanes under work/e27/lanes (coverage). Writes only to --out. Starts nothing. Engineering data: nothing here was played in the client.

Output: <id>.json for the quests that need only served capabilities (definitions-e25d record + `e27gu2` block with the unlock as pending effects),
unlock-facts.json (one fact row per selected quest incl. classification), register.json (integrator list).

Usage: python -I -B -X utf8 build_gap_unlock_2.py --repo-root <repo> --out <dir>
"""
import argparse
import os
import json
import re
import sys
from pathlib import Path

LANE = 'gap-unlock-2'
IDS = [65632, 65894, 65896, 65967, 66211, 66236, 66238, 66406, 66515, 66572, 66665, 66667, 66669, 66672, 66718, 66751, 66925, 66947, 67061, 67096]
def exd_root(repo):
    default = Path(repo).resolve().parent / 'FINAL FANTASY XIV TC'
    return Path(os.environ.get('E27_EXD') or Path(os.environ.get('E27_TC') or default) / '素材提取/named_tables/exd')


QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'
CFC_SCHEMA = 'state/test-work/story-schemas/ContentFinderCondition.yml'
IC_SCHEMA = 'state/test-work/story-schemas/InstanceContent.yml'
LEVEL_SCHEMA = 'tools/engine_route/town_schemas/Level.yml'
ENPC_SCHEMA = 'tools/engine_route/town_schemas/ENpcResident.yml'
# quests another lane already holds (found in <lane>/register.json, STATUS.md or the lane patch at build time; the checker re-greps)
COVERED = {
    66236: ['open-chocobo (register.json blockedQuests, unlock-quests.json)', 'gap-order-1 (held definition, order-dp pinned)'],
    66238: ['open-chocobo (register.json blockedQuests)', 'gap-order-3 (register.json)'],
    67096: ['open-chocobo (register.json blockedQuests, unlock-quests.json)'],
    66572: ['gap-data-1 (66572.json, status superseded by 70057)'],
    66751: ['gap-data-2 (66751.json, receiver EObj 2003023 Level 4515177 resolved)'],
}
# the quests that need no capability beyond the served ones (accept / talk / report only)
CANDIDATES = [66406, 66515, 66925, 66947]
def served_sets(repo):
    src = (repo / 'src/Reimagined.Runs/ClientQuests.cs').read_text(encoding='utf-8')
    m = re.search(r'FrontServedCapabilities\s*=\s*new HashSet<string>\([^)]*\)\s*\{([^}]*)\}', src)
    host = set(re.findall(r'"([^"]+)"', m.group(1)))
    ef = (repo / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    m2 = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', ef, re.M)
    front = set(re.findall(r"'([^']+)'", m2.group(1)))
    if not host or host != front:
        raise ValueError('Host and front capability sets must agree and be nonempty')
    return host, front


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


class Sheets:
    def __init__(self, repo):
        sys.path.insert(0, str(Path(repo) / 'tools' / 'story'))
        import _msq_schema as S
        self.S, self.repo = S, Path(repo)

    def raw(self, name, ids, schema=None, want=None):
        return self.S.read(exd_root(self.repo), name, (self.repo / schema) if schema else None, rows=None if ids is None else set(ids), want=want)


def quest_params(sh, qid):
    row = sh.raw('Quest', [qid], QUEST_SCHEMA)[qid]
    out = []
    for i in range(128):
        k = 'QuestParams[%d].ScriptInstruction' % i
        if k not in row:
            break
        if row[k]:
            out.append((row[k], row['QuestParams[%d].ScriptArg' % i]))
    return out


def script_markers(story):
    """Unlock / notification steps of the decoded client script: (scene, method, define, define value, condition, text)."""
    out = []
    df = story['defines']
    for sc in story['scenes']:
        for x in sc['steps']:
            m = x.get('method')
            if m not in ('ScreenImage', 'LogMessage', 'SystemTalk'):
                continue
            a = x.get('args')
            define = None
            if isinstance(a, list) and a and isinstance(a[0], dict) and 'define' in a[0]:
                define = a[0]['define']
            row = {'scene': sc['scene'], 'method': m, 'define': define, 'defineValue': (df.get(define) or {}).get('value') if define else None,
                   'condition': x.get('condition')}
            if m == 'SystemTalk':
                row['textKey'] = x.get('textKey')
                row['text'] = x.get('text')
            out.append(row)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    repo, out = Path(a.repo_root), Path(a.out)
    served, _ = served_sets(repo)
    out.mkdir(parents=True, exist_ok=True)
    qdir = repo / 'data/original-client/quests'
    defs = {x['questId']: x for x in jload(qdir / 'definitions-e25d.json')['quests']}
    playable = {x['questId'] for x in jload(qdir / 'playable.json')['quests']}
    sh = Sheets(repo)
    allq = sh.raw('Quest', None, QUEST_SCHEMA)
    q = {i: allq[i] for i in IDS}
    ic = sh.raw('InstanceContent', None, IC_SCHEMA, want={'ContentFinderCondition'})
    cfc = sh.raw('ContentFinderCondition', None, CFC_SCHEMA)
    lm = sh.raw('LogMessage', [3702], None, want={'Column5'})
    names_to_ids = {}
    for k, v in allq.items():
        names_to_ids.setdefault(v['Name'], []).append(k)

    def cfc_of(ic_row):
        c = (ic.get(ic_row) or {}).get('ContentFinderCondition')
        r = cfc.get(c) if c else None
        if not r:
            return None
        return {'instanceContentRow': ic_row, 'cfcRow': c, 'name': r['Name'], 'territoryType': r['TerritoryType'], 'classJobLevelRequired': r['ClassJobLevelRequired'],
                'itemLevelRequired': r['ItemLevelRequired'], 'unlockQuestColumn': r['UnlockQuest'], 'highLevelRoulette': bool(r['HighLevelRoulette']),
                'levelingRoulette': bool(r['LevelingRoulette'])}

    enpc_ids = set()
    for i in IDS:
        enpc_ids |= {q[i]['IssuerStart'], q[i]['TargetEnd']}
    enpc = sh.raw('ENpcResident', [e for e in enpc_ids if e < 2000000], ENPC_SCHEMA, want={'Singular'})

    facts = []
    for qid in IDS:
        r = q[qid]
        story = jload(repo / ('data/story/scenes/%d.json' % qid))
        d = defs[qid]
        iss_name = (enpc.get(r['IssuerStart']) or {}).get('Singular')
        marks = script_markers(story)
        script_ic = {k: v['value'] for k, v in story['defines'].items() if re.fullmatch(r'INSTANCEDUNGEON\d+', k) and v.get('value') is not None}
        step_types = [s['type'] for s in d['steps']]
        retired = (r['IssuerLocation'] == 0 and not iss_name)
        if retired:
            klass = 'retired-variant'
        elif qid in COVERED:
            klass = 'covered-by-other-lane'
        elif r['InstanceContentUnlock']:
            klass = 'instance-unlock'
        elif 'instance-entry' in step_types:
            klass = 'instance-entry'
        else:
            klass = 'other'
        if qid in COVERED and not retired:
            klass = 'covered-by-other-lane'
        # successors of a retired variant: same-name rows, QuestLock links in both directions
        succ = None
        if retired:
            same = [x for x in names_to_ids[r['Name']] if x != qid]
            locks_fwd = [x for x in (r['QuestLock[0]'], r['QuestLock[1]']) if x]
            locks_rev = sorted(k for k, v in allq.items() if qid in (v['QuestLock[0]'], v['QuestLock[1]']))
            succ = {'sameNameRows': same, 'questLockOfThis': locks_fwd, 'rowsLockingThis': locks_rev,
                    'sameNameRowsDetail': [{'questId': x, 'issuerStart': allq[x]['IssuerStart'], 'issuerLocation': allq[x]['IssuerLocation'], 'previous': allq[x]['PreviousQuest[0]']} for x in same]}
        f = {
            'questId': qid, 'name': r['Name'], 'nativeId': r['Id'], 'level': r['ClassJobLevel[0]'], 'class': klass,
            'previous': [x for x in (r['PreviousQuest[0]'], r['PreviousQuest[1]'], r['PreviousQuest[2]']) if x],
            'issuerStart': r['IssuerStart'], 'issuerName': iss_name, 'issuerLocation': r['IssuerLocation'], 'targetEnd': r['TargetEnd'],
            'grandCompany': r['GrandCompany'], 'instanceContentUnlock': r['InstanceContentUnlock'],
            'instanceContentUnlockResolved': cfc_of(r['InstanceContentUnlock']) if r['InstanceContentUnlock'] else None,
            'questInstanceContent': [x for x in (r['InstanceContent[0]'], r['InstanceContent[1]'], r['InstanceContent[2]']) if x],
            'questInstanceContentResolved': [cfc_of(x) for x in (r['InstanceContent[0]'], r['InstanceContent[1]'], r['InstanceContent[2]']) if x],
            'scriptInstanceDungeon': {k: cfc_of(v) for k, v in script_ic.items()},
            'stepTypes': step_types, 'scriptMarkers': marks,
            'successors': succ, 'coveredBy': COVERED.get(qid),
            'inPlayable': qid in playable,
        }
        facts.append(f)
    json.dump({'schema': 'e27-gap-unlock-2/facts/1', 'enabled': False, 'selectionRule': 'quest-status.json reason contains "not an MSQ or class/job quest", sorted by id, index % 2 == 1 (INFERRED)',
               'logMessage3702': lm[3702]['Column5'], 'facts': facts}, open(out / 'unlock-facts.json', 'w', encoding='utf-8', newline='\n'), ensure_ascii=False, indent=1)
    (out / 'unlock-facts.json').open('a', encoding='utf-8', newline='\n').write('\n')

    # ---------------- definitions for the quests that need only served capabilities ----------------
    cand_rows = []
    for qid in CANDIDATES:
        f = next(x for x in facts if x['questId'] == qid)
        rec = json.loads(json.dumps(defs[qid]))
        tokens = []
        for st in rec['steps']:
            if st['type'] not in ('accept', 'talk', 'report'):
                tokens.append(st['type'])
        generator_caps = list(rec.get('capabilities') or [])
        rec['capabilities'] = tokens
        eff = []
        for m in f['scriptMarkers']:
            if m['define'] == 'UNLOCK_IMAGE_DUNGEON':
                eff.append({'kind': 'screen-image', 'scene': m['scene'], 'screenImageRow': m['defineValue'], 'condition': m['condition'], 'label': 'MEASURED-static (decoded script)'})
            elif m['define'] == 'UNLOCK_ADD_NEW_CONTENT_TO_CF':
                eff.append({'kind': 'log-message', 'scene': m['scene'], 'logMessageRow': m['defineValue'], 'text': lm[m['defineValue']]['Column5'], 'condition': m['condition'], 'label': 'MEASURED-static (decoded script + LogMessage sheet)'})
            elif m['define'] == 'SCREENIMAGE1':
                eff.append({'kind': 'screen-image', 'scene': m['scene'], 'screenImageRow': m['defineValue'], 'condition': m['condition'], 'note': 'first Content Finder unlock image', 'label': 'MEASURED-static (decoded script)'})
            elif m['method'] == 'SystemTalk':
                eff.append({'kind': 'system-talk', 'scene': m['scene'], 'textKey': m['textKey'], 'text': m['text'], 'condition': m['condition'], 'label': 'MEASURED-static (decoded script text)'})
        unl = f['instanceContentUnlockResolved']
        pending = [{'kind': 'instance-content-unlock', 'source': 'Quest.InstanceContentUnlock = %d' % f['instanceContentUnlock'], 'instanceContentRow': unl['instanceContentRow'],
                    'cfc': unl['cfcRow'], 'cfcName': unl['name'], 'territoryType': unl['territoryType'], 'classJobLevelRequired': unl['classJobLevelRequired'],
                    'itemLevelRequired': unl['itemLevelRequired'], 'appliesWhen': 'quest complete (QuestReward scene), unless already unlocked', 'status': 'PENDING (no consumer: ClientDuties reads unlock.msqQuest only)', 'label': 'MEASURED (Quest, InstanceContent, ContentFinderCondition rows)'}]
        if any(e.get('note') == 'first Content Finder unlock image' for e in eff):
            pending.append({'kind': 'content-finder-unlock', 'appliesWhen': 'quest complete while IsContentFinderUnlocked() == false', 'status': 'PENDING (where the client stores the unlock is OPEN: docs/original-client-play.md 4264)', 'label': 'MEASURED-static (script condition); packet OPEN'})
        rec['e27gu2'] = {
            'lane': LANE, 'enabled': False, 'status': 'CANDIDATE', 'note': 'definition only; nothing reads this folder; nothing here was played',
            'requiresCapabilities': tokens, 'generatorCapabilities': generator_caps,
            'generatorCapabilityNote': 'instance-duty in generatorCapabilities comes from instances[] (the unlocked duty), not from a step: the steps are accept/report only' if 'instance-duty' in generator_caps else None,
            'servedAtBuild': sorted(served),
            'unlockClass': f['class'], 'pendingEffects': pending, 'scriptEffects': eff,
            'previousStatus': [{'questId': p, 'inPlayable': p in playable, 'inDefinitions': p in defs} for p in rec['requirements']['previous']],
        }
        with open(out / ('%d.json' % qid), 'w', encoding='utf-8', newline='\n') as fh:
            json.dump(rec, fh, ensure_ascii=False, indent=1)
            fh.write('\n')
        cand_rows.append({'questId': qid, 'name': rec['name'], 'level': rec['level'], 'definition': '%d.json' % qid, 'requiresCapabilities': tokens,
                          'previous': rec['requirements']['previous'], 'previousInPlayable': [p in playable for p in rec['requirements']['previous']],
                          'unlocks': {'cfc': unl['cfcRow'], 'name': unl['name']}})
    # ---------------- register ----------------
    by = {f['questId']: f for f in facts}
    items = sh.raw('Item', [9542, 9512, 9513, 9539, 9540, 9544, 9516, 9517], None, want={'Column9'})
    evitems = sh.raw('EventItem', [2001532, 2001533, 2001534, 2001535, 2001540, 2001541, 2001542, 2001543], None, want={'Column0'})
    zodiac = {'65894': {'tradeItems': {str(k): items[k]['Column9'] for k in (9542, 9512, 9513, 9539, 9540)},
                        'eventItems': {str(k): evitems[k]['Column0'] for k in (2001532, 2001533, 2001534, 2001535)}},
              '65896': {'tradeItems': {str(k): items[k]['Column9'] for k in (9539, 9540, 9544, 9516, 9517)},
                        'eventItems': {str(k): evitems[k]['Column0'] for k in (2001540, 2001541, 2001542, 2001543)}}}
    for k, v in zodiac.items():
        v['label'] = 'MEASURED (Quest.QuestParams RITEMn / ITEMn rows, Item and EventItem sheets, names verbatim)'

    def dn(qid):
        return {k: (v or {}).get('name') for k, v in by[qid]['scriptInstanceDungeon'].items()}

    held = [
        {'questId': 65632, 'name': by[65632]['name'], 'class': 'instance-entry (hard Kan\'n sanctuary)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[65632]['previous'], 'duties': dn(65632), 'questSheetInstanceContent': [c['name'] for c in by[65632]['questInstanceContentResolved']],
         'needs': ['instance-duty: quest-driven duty entry for CFC 26 (steps seq 3 and 4 are both instance-entry with the same journal text; whether two clears or one is OPEN)',
                   'prerequisite 70058 (final 2.0 MSQ quest) is not in playable.json'],
         'unlockEvidence': 'scene 5 (talk 比比姆, seq 2) plays ScreenImage 252 + LogMessage 3702 with no condition (MEASURED-static script); text of 3702 = the Content Finder gained new content (MEASURED sheet). CFC 26 has UnlockQuest 0 and the quest has no InstanceContentUnlock: the unlock of CFC 26 by this scene is INFERRED from the message',
         'open': [{'code': 'duty-conflict', 'label': 'OPEN', 'detail': 'Quest.InstanceContent[0] = 9 (古代遺跡喀恩埋沒聖堂, normal) but script INSTANCEDUNGEON0 = 26 (甦醒遺跡喀恩埋沒聖堂) and the journal text names 甦醒遺跡: which duty credits the step is not decided by any local source'}],
         'shortestMeasurement': ['with 70058 done and the quest at seq 2: talk to 比比姆 (territory 146) and watch whether the client plays ScreenImage 252 and shows LogMessage 3702, then open the Content Finder and look for 甦醒遺跡喀恩埋沒聖堂; then clear it and record the packet that advances seq 3 -> 4 -> 255']},
        {'questId': 65967, 'name': by[65967]['name'], 'class': 'instance-entry (hard 放浪神古神殿)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[65967]['previous'], 'duties': dn(65967), 'questSheetInstanceContent': [c['name'] for c in by[65967]['questInstanceContentResolved']],
         'needs': ['instance-duty: quest-driven duty entry for CFC 30 (武裝聖域放浪神古神殿)', 'prerequisite 70058 not in playable.json', 'the sibling unlock quest 66406 (CFC 10) is a candidate of this lane'],
         'unlockEvidence': 'scene 5 (seq 2 talk with 阿巴濟・恰巴濟) plays ScreenImage 265 + LogMessage 3702-class message (define LOG_MESSAGE_ADD_NEW_CONTENT_TO_CF has no value in the decoded script: the message row is OPEN); CFC 30 UnlockQuest 0',
         'open': [{'code': 'duty-conflict', 'label': 'OPEN', 'detail': 'Quest.InstanceContent[0] = 10 (神靈聖域放浪神古神殿) vs script INSTANCEDUNGEON0 = 30 (武裝聖域放浪神古神殿)'},
                  {'code': 'log-message-row', 'label': 'OPEN', 'detail': 'LOG_MESSAGE_ADD_NEW_CONTENT_TO_CF is a define without a value in the decoded script'}],
         'shortestMeasurement': ['at seq 2 talk to the scene-5 actor and record the LogMessage row the client shows; enter CFC 30 from the Content Finder and note whether the quest step is credited']},
        {'questId': 67061, 'name': by[67061]['name'], 'class': 'instance-entry (hard 激戰城塞石衛塔)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[67061]['previous'], 'duties': dn(67061), 'questSheetInstanceContent': [],
         'needs': ['instance-duty: quest-driven entry for CFC 25 激戰城塞石衛塔', 'prerequisite 70058 not in playable.json'],
         'unlockEvidence': 'scene 4 plays ScreenImage 224 + LogMessage 3702 (no condition); CFC 25 UnlockQuest 0, no InstanceContentUnlock (INFERRED unlock by message)',
         'open': [], 'shortestMeasurement': ['at seq 2 (talk 納特朗) watch ScreenImage 224 / LogMessage 3702, then check the Content Finder for CFC 25']},
        {'questId': 66665, 'name': by[66665]['name'], 'class': 'instance-entry (Grand Company, 雙蛇黨)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[66665]['previous'], 'duties': dn(66665), 'grandCompany': 2,
         'needs': ['grand-company membership + rank 7 gate (see open-grand-company lane: gc-table.json gcGatedQuests, rank quests 66664/5/6)', 'instance-duty entry for CFC 13 (unlocked by 66515, a candidate of this lane)', 'Quest.CurrencyRewardCount 1265 (MEASURED; the currency item is INFERRED to be the company seal, item 21) has no grant path'],
         'open': [{'code': 'gc-state', 'label': 'OPEN', 'detail': 'no Grand Company membership/rank state exists (open-grand-company STATUS gap 1)'}],
         'shortestMeasurement': ['as a rank 7 member of the matching company, accept at the officer, talk to 奧菲麗 (territory 155) and enter CFC 13; record the duty-entry packet and the seal grant on report']},
        {'questId': 66667, 'name': by[66667]['name'], 'class': 'instance-entry (Grand Company, 黑渦團)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[66667]['previous'], 'duties': dn(66667), 'grandCompany': 1,
         'needs': ['grand-company membership + rank 8 gate (open-grand-company lane)', 'instance-duty entry for CFC 5 毒霧洞窟黃金谷', 'Quest.CurrencyRewardCount 1366 (MEASURED; currency item INFERRED = company seal, item 20) has no grant path'],
         'open': [{'code': 'gc-state', 'label': 'OPEN', 'detail': 'no Grand Company state'}],
         'shortestMeasurement': ['as rank 8 黑渦團: accept, talk to 威廉姆斯 (155), enter CFC 5, report; record the entry packet and seal grant']},
        {'questId': 66669, 'name': by[66669]['name'], 'class': 'instance-entry (Grand Company, 不滅隊)', 'requiresCapabilities': ['instance-duty'],
         'previous': by[66669]['previous'], 'duties': dn(66669), 'grandCompany': 3,
         'needs': ['grand-company membership + rank 8 gate (open-grand-company lane)', 'instance-duty entry for CFC 5 毒霧洞窟黃金谷', 'Quest.CurrencyRewardCount 1366 (MEASURED; currency item INFERRED = company seal, item 22)'],
         'open': [{'code': 'gc-state', 'label': 'OPEN', 'detail': 'no Grand Company state'}],
         'shortestMeasurement': ['as rank 8 不滅隊: same as 66667 with the 不滅隊 officer 斯威夫特']},
        {'questId': 65894, 'name': by[65894]['name'], 'class': 'relic chain (黃道武器, Zodiac)', 'requiresCapabilities': ['instance-duty', 'hand-over-multi'],
         'previous': by[65894]['previous'], 'duties': dn(65894), 'items': zodiac['65894'],
         'needs': ['instance-duty for 4 duties, each yielding a quest event item (ITEM0..3)', 'multi-item NpcTrade hand-over (steps 1, 3, 5, 6 deliver several items; trade-multi.json is the existing route)', 'relic chain 65892.. (黃道武器 start quest) not in playable.json', 'reward item 9507 (Quest.Reward[0]) a relic stage'],
         'open': [{'code': 'duty-item-drop', 'label': 'OPEN', 'detail': 'how an event item is granted on duty clear (ITEMn <-> INSTANCEDUNGEONn pairing is by index in the script: MEASURED-static; the grant packet is OPEN)'}],
         'shortestMeasurement': ['hand the first set to 蓋丁・斯塔 (156), enter CFC 5 and record how ITEM0 is granted at the final boss/chest']},
        {'questId': 65896, 'name': by[65896]['name'], 'class': 'relic chain (黃道武器, Zodiac)', 'requiresCapabilities': ['instance-duty', 'hand-over-multi'],
         'previous': by[65896]['previous'], 'duties': dn(65896), 'items': zodiac['65896'],
         'needs': ['instance-duty for 4 duties (14, 17, 24, 25) with event items', 'multi-item hand-over', 'prerequisites 65892 and 66676 not in playable.json', 'reward item 9509 (Quest.Reward[0])'],
         'open': [{'code': 'duty-item-drop', 'label': 'OPEN', 'detail': 'as 65894'}],
         'shortestMeasurement': ['as 65894 with 布蘭格維茵 (156) and 艾爾德瓦因 (138)']},
    ]
    retired = []
    for qid, nxt in ((66211, 65781), (66672, 69409), (66718, None)):
        f = by[qid]
        retired.append({'questId': qid, 'name': f['name'], 'class': 'retired-variant', 'issuerStart': f['issuerStart'], 'issuerName': f['issuerName'], 'issuerLocation': f['issuerLocation'],
                        'successors': f['successors'],
                        'successor': nxt, 'successorLabel': ('INFERRED (same Name row; QuestLock link)' if qid == 66211 else 'INFERRED (same Name row, same chain position)') if nxt else 'OPEN: no same-name row and no QuestLock link; the retired chain 66716/66718/66720/66721 has same-name successors 69412 (前往喪靈鐘), 67097 (斯拉佛伯恩的煩惱), 67098 (冒險者行會的委託) but none for 66718',
                        'decision': 'no definition, no placement: the issuer ENpc has an empty name and no Level row, the ToDo text tells the player to abandon the quest and re-accept at the new giver (MEASURED text in definitions-e25d journalText)'})
    reg = {'schema': 'e27-lane-register/1', 'lane': LANE, 'enabled': False,
           'selection': {'rule': 'work/codex/arr-base/quest-status.json reason contains "not an MSQ or class/job quest"; sorted by questId; index % 2 == 1 (INFERRED: the file has no group field)', 'ids': IDS},
           'switch': 'none: data only; nothing reads data/original-client/quests/e27-gap-unlock-2/',
           'servedCapabilitiesAtBuild': sorted(served), 'register': [],
           'registerNote': 'No quest is registered for play. The four candidates need no capability beyond the served ones but still lack a consumer for their unlock effect and (66925, 66947) a reachable prerequisite 70058.',
           'candidates': [dict(c, status='CANDIDATE', open=[
               {'code': 'unlock-consumer', 'label': 'OPEN', 'detail': 'the pending instance-content-unlock has no reader (ClientDuties.cs:34 reads unlock.msqQuest only)'}] + (
               [{'code': 'prerequisite', 'label': 'OPEN', 'detail': 'previous quest %s is in definitions-e25d but not in playable.json' % c['previous']}] if c['previous'] and not all(c['previousInPlayable']) else []) + (
               [{'code': 'scene-map', 'label': 'OPEN', 'detail': 'sceneDispatch speaker-join / join confidence: the report step has two interactions (scene 3 completes, scene 4 does not); measure which scene the client plays'}] if c['questId'] in (66925, 66947) else [])) for c in cand_rows],
           'held': held, 'retired': retired,
           'covered': [{'questId': k, 'name': by[k]['name'], 'by': v} for k, v in COVERED.items()],
           'systemSpec': [
               {'id': 'S1', 'item': 'side-quest duty unlock', 'detail': 'Quest.InstanceContentUnlock (MEASURED) names the duty a plain talk quest unlocks: 66406 -> CFC 10, 66515 -> CFC 13, 66751 -> CFC 19 (gap-data-2), 66947 -> CFC 20, 66925 -> CFC 22. ClientDuties.cs:34 reads only duty.unlock.msqQuest.id and DutyHost.Unlocked (DutyHost.cs:66-69) tests one quest id in QuestsSeen. Needed: an additional unlock quest list per duty (any-of), filled from these rows.', 'label': 'MEASURED + spec'},
               {'id': 'S2', 'item': 'duty files', 'detail': 'data/original-client/duties has no cfc-5/9/10/13/14/19/20/22/25/26/28/30 (cfc-4 and 15 exist). Without a duty file the catalog cannot list the unlocked duty.', 'label': 'MEASURED'},
               {'id': 'S3', 'item': 'Content Finder itself', 'detail': '66406 and 66515 unlock the Content Finder when IsContentFinderUnlocked() == false (ScreenImage 91 + SystemTalk text, MEASURED-static). Where the client stores the unlocked flag is OPEN (docs/original-client-play.md 4264); PlayerSetup currently sends unlock links 1 and 4 only.', 'label': 'MEASURED-static + OPEN'},
               {'id': 'S4', 'item': 'unlock notification', 'detail': 'ScreenImage rows 88 / 83 (UNLOCK_IMAGE_DUNGEON) and LogMessage 3702 are played by the quest scene itself when the front answers the reward scene; no server packet is known to be required (OPEN, not measured).', 'label': 'MEASURED-static + OPEN'},
               {'id': 'S5', 'item': 'retired variants', 'detail': 'never offer 66211, 66672, 66718 (issuer ENpc 1034221 has no name or placement); 66572 likewise (gap-data-1).', 'label': 'MEASURED'},
               {'id': 'S6', 'item': 'duty-entry quests', 'detail': '65632 / 65967 / 67061 need the quest-driven duty entry and the clear credit (CFC 26 / 30 / 25), plus prerequisite 70058. The scene-5/4 ScreenImage + LogMessage at the middle talk step announces the Content Finder entry; the stored unlock is INFERRED.', 'label': 'MEASURED-static + INFERRED'}],
           'merge': ['1. For each candidate whose previous quests are served: append e27-gap-unlock-2/<id>.json to playable.json (drop the e27gu2 block if the loader rejects unknown keys).',
                     '2. Wire S1 before relying on the unlock: until then completing the quest unlocks nothing.',
                     '3. Rerun check_gap_unlock_2.py (it re-derives everything from the sheets).']}
    with open(out / 'register.json', 'w', encoding='utf-8', newline='\n') as fh:
        json.dump(reg, fh, ensure_ascii=False, indent=1)
        fh.write('\n')
    print('wrote', len(cand_rows), 'definitions, unlock-facts.json and register.json to', out)


if __name__ == '__main__':
    main()
