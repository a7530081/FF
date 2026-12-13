"""E27 lane gap-unlock-1: 2.0 quests of the group "out-of-scope unlock quests" (slice 1 of 2): per-quest definitions, unlock effects, register data.

Group = quest-status.json entries whose reason says "not an MSQ or class/job quest (groups ['unlock:...'])", sorted by id, index mod 2 == 0 (20 quests).
Reads only: data/original-client/quests/{definitions-e25d,data-ready-e25d,kill-bindings-e25d,playable,trade-multi,unlocks}.json,
data/original-client/npcs/*.json, data/original-client/duties/index.json, data/story/scenes/<id>.json, the installed TC sheets (Quest.QuestParams),
src/Reimagined.Runs/ClientQuests.cs and work/original-client-run/event_flow.py (served capability sets). Writes only to --out.
Never starts anything. Engineering data: nothing here was played in the client.

Output per quest: <id>.json = the definitions-e25d record (playable.json shape) with `capabilities` = the tokens the STEPS need, the scope gate
"not an MSQ or class/job quest" removed from `gates` (kept in e27gu1.originalGates) and an `e27gu1` block (unlock effect, derivation, placements,
QuestParams). register.json = a disabled proposal with empty register: `proposedRegister` (quests with no closed token and no blocking open item), `held` (the others), and
`pendingEffects` per quest (the unlock is NOT applied by anything today).

Usage: python -I -B -X utf8 build_gap_unlock_1.py --repo-root <repo> --out <dir>
"""
import argparse
import os
import json
import re
import sys
from pathlib import Path

LANE = 'gap-unlock-1'
QUESTS = [65630, 65893, 65895, 65966, 66060, 66233, 66237, 66300, 66457, 66550, 66664, 66666, 66668, 66671, 66677, 66744, 66752, 66946, 67060, 67062]
# already listed in playable.json (held closed by the `attune` token); owned by the intro-tour module (work/e26/specs/adventurer-intro.md),
# so no second definition is written here.
LISTED = []

def exd_root(repo):
    default = Path(repo).resolve().parent / 'FINAL FANTASY XIV TC'
    return Path(os.environ.get('E27_EXD') or Path(os.environ.get('E27_TC') or default) / '素材提取/named_tables/exd')


QUEST_SCHEMA = 'state/test-work/story-schemas/04c6c0831280e8ece7442cbd10b13e6715f9cd24.Quest.yml'

# token -> switch / gate that has to be on for the capability to be served (data/original-client/quests/station-trial.json capabilitySwitch,
# work/e26/specs/trade-multi + adventurer-intro.md, docs/original-client-play.md OF_DUTY). Documentation only, nothing reads it.
SWITCHES = {
    'eobj-interact': 'OF_QUEST_EOBJ',
    'quest-battle': 'OF_QUEST_BATTLE',
    'event-enemies': 'OF_QUEST_EVENT_ENEMIES',
    'emote': 'OF_QUEST_EMOTE',
    'hand-over': 'OF_QUEST_ALLOW_HANDOVER (served set already lists hand-over, the switch gates the offer)',
    'hand-over-multi': 'OF_QUEST_TRADE_MULTI',
    'attune': 'OF_QUEST_TRIAL_CAPS=attune (proposal of work/e26/specs/adventurer-intro.md)',
    'instance-duty': 'OF_DUTY=1 (ClientDuties/DutyHost; quest-driven duty entry is not wired)',
    'ui-unlock': 'no switch exists',
}
SCOPE_GATE = 'not an MSQ or class/job quest'   # generator scope gate of definitions-e25d: the whole group carries it, it is not a capability gap
BLOCKING = {'order-dp', 'npc-placement', 'eobj-placement', 'placement', 'gc-gate', 'gate', 'scene-map-vs-define', 'enemy-row-unbound', 'kill-count', 'token-generator-only', 'trade-item', 'duty-clear-gate'}
UNLOCK_PARAM = re.compile(r'(UNLOCK|INSTANCEDUNGEON|HOW_?TO|REWARD|OPEN|ADD_NEW)')
# what the SYSTEM side needs per unlock kind (specification, nothing here is implemented)
SYSTEM_SPEC = {
    'duty-unlock': 'rules: record the unlocked duty when the quest completes (the quest is the unlock; DutyHost.Unlocked() today reads DutyDef.UnlockQuest of a data/original-client/duties/cfc-<n>.json file and w.QuestsSeen, src/Reimagined.OriginalFront/DutyHost.cs:66-69), so a duty file with unlock.msqQuest = this quest is needed; '
                   'client: the Duty Finder list needs the "duty unlocked" bit, whose storage is UNKNOWN (work/original-client-run/duty_flow.py:163-165; candidate ACS 131 UnlockInstanceContent {InstanceContent row, 1}, REFERENCE only, work/original-client-run/duty_director.py:34, work/e26/specs/duty-packets.md:76)',
    'duty-clear': 'rules: the quest requires the duty to have been cleared; DutyHost keeps a cleared set (src/Reimagined.OriginalFront/DutyHost.cs:74) but ClientQuests does not read it when offering the quest; needs a clear-state gate in the offer check, and the clear itself needs the duty lane',
    'system-flag': 'rules: store the flag when the quest completes; client effect UNKNOWN (instruction meaning is from its name only)',
    'quest-reward-other': 'rules: grant QuestRewardOther row on completion; client packet UNKNOWN (see work/e27/lanes/open-chocobo/STATUS.md for the chocobo companion)',
    'grand-company': 'rules: evaluate Quest.GrandCompany / GrandCompanyRank before offering the quest (not evaluated anywhere in src/, work/e27/lanes/open-grand-company/STATUS.md item 7)',
}
KNOWN_TOKENS = {'cutscene', 'guild-join', 'scene-zone-move', 'hand-over', 'hand-over-multi', 'eobj-interact', 'quest-battle',
                'event-enemies', 'emote', 'attune', 'instance-duty'}


