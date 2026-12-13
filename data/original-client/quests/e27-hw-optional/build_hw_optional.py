"""E27 lane c5-hw-optional: per-quest definition files for named non-main Heavensward quests (Expansion=1) of the Codex optional list (read-only on the repo).

Usage: python -I -B -X utf8 build_hw_optional.py --repo-root <repo> --out <dir> [--exd <TC exd dir>] [--head <label>]
Reads: Quest / JournalGenre / ENpcResident / Item sheets (--exd, default <repo>/../FINAL FANTASY XIV TC/素材提取/named_tables/exd), tools/story/tc-layout.json,
data/story/quests/quests/<id>.json, data/story/scenes/<id>.json, data/story/quests/scene-map.json, data/territories/served-index.json,
data/original-client/npcs/*.json, data/original-client/quests/playable.json + definitions-e25c/d.json (listing status only),
src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities). work/codex/hw-base/routes/side.json is a CLUE: the id set is re-derived from the sheet
and the difference is recorded, no value is taken from it.
Writes <out>/<id>.json (one definition per quest), <out>/register.json, <out>/inventory.json. Never starts anything. Engineering data only.

Rules (same as lane x-hw-3, so there is one rule set): a quest may be registered only when (a) every territory it touches has NPC data
(data/original-client/npcs/<t>.json) and every NPC target is an exact base+instance there, (b) every capability token is in FrontServedCapabilities
(guild-join, scene-zone-move, hand-over, cutscene, quest-battle, quest-var-sync, event-abort-cleanup), (c) scene-map.json says complete=true with a basis other than inferred-order, and (d) it has no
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

LANE = 'c5-hw-optional'
SCHEMA = 'e27-hw-optional-definition/1'
# JournalGenre ids taken (names are read from the sheet and recorded; the grouping label is INFERRED from the genre name and ToDo text).
TAKE_GENRES = [0, 18, 19, 20, 74, 77, 81, 87, 93, 96, 98, 99, 101, 110, 111, 114]
# Genres left to an owning lane (systems that own the quests): beast tribes (c5-sys-beast-tribes: 49-54), levequest unlock 67642 (c5-sys-leves).
OWNED_ELSEWHERE_GENRES = {49: 'c5-sys-beast-tribes', 50: 'c5-sys-beast-tribes', 51: 'c5-sys-beast-tribes', 52: 'c5-sys-beast-tribes', 53: 'c5-sys-beast-tribes', 54: 'c5-sys-beast-tribes'}
OWNED_ELSEWHERE_IDS = {67642: 'c5-sys-leves', 67645: 'c5-hw-jobs', 67646: 'c5-hw-jobs', 67659: 'c5-hw-jobs'}
ZONE_SIDE_GENRES = [113, 115, 116, 117, 118, 119, 120, 121]   # zone side quests: defined only when the quest carries an unlock signal (zone_hit), the rest are counted
AETHER_CURRENT_UNLOCK = '風脈泉'   # otherReward name (Quest reward column); these quests belong to the aether-current lane (c5-hw-currents)
CATEGORY = {   # INFERRED label from the JournalGenre name (sheet) - a grouping aid only
    0: 'feature-unlock / job intro / misc', 18: 'raid-chain: alexander', 19: 'raid-chain: primal / extreme', 20: 'raid-chain: alliance (shadow of mhach)',
    74: 'ally quests', 77: 'story side chain', 81: 'story side chain', 87: 'relic weapon chain', 93: 'story side chain', 96: 'story side chain',
    113: 'zone side quest with unlock signal', 115: 'zone side quest with unlock signal', 116: 'zone side quest with unlock signal', 117: 'zone side quest with unlock signal',
    118: 'zone side quest with unlock signal', 119: 'zone side quest with unlock signal', 120: 'zone side quest with unlock signal', 121: 'zone side quest with unlock signal',
    98: 'ishgard restoration: story', 99: 'ishgard restoration: side', 101: 'duty unlock chain', 110: 'duty unlock', 111: 'duty unlock', 114: 'feature-unlock / crafting & gathering / misc',
}
CAP_CLOSED_REASON = {
    'eobj-interact': 'object / area step is not served (no EObj or area-marker dispatch in the front)',
    'event-enemies': 'enemy kill step is not served; BNpcName has no placement evidence in the quest layer',
    'quest-battle': 'quest battle is not served for these ids',
    'instance-duty': 'duty entry / result machinery has no file for this duty',
    'emote': 'emote objective is not served',
    'content-result': 'content / battle result pseudo listener without a duty param: no served result path, meaning OPEN',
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


def story(root, qid):
    return jload(os.path.join(root, 'data', 'story', 'quests', 'quests', '%d.json' % qid))


def zone_signal(p):
    """The unlock / system signals of a quest projection (MEASURED fields of data/story/quests/quests/<id>.json). Aether-current only quests return ['aether-current']."""
    rw, sig = p['rewards'], []
    if rw['instanceContentUnlock']:
        sig.append('duty-unlock')
    if any(x.get('instruction', '').startswith('INSTANCEDUNGEON') for x in p['content']['instanceContent']):
        sig.append('instance-param')
    if p['unlockParams']:
        sig.append('unlock-param')
    other = rw.get('otherReward')
    if other and other.get('name') != AETHER_CURRENT_UNLOCK:
        sig.append('other-reward')
    for k in ('systemReward', 'emote', 'action', 'currency', 'gcTypeReward', 'generalActions'):
        if rw.get(k):
            sig.append(k)
    for u in rw['unlocks']:
        if u.get('kind') not in ('otherReward', 'instance'):
            sig.append('unlock:%s' % u.get('kind'))
    if not sig and other and other.get('name') == AETHER_CURRENT_UNLOCK:
        return ['aether-current']
    return sorted(set(sig))


def served_capabilities(root):
    cs = open(os.path.join(root, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
    line = next(l for l in cs.splitlines() if ' FrontServedCapabilities = ' in l)
    served = set(re.findall(r'"([^"]+)"', line))
    front = (Path(root) / 'work/original-client-run/event_flow.py').read_text(encoding='utf-8')
    match = re.search(r'^SUPPORTED_CAPABILITIES\s*=\s*\{([^}]*)\}', front, re.M)
    if not match or set(re.findall(r"'([^']+)'", match.group(1))) != served or len(served) != 7:
        raise ValueError('front/rules capability snapshot drift')
    return served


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
        assert self.served == {'guild-join', 'scene-zone-move', 'hand-over', 'cutscene', 'quest-battle', 'quest-var-sync', 'event-abort-cleanup'}, self.served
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
        self.hw_msq = {i for i, q in self.quest.items() if q.get('Expansion') == 1 and q.get('JournalGenre') in (3, 4, 5) and i in self.tree}
        cs = open(os.path.join(self.root, 'src', 'Reimagined.Runs', 'ClientQuests.cs'), encoding='utf-8-sig').read()
        blk = cs[cs.index('CombatClassIds = new'):]
        blk = blk[:blk.index('};')]
        self.job_ids = {int(x) for x in re.findall(r'\[\"[A-Z]{3}\"\] = (\d+)', blk)}
        self.scene_plan = {int(f[:-5]) for f in os.listdir(os.path.join(d, 'scenes')) if f.endswith('.json') and f[:-5].isdigit()}

    def npcs(self, t):
        if t not in self._np:
            p = os.path.join(self.root, 'data', 'original-client', 'npcs', '%d.json' % t)
            if os.path.isfile(p):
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
        ids = []
        for i, q in self.quest.items():
            if q.get('Expansion') != 1 or not q.get('Name') or i in self.tree or i in OWNED_ELSEWHERE_IDS:
                continue
            g = q.get('JournalGenre')
            if g in TAKE_GENRES or (g in ZONE_SIDE_GENRES and zone_signal(story(self.root, i)) not in ([], ['aether-current'])):
                ids.append(i)
        order = lambda g: TAKE_GENRES.index(g) if g in TAKE_GENRES else 100 + g
        return sorted(ids, key=lambda i: (order(self.quest[i]['JournalGenre']), i))

    def aether_current_ids(self):
        return sorted(i for i, q in self.quest.items() if q.get('Expansion') == 1 and q.get('Name') and i not in self.tree and q.get('JournalGenre') in ZONE_SIDE_GENRES
                      and zone_signal(story(self.root, i)) == ['aether-current'])

    def counts_elsewhere(self):
        out = {}
        for i, q in self.quest.items():
            if q.get('Expansion') == 1 and q.get('Name') and i not in self.tree:
                g = q.get('JournalGenre')
                if g in OWNED_ELSEWHERE_GENRES or i in OWNED_ELSEWHERE_IDS:
                    out.setdefault('owned:%s' % (OWNED_ELSEWHERE_IDS.get(i) or OWNED_ELSEWHERE_GENRES[g]), []).append(i)
                elif g in ZONE_SIDE_GENRES:
                    sg = zone_signal(story(self.root, i))
                    out.setdefault('zone-side-aether-current-only (owner c5-hw-currents)' if sg == ['aether-current'] else 'zone-side-defined-here' if sg else 'zone-side-no-signal-not-defined', []).append(i)
                elif g not in TAKE_GENRES and not (154 <= (g or 0) <= 195):
                    out.setdefault('other-genre', []).append(i)
        return {k: len(v) for k, v in sorted(out.items())}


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
            if ('special', 'enemy-group') in roles:
                kinds.add('kill')
                kills.append(dict(bnpcBaseId=None, layoutInstanceId=None, bnpcNameId=None, group=True,
                                  evidence='OPEN: enemy group pseudo listener (ENEMY# layout instances); BNpcName not bound, no placement evidence'))
            if ('special', 'content-result') in roles:
                kinds.add('content-result')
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
    sk = defaultdict(list)
    for s in sc['scenes']:
        for x in s['steps']:
            if x['kind'] in ('trade', 'cutscene', 'menu', 'yes_no', 'yes_no_battle', 'equip', 'screen_image', 'staff_roll', 'gimmick', 'system_talk', 'move', 'spawn', 'despawn'):
                sk[x['kind']].append(s['scene'])
    kinds_flat = {k for s in stl for k in s['kinds']}
    caps = set()
    if 'kill' in kinds_flat:
        caps.add('event-enemies')
    if 'interact-eobj' in kinds_flat or 'area' in kinds_flat:
        caps.add('eobj-interact')
    if any('情感動作' in t['text'] for s in stl for t in s['todos']):
        caps.add('emote')
    if p['content']['questBattles']:
        caps.add('quest-battle')
    entries = [i for i in p['content']['instanceContent'] if i.get('instruction', '').startswith('INSTANCEDUNGEON')]
    if 'content-result' in kinds_flat and entries:
        caps.add('instance-duty')   # a content-result step with an INSTANCEDUNGEON param = an instance entry; a param without a step is an unlock reference (gap-unlock-1 rule)
    elif 'content-result' in kinds_flat:
        caps.add('content-result')  # a content / battle result pseudo listener with no duty param: not served, meaning OPEN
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
    sheet_unlock = (rw['instanceContentUnlock'] or {}).get('cfcId')
    if 'instance-duty' not in caps:
        for ic in entries:
            if ic['cfcId'] != sheet_unlock:
                effects.append(dict(kind='duty-unlock', detail=dict(cfcId=ic['cfcId'], name=ic['name'], territoryId=ic['territoryId'], instruction=ic['instruction']),
                                    label='INFERRED (INSTANCEDUNGEON param without an instance-entry step; same rule as gap-unlock-1)'))
    prev = [x['id'] for x in req['previousQuests']]
    prev_status = []
    for pid in prev:
        st = 'playable-listed' if pid in c.playable else 'defined-e25' if pid in c.defined else 'hw-main-scenario' if pid in c.hw_msq else 'this-lane' if pid in c.lane_ids else 'other-unlisted'
        prev_status.append(dict(id=pid, name=next((x['name'] for x in req['previousQuests'] if x['id'] == pid), None), status=st))
    d = dict(
        schema=SCHEMA, questId=qid, name=p['name'], nativeId=p['nativeId'], level=req['classJobLevel'], genre=(c.genre[qs['JournalGenre']]['Column3'] or ''),
        genreId=qs['JournalGenre'], category=CATEGORY[qs['JournalGenre']], groups=['optional:heavensward', 'genre:%d' % qs['JournalGenre']],
        requirements=dict(categoryName=req['classJobCategory']['name'], categoryId=req['classJobCategory']['id'], startClassJobId=(req['startClassVariant'] or {}).get('classJobId'),
                          previous=prev, previousJoin=req['previousQuestJoinMeaning'], questLock=req['questLock'], grandCompany=req['grandCompany'],
                          grandCompanyRank=req['grandCompanyRank'], evidence='client-sheet'),
        previousStatus=prev_status,
        issuer=issuer, receiver=receiver, steps=stl,
        rewards=dict(gil=rw['gil'], expFactor=rw['expFactor'], expAmount=None, items=rw['items'], optionalItems=rw['optionalItems'], systemRewards=rw['systemReward'], evidence='client-sheet'),
        instances=[dict(cfcId=i['cfcId'], instanceContentId=i['instanceContentId'], name=i['name'], territoryId=i['territoryId'], levelRequired=i['levelRequired'], evidence='client-sheet')
                   for i in entries],
        dutyClearRequirements=[dict(cfcId=i['cfcId'], instanceContentId=i['instanceContentId'], name=i['name'], evidence='Quest.InstanceContent[] (sheet column via data/story projection); meaning INFERRED as a required cleared duty (gap-unlock-1)')
                               for i in p['content']['instanceContent'] if i.get('instruction') == 'Quest.InstanceContent'],
        questBattles=[dict(q) for q in p['content']['questBattles']],
        itemsUsed=[dict(instruction=i['instruction'], eventItemId=i['eventItemId'], name=i['name']) for i in p['itemsUsed']],
        cutscenes=[dict(instruction=x['instruction'], cutsceneId=x['cutsceneId']) for x in p['cutscenes']],
        capabilities=sorted(caps), sceneMapFile=None, sceneSchema=2, enabled=False, clientEvidenceComplete=False,
        sceneDispatch=dict(complete=m['complete'], basis=m['basis'], acceptScenes=(m.get('accept') or {}).get('scenes'), turnInScene=(m.get('turnIn') or {}).get('scene'),
                           unassignedScenes=m['unassignedScenes'], noUnassignedContent=m.get('noUnassignedContent'),
                           steps=[dict(todoIndex=s['todoIndex'], kind=s['kind'], id=s['id'], name=s['name'], scenes=s['scenes'], basis=s['basis']) for s in m['steps']],
                           source='data/story/quests/scene-map.json (client-lua-static; the dispatch itself is server logic and is not in the client)'),
        scriptKinds={k: sorted(set(v)) for k, v in sorted(sk.items())},
        pendingEffects=effects,
        gates=['OPEN: no front scene plan (data/original-client/quests/scenes/%d.json) and no client evidence' % qid],
    )
    d['territoriesTouched'] = sorted(t for t in terrs if qid in terrs[t])
    return d, p


MODELLED_COMBAT_TOKENS = {'所有職業', '戰鬥精英', '魔法導師'}


def class_gap(c, d):
    """INFERRED from the ClassJobCategory name (sheet text): the category must contain a job that QuestCatalog.ClassJobIds models. Crafter / gatherer
    categories (能工巧匠, 大地使者) match none of the 19 modelled combat jobs (WAVE2 summary 0.3: no crafter / gatherer model)."""
    name = d['requirements']['categoryName'] or ''
    toks = set(re.split(r'[\s（）()]+|和|除設限特職', name)) - {''}
    combat_job_names = {'騎士', '武僧', '戰士', '龍騎士', '吟遊詩人', '白魔道士', '黑魔道士', '召喚士', '學者', '忍者', '劍術師', '格鬥家', '斧術士', '槍術師', '弓箭手', '幻術師', '咒術師', '秘術師', '雙劍士'}
    if toks & (MODELLED_COMBAT_TOKENS | combat_job_names):
        return None
    return 'ClassJobCategory %r (%d) holds no job modelled in QuestCatalog.ClassJobIds (INFERRED from the category name)' % (name, d['requirements']['categoryId'])


def job_gap(c, d):
    """INFERRED from the quest name: the three Heavensward jobs have no row in QuestCatalog.ClassJobIds (MEASURED by reading that array), so their
    introduction quests cannot grant or recognise the job."""
    names = {'機工士': 31, '暗黑騎士': 32, '占星術師': 33}
    hit = [(n, j) for n, j in names.items() if n in d['name']]
    if hit and not any(j in c.job_ids for _, j in hit):
        return 'job %s (ClassJob %d) is not in QuestCatalog.ClassJobIds (src/Reimagined.Runs/ClientQuests.cs); INFERRED from the quest name' % (hit[0][0], hit[0][1])
    return None


def classify(c, d, TERR):
    caps = set(d['capabilities'])
    closed = sorted(caps - c.served)
    terr = sorted(set(d['territoriesTouched']) | {pl['territoryId'] for s in d['steps'] for t in s['targetEnpc'] + s['targetEobj'] for pl in t['placements'] if pl.get('territoryId')} |
                  {x['territoryId'] for x in (d['issuer'], d['receiver']) if x['territoryId']} | ({i['territoryId'] for i in d['instances'] if i['territoryId']} if 'instance-duty' in caps else set()))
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
    if any('itemId' not in i for k in ('items', 'optionalItems') for i in d['rewards'][k]):
        kinds.append('reward-unexpanded')
        blockers.append('reward slot is a QuestClassJobReward link (subrow sheet, not expanded here): conditional reward OPEN')
    for qb in d['questBattles']:
        blockers.append('quest battle %s' % json.dumps(qb, ensure_ascii=False))
    if 'instance-duty' in caps:
        for ic in d['instances']:
            blockers.append('instance content %s %s' % (ic['cfcId'], ic['name']))
    if any(k['evidence'].startswith('OPEN') for s in d['steps'] for k in s['kills']):
        kinds.append('enemy-name-unbound')
    bad = [(s['seq'], t['name'], pl['territoryId']) for s in d['steps'] for t in s['targetEnpc'] for pl in t['placements'] if not pl['exactInstance'] and TERR.get(pl['territoryId'], {}).get('npcData')]
    if not unserved and bad:
        kinds.append('placement-not-exact')
        blockers.append('NPC target placements without an exact base+instance in the NPC data: %s' % bad)
    missing = [(s['seq'], t['name']) for s in d['steps'] for t in s['targetEnpc'] if not any(pl['levelRow'] for pl in t['placements'])]
    if missing:
        kinds.append('npc-placement-missing')
        blockers.append('NPC target without a Level row placement in the Quest sheet projection: %s' % missing)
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
    if sd['complete']:
        if sd['unassignedScenes'] and not sd.get('noUnassignedContent', False):
            kinds.append('scene-unassigned')
            blockers.append('scene-map.json noUnassignedContent=false: scenes %s are not assigned to any step (a content scene with no known trigger)' % sd['unassignedScenes'])
        shared = defaultdict(list)
        for s in sd['steps']:
            if s['scenes']:
                shared[tuple(s['scenes'])].append(s['todoIndex'])
        dup = {k: v for k, v in shared.items() if len(v) > 1}
        if dup:
            kinds.append('scene-shared')
            blockers.append('several ToDo steps share the same scene list (which scene plays at which step is not determined): %s' % [(list(k), v) for k, v in dup.items()])
    cg = class_gap(c, d)
    if cg:
        kinds.append('class-not-modelled')
        blockers.append(cg)
    if d['dutyClearRequirements']:
        kinds.append('duty-clear-gate')
        blockers.append('requires cleared duty %s (Quest.InstanceContent[]); the cleared-duty set is a duty-lane result' % [(x['cfcId'], x['name']) for x in d['dutyClearRequirements']])
    if 'content-result' in caps:
        kinds.append('content-result-open')
    jobs = job_gap(c, d)
    if jobs:
        kinds.append('job-not-modelled')
        blockers.append(jobs)
    if not blockers and not unserved:
        kinds.append('candidate-review')
        blockers.append('OPEN: additional NPC coverage needs independent interaction replay; no registration')
    kinds = sorted(set(kinds))
    registrable = not blockers and not unserved
    scene_only = bool(blockers) and set(kinds) <= {'scene-dispatch-open', 'scene-dispatch-inferred', 'scene-unassigned', 'scene-shared'}
    if registrable:
        decision = '接'
    elif not closed and not d['questBattles'] and not {'non-npc-endpoint', 'unresolved-step', 'job-not-modelled', 'enemy-name-unbound', 'npc-placement-missing', 'reward-unexpanded', 'class-not-modelled', 'duty-clear-gate', 'content-result-open'} & set(kinds):
        decision = '要改'
    else:
        decision = '先留'
    return dict(sceneOnly=scene_only, territories=terr, unservedTerritories=unserved, closedCapabilities=closed, blockers=blockers, blockerKinds=kinds, registrable=registrable, decision=decision)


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
    clue_p = os.path.join(c.root, 'work', 'codex', 'hw-base', 'routes', 'side.json')
    clue = {x['id'] for x in jload(clue_p)} if os.path.isfile(clue_p) else set()
    terrs, defs, bodies = {}, {}, {}
    for qid in ids:
        defs[qid], bodies[qid] = build_quest(c, qid, terrs)
    TERR = {t: c.terr_row(t) for t in sorted(terrs)}
    for qid, d in defs.items():
        info = classify(c, d, TERR)
        d['e27hwo'] = dict(
            lane=LANE, decision=info['decision'], sceneOnlyBlocked=info['sceneOnly'], registrable=info['registrable'], blockerKinds=info['blockerKinds'], blockers=info['blockers'], territories=info['territories'],
            closedCapabilities=info['closedCapabilities'], unservedTerritories=info['unservedTerritories'],
            needsTestGrant=[x['id'] for x in d['previousStatus'] if x['status'] != 'playable-listed'],
            frontScenePlan=qid in c.scene_plan, sourceRule='Codex hw-base/optional-quests list (clue) re-derived from the Quest sheet; rules = lane x-hw-3')
        dump(d, os.path.join(a.out, '%d.json' % qid))
    regs = [d for d in defs.values() if d['e27hwo']['registrable']]
    cnt = defaultdict(int)
    for d in defs.values():
        cnt[d['e27hwo']['decision']] += 1
    reg = dict(
        schema='e27-hw-optional-register/1', lane=LANE, head=a.head, enabled=False, live=False,
        note='Inert data. Nothing reads data/original-client/quests/e27-hw-optional. register[] = quests that pass rules (a)-(d) of build_hw_optional.py; every other quest is in notRegistered with exact blockers.',
        servedCapabilities=sorted(c.served), takeGenres=TAKE_GENRES, count=len(defs), decisions=dict(sorted(cnt.items())),
        register=[dict(questId=d['questId'], name=d['name'], file='e27-hw-optional/%d.json' % d['questId'], needsTestGrant=d['e27hwo']['needsTestGrant'],
                       frontScenePlan=d['e27hwo']['frontScenePlan'], pendingEffects=d['pendingEffects']) for d in regs],
        candidatesSceneOnly=[dict(questId=d['questId'], name=d['name'], blockerKinds=d['e27hwo']['blockerKinds'], needsTestGrant=d['e27hwo']['needsTestGrant']) for d in defs.values() if d['e27hwo']['sceneOnlyBlocked']],
        notRegistered=[dict(questId=d['questId'], name=d['name'], decision=d['e27hwo']['decision'], blockerKinds=d['e27hwo']['blockerKinds'], blockers=d['e27hwo']['blockers'])
                       for d in defs.values() if not d['e27hwo']['registrable']],
        territories=[dict(TERR[t], quests=sorted(terrs[t] & set(ids))) for t in sorted(TERR)],
        codexClue=dict(source='work/codex/hw-base/routes/side.json', rowsInClue=len(clue), rowsTakenHere=len(set(ids) & clue), idsHereNotInClue=sorted(set(ids) - clue),
                       clueGenreNotTaken=dict(sorted(
                           {g: sum(1 for i in clue if c.quest[i]['JournalGenre'] == g) for g in {c.quest[i]['JournalGenre'] for i in clue} - set(TAKE_GENRES)}.items()))),
        notDefinedElsewhere=c.counts_elsewhere(), aetherCurrentOnlyIds=dict(owner='c5-hw-currents', ids=c.aether_current_ids()),
    )
    dump(reg, os.path.join(a.out, 'register.json'))
    dump(dict(schema='e27-hw-optional-inventory/1', lane=LANE, head=a.head, ids=ids,
              quests=[dict(questId=q, name=d['name'], genreId=d['genreId'], decision=d['e27hwo']['decision'], capabilities=d['capabilities'], closed=d['e27hwo']['closedCapabilities'],
                           blockerKinds=d['e27hwo']['blockerKinds'], territories=d['e27hwo']['territories'], previous=d['requirements']['previous'],
                           needsTestGrant=d['e27hwo']['needsTestGrant'], sceneMap='%s/%s' % ('complete' if d['sceneDispatch']['complete'] else 'open', d['sceneDispatch']['basis'])) for q, d in defs.items()]),
         os.path.join(a.out, 'inventory.json'))
    print('quests', len(defs), 'decisions', dict(cnt), 'registrable', [d['questId'] for d in regs])


if __name__ == '__main__':
    main()
