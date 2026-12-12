"""fate-1: build data/original-client/e27-fate-1/ (FATE catalogue for La Noscea and the Black Shroud).

Lane tool, not part of the patch. Read-only inputs:
  Fate / BNpcName / Item sheets   work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/*.jsonl.gz
  client layout markers           state/conversion-cache/territories/<bg>/scene/markers.json  (planevent.lgb EventRange, layer FATE_nnn)
  placement reference (legacy)    data/original-client/spawns/<territory>.json  separate.legacyFate / observedFateRows
  community item relations        work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_fate_item_edges_community.jsonl.gz
Run from the repo root:
  work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/e27/lanes/fate-1/build_fate_1.py
"""
import base64, gzip, hashlib, json, math, os, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..', '..', '..'))
SHEETS = 'work/world-evidence-pack/v2/FFXIV_TW_7_3_Official_Client_Audit/client_tables/sheets/'
EDGES = 'work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/stats_fate_item_edges_community.jsonl.gz'
OUT = os.path.join(ROOT, 'work/e27/lanes/fate-1/stage/data/original-client/e27-fate-1')
TERR = {134: 'La Noscea', 135: 'La Noscea', 137: 'La Noscea', 138: 'La Noscea', 139: 'La Noscea', 180: 'La Noscea',
        148: 'The Black Shroud', 152: 'The Black Shroud', 153: 'The Black Shroud', 154: 'The Black Shroud'}


def rd(p):
    return os.path.join(ROOT, p)


def sheet(name):
    out = {}
    with gzip.open(rd(SHEETS + name), 'rt', encoding='utf-8') as f:
        for l in f:
            r = json.loads(l)
            out[r['row_id']] = r['values']
    return out


def sstr(v):
    """SeString cell -> (text, payload type list). 02 <type> <len+1> <data> 03; type 0x10 = new line."""
    if isinstance(v, str):
        return v, []
    if not isinstance(v, dict) or 'raw_base64' not in v:
        return '', []
    b = base64.b64decode(v['raw_base64'])
    out, types, i = bytearray(), [], 0
    while i < len(b):
        if b[i] == 2 and i + 3 < len(b):
            t, ln = b[i + 1], b[i + 2]
            if ln >= 0xF0:
                raise SystemExit('multi-byte SeString length not handled')
            n = ln - 1
            types.append(t)
            out += b'\n' if t == 0x10 else ('{payload:%02x}' % t).encode()
            i += 3 + n + 1
        else:
            out.append(b[i]); i += 1
    return out.decode('utf-8'), types


def sha(p):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for c in iter(lambda: f.read(1 << 20), b''):
            h.update(c)
    return h.hexdigest()