def duty_info(repo, cfc):
    f = repo / ('data/original-client/duties/cfc-%d.json' % cfc)
    if not f.exists():
        return {'cfcId': cfc, 'dutyFile': None, 'note': 'no data/original-client/duties/cfc-%d.json (no duty data: the duty cannot be entered by DutyHost either)' % cfc}
    d = jload(f)['duty']
    return {'cfcId': cfc, 'dutyFile': f.name, 'unlockMsqQuest': (d.get('unlock') or {}).get('msqQuest'), 'cfcUnlockQuest': (d.get('unlock') or {}).get('cfcUnlockQuest')}



def jload(p):
    with open(p, encoding='utf-8') as f:
        return json.load(f)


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


def quest_row(repo, qid):
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S
    return S.read(exd_root(repo), 'Quest', repo / QUEST_SCHEMA, rows={qid})[qid]


def instance_cfc(repo, ic_ids):
    """InstanceContent row id -> (CFC id, CFC name, territory) from the installed sheets (INSTANCEDUNGEON# args and Quest.InstanceContent[] are InstanceContent ids)."""
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S
    ic = S.read(exd_root(repo), 'InstanceContent', repo / 'state/test-work/story-schemas/InstanceContent.yml', rows=set(ic_ids))
    cf = S.read(exd_root(repo), 'ContentFinderCondition', repo / 'state/test-work/story-schemas/ContentFinderCondition.yml', rows={r['ContentFinderCondition'] for r in ic.values()})
    return {i: (r['ContentFinderCondition'], cf[r['ContentFinderCondition']]['Name'], cf[r['ContentFinderCondition']]['TerritoryType']) for i, r in ic.items()}


def quest_params(repo, qid):
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S
    row = S.read(exd_root(repo), 'Quest', repo / QUEST_SCHEMA, rows={qid})[qid]
    out = []
    for i in range(128):
        k = 'QuestParams[%d].ScriptInstruction' % i
        if k not in row:
            break
        if row[k]:
            out.append((row[k], row['QuestParams[%d].ScriptArg' % i]))
    return out


def level_rows(repo, ids):
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S
    return S.read(exd_root(repo), 'Level', repo / 'tools/engine_route/town_schemas/Level.yml', rows=set(ids))


def norm_layer(s):
    return re.sub(r'[^a-z0-9]', '', s.lower())


def npc_index(repo):
    idx = {}
    for f in sorted((repo / 'data/original-client/npcs').glob('*.json')):
        d = jload(f)
        for n in d.get('npcs', []):
            idx.setdefault(n['enpcBaseId'], []).append({'territory': d['territory'], 'instanceId': n['instanceId'], 'layer': n['layer'],
                'levelRow': (n.get('levelRow') or {}).get('row'), 'position': n['position'], 'name': n.get('name'),
                'source': 'data/original-client/npcs/%s.json npcs[]' % f.stem})
    return idx


def eobj_index(repo):
    idx = {}
    for f in sorted((repo / 'data/original-client/npcs').glob('*.json')):
        d = jload(f)
        for e in d.get('eobjs', []):
            idx.setdefault(e['eobjBaseId'], []).append({
                'territory': d['territory'], 'instanceId': e['instanceId'], 'layer': e['layer'], 'layerClass': e.get('layerClass'),
                'position': e['position'], 'name': e.get('name'), 'source': 'data/original-client/npcs/%s.json eobjs[]' % f.stem})
    return idx


