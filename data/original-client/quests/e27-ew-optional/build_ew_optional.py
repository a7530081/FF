"""E27 lane c5-ew-optional: per-quest definition files for named non-main Endwalker quests (Expansion=4) of the Codex optional list (read-only on the repo).

Usage: python -I -B -X utf8 build_ew_optional.py --repo-root <repo> --out <dir> [--exd <TC exd dir>] [--head <label>]
Reads: Quest / JournalGenre / ENpcResident / Item sheets (--exd, default <repo>/../FINAL FANTASY XIV TC/素材提取/named_tables/exd), tools/story/tc-layout.json,
data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/quests/scene-map.json, data/territories/served-index.json,
data/original-client/npcs/*.json, data/original-client/quests/playable.json + definitions-e25c/d.json (listing status only),
src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities). work/codex/ew-base/optional-quests/inventory.json (key new) is a CLUE: the id set is re-derived from the sheet
and the difference is recorded, no value is taken from it.
Writes <out>/<id>.json (one definition per quest), <out>/register.json, <out>/inventory.json. Never starts anything. Engineering data only.

Rules (same as lane x-ew-4, so there is one rule set): a quest may be registered only when (a) every territory it touches has NPC data
(data/original-client/npcs/<t>.json) and every NPC target is an exact base+instance there, (b) every capability token is in FrontServedCapabilities
(guild-join, scene-zone-move, hand-over, cutscene), (c) scene-map.json says complete=true with a basis other than inferred-order, and (d) it has no
quest battle, instance content, enemy or EObj / area / emote step. Pending unlock effects do not block (same precedent as gap-unlock-1) but are recorded.
"""
import argparse
import hashlib
import json
import os
import re
import sys
from collections import defaultdict
from pathlib import Path

LANE = 'c5-ew-optional'
SCHEMA = 'e27-ew-optional-definition/1'
# JournalGenre ids taken (names are read from the sheet and recorded; the grouping label is INFERRED from the genre name and ToDo text).
TAKE_GENRES = [0, 22, 28, 29, 30, 76, 79, 83, 84, 95, 100, 103, 105, 106, 107, 108, 202, 203, 204, 205, 206, 207]
# FINAL (WAVE5-SUMMARY 0.4 'jobs lane wins'): role quests 219-224 (69638-69667, 70115-70118) are owned by c5-ew-jobs, not defined here.
# Genres left to an owning lane: beast tribes (c5-sys-beast-tribes owns the tribe quest ladder; genres 67-72 are the Expansion 4 tribe story/daily genres).
OWNED_ELSEWHERE_GENRES = {g: 'c5-sys-beast-tribes' for g in (67, 68, 69, 70, 71, 72)}
OWNED_ELSEWHERE_GENRES.update({g: 'c5-ew-jobs' for g in (219, 220, 221, 222, 223, 224)})
OWNED_ELSEWHERE_IDS = {}
JOB_GENRES = {191: 'new job quest (賢者): job lanes', 192: 'new job quest (奪魂者): job lanes'}
ZONE_SIDE_GENRES = [130, 135, 138, 139, 140, 141, 142, 143, 144, 145]   # zone side quests: classified in a summary, not defined
CATEGORY = {   # INFERRED label from the JournalGenre name (sheet) - a grouping aid only
    0: 'feature-unlock / misc', 22: 'raid-chain: omega (alliance/raid side)', 28: 'raid-chain: pandaemonium', 29: 'raid-chain: pandaemonium side', 30: 'raid / trial chain: eorzean myth',
    76: 'ally quests', 79: 'story side chain: new adventures', 83: 'story side chain: hildibrand', 84: 'relic weapon chain: manderville', 95: 'custom deliveries: tataru shop',
    100: 'crafting/gathering tool quests: moen', 103: 'eureka chain', 105: 'island sanctuary quests', 106: 'variant/criterion dungeon quests', 107: 'cosmic exploration story', 108: 'cosmic exploration side',
    202: 'sarean university faculty: archaeology', 203: 'sarean university faculty: astronomy', 204: 'sarean university faculty: medicine', 205: 'sarean university faculty: culture',
    206: 'sarean university faculty: aetherology', 207: 'sarean university story',
    219: 'role quests: tank', 220: 'role quests: healer', 221: 'role quests: melee', 222: 'role quests: physical ranged', 223: 'role quests: magical ranged', 224: 'role story quests',
}
CAP_CLOSED_REASON = {
    'eobj-interact': 'object / area step is not served (no EObj or area-marker dispatch in the front)',
    'event-enemies': 'enemy kill step is not served; BNpcName has no placement evidence in the quest layer',
    'quest-battle': 'quest battle is not served for these ids',
    'instance-duty': 'duty entry / result machinery has no file for this duty',
    'emote': 'emote objective is not served',
}
GLYPHS = ''