def main():
    fate = sheet('fate_tc.jsonl.gz')
    bn = sheet('bnpcname_tc.jsonl.gz')
    item = sheet('item_tc.jsonl.gz')
    loc2fate = {}
    for rid, v in fate.items():
        if v[9]:
            loc2fate.setdefault(v[9], []).append(rid)
    edges = {}
    with gzip.open(rd(EDGES), 'rt', encoding='utf-8') as f:
        for l in f:
            e = json.loads(l)
            edges.setdefault(int(e['fate_id']), []).append(e)

    entries, seasonal, orphans, problems, unnamed = [], [], [], [], []
    dropped, gidstat = [], {}
    srcfiles = {}
    for tid in sorted(TERR):
        sp = json.load(open(rd('data/original-client/spawns/%d.json' % tid), encoding='utf-8'))
        t = sp['territory']
        mp = 'state/conversion-cache/territories/%s/scene/markers.json' % t['bg']
        srcfiles[str(tid)] = {'spawns': 'data/original-client/spawns/%d.json' % tid, 'markers': mp, 'markersSha256': sha(rd(mp))}
        mk = json.load(open(rd(mp), encoding='utf-8'))['markers']
        groups = {}
        for g in sp['separate']['legacyFate']:
            groups.setdefault(g['layer'], []).append(g)
        observed = {}
        for o in sp['separate']['observedFateRows']:
            observed.setdefault(o['fateId'], []).append(o)
        matched_layers = set()
        lgid = {}
        sp2 = json.load(open(rd('state/conversion-cache/territories/%s/spawns/spawns.json' % t['bg']), encoding='utf-8'))
        for g in sp2['groups']:
            if g.get('category') == 'fate':
                for p in g.get('points', []):
                    lgid.setdefault(p['layer'], set()).add(p['reference']['baseInfo']['groupId'])
        seen_fate_ids = set()
        for m in mk['eventRanges']:
            lay = m['layer']
            ids = loc2fate.get(m['InstanceId'])
            numbered = lay.startswith('FATE_') and lay[5:].isdigit()
            if not ids:
                if numbered:
                    orphans.append({'territory': tid, 'layer': lay, 'instanceId': m['InstanceId']})
                continue
            for fid in ids:
              v = fate[fid]
              name, _ = sstr(v[0])
              if not (numbered or lay.startswith('FATE_ODIN_')):  # also catches non-FATE-prefixed layers (e.g. NEWYEAR_2016_06) whose InstanceId is a Fate.Location
                  seen_fate_ids.add(fid)
                  seasonal.append({'fateId': fid, 'name': name, 'territory': tid, 'layer': lay,
                                   'reason': 'layer name is an event/collaboration/special layer, not a numbered FATE_nnn layer; out of lane scope; purpose OPEN'})
                  continue
              if not name:
                  problems.append('fate %d has empty name' % fid)
              desc, dt = sstr(v[1]); obj, ot = sstr(v[2])
              if set(dt + ot) - {0x10}:
                  problems.append('fate %d unexpected SeString payload %s' % (fid, set(dt + ot)))
              status = [sstr(v[i])[0] for i in (3, 4, 5)]
              seen_fate_ids.add(fid)
              cx, cy, cz = m['position']
              sc = m['transform']['scale']
              matched_layers.add(lay)
              # monsters: legacy layer groups (client layer name == legacy layer name) + community observations
              lg = []
              for g in groups.get(lay, []):
                  nid = g['bnpcName']['id']['value']
                  pts = []
                  for p in g['points']:
                      d = math.hypot(p['position'][0] - cx, p['position'][2] - cz)
                      pts.append({'instanceId': p['instanceId'], 'position': p['position'], 'level': p['level'],
                                  'wanderingRangeRaw': p['wanderingRangeRaw'], 'popIntervalRaw': p['popIntervalRaw'],
                                  'horizontalDistanceToCentre': round(d, 3)})
                  lg.append({'bnpcNameId': nid, 'bnpcBase': g['bnpcBase']['value'],
                             'tcName': (bn[nid][0] if nid in bn and bn[nid][0] else None), 'levelRange': g['levelRange'],
                             'count': g['count'], 'points': pts,
                             'evidence': 'legacy_layout_candidate (Sapphire 620aed1 layer %s, targets 3.3); name re-read from BNpcName' % lay})
              ob = [{'bnpcNameId': o['bnpcNameId'], 'bnpcBase': o['bnpcBase'], 'tcName': bn[o['bnpcNameId']][0] or None,
                     'rows': o['rows'], 'evidence': 'community Mappy observation (no version, no position)'} for o in observed.get(fid, [])]
              shared = len(ids) > 1
              lset = {(g['bnpcNameId'], g['bnpcBase']) for g in lg}
              oset = {(g['bnpcNameId'], g['bnpcBase']) for g in ob}
              mons = {}
              for g in lg:
                  k = (g['bnpcNameId'], g['bnpcBase'])
                  attributed = (not shared) or k in oset
                  mons[k] = {'bnpcNameId': k[0], 'bnpcBase': k[1], 'tcName': g['tcName'], 'levelRange': g['levelRange'], 'count': g['count'],
                             'points': g['points'], 'seenInObservation': k in oset,
                             'attribution': 'layer-single-fate' if not shared else ('layer-shared-and-observed-for-this-fate' if attributed else 'layer-shared-UNRESOLVED'),
                             'evidence': g['evidence']}
              for o in ob:
                  k = (o['bnpcNameId'], o['bnpcBase'])
                  if k not in mons:
                      mons[k] = {'bnpcNameId': k[0], 'bnpcBase': k[1], 'tcName': o['tcName'], 'levelRange': None, 'count': None, 'points': [],
                                 'seenInObservation': True, 'attribution': 'observation-only', 'evidence': o['evidence']}
              ml = sorted(mons.values(), key=lambda x: (x['bnpcNameId'], x['bnpcBase']))
              for x in ml:
                  x['role'] = 'OPEN (hostile / ally / interactable object not told apart by any local field)'
                  lr = x['levelRange']
                  x['levelOutsideFateBand'] = bool(lr) and (lr[1] < v[10] or lr[0] > v[11])
                  for p in x['points']:
                      p['beyondScaleX'] = p['horizontalDistanceToCentre'] > sc[0]
              if lg and ob:
                  agree = 'observation-subset-of-layer' if oset <= lset else 'observation-has-extra-pairs'
              elif lg:
                  agree = 'layer-only'
              elif ob:
                  agree = 'observation-only'
              else:
                  agree = 'none'
              ri = []
              for e in edges.get(fid, []):
                  iid = int(e['item_id'])
                  nm = item[iid][0] if iid in item else None
                  if nm != e['item_name_tw']:
                      problems.append('fate %d item %d name differs: sheet %r edge %r' % (fid, iid, nm, e['item_name_tw']))
                  ri.append({'itemId': iid, 'name': nm, 'evidence': 'community Teamcraft fate-sources relation; medal condition, quantity, probability UNVERIFIED'})
              rule = v[7]
              oi = ['goal count / progress per event', 'duration', 'rewards.exp', 'rewards.gil', 'start/progress/end carrier (see packets.json)']
              if not ml:
                  oi.append('bnpcs: none bound')
              oi.append('which bnpcs are the enemies to defeat (role OPEN)')
              if any(not m['points'] for m in ml):
                  oi.append('bnpc placement missing for: ' + ', '.join(str(m['tcName']) for m in ml if not m['points']))
              if any(m['attribution'] == 'layer-shared-UNRESOLVED' for m in ml):
                  oi.append('shared EventRange %s: which fate owns the layer monsters' % ids)
              if rule == 2:
                  oi.append('motivation NPC identity and position (turn-in)')
              if any(m['tcName'] is None for m in ml):
                  oi.append('bnpc with empty BNpcName: stays unbound')
              if not (lg or ob):
                  pass
              entries.append({
                  'fateId': fid, 'name': name, 'category': 'odin-layer' if lay.startswith('FATE_ODIN_') else 'numbered-layer',
                  'description': desc, 'objectiveText': obj, 'statusText': status,
                  'territory': {'id': tid, 'region': TERR[tid], 'bg': t['bg'], 'placeNameId': t['placeNameId'], 'placeName': t['placeName']},
                  'sharedLocationWith': [x for x in ids if x != fid],
                  'location': {'instanceId': m['InstanceId'], 'layer': lay, 'layerId': m['layerId'], 'file': m['id'].split('/%d/' % m['layerId'])[0],
                               'shape': m['trigger']['shape'], 'position': m['position'], 'scale': sc,
                               'evidence': 'MEASURED client layout: Fate.Location == planevent EventRange InstanceId; tier client_layout'},
                  'level': {'min': v[10], 'max': v[11]},
                  'columns': {'rule': rule, 'fateRuleEx': v[8], 'iconObjective': v[16], 'iconMap': v[17], 'music': v[19],
                              'screenImageAccept': v[21], 'screenImageComplete': v[22], 'screenImageFailed': v[23],
                              'col39': v[39], 'col40': v[40]},
                  'objective': {'kindCandidate': 'gather-and-turn-in' if rule == 2 else 'unresolved',
                                'evidence': 'INFERRED: Rule==2 labelled Gathering by Kawari FateRule (REFERENCE, Global build); other rule values unnamed',
                                'goalCount': None, 'goalCountStatus': 'OPEN (no local column)'},
                  'bnpcs': ml, 'bnpcSourceAgreement': agree,
                  'rewards': {'itemCandidates': ri, 'exp': None, 'gil': None, 'expStatus': 'OPEN: local EXP matrix covers levels 80-99 only',
                              'gilStatus': 'OPEN'},
                  'duration': {'seconds': None, 'status': 'OPEN (REFERENCE only: Kawari FATE_TIME_LIMIT 900 s, Global-build emulator constant)'},
                  'playable': False, 'openItems': oi})
        for fid in sorted(set(observed) - seen_fate_ids):
            dropped.append({'fateId': fid, 'territory': tid, 'name': sstr(fate[fid][0])[0] if fid in fate else None,
                            'reason': 'community-observed in this territory but no EventRange here carries this Fate.Location (Location=%s); stays closed' % (fate[fid][9] if fid in fate else None)})
        glay = {}
        for e in entries:
            if e['territory']['id'] == tid and e['location']['layer'] in lgid:
                e['legacyGroupIdMatchesLayerId'] = (lgid[e['location']['layer']] == {e['location']['layerId']})
                glay[e['legacyGroupIdMatchesLayerId']] = glay.get(e['legacyGroupIdMatchesLayerId'], 0) + 1
        gidstat[str(tid)] = glay
    entries.sort(key=lambda e: e['fateId'])
    seasonal.sort(key=lambda e: (e['territory'], e['fateId']))
    orphans.sort(key=lambda e: (e['territory'], e['layer']))
    ids = [e['fateId'] for e in entries]
    if len(ids) != len(set(ids)):
        problems.append('fate id appears in more than one territory/layer')
    agree = {}
    for e in entries:
        agree[e['bnpcSourceAgreement']] = agree.get(e['bnpcSourceAgreement'], 0) + 1
    doc = {'schema': 'e27-fate-1/1', 'generatedBy': 'work/e27/lanes/fate-1/build_fate_1.py',
           'scope': 'FATEs whose Fate.Location EventRange lies in La Noscea (134,135,137,138,139,180) or The Black Shroud (148,152,153,154); numbered FATE_nnn and FATE_ODIN_nn layers only',
           'sources': srcfiles, 'counts': {'entries': len(entries), 'byTerritory': {str(k): sum(1 for e in entries if e['territory']['id'] == k) for k in sorted(TERR)},
                                           'bnpcSourceAgreement': agree, 'seasonalExcluded': len(seasonal), 'observedNotCatalogued': len(dropped), 'legacyGroupIdCheckByTerritory': gidstat, 'unnamedExcluded': len(unnamed), 'orphanNumberedLayers': len(orphans)},
           'unnamedExcluded': unnamed, 'observedNotCatalogued': dropped, 'legacyGroupIdCheckByTerritory': gidstat, 'problems': problems, 'fates': entries, 'seasonalExcluded': seasonal, 'orphanNumberedLayers': orphans}
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, 'fates.json'), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1, sort_keys=True); f.write('\n')
    print(json.dumps(doc['counts'], ensure_ascii=False), 'problems', problems)