def define_bindings(q, story):
    """SEQ_<n>_<ACTOR|EOBJECT><k>[_suffix] = scene number defines of the decoded script (MEASURED-static). n is the ordinal of the step in the
    quest's sorted sequence list (0..255); the target id comes from the ACTOR<k> / EOBJECT<k> define."""
    seqs = sorted(st['seq'] for st in q['steps'])
    df = story['defines']
    scenes = {sc['scene']: sc for sc in story['scenes']}
    out = []
    for name, v in df.items():
        m = re.fullmatch(r'SEQ_(\d+)_(ACTOR|EOBJECT)(\d+)(?:_([A-Z0-9_]+))?', name)
        if not m or 'value' not in v:
            continue
        n, kind, k, suffix = int(m.group(1)), m.group(2), m.group(3), m.group(4)
        tgt = df.get('%s%s' % (kind, k), {})
        seq = seqs[n] if n < len(seqs) else None
        sc = scenes.get(v['value'])
        out.append({'define': name, 'seq': seq, 'targetKind': kind, 'targetId': tgt.get('value'), 'targetName': tgt.get('name'), 'suffix': suffix,
                    'scene': v['value'], 'sceneHasNpcTrade': bool(sc and any(x.get('method') == 'NpcTrade' for x in sc['steps'])),
                    'label': 'MEASURED-static (define of the decoded client script)'})
    out.sort(key=lambda r: (r['seq'] if r['seq'] is not None else -1, str(r['targetId']), r['scene']))
    return out


def derive_tokens(q, trade_multi_ids, story=None):
    """Return (tokens, evidence{token: [str]}). Deterministic; every token carries the rows that demand it."""
    ev = {}

    def add(tok, why):
        ev.setdefault(tok, []).append(why)

    has_entry = any(st['type'] == 'instance-entry' for st in q['steps'])
    for tok in q.get('capabilities') or []:
        if tok == 'instance-duty' and not has_entry:
            continue   # generator adds it from instances[] alone; an unlock quest does not enter the duty (see below)
        add(tok, 'generator capabilities field (definitions-e25d.json)')
    for st in q['steps']:
        sq = st['seq']
        if st['type'] == 'attune-aetheryte':
            add('attune', 'seq %d type attune-aetheryte' % sq)
        if st['type'] == 'wait-at-location':
            add('eobj-interact', 'seq %d wait-at-location (EObj 指定地點 + Level row, same path as the other lanes)' % sq)
        for e in st.get('targetEobj') or []:
            if any(i['trigger'] == 'interact-eobj' and i['actorId'] == e['eobjId'] for i in st['interactions']):
                add('eobj-interact', 'seq %d EObj %s %s' % (sq, e['eobjId'], e.get('name') or '(unnamed)'))
        if st.get('kills') and any(k.get('eventEnemy') for k in st['kills']):
            add('event-enemies', 'seq %d kill by Level-row event enemies (%s)' % (sq, ', '.join(sorted({k['name'] for k in st['kills']}))))
        if st['type'] == 'instance-entry' or any(i['trigger'] == 'duty-entry' for i in st['interactions']):
            add('instance-duty', 'seq %d %s' % (sq, st['type']))
        for i in st['interactions']:
            if i.get('startsQuestBattle'):
                add('quest-battle', 'seq %d actor %s starts QuestBattle %s' % (sq, i['actorId'], i['startsQuestBattle']['questBattleId']))
            if i.get('tradeItems'):
                add('hand-over', 'seq %d actor %s trades %s' % (sq, i['actorId'], ', '.join((t.get('name') or '(item without name: eventItemId %s)' % t.get('eventItemId')) for t in i['tradeItems'])))
    for qb in q.get('questBattles') or []:
        add('quest-battle', 'questBattles[] QB %s' % qb['questBattleId'])
    # E27 gap-unlock-1: instances[] alone does NOT demand instance-duty. For an unlock quest the duty is unlocked by the quest
    # (Quest.InstanceContentUnlock), not entered; only an instance-entry step (above) needs the duty capability.
    if any(st['type'] == 'instance-entry' for st in q['steps']):
        for ins in q.get('instances') or []:
            add('instance-duty', 'instances[] CFC %s %s (quest has an instance-entry step)' % (ins['cfcId'], ins['name']))
    if story is not None:
        for b in define_bindings(q, story):
            if b['sceneHasNpcTrade']:
                add('hand-over', 'scene %d has an NpcTrade step (%s -> seq %s, %s)' % (b['scene'], b['define'], b['seq'], b['targetName']))
    if q['questId'] in trade_multi_ids:
        add('hand-over-multi', 'listed in trade-multi.json')
    return sorted(ev), ev