def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


def dump(obj, p):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, indent=1)
        f.write('\n')


def served_capabilities(root):
    cs = open(os.path.join(root, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
    line = next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)
    return set(re.findall(r'"([^"]+)"', line))


class Ctx:
    def __init__(self, root, exd):
        self.root, self.exd = os.path.abspath(root), Path(exd)
        sys.path.insert(0, os.path.join(self.root, 'tools', 'story'))
        import _msq_schema as sheets
        self.sheets = sheets
        layout = jload(os.path.join(self.root, 'tools', 'story', 'tc-layout.json'))['sheets']['Quest']
        assert hashlib.sha256(open(self.exd / 'Quest.exh', 'rb').read()).hexdigest() == layout['headerSha256'], 'Quest.exh hash differs from tc-layout.json'
        physical = {(k, o): n for n, k, o, _ in sheets.named_columns(self.exd, 'Quest', None)[1]}
        col = {physical[tuple(v)]: k for k, v in layout['fields'].items()}
        sheets.MISSING_PAGES.clear()
        self.quest = {i: {col[c]: v for c, v in r.items() if c in col} for i, r in sheets.read(self.exd, 'Quest', want=set(col)).items()}
        self.tree = sheets.read(self.exd, 'ScenarioTree', want={'Column0', 'Column6'})
        self.genre = sheets.read(self.exd, 'JournalGenre', want={'Column3'})
        self.enpc = sheets.read(self.exd, 'ENpcResident', want={'Column0'})
        self.tterr = sheets.read(self.exd, 'TerritoryType', want={'Column0', 'Column1', 'Column5'})
        self.place = sheets.read(self.exd, 'PlaceName', want={'Column0'})
        assert not sheets.MISSING_PAGES
        self.served = served_capabilities(self.root)
        from e27_defaults import snapshot
        declared, self.default_npcs = snapshot(self.root)
        if self.served != declared:
            raise ValueError('Capability drift')
        self.scene_map = jload(os.path.join(self.root, 'data', 'story', 'quests', 'scene-map.json'))['quests']
        self.authority = {v['territoryId']: dict(bg=k, **v) for k, v in jload(os.path.join(self.root, 'data', 'territories', 'served-index.json'))['territories'].items()}
        self._np = {}
        d = os.path.join(self.root, 'data', 'original-client', 'quests')
        self.playable = {q['questId'] for q in jload(os.path.join(d, 'playable.json'))['quests']}
        self.defined = set()
        for n in ('definitions-e25c.json', 'definitions-e25d.json'):
            if os.path.isfile(os.path.join(d, n)):
                x = jload(os.path.join(d, n))
                self.defined |= {q['questId'] for q in (x['quests'] if isinstance(x, dict) else x)}
        self.ew_msq = {i for i, q in self.quest.items() if q.get('Expansion') == 4 and q.get('JournalGenre') in (11, 12) and i in self.tree}
        self.scene_plan = {int(f[:-5]) for f in os.listdir(os.path.join(d, 'scenes')) if f.endswith('.json') and f[:-5].isdigit()}

    def npcs(self, t):
        if t not in self._np:
            p = os.path.join(self.root, 'data', 'original-client', 'npcs', '%d.json' % t)
            if t in self.default_npcs:
                d = jload(p)
                self._np[t] = ({(n['enpcBaseId'], n['instanceId']) for n in d.get('npcs', [])}, {(n['eobjBaseId'], n['instanceId']) for n in d.get('eobjs', [])})
            else:
                self._np[t] = None
        return self._np[t]

    def terr_row(self, t):
        r = self.tterr[t]
        a = self.authority.get(t) or {}
        return dict(id=t, bg=r['Column0'], bgPath=r['Column1'], placeNameId=r['Column5'], placeName=self.place.get(r['Column5'], {}).get('Column0') or None,
                    npcData=self.npcs(t) is not None, authorityServed=a.get('served'))

    def source_ids(self):
        """Quest ids of the slice, re-derived from the sheet: Expansion=1, named, no ScenarioTree row, JournalGenre in TAKE_GENRES."""
        ids = [i for i, q in self.quest.items() if q.get('Expansion') == 4 and q.get('Name') and i not in self.tree and q.get('JournalGenre') in TAKE_GENRES
               and i not in OWNED_ELSEWHERE_IDS]
        return sorted(ids, key=lambda i: (TAKE_GENRES.index(self.quest[i]['JournalGenre']), self.quest[i]['SortKey'] if 'SortKey' in self.quest[i] else 0, i))

    def counts_elsewhere(self):
        out = {}
        for i, q in self.quest.items():
            if q.get('Expansion') == 4 and q.get('Name') and i not in self.tree:
                g = q.get('JournalGenre')
                if g in OWNED_ELSEWHERE_GENRES:
                    out.setdefault('owned:%s' % OWNED_ELSEWHERE_GENRES[g], []).append(i)
                elif g in JOB_GENRES:
                    out.setdefault('job-lanes:genre %d' % g, []).append(i)
                elif g in ZONE_SIDE_GENRES:
                    out.setdefault('zone-side-summary-only', []).append(i)
                elif g not in TAKE_GENRES:
                    out.setdefault('other-genre', []).append(i)
        return {k: len(v) for k, v in sorted(out.items())}

    def zone_side_ids(self):
        return sorted(i for i, q in self.quest.items() if q.get('Expansion') == 4 and q.get('Name') and i not in self.tree and q.get('JournalGenre') in ZONE_SIDE_GENRES)


def endpoint(c, x):
    """issuer / receiver as an endpoint: ENpc ids stay NPC ids, anything else keeps its kind and is never filed as an NPC (xrev-蒼天-b correction 1)."""
    if not x:
        return dict(kind=None, id=None, name=None, territoryId=None, levelRow=None, position=None, exactInstance=False, evidence='OPEN: no endpoint')
    pl = x.get('placement') or {}
    t = pl.get('territoryId')
    ex = bool(t and c.npcs(t) and (x['id'], pl.get('levelId')) in c.npcs(t)[0 if x['kind'] == 'ENpcResident' else 1])
    return dict(kind=x['kind'], id=x['id'], name=x['name'], territoryId=t, levelRow=pl.get('levelId'), position=pl.get('position'), exactInstance=ex,
                evidence='client-sheet (Quest.IssuerStart/IssuerLocation/TargetEnd -> Level)')


def build_quest(c, qid, terrs):
    p = jload(os.path.join(c.root, 'data', 'story', 'quests', 'quests', '%d.json' % qid))
    sc = jload(os.path.join(c.root, 'data', 'story', 'scenes', '%d.json' % qid))
    qs = c.quest[qid]
    req = p['requirements']
    issuer, receiver = endpoint(c, p['issuer']), endpoint(c, p['target'])
    steps = defaultdict(list)
    for t in p['objectives']['todos']:
        steps[t['completesSeq']].append(t)
    journal = {r['key']: r['text'] for r in p['text']['journal']}
    seqs = sorted(set(steps) | {0, 255})
    stl = []
    for seq in seqs:
        kinds, enpcs, eobjs, kills = set(), [], [], []
        for t in steps.get(seq, []):
            roles = {(x['kind'], x['role']) for x in t['targets']}
            for x in t['targets']:
                pls = [d for d in t['levelDetails'] if d and d.get('object') == x['id']]
                if x['kind'] == 'ENpcResident' and x['role'] == 'target':
                    enpcs.append(dict(enpcBaseId=x['id'], name=x['name'], placements=[dict(territoryId=d['territoryId'], levelRow=d['levelId'], position=d['position'],
                                      exactInstance=bool(c.npcs(d['territoryId']) and (x['id'], d['levelId']) in c.npcs(d['territoryId'])[0])) for d in pls]))
                elif x['kind'] == 'EObj' and x['role'] != 'area-target':
                    eobjs.append(dict(eobjId=x['id'], name=x['name'], placements=[dict(territoryId=d['territoryId'], levelRow=d['levelId'], position=d['position']) for d in pls]))
                elif x['kind'] == 'BNpcBase':
                    kills.append(dict(bnpcBaseId=x['id'], layoutInstanceId=x.get('layoutInstanceId'), bnpcNameId=None,
                                      evidence='OPEN: BNpcName not bound (no placement evidence in the quest layer: %s)' % x.get('bnpcNameBasis')))
            if ('BNpcBase', 'enemy') in roles:
                kinds.add('kill')
            if any(k == 'EObj' and rl != 'area-target' for k, rl in roles):
                kinds.add('interact-eobj')
            if any(rl == 'area-target' for k, rl in roles) or any(d and d.get('levelType') == 51 for d in t['levelDetails']):
                kinds.add('area')
            if any(k == 'ENpcResident' and rl == 'target' for k, rl in roles):
                kinds.add('talk')
            if any(k == 'special' for k, rl in roles):
                kinds.add('special')
            if t['standingBy']:
                kinds.add('standby')
            for d in t['levelDetails']:
                if d and d.get('territoryId'):
                    terrs.setdefault(d['territoryId'], set()).add(qid)
        if seq == 0:
            stype = 'accept'
            if issuer['kind'] == 'ENpcResident':
                enpcs = [dict(enpcBaseId=issuer['id'], name=issuer['name'], placements=[dict(territoryId=issuer['territoryId'], levelRow=issuer['levelRow'], position=issuer['position'],
                                                                                          exactInstance=issuer['exactInstance'])])]
            elif issuer['kind'] == 'EObj':
                eobjs.append(dict(eobjId=issuer['id'], name=issuer['name'], placements=[dict(territoryId=issuer['territoryId'], levelRow=issuer['levelRow'], position=issuer['position'])]))
                kinds.add('interact-eobj')
        elif seq == 255 and not steps.get(255):
            stype = 'report'
            if receiver['kind'] == 'ENpcResident':
                enpcs = [dict(enpcBaseId=receiver['id'], name=receiver['name'], placements=[dict(territoryId=receiver['territoryId'], levelRow=receiver['levelRow'],
                                                                                              position=receiver['position'], exactInstance=receiver['exactInstance'])])]
            elif receiver['kind'] == 'EObj':
                eobjs.append(dict(eobjId=receiver['id'], name=receiver['name'], placements=[dict(territoryId=receiver['territoryId'], levelRow=receiver['levelRow'], position=receiver['position'])]))
                kinds.add('interact-eobj')
        else:
            stype = 'talk' if kinds == {'talk'} else 'report' if (seq == 255 and kinds <= {'talk'}) else 'unresolved'
        if seq == 255 and steps.get(255) and stype == 'talk':
            stype = 'report'
        stl.append(dict(seq=seq, type=stype, kinds=sorted(kinds), targetEnpc=enpcs, targetEobj=eobjs, kills=kills,
                        todos=[dict(index=t['index'], text=t['text'], qty=t['qty']) for t in steps.get(seq, [])], interactions=[], scenes=[],
                        journalText=journal.get('SEQ_%02d' % seq)))
    for x in (p['issuer'], p['target']):
        if x and (x.get('placement') or {}).get('territoryId'):
            terrs.setdefault(x['placement']['territoryId'], set()).add(qid)
    for t in p['territories']:
        terrs.setdefault(t['id'], set()).add(qid)
    for t in p['content']['territoryParams']:
        terrs.setdefault(t['territoryId'], set()).add(qid)
    for pr in p['content']['popRanges']:
        t = (pr.get('levelRow') or {}).get('territoryId')
        if t:
            terrs.setdefault(t, set()).add(qid)
    for ic in p['content']['instanceContent']:
        if ic.get('territoryId'):
            terrs.setdefault(ic['territoryId'], set()).add(qid)
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            if x['kind'] in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'system_talk', 'move', 'spawn', 'despawn'):
                sk[x['kind']].append(s['scene'])
    kinds_flat = {k for s in stl for k in s['kinds']}
    caps = set()
    if 'kill' in kinds_flat:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat or 'special' in kinds_flat:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s in stl for t in s['todos']):
        caps.add('emote')
    if p['content']['questBattles']:
        caps.add('quest-battle')
    if p['content']['instanceContent'] or 'special' in kinds_flat:
        caps.add('instance-duty')
    if p['cutscenes']:
        caps.add('cutscene')
    if 'trade' in sk:
        caps.add('hand-over')
    m = c.scene_map[str(qid)]
    rw = p['rewards']
    effects = []
    if rw['instanceContentUnlock']:
        effects.append(dict(kind='duty-unlock', detail=rw['instanceContentUnlock'], label='MEASURED (Quest.InstanceContentUnlock via data/story projection)'))
    for u in rw['unlocks']:
        effects.append(dict(kind='unlock-param', detail=u, label='INFERRED (instruction name only)'))
    for k in ('systemReward', 'emote', 'action', 'currency', 'otherReward', 'gcTypeReward'):
        if rw.get(k):
            effects.append(dict(kind=k, detail=rw[k], label='MEASURED (Quest reward column)'))
    for g in rw['generalActions']:
        effects.append(dict(kind='general-action', detail=g, label='MEASURED (Quest reward column)'))
    for u in p['unlockParams']:
        effects.append(dict(kind='unlock-param', detail=u, label='MEASURED (QuestParams instruction); meaning OPEN'))
    prev = [x['id'] for x in req['previousQuests']]
    prev_status = []
    for pid in prev:
        st = 'playable-listed' if pid in c.playable else 'defined-e25' if pid in c.defined else 'ew-main-scenario' if pid in c.ew_msq else 'this-lane' if pid in c.lane_ids else 'other-unlisted'
        prev_status.append(dict(id=pid, name=next((x['name'] for x in req['previousQuests'] if x['id'] == pid), None), status=st))
    d = dict(
        schema=SCHEMA, questId=qid, name=p['name'], nativeId=p['nativeId'], level=req['classJobLevel'], genre=(c.genre[qs['JournalGenre']]['Column3'] or ''),
        genreId=qs['JournalGenre'], category='genre %d %s (JournalGenre sheet name; grouping label only)' % (qs['JournalGenre'], c.genre[qs['JournalGenre']]['Column3']), groups=['optional:endwalker', 'genre:%d' % qs['JournalGenre']],
        requirements=dict(categoryName=req['classJobCategory']['name'], categoryId=req['classJobCategory']['id'], startClassJobId=(req['startClassVariant'] or {}).get('classJobId'),
                          previous=prev, previousJoin=req['previousQuestJoinMeaning'], questLock=req['questLock'], grandCompany=req['grandCompany'],
                          grandCompanyRank=req['grandCompanyRank'], evidence='client-sheet'),
        previousStatus=prev_status,
        issuer=issuer, receiver=receiver, steps=stl,
        rewards=dict(gil=rw['gil'], expFactor=rw['expFactor'], expAmount=None, items=rw['items'], optionalItems=rw['optionalItems'], systemRewards=rw['systemReward'], evidence='client-sheet'),
        instances=[dict(cfcId=i['cfcId'], instanceContentId=i['instanceContentId'], name=i['name'], territoryId=i['territoryId'], levelRequired=i['levelRequired'], evidence='client-sheet')
                   for i in p['content']['instanceContent']],
        questBattles=[dict(q) for q in p['content']['questBattles']],
        itemsUsed=[dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']],
        cutscenes=[dict(instruction=x['instruction'], cutsceneId=x['cutsceneId']) for x in p['cutscenes']],
        capabilities=sorted(caps), sceneMapFile=None, sceneSchema=2, enabled=False, clientEvidenceComplete=False,
        sceneDispatch=dict(complete=m['complete'], basis=m['basis'], acceptScenes=(m.get('accept') or {}).get('scenes'), turnInScene=(m.get('turnIn') or {}).get('scene'),
                           unassignedScenes=m['unassignedScenes'],
                           steps=[dict(todoIndex=s['todoIndex'], kind=s['kind'], id=s['id'], name=s['name'], scenes=s['scenes'], basis=s['basis']) for s in m['steps']],
                           source='data/story/quests/scene-map.json (client-lua-static; the dispatch itself is server logic and is not in the client)'),
        scriptKinds={k: sorted(set(v)) for k, v in sorted(sk.items())},
        pendingEffects=effects,
        gates=['OPEN: no front scene plan (data/original-client/quests/scenes/%d.json) and no client evidence' % qid],
    )
    return d, p


def classify(c, d, TERR):
    caps = set(d['capabilities'])
    closed = sorted(caps - c.served)
    terr = sorted({pl['territoryId'] for s in d['steps'] for t in s['targetEnpc'] + s['targetEobj'] for pl in t['placements'] if pl.get('territoryId')} |
                  {x['territoryId'] for x in (d['issuer'], d['receiver']) if x['territoryId']} | {i['territoryId'] for i in d['instances'] if i['territoryId']})
    unserved = [t for t in terr if not TERR[t]['npcData']]
    kinds, blockers = [], []
    if unserved:
        kinds.append('territory-not-served')
        blockers.append('territory without NPC data in data/original-client/npcs: ' + ', '.join('%d %s' % (t, TERR[t]['placeName']) for t in unserved))
    if closed:
        kinds.append('unserved-capability')
        blockers.append('closed capability: ' + ', '.join('%s (%s)' % (x, CAP_CLOSED_REASON[x]) for x in closed))
    if any(d[k]['kind'] not in (None, 'ENpcResident') for k in ('issuer', 'receiver')):
        kinds.append('non-npc-endpoint')
        blockers.append('issuer / receiver is not an ENpcResident: %s' % [(k, d[k]['kind'], d[k]['name']) for k in ('issuer', 'receiver') if d[k]['kind'] not in (None, 'ENpcResident')])
    for k in ('issuer', 'receiver'):
        if d[k]['kind'] == 'ENpcResident' and d[k]['name'] == '':
            kinds.append('npc-name-empty')
            blockers.append('%s ENpcResident %s has an empty name in the sheet (name stays OPEN)' % (k, d[k]['id']))
    for qb in d['questBattles']:
        blockers.append('quest battle %s' % json.dumps(qb, ensure_ascii=False))
    for ic in d['instances']:
        blockers.append('instance content %s %s' % (ic['cfcId'], ic['name']))
    if any(k['evidence'].startswith('OPEN') for s in d['steps'] for k in s['kills']):
        kinds.append('enemy-name-unbound')
    bad = [(s['seq'], t['name'], pl['territoryId']) for s in d['steps'] for t in s['targetEnpc'] for pl in t['placements'] if not pl['exactInstance'] and TERR.get(pl['territoryId'], {}).get('npcData')]
    if not unserved and bad:
        kinds.append('placement-not-exact')
        blockers.append('NPC target placements without an exact base+instance in the NPC data: %s' % bad)
    unresolved = [s['seq'] for s in d['steps'] if s['type'] == 'unresolved']
    if unresolved:
        kinds.append('unresolved-step')
        blockers.append('steps with no typed rule (area / special / mixed targets): %s' % unresolved)
    sd = d['sceneDispatch']
    if not sd['complete']:
        kinds.append('scene-dispatch-open')
        blockers.append('scene-map.json complete=false (steps without scene: %s; %d unassigned scenes)' % ([s['name'] for s in sd['steps'] if not s['scenes']], len(sd['unassignedScenes'])))
    elif sd['basis'] == 'inferred-order':
        kinds.append('scene-dispatch-inferred')
        blockers.append('scene dispatch only inferred-order in scene-map.json')
    kinds = sorted(set(kinds))
    registrable = not blockers and not unserved
    if registrable:
        decision = '接'
    elif not closed and not d['questBattles'] and not d['instances'] and 'non-npc-endpoint' not in kinds and 'unresolved-step' not in kinds:
        decision = '要改'
    else:
        decision = '先留'
    return dict(territories=terr, unservedTerritories=unserved, closedCapabilities=closed, blockers=blockers, blockerKinds=kinds, registrable=registrable, decision=decision)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--exd', default=None)
    ap.add_argument('--head', default='')
    a = ap.parse_args()
    exd = a.exd or os.path.join(os.path.dirname(os.path.abspath(a.repo_root)), 'FINAL FANTASY XIV TC', '素材提取', 'named_tables', 'exd')
    c = Ctx(a.repo_root, exd)
    ids = c.source_ids()
    c.lane_ids = set(ids)
    clue_p = os.path.join(c.root, 'work', 'codex', 'ew-base', 'optional-quests', 'inventory.json')
    clue = {int(k) for k in jload(clue_p)['new']} if os.path.isfile(clue_p) else set()
    terrs, defs, bodies = {}, {}, {}
    for qid in ids:
        defs[qid], bodies[qid] = build_quest(c, qid, terrs)
    zdefs = {}
    zids = c.zone_side_ids()
    for qid in zids:
        zdefs[qid], _ = build_quest(c, qid, terrs)
    TERR = {t: c.terr_row(t) for t in sorted(terrs)}
    for qid, d in defs.items():
        info = classify(c, d, TERR)
        d['e27ewo'] = dict(
            lane=LANE, decision=info['decision'], registrable=info['registrable'], blockerKinds=info['blockerKinds'], blockers=info['blockers'], territories=info['territories'],
            closedCapabilities=info['closedCapabilities'], unservedTerritories=info['unservedTerritories'],
            needsTestGrant=[x['id'] for x in d['previousStatus'] if x['status'] != 'playable-listed'],
            frontScenePlan=qid in c.scene_plan, sourceRule='Codex ew-base/optional-quests list (clue) re-derived from the Quest sheet; rules = lane x-ew-4 (same rule set as c5-hw-optional)')
        dump(d, os.path.join(a.out, '%d.json' % qid))
    zsum = defaultdict(lambda: defaultdict(int))
    zregistrable, zonly = [], []
    for qid, d in zdefs.items():
        info = classify(c, d, TERR)
        g = d['genreId']
        zsum[g]['quests'] += 1
        zsum[g]['name'] = d['genre']
        zsum[g]['decision:' + info['decision']] += 1
        for k in info['blockerKinds']:
            zsum[g]['blocker:' + k] += 1
        if info['registrable']:
            zregistrable.append(qid)
        if info['blockerKinds'] == ['territory-not-served']:
            zonly.append(qid)
    regs = [d for d in defs.values() if d['e27ewo']['registrable']]
    cnt = defaultdict(int)
    for d in defs.values():
        cnt[d['e27ewo']['decision']] += 1
    reg = dict(
        schema='e27-ew-optional-register/1', lane=LANE, head=a.head, enabled=False, live=False,
        note='Inert data. Nothing reads data/original-client/quests/e27-ew-optional. register[] = quests that pass rules (a)-(d) of build_ew_optional.py; every other quest is in notRegistered with exact blockers.',
        servedCapabilities=sorted(c.served), takeGenres=TAKE_GENRES, count=len(defs), decisions=dict(sorted(cnt.items())),
        register=[dict(questId=d['questId'], name=d['name'], file='e27-ew-optional/%d.json' % d['questId'], needsTestGrant=d['e27ewo']['needsTestGrant'],
                       frontScenePlan=d['e27ewo']['frontScenePlan'], pendingEffects=d['pendingEffects']) for d in regs],
        notRegistered=[dict(questId=d['questId'], name=d['name'], decision=d['e27ewo']['decision'], blockerKinds=d['e27ewo']['blockerKinds'], blockers=d['e27ewo']['blockers'])
                       for d in defs.values() if not d['e27ewo']['registrable']],
        territories=[dict(TERR[t], quests=sorted(terrs[t] & set(ids))) for t in sorted(TERR) if terrs[t] & set(ids)],
        zoneSideSummary=dict(note='zone side quests (genres %s): classified with the same rules, definitions NOT written' % ZONE_SIDE_GENRES, count=len(zids),
                             registrable=zregistrable, territoryOnlyBlocked=zonly, byGenre={str(g): dict(v) for g, v in sorted(zsum.items())},
                             territories=[dict(TERR[t], quests=sorted(terrs[t] & set(zids))) for t in sorted(TERR) if terrs[t] & set(zids)]),
        codexClue=dict(source='work/codex/ew-base/optional-quests/inventory.json (key new)', rowsInClue=len(clue), rowsTakenHere=len(set(ids) & clue), idsHereNotInClue=sorted(set(ids) - clue),
                       clueGenreNotTaken=dict(sorted(
                           {g: sum(1 for i in clue if c.quest[i]['JournalGenre'] == g) for g in {c.quest[i]['JournalGenre'] for i in clue} - set(TAKE_GENRES)}.items()))),
        notDefinedElsewhere=c.counts_elsewhere(),
    )
    dump(reg, os.path.join(a.out, 'register.json'))
    dump(dict(schema='e27-ew-optional-inventory/1', lane=LANE, head=a.head, ids=ids,
              quests=[dict(questId=q, name=d['name'], genreId=d['genreId'], decision=d['e27ewo']['decision'], capabilities=d['capabilities'], closed=d['e27ewo']['closedCapabilities'],
                           blockerKinds=d['e27ewo']['blockerKinds'], territories=d['e27ewo']['territories'], previous=d['requirements']['previous'],
                           needsTestGrant=d['e27ewo']['needsTestGrant'], sceneMap='%s/%s' % ('complete' if d['sceneDispatch']['complete'] else 'open', d['sceneDispatch']['basis'])) for q, d in defs.items()]),
         os.path.join(a.out, 'inventory.json'))
    print('quests', len(defs), 'decisions', dict(cnt), 'registrable', [d['questId'] for d in regs])


if __name__ == '__main__':
    main()
