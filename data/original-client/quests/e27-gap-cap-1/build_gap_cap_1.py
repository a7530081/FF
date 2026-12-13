"""E27 lane gap-cap-1: build the closed registration data for 2.0 quests that wait for a front/rules capability.

Reads only: data/original-client/quests/{definitions-e25d,data-ready-e25d,kill-bindings-e25d,station-trial,playable,trade-multi}.json,
data/original-client/npcs/*.json (client-layout EObj placements), data/story/scenes/<id>.json (decoded scripts), the installed TC sheets
(Quest.QuestParams for ENEMYn/EOBJECTn/EVENTRANGEn/...), src/Reimagined.Runs/ClientQuests.cs and work/original-client-run/event_flow.py
(served capability sets). Writes only to --out. Never starts anything. Engineering data: nothing here was played in the client.

Output per quest: <id>.json = the definitions-e25d record (playable.json shape) with `capabilities` set to the exact closed tokens it needs and
an `e27gc1` block (derivation, EObj layout placements, QuestParams resolution); register.json = the integrator list (tokens, switches,
open items, shortest live measurement). The quests stay closed: every listed token is absent from the served sets.

Usage: python -I -B -X utf8 build_gap_cap_1.py --repo-root <repo> --out <dir>
"""
import argparse
import json
import re
import sys
from pathlib import Path

LANE = 'gap-cap-1'
QUESTS = [65618, 65770, 65879, 65915, 65954, 66055, 66255, 66336, 66368, 66537, 66895, 69406]
# already listed in playable.json (held closed by the `attune` token); owned by the intro-tour module (work/e26/specs/adventurer-intro.md),
# so no second definition is written here.
LISTED = [65644, 66104]

INSTALL_EXD = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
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
}
KNOWN_TOKENS = {'cutscene', 'guild-join', 'scene-zone-move', 'hand-over', 'hand-over-multi', 'eobj-interact', 'quest-battle',
                'event-enemies', 'emote', 'attune', 'instance-duty'}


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
    return host, front


def quest_params(repo, qid):
    sys.path.insert(0, str(repo / 'tools' / 'story'))
    import _msq_schema as S
    row = S.read(INSTALL_EXD, 'Quest', repo / QUEST_SCHEMA, rows={qid})[qid]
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
    return S.read(INSTALL_EXD, 'Level', repo / 'tools/engine_route/town_schemas/Level.yml', rows=set(ids))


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

    for tok in q.get('capabilities') or []:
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
                add('hand-over', 'seq %d actor %s trades %s' % (sq, i['actorId'], ', '.join(t['name'] for t in i['tradeItems'])))
    for qb in q.get('questBattles') or []:
        add('quest-battle', 'questBattles[] QB %s' % qb['questBattleId'])
    for ins in q.get('instances') or []:
        add('instance-duty', 'instances[] CFC %s %s' % (ins['cfcId'], ins['name']))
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
                    meas.append('seq %d: hand over %s to %s %d; record the NpcTrade scene return values (ret#n) and the scene that follows' % (sq, ', '.join(t['name'] for t in i['tradeItems']), i['actorName'], i['actorId']))
            if st['type'] == 'instance-entry':
                meas.append('seq %d instance-entry (%s): record how the client enters the duty (content-result / duty-entry 5020000 or NPC scene) and what it sends on clear, for CFC %s' % (sq, jt, ', '.join('%s %s' % (x['cfcId'], x['name']) for x in q.get('instances') or [])))
        for t in tokens:
            if t not in served and all(w.startswith('generator capabilities field') for w in tev[t]):
                open_items.append({'code': 'token-generator-only', 'label': 'OPEN', 'detail': 'token %s comes only from the generator capabilities field; no step of the definition shows an EObj / event enemy / quest battle that needs it (step types: %s). It stays as a closed gate until a live check shows what the step really needs' % (t, sorted({st['type'] for st in q['steps']}))})
        # prerequisites
        prev = q['requirements']['previous']
        prereq = [{'questId': p, 'inPlayable': p in playable, 'inDefinitions': p in defs} for p in prev]
        q['capabilities'] = tokens
        q['e27gc1'] = {
            'lane': LANE, 'status': 'CLOSED', 'note': 'registration data only: the quest stays closed until every requiresCapabilities token is served; nothing here was played',
            'requiresCapabilities': tokens, 'capabilityEvidence': tev, 'generatorCapabilities': generator_caps,
            'servedHostAtBuild': sorted(host), 'servedFrontAtBuild': sorted(front),
            'eobjPlacements': eobj_pl, 'npcPlacementsResolved': npc_res, 'questParams': qp, 'killRows': kill_rows,
            'killBindings': [b for b in kb.get(qid, [])],
            'dataReadyGroups': dready.get(qid, {}).get('eventEnemyGroups'),
            'previousStatus': prereq, 'defineBindings': dbind,
        }
        with open(out / ('%d.json' % qid), 'w', encoding='utf-8', newline='\n') as f:
            json.dump(q, f, ensure_ascii=False, indent=1, sort_keys=False)
            f.write('\n')
        register.append({'questId': qid, 'name': q['name'], 'level': q['level'], 'definition': '%d.json' % qid, 'status': 'CLOSED',
                         'requiresCapabilities': tokens, 'closedTokens': closed, 'requiresSwitches': {t: SWITCHES.get(t, 'served now') for t in tokens},
                         'previous': prev, 'previousJoin': q['requirements']['previousJoin'], 'previousInPlayable': [p['inPlayable'] for p in prereq],
                         'open': open_items, 'shortestMeasurement': meas})
    listed_rows = []
    for qid in LISTED:
        d = defs[qid]
        listed_rows.append({'questId': qid, 'name': d['name'], 'level': d['level'], 'tokens': sorted(derive_tokens(d, tm_ids)[0]), 'inPlayable': qid in playable,
                            'note': 'already in playable.json (closed by the attune token); no second definition written. seq-1 interactions of the generated map are order-dp (see work/e26/specs/adventurer-intro.md section on 65644/66104).'})
    reg = {'schema': 'e27-lane-register/1', 'lane': LANE, 'alreadyListed': listed_rows,
           'switch': 'none: data only; nothing reads data/original-client/quests/e27-gap-cap-1/',
           'servedCapabilitiesAtBuild': {'host': sorted(host), 'front': sorted(front)},
           'register': [], 'registerNote': 'No quest is registered for play: every quest needs at least one closed token. `held` lists them with the tokens; the integrator appends a quest to playable.json only after every token in closedTokens is served on both sides.',
           'held': register,
           'merge': ['1. Per quest, when all of closedTokens are served: append e27-gap-cap-1/<id>.json to playable.json quests (drop the e27gc1 block if the loader rejects unknown keys; the front reads capabilities, sceneMapFile, nativeId).',
                     '2. Each quest keeps sceneMapFile scenes/<id>.json (unchanged); order-dp items in register held[].open are still unmeasured.',
                     '3. Rerun check_gap_cap_1.py (with --merged after the merge).']}
    with open(out / 'register.json', 'w', encoding='utf-8', newline='\n') as f:
        json.dump(reg, f, ensure_ascii=False, indent=1)
        f.write('\n')
    print('wrote %d quests to %s' % (len(register), out))


if __name__ == '__main__':
    main()