def speaker_keys(story):
    return {s['scene']: sorted({x.get('speakerKey') for x in s['steps'] if x.get('speakerKey')}) for s in story['scenes']}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--repo-root', required=True)
    ap.add_argument('--out', required=True)
    a = ap.parse_args()
    repo, out = Path(a.repo_root), Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    qdir = repo / 'data/original-client/quests'
    defs = {x['questId']: x for x in jload(qdir / 'definitions-e25d.json')['quests']}
    dready = {x['questId']: x for x in jload(qdir / 'data-ready-e25d.json')['quests']}
    kb = {}
    for b in jload(qdir / 'kill-bindings-e25d.json')['bindings']:
        kb.setdefault(b['questId'], []).append(b)
    host, front = served_sets(repo)
    served = host & front
    playable = {x['questId'] for x in jload(qdir / 'playable.json')['quests']}
    unl_all = {x['questId']: x for x in jload(qdir / 'unlocks.json')['quests']}
    unl_sets = {}
    for gname, rows in jload(qdir / 'unlocks.json')['sets'].items():
        for r in rows:
            unl_sets.setdefault(r['questId'], []).append(dict(r, set=gname))
    tm = jload(qdir / 'trade-multi.json')
    tm_ids = {x['questId'] for x in tm['quests']}
    eidx = eobj_index(repo)
    nidx = npc_index(repo)
    register = []
    for qid in QUESTS:
        q = json.loads(json.dumps(defs[qid]))
        story = jload(repo / ('data/story/scenes/%d.json' % qid))
        tokens, tev = derive_tokens(q, tm_ids, story)
        generator_caps = list(q.get('capabilities') or [])
        closed = [t for t in tokens if t not in served]
        params = quest_params(repo, qid)
        native_prefix = 'QST_' + q['nativeId'].rsplit('_', 1)[0]
        # EObj placements: definitions (Level rows) + client layout
        eobj_pl = {}
        open_items = []
        for st in q['steps']:
            for e in st.get('targetEobj') or []:
                eid = e['eobjId']
                cands = eidx.get(eid, [])
                for c in cands:
                    c['questLayer'] = norm_layer(c['layer']).startswith(norm_layer(native_prefix))
                eobj_pl[str(eid)] = {'name': e.get('name'), 'levelRow': e.get('levelRow'), 'definitionEvidence': e.get('evidence'), 'layoutCandidates': cands}
        for eid, pl in eobj_pl.items():
            if pl['levelRow'] is None and not pl['layoutCandidates']:
                open_items.append({'code': 'eobj-placement', 'label': 'OPEN', 'detail': 'EObj %s %s: no Level row and no client-layout instance in data/original-client/npcs/*.json' % (eid, pl['name'] or '(unnamed)')})
            elif pl['levelRow'] is None and not any(c['questLayer'] for c in pl['layoutCandidates']):
                open_items.append({'code': 'eobj-placement-layer', 'label': 'INFERRED', 'detail': 'EObj %s %s: layout instance(s) exist but none on the quest layer %s: %s' % (eid, pl['name'] or '(unnamed)', native_prefix, [(c['territory'], c['layer']) for c in pl['layoutCandidates']])})
        # step targets whose definition has no Level row (INFERRED placement): look for the client-layout instance on the quest layer
        npc_res = []
        for st in q['steps']:
            for n in st['targetEnpc']:
                if n.get('levelRow') is None:
                    cands = [dict(c, questLayer=norm_layer(c['layer']).startswith(norm_layer(native_prefix))) for c in nidx.get(n['enpcBaseId'], [])]
                    npc_res.append({'seq': st['seq'], 'enpcBaseId': n['enpcBaseId'], 'name': n['name'], 'definitionEvidence': n.get('evidence'), 'layoutCandidates': cands})
                    if not any(c['questLayer'] for c in cands):
                        open_items.append({'code': 'npc-placement', 'label': 'OPEN', 'detail': 'seq %d target %d %s: definition has no Level row and no quest-layer client-layout instance' % (st['seq'], n['enpcBaseId'], n['name'])})
        # QuestParams resolution (Quest sheet row: ENEMYn / EVENTRANGEn / EOBJECTn ... = the quest's own slot table)
        enemy_params = [(k, v) for k, v in params if re.fullmatch(r'ENEMY\d+', k)]
        lv = level_rows(repo, [v for _, v in enemy_params])
        known = {}   # BNpcBase -> (BNpcName id, name, evidence) from this quest's definition kills and kill-bindings
        for st in q['steps']:
            for k in st.get('kills') or []:
                if k.get('bnpcBaseId') is not None:
                    known[k['bnpcBaseId']] = (k['bnpcNameId'], k['name'], k.get('nameEvidence'))
        for b in kb.get(qid, []):
            if b.get('bnpcBaseId') is not None and b.get('bnpcNameId') is not None:
                known.setdefault(b['bnpcBaseId'], (b['bnpcNameId'], b.get('name'), b.get('evidence')))
        enemy_rows = []
        for k, v in enemy_params:
            r = lv.get(v)
            base = r['Object'] if r else None
            nm = known.get(base)
            enemy_rows.append({'param': k, 'levelRow': v, 'bnpcBaseId': base, 'territory': r and r['Territory'], 'levelType': r and r['Type'],
                               'position': r and [round(r['X'], 3), round(r['Y'], 3), round(r['Z'], 3)], 'radius': r and r['Radius'],
                               'bnpcNameId': nm[0] if nm else None, 'name': nm[1] if nm else None, 'nameEvidence': nm[2] if nm else None})
        qp = {'instructions': [{'instruction': k, 'arg': v} for k, v in params],
              'enemyRows': enemy_rows,
              'eobjectIds': [v for k, v in params if re.fullmatch(r'EOBJECT\d+', k)],
              'eventRangeRows': [v for k, v in params if re.fullmatch(r'EVENTRANGE\d+', k)]}
        unbound = [e['levelRow'] for e in enemy_rows if e['bnpcNameId'] is None]
        if unbound:
            open_items.append({'code': 'enemy-row-unbound', 'label': 'OPEN', 'detail': '%d of %d ENEMYn Level rows have no BNpcName binding in definitions/kill-bindings (BNpcBase only): %s' % (len(unbound), len(enemy_rows), unbound)})
        # speaker keys per scene used by the interactions
        spk = speaker_keys(story)
        order_dp = []
        noscene = []
        for st in q['steps']:
            if st['seq'] != 0 and not any(i['completesStep'] for i in st['interactions']) and st['type'] not in ('kill', 'instance-entry', 'quest-battle', 'wait-at-location', 'interact-eobj', 'attune-aetheryte'):
                noscene.append(st['seq'])
            for i in st['interactions']:
                if i['confidence'] == 'order-dp':
                    order_dp.append({'seq': st['seq'], 'actorId': i['actorId'], 'actorName': i['actorName'], 'trigger': i['trigger'], 'scene': i['headScene'], 'speakerKeys': spk.get(i['headScene'], [])})
        if order_dp:
            open_items.append({'code': 'order-dp', 'label': 'OPEN', 'detail': '%d interaction(s) mapped by script order alone' % len(order_dp), 'items': order_dp})
        # kill-name evidence
        kill_rows = []
        for st in q['steps']:
            for k in st.get('kills') or []:
                kill_rows.append({'seq': st['seq'], 'bnpcNameId': k['bnpcNameId'], 'name': k['name'], 'bnpcBaseId': k.get('bnpcBaseId'),
                                  'levelRow': (k.get('eventEnemy') or {}).get('levelRow'), 'nameEvidence': k.get('nameEvidence'), 'qty': k['qty'], 'qtySource': k['qtySource']})
        zero = sorted({(r['seq'], r['name']) for r in kill_rows if r['qty'] == 0})
        if zero:
            open_items.append({'code': 'kill-count', 'label': 'OPEN', 'detail': 'qty 0 (script counter max, Lua GetTodoArgs) for %s; the kill count / respawn rule of the event enemy group is not measured' % ', '.join('seq %d %s' % z for z in zero)})
        inferred = sorted({(r['seq'], r['bnpcBaseId'], r['bnpcNameId'], r['name'], r['nameEvidence']) for r in kill_rows if any(w in (r['nameEvidence'] or '') for w in ('pack-reference', 'legacy', 'Garland'))}, key=str)
        if inferred:
            open_items.append({'code': 'enemy-name', 'label': 'INFERRED', 'detail': 'BNpcBase -> BNpcName binding is not a client-sheet row (pack/legacy/Garland evidence); the displayed name equals the TC BNpcName sheet row (checked), the placement-to-name link is inferred', 'items': [{'seq': a, 'bnpcBaseId': b, 'bnpcNameId': c, 'name': d, 'nameEvidence': e} for a, b, c, d, e in inferred]})
        dbind = define_bindings(q, story)
        for b in dbind:
            st = next((x for x in q['steps'] if x['seq'] == b['seq']), None)
            heads = {i['headScene'] for i in st['interactions'] if i['actorId'] == b['targetId']} if st else set()
            plays = {pp['scene'] for i in (st['interactions'] if st else []) if i['actorId'] == b['targetId'] for pp in i['playPlan']}
            b['definitionHeadScenes'] = sorted(heads)
            b['agreesWithDefinition'] = (b['scene'] in heads or b['scene'] in plays) if b['suffix'] is None else None
        bad = [b for b in dbind if b['agreesWithDefinition'] is False]
        if bad:
            open_items.append({'code': 'scene-map-vs-define', 'label': 'OPEN', 'detail': 'the generated interaction scene differs from the SEQ_ define scene of the decoded script for %d binding(s); definitions and scenes/<id>.json were left unchanged, the define scene is the better-evidenced candidate (MEASURED-static define; which scene the client plays is not measured)' % len(bad), 'items': [{k: b[k] for k in ('define', 'seq', 'targetId', 'targetName', 'scene', 'definitionHeadScenes')} for b in bad]})
        # shortest live measurement: one line per blocking step (generated from the step data, never from client behaviour)
        meas = []
        defs_story = story['defines']
        for st in q['steps']:
            sq = st['seq']
            jt = (st.get('journalText') or '').split('\n')[0]
            if st['type'] == 'attune-aetheryte':
                aid = (defs_story.get('AETHERYTE0') or {}).get('value')
                meas.append('seq %d (%s): in the issuer city with a character of the quest start class, touch the city aetheryte (AETHERYTE0 = Aetheryte row %s), then talk to %s; watch which handler/target the client sends for the aetheryte touch, whether a quest scene plays, and which ToDo counters (UI8BL / UI8BH / UI8AL) the host would have to set' % (sq, jt, aid, ' and '.join('%s %d' % (n['name'], n['enpcBaseId']) for n in st['targetEnpc'])))
            if st['type'] in ('interact-eobj', 'wait-at-location') or (st.get('targetEobj') and st['type'] == 'kill'):
                tg = ', '.join('EObj %s %s%s' % (e['eobjId'], e.get('name') or '(unnamed)', (' Level row %s' % e['levelRow']) if e.get('levelRow') else '') for e in st['targetEobj'])
                meas.append('seq %d %s (%s): walk to %s and use / enter it; record the EventStart (handler, target id, event type) the client sends, whether a read-bar appears, and which scene must answer (candidate scenes in the interactions list)' % (sq, st['type'], jt, tg))
            if st.get('kills') and any(k.get('eventEnemy') for k in st['kills']):
                meas.append('seq %d kill (%s): after the stage change watch whether the client creates the event enemy actors of the Level rows %s and what it sends when one dies (per-instance credit, counter UI8..)' % (sq, jt, sorted({(k.get('eventEnemy') or {}).get('levelRow') for k in st['kills']})))
            for i in st['interactions']:
                if i.get('startsQuestBattle'):
                    meas.append('seq %d: talk to %s %d; record the YesNoQuestBattle prompt scene, the answer return value and the packets that start QuestBattle %s' % (sq, i['actorName'], i['actorId'], i['startsQuestBattle']['questBattleId']))
                if i.get('tradeItems'):
                    meas.append('seq %d: hand over %s to %s %d; record the NpcTrade scene return values (ret#n) and the scene that follows' % (sq, ', '.join((t.get('name') or '(item without name: eventItemId %s)' % t.get('eventItemId')) for t in i['tradeItems']), i['actorName'], i['actorId']))
            if st['type'] == 'instance-entry':
                meas.append('seq %d instance-entry (%s): record how the client enters the duty (content-result / duty-entry 5020000 or NPC scene) and what it sends on clear, for CFC %s' % (sq, jt, ', '.join('%s %s' % (x['cfcId'], x['name']) for x in q.get('instances') or [])))
        for t in tokens:
            if t not in served and all(w.startswith('generator capabilities field') for w in tev[t]):
                open_items.append({'code': 'token-generator-only', 'label': 'OPEN', 'detail': 'token %s comes only from the generator capabilities field; no step of the definition shows an EObj / event enemy / quest battle that needs it (step types: %s). It stays as a closed gate until a live check shows what the step really needs' % (t, sorted({st['type'] for st in q['steps']}))})
        # remaining generator gates (the scope gate is the lane's group definition, not a gap)
        orig_gates = list(q.get('gates') or [])
        keep_gates = [g_ for g_ in orig_gates if SCOPE_GATE not in g_]
        for g_ in keep_gates:
            if g_.startswith('issuer has no placement') or g_.startswith('receiver has no placement'):
                open_items.append({'code': 'placement', 'label': 'OPEN', 'detail': 'generator gate: %s (no Level row for the Quest sheet issuer/receiver in the definition)' % g_})
            elif g_.startswith('grand company requirement'):
                open_items.append({'code': 'gc-gate', 'label': 'OPEN', 'detail': 'generator gate: grand company requirement (Quest.GrandCompany / GrandCompanyRank are not evaluated by the rules host)'})
            elif g_.startswith('steps ') and 'order alone' in g_:
                pass   # reported as order-dp above
            else:
                open_items.append({'code': 'gate', 'label': 'OPEN', 'detail': 'generator gate: %s' % g_})
        q['gates'] = keep_gates
        # unlock effect: Quest sheet / unlocks.json record + the quest's own unlock-related QuestParams instructions
        ur = unl_all.get(qid) or {}
        urw = ur.get('rewards') or {}
        icu = urw.get('instanceContentUnlock')
        effects = []
        seen_cfc = set()
        if icu:
            seen_cfc.add(icu['cfcId'])
            effects.append({'kind': 'duty-unlock', 'cfcId': icu['cfcId'], 'name': icu['name'], 'territoryId': icu['territoryId'], 'basis': 'Quest.InstanceContentUnlock (local sheet)', 'label': 'MEASURED', 'duty': duty_info(repo, icu['cfcId'])})
        # duties named by INSTANCEDUNGEON# params (InstanceContent ids): unlocked when the quest also has UNLOCK_ADD_NEW_CONTENT_TO_CF (INFERRED from the
        # instruction name), otherwise only entered / referenced
        has_add = any(k == 'UNLOCK_ADD_NEW_CONTENT_TO_CF' for k, _ in params)
        is_entry = any(st['type'] == 'instance-entry' for st in q['steps'])
        qrow = quest_row(repo, qid)
        req_ids = [qrow['InstanceContent[%d]' % i_] for i_ in range(3) if qrow['InstanceContent[%d]' % i_]]
        pdut = [(k, v) for k, v in params if re.fullmatch(r'INSTANCEDUNGEON\d+', k)]
        icmap = instance_cfc(repo, [v for _, v in pdut] + req_ids)
        for k, v in pdut:
            cfcid, nm, terr = icmap[v]
            if cfcid in seen_cfc:
                continue
            seen_cfc.add(cfcid)
            effects.append({'kind': 'duty-unlock' if has_add else 'duty-entered', 'cfcId': cfcid, 'name': nm, 'territoryId': terr, 'enteredByQuest': is_entry,
                            'basis': 'QuestParams %s = InstanceContent %d' % (k, v) + (' + UNLOCK_ADD_NEW_CONTENT_TO_CF (unlock meaning from the instruction name)' if has_add else ' (the quest names the duty; the sheet does not say it unlocks it)'),
                            'label': 'INFERRED' if has_add else 'MEASURED (reference) / OPEN (whether it also unlocks)', 'duty': duty_info(repo, cfcid)})
        for u_ in urw.get('unlocks') or []:
            if u_['kind'] == 'system':
                effects.append({'kind': 'system-flag', 'instruction': u_['instruction'], 'value': u_['value'], 'basis': u_['basis'], 'label': 'INFERRED'})
        clear_req = []
        for v in req_ids:
            cfcid, nm, terr = icmap[v]
            clear_req.append({'instanceContentId': v, 'cfcId': cfcid, 'name': nm, 'territoryId': terr, 'basis': 'Quest.InstanceContent[] (local sheet), join %s' % qrow['InstanceContentJoin'], 'label': 'MEASURED (column) / INFERRED (meaning: the duty has to be cleared)',
                              'systemSide': SYSTEM_SPEC['duty-clear'], 'duty': duty_info(repo, cfcid)})
        if clear_req:
            open_items.append({'code': 'duty-clear-gate', 'label': 'OPEN', 'detail': 'Quest.InstanceContent[] names the duty/duties %s as a requirement (not an unlock); nothing evaluates a cleared-duty requirement when offering the quest (DutyHost.Cleared is not read by ClientQuests)' % [(c_['cfcId'], c_['name']) for c_ in clear_req]})
        for s_ in urw.get('systemRewards') or []:
            effects.append({'kind': 'quest-reward-other', 'questRewardOtherId': s_['questRewardOtherId'], 'name': s_['name'], 'icon': s_.get('icon'), 'basis': 'Quest.QuestRewardOther (local sheet; the row name is unreadable "%s")' % s_['name'], 'label': 'MEASURED (row id) / OPEN (meaning)'})
        gcreq = (ur.get('requirements') or {})
        if gcreq.get('grandCompany'):
            effects.append({'kind': 'grand-company', 'grandCompany': gcreq['grandCompany'], 'rank': gcreq.get('grandCompanyRank'), 'basis': 'Quest.GrandCompany / GrandCompanyRank (local sheet)', 'label': 'MEASURED', 'role': 'requirement'})
        for e_ in effects:
            e_['systemSide'] = SYSTEM_SPEC[e_['kind']] if e_['kind'] in SYSTEM_SPEC else 'the duty is entered by an instance-entry step of this quest (duty lane: DutyHost / cfc data); nothing is unlocked by the quest itself'
        unlock_params = [{'instruction': k, 'arg': v} for k, v in params if UNLOCK_PARAM.search(k)]
        unlock_block = {'groups': q.get('groups'), 'setMemberships': [{'set': r_['set'], 'role': r_['role'], 'note': r_['note']} for r_ in unl_sets.get(qid, [])],
                        'effects': effects, 'dutyClearRequirements': clear_req, 'unlockParams': unlock_params,
                        'presentationNote': 'UNLOCK_IMAGE_DUNGEON / HOW_TO_nnn / SCREENIMAGEn / UNLOCK_ADD_NEW_CONTENT_TO_CF args are script instructions of the quest (MEASURED, Quest.QuestParams); what the client shows for them (unlock image, how-to page, new-content notice) and which sheet their arg indexes is OPEN', 'unlocksJsonRecord': bool(ur)}
        noitem = [(st['seq'], i['actorId']) for st in q['steps'] for i in st['interactions'] for t in (i.get('tradeItems') or []) if t.get('eventItemId') is None]
        if noitem:
            open_items.append({'code': 'trade-item', 'label': 'OPEN', 'detail': 'the hand-over interaction(s) %s carry a trade item without eventItemId / name in the definition (the generated map has no event item for the hand-over); the item the step needs is not data-resolved' % noitem})
        # prerequisites
        prev = q['requirements']['previous']
        prereq = [{'questId': p, 'inPlayable': p in playable, 'inDefinitions': p in defs} for p in prev]
        if any(not p_['inPlayable'] for p_ in prereq):
            open_items.append({'code': 'prereq-not-listed', 'label': 'INFERRED', 'detail': 'previous quest(s) %s are not in playable.json: the quest is reachable only by a test grant until they are playable (Quest sheet PreviousQuest, MEASURED)' % [p_['questId'] for p_ in prereq if not p_['inPlayable']]})
        q['capabilities'] = tokens
        q['e27gu1'] = {
            'enabled': False,
            'lane': LANE, 'status': 'CLOSED' if (closed or any(o['code'] in BLOCKING and o['label'] == 'OPEN' for o in open_items)) else 'CANDIDATE', 'note': 'registration data only; nothing here was played; CANDIDATE = no closed token and no blocking open item',
            'requiresCapabilities': tokens, 'capabilityEvidence': tev, 'generatorCapabilities': generator_caps,
            'servedHostAtBuild': sorted(host), 'servedFrontAtBuild': sorted(front),
            'eobjPlacements': eobj_pl, 'npcPlacementsResolved': npc_res, 'questParams': qp, 'killRows': kill_rows,
            'killBindings': [b for b in kb.get(qid, [])],
            'dataReadyGroups': dready.get(qid, {}).get('eventEnemyGroups'),
            'previousStatus': prereq, 'defineBindings': dbind,
            'originalGates': orig_gates, 'unlock': unlock_block,
            'note': 'the quest has no closed capability token only if requiresCapabilities has no token missing from the served sets; the unlock effects are PENDING (nothing applies them)',
        }
        with open(out / ('%d.json' % qid), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(q, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write('\n')
        register.append({'questId': qid, 'name': q['name'], 'level': q['level'], 'definition': '%d.json' % qid, 'status': 'CLOSED',
                         'requiresCapabilities': tokens, 'closedTokens': closed, 'requiresSwitches': {t: SWITCHES.get(t, 'served now') for t in tokens},
                         'previous': prev, 'previousJoin': q['requirements']['previousJoin'], 'previousInPlayable': [p['inPlayable'] for p in prereq],
                         'candidate': q['e27gu1']['status'] == 'CANDIDATE',
                         'dutyClearRequirements': [{k_: v_ for k_, v_ in c_.items() if k_ != 'duty'} | {'dutyData': c_['duty']} for c_ in clear_req],
                         'pendingEffects': [{k_: v_ for k_, v_ in e_.items() if k_ != 'duty'} | ({'dutyData': e_['duty']} if 'duty' in e_ else {}) for e_ in effects],
                         'open': open_items, 'shortestMeasurement': meas})
    listed_rows = []
    for qid in LISTED:
        d = defs[qid]
        listed_rows.append({'questId': qid, 'name': d['name'], 'level': d['level'], 'tokens': sorted(derive_tokens(d, tm_ids)[0]), 'inPlayable': qid in playable,
                            'note': 'already in playable.json (closed by the attune token); no second definition written. seq-1 interactions of the generated map are order-dp (see work/e26/specs/adventurer-intro.md section on 65644/66104).'})
    reg = {'schema': 'e27-lane-register/1', 'lane': LANE, 'alreadyListed': listed_rows,
           'switch': 'none: data only; nothing reads data/original-client/quests/e27-gap-unlock-1/',
           'servedCapabilitiesAtBuild': {'host': sorted(host), 'front': sorted(front)},
           'enabled': False, 'register': [],
           'proposedRegister': [{'questId': r_['questId'], 'name': r_['name'], 'file': 'e27-gap-unlock-1/%s' % r_['definition'], 'needsTestGrant': r_['previous'] if not all(r_['previousInPlayable']) else [],
                         'pendingEffects': r_['pendingEffects']} for r_ in register if r_['candidate']],
           'registerNote': 'Nothing registered. proposedRegister is for review only. Unlock effects remain pending.',
           'held': [r_ for r_ in register if not r_['candidate']],
           'candidates': [r_ for r_ in register if r_['candidate']],
           'merge': ['1. Keep candidates disabled until prerequisites, open items and pending unlock effects have been reviewed and implemented.',
                     '2. Each quest keeps sceneMapFile scenes/<id>.json (unchanged); the scope gate was removed from `gates` (e27gu1.originalGates keeps it); order-dp items in held[].open are still unmeasured.',
                     '3. Rerun check_gap_unlock_1.py (with --merged after the merge).']}
    with open(out / 'register.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote %d quests to %s' % (len(register), out))


if __name__ == '__main__':
    main()