KAWARI = 'work/world-evidence-pack/v2/research_completion/combat_stats/repositories/redstrate__Kawari/source/'
PACKETS = {
    'schema': 'e27-fate-1-packets/1',
    'note': 'Needed carriers for a FATE. Opcodes of the server packets are the TC 7.3 numbers from data/original-client/opcodes-tc-7.3.json. ActorControl category numbers and field layouts are REFERENCE (Kawari, Global-build emulator): none is measured in the TC client. No packet is sent by this lane.',
    'reference': {'repo': 'redstrate/Kawari (copy in the evidence pack)', 'commit': 'eaac3f4156bfd74f865338d2429ffa0867a7033d', 'files': [KAWARI + 'core/src/ipc/zone/server/actor_control.rs', KAWARI + 'servers/world/src/server/fate.rs', KAWARI + 'core/src/ipc/zone/client/client_trigger.rs']},
    'serverToClient': [
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2353, 'meaning': 'FateInit {fate_id u32, state u32}', 'carrier': 'ActorControlSelf', 'ourDocsKnow': 'opcode yes (opcodes-tc-7.3.json); category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2356, 'meaning': 'CreateFateContext {fate_id, is_bonus}', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2366, 'meaning': 'FateProgress {fate_id, progress 0..100 assumed}', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2364, 'meaning': 'FateUpdate {fate_id, progress, param}', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2362, 'meaning': 'FateLevelSynced {fate_id} (without it the Level Sync button disappears)', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2359, 'meaning': 'SetupMotivationNpc {fate_id, npc object id, unk, x, y, z x1000 i32} (turn-in FATEs)', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2360, 'meaning': 'SetCollectionPointNpc {fate_id, npc object id}', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2370, 'meaning': 'FateUpdateTargetableStatus {fate_id}', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'ActorControlSelf', 'tcOpcode': 522, 'tcSize': 32, 'category': 2351, 'meaning': 'FateStartNpc {actor id}: marks an NPC as FATE start NPC (reply to RequestFateNpc)', 'ourDocsKnow': 'category NO', 'label': 'REFERENCE'},
        {'name': 'UnkFate (Global opcode 340, 24 B)', 'tcOpcode': None, 'meaning': '{fate_id, unk, start_timestamp, unk, time_limit seconds, unk}: start time and duration for the countdown', 'ourDocsKnow': 'NO: no TC opcode of this name in opcodes-tc-7.3.json', 'label': 'REFERENCE (Global opcode); TC number unmeasured'},
        {'name': 'SharedFATEInformation (Global opcode 647, 16 B)', 'tcOpcode': None, 'meaning': 'Shared FATE window page; per-zone counts', 'ourDocsKnow': 'NO (docs/original-client-features.md lists 0x3F3/1011 OpenSharedFATEWindow as ClientTrigger only)', 'label': 'REFERENCE; not needed for single-player'},
        {'name': 'NpcSpawn', 'tcOpcode': 198, 'tcSize': 656, 'meaning': 'CommonSpawn.fate_id u16 (after display flags, before resource points) and display flag 0x004 FATE_START_NPC', 'ourDocsKnow': 'opcode yes; fate_id offset NOT in our docs and e3_exp.py p_npc_spawn writes no fate field', 'label': 'REFERENCE'},
        {'name': 'ObjectSpawn', 'tcOpcode': 786, 'tcSize': 64, 'meaning': 'fate u16 at +0x24', 'ourDocsKnow': 'YES, MEASURED (docs/original-client-event-packets.md:126; event_packets.py spawn_object fate=)', 'label': 'MEASURED'},
    ],
    'clientToServer': [
        {'name': 'ClientTrigger', 'tcOpcode': 119, 'command': 809, 'meaning': 'StartPreparingFATE {fate_id, motivation npc id}', 'ourDocsKnow': 'opcode 119 yes (unnamed in the opcode file; docs name it ClientTrigger); command NO', 'label': 'REFERENCE'},
        {'name': 'ClientTrigger', 'tcOpcode': 119, 'command': 812, 'meaning': 'EnteredRunningFate {fate_id}', 'ourDocsKnow': 'command NO', 'label': 'REFERENCE'},
        {'name': 'ClientTrigger', 'tcOpcode': 119, 'command': 813, 'meaning': 'FateLevelSync {fate_id, unk}', 'ourDocsKnow': 'command NO', 'label': 'REFERENCE'},
        {'name': 'ClientTrigger', 'tcOpcode': 119, 'command': 814, 'meaning': 'RequestFateNpc {actor id}; answer with ActorControlSelf FateStartNpc', 'ourDocsKnow': 'command NO', 'label': 'REFERENCE'},
        {'name': 'ClientTrigger', 'tcOpcode': 119, 'command': 1009, 'meaning': 'OpenSharedFATEWindow {page}', 'ourDocsKnow': 'listed as ignore (docs/original-client-features.md:105,234)', 'label': 'REFERENCE'},
    ],
    'referenceSequence': 'Kawari inform_fate_spawn: FateInit(state 1) -> SetupMotivationNpc (if any) -> CreateFateContext -> UnkFate (if Running) -> FateInit(real state) -> SetupMotivationNpc again -> FateUpdateTargetableStatus. Progress: FateUpdate; at 100 the FATE moves to Ended. REFERENCE only.',
    'referenceStates': {'0': 'Unk0', '1': 'Unk1', '2': 'Unk2', '3': 'Preparing (needs a motivation NPC)', '4': 'Running', '5': 'Ending', '6': 'Unk6', '7': 'Ended', '8': 'Failed', '9': 'Unk9', '10': 'Unk10'},
    'measurementToClose': 'Read the TC ActorControlSelf (522) dispatcher cat table for 2351..2370 (the same way categories 203/509 were traced, docs/original-client-event-packets.md:71-72), then fill FateContext with FateInit+CreateFateContext+FateUpdate and look at the client FATE UI (circle, progress bar, timer).'}
REGISTER = {'lane': 'fate-1', 'enabled': False, 'switch': 'OF_E27_FATE1', 'catalog': 'data/original-client/e27-fate-1/fates.json',
            'packets': 'data/original-client/e27-fate-1/packets.json', 'playable': [],
            'note': 'Data only. No FATE is playable: goal, duration, EXP/gil, packet categories and (for many) monster placement are OPEN. Overlaps data/original-client/e27-sys-fates (lane c5-sys-fates): same Fate ids, but that file has no position, description or per-monster spawn points.'}
os.makedirs(OUT, exist_ok=True)
for n, o in (('packets.json', PACKETS), ('register.json', REGISTER)):
    with open(os.path.join(OUT, n), 'w', encoding='utf-8', newline='\n') as f:
        json.dump(o, f, ensure_ascii=False, indent=1, sort_keys=True); f.write('\n')
main()
