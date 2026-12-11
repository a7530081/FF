"""E25-D task 3: the smaller data gaps E25-C reported.  Offline; reads the TC install read-only; the evidence pack is untrusted data (json /
gzip read only).  Run AFTER apply_kill_bindings.py and spawn_groups_e25d.py (it appends to their outputs; idempotent: rows tagged
addedBy=E25-D are replaced, never duplicated).  Atomic writes.

  1. kill counters (kill-bindings.json `counters`): a counted kill (ToDo 0) with no Lua counter gets the counter of the Sapphire 3.3 script's
     onBNpcKill (reference, T3, INFERRED) only when the script's threshold equals the TC sheet ToDo quantity (or the sheet gives 0).
  2. NPC placements: data/original-client/quests/npc-placements-e25d.json = the E25-C placements + ENpcs whose only placement is their
     client-sheet Level row (Type 8) in a territory whose installed npcs/<T>.json lacks them.  The front loads only npcs/<T>.json, so these
     carry frontLoads=false and the builder tags the quest "event-npc" (an unserved capability; R0).
  3. ROG 65646 哥布林賭徒 (BNpcName 3099, BNpcBase 769, records binding): no field spawn group.  Mappy actor observations (Teamcraft Mappy via the
     world evidence pack, T3 community) give 6 positions in territory 134 at Lv7; the Sapphire 3.3 layout puts BNpcName 367 at the same
     anchor (134.ambient.367.769).  Added as a quest-gated group (front must spawn it: capability event-enemies), positions = observations.
  4. findings only (no data change): quest-battle entry interactions, untyped MSQ steps, counters left OPEN -> work/e25d/out/small-gaps.json."""
from pathlib import Path
import json, os, gzip, sys, collections
ROOT = str(Path(__file__).resolve().parents[3])
Q = ROOT + '/data/original-client/quests/'
sys.path.insert(0, ROOT + '/tools/job_audit')
from local_excel import read_sheet  # noqa: E402
REFERENCE_ROOT = os.environ.get('E25D_REFERENCE_ROOT', ROOT)
TABLES = Path('D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd')
records = json.load(open(ROOT + '/work/quest-data/cache/records.json', encoding='utf-8'))
SAP = 'work/world-evidence-pack/v2/research_completion/rewards_scripts/sources/Sapphire/src/scripts/quest/'


def dump(doc, path):
    with open(path + '.tmp', 'w', encoding='utf-8') as f:
        json.dump(doc, f, ensure_ascii=False, indent=1)
    os.replace(path + '.tmp', path)


findings = collections.OrderedDict()
# ---------------------------------------------------------------- 1. counters
COUNTERS = [  # quest, seq, todo, var, threshold, Sapphire file, lines read
    (65797, 1, 0, 'UI8AL', 2, SAP + 'classquest/DoW/GLA/ClsGla100.cpp', 'onBNpcKill Enemy0/Enemy1 (layout 3976825/3976826) -> setUI8AL(currentKC); == 2 -> setSeq(Seq2)'),
    (65917, 1, 0, 'UI8AL', 2, SAP + 'subquest/blackshroud_central/SubFst060.cpp', 'onBNpcKill Enemy0/Enemy1 (layout 3838969/3838970) -> setUI8AL(+1); >= 2 -> setSeq(SeqFinish)'),
    (66358, 1, 0, 'UI8BH', 1, SAP + 'subquest/thanalan_south/GaiUsb103.cpp', 'onBNpcKill Enemy0 -> setUI8BH(1); setSeq(Seq2)'),
]
OPEN_COUNTERS = [
    dict(questId=65824, seq=1, todoIndex=0, why='Sapphire ClsGla101 counts 2 kills (UI8AL == 2) but the TC sheet ToDo quantity is 1: conflict, left OPEN'),
    dict(questId=65843, seq=1, todoIndex=0, why='Sapphire SubWil064 chains spawns (Enemy0 kill spawns Enemy1/2) and counts UI8AL to 4 with UI8BH as a flag; sheet quantity 0: '
                                   'not a plain counter, left OPEN'),
]
def record_open_counters(bindings, rows):
    # Preserve separate policies; regenerate only this producer's entries on each run.
    kept = [row for row in bindings.get('blockedCounters', []) if row.get('addedBy') != 'E25-D']
    existing = {(c['questId'], c['seq'], c['todoIndex']) for c in kept}
    bindings['blockedCounters'] = kept + [
        dict(questId=row['questId'], seq=row['seq'], todoIndex=row['todoIndex'],
             reason=row['why'], label='OPEN', addedBy='E25-D')
        for row in rows if 'todoIndex' in row and (row['questId'], row['seq'], row['todoIndex']) not in existing
    ]


kb = json.load(open(Q + 'kill-bindings.json', encoding='utf-8'))
kb['counters'] = [c for c in kb['counters'] if c.get('addedBy') != 'E25-D']
for q, seq, ti, var, thr, path, how in COUNTERS:
    st = next(s for s in records[str(q)]['steps'] if s.get('seq') == seq)
    td = next(t for t in st['todos'] if t['todoIndex'] == ti)
    src = open(REFERENCE_ROOT + '/' + path, encoding='utf-8', errors='replace').read()
    assert ('set' + var) in src, (q, var)
    if td['qty'] not in (0, thr):
        OPEN_COUNTERS.append(dict(questId=q, seq=seq, why='sheet qty %s != script threshold %s' % (td['qty'], thr))); continue
    k = next(k for k in st['kill'] if k['todoIndex'] == ti)
    kb['counters'].append(dict(questId=q, seq=seq, todoIndex=ti, bnpcBaseId=k['bnpcBaseId'], var=var, max=thr, kind='kill-counter',
                               evidence='Sapphire 3.3 %s: %s (reference, T3); TC sheet ToDo qty %s' % (path.split('/')[-1], how, td['qty']),
                               label='INFERRED', rule='IC-E25D-CNT-1', addedBy='E25-D'))
record_open_counters(kb, OPEN_COUNTERS)
dump(kb, Q + 'kill-bindings.json')
findings['counters'] = dict(added=[c for c in kb['counters'] if c.get('addedBy') == 'E25-D'], open=OPEN_COUNTERS)

# ---------------------------------------------------------------- 2. NPC placements
npe = json.load(open(Q + 'npc-placements-e25c.json', encoding='utf-8'))
names = read_sheet(TABLES, 'ENpcResident', source_columns={0})
extra = []
for m in npe['missing']:
    e, t = m['enpcBaseId'], m['territory']
    if not (1000000 <= e < 2000000) or not m['levelRows']:
        continue
    # the actor detail the records took from the same Level row (TC Level sheet: territory, position)
    det = None
    for r in records.values():
        for a in [r.get('issuer') or {}, r.get('receiver') or {}] + [a for s in r['steps'] for a in s.get('actors', [])]:
            if a.get('id') == e and a.get('levelId') in m['levelRows'] and a.get('position'):
                det = a; break
        if det:
            break
    if det:
        extra.append(dict(enpcBaseId=e, name=(names.rows.get(e) or {}).get('Column0') or det.get('name'), territory=t, levelRow=det['levelId'],
                          position=det['position'], spawn=dict(policy='quest Level row (Type 8)', questIds=sorted(int(q) for q, r in records.items()
                                                                                                          if any(a.get('id') == e for a in [r.get('issuer') or {}, r.get('receiver') or {}]))),
                          frontLoads=False, source='level-row',
                          evidence='client-sheet Level row %d (Type 8, Object = ENpcBase %d) read into work/quest-data records; not in data/original-client/npcs/%d.json' % (det['levelId'], e, t)))
missing = [m for m in npe['missing'] if m['enpcBaseId'] not in {x['enpcBaseId'] for x in extra}]
for m in missing:
    m['e25d'] = 'not an ENpc (EObj id used as the quest receiver): the report target is an EObj interaction, not a placement gap' if m['enpcBaseId'] >= 2000000 else 'no Level row'
doc = dict(npe, schema='e25d-npc-placements/1', generatedBy='work/e25d/tools/small_gaps_e25d.py (E25-C placements + Level-row-only ENpcs)',
           placements=npe['placements'] + extra, missing=missing,
           e25dNote='rows with source=level-row are not in any npcs/<T>.json file the front loads (frontLoads=false): quests needing them get capability event-npc')
dump(doc, Q + 'npc-placements-e25d.json')
findings['npcPlacements'] = dict(added=extra, stillMissing=missing,
                                 other=[dict(questId=65900, enpc=1010849, why='receiver 伊爾伯德 has no Level row and no npcs file entry (placementLabel unknown): OPEN'),
                                        dict(questId=65645, target=8, why='deliver-item step whose target is Aetheryte 8 (冒險者入門 variant): the step is mistyped in the records (attune), '
                                                                          'not a placement gap; left as is')])

# ---------------------------------------------------------------- 3. 65646 哥布林賭徒 from Mappy observations
obs = []
for line in gzip.open(REFERENCE_ROOT + '/work/world-evidence-pack/FFXIV_TW_7_3_World_Evidence/tables/mappy_actor_observations.jsonl.gz', 'rt', encoding='utf-8'):
    x = json.loads(line)
    if x.get('bnpc_name_id') == 3099 and x.get('territory_id') == 134 and x.get('duplicate_of') is None:
        obs.append(x)
sg = json.load(open(Q + 'spawn-groups-e25d.json', encoding='utf-8'))
sg['groups'] = [g for g in sg['groups'] if g.get('addedBy') != 'E25-D']
bn = read_sheet(TABLES, 'BNpcName', source_columns={0})
if obs:
    sg['groups'].append(dict(questId=65646, quest=records['65646']['name'], seq=6, bnpcNameId=3099, tcName=(bn.rows.get(3099) or {}).get('Column0'), territoryId=134,
                             kind='quest-gated field group', nameEvidence='records binding (quest 65646 seq 6, BNpcBase 769 -> 3099)',
                             placements=[dict(levelRow=None, bnpcBaseId=x['bnpc_base_id'], position=[x['world_x'], x['world_y'], x['world_z']], level=x.get('actor_level_raw'),
                                              evidence='Mappy observation %s (community, T3; source %s row %s; coordinate convention: %s)' % (x['observation_id'], x['source_id'], x['source_row'], x['coordinate_convention']))
                                         for x in obs],
                             note='Questionable 65646 seq 6: OverworldEnemies, BNpcBase 769, territory 134 (T3). Sapphire 3.3 layout has BNpcName 367 at the same anchor '
                                  '(134.ambient.367.769), so 3099 is read as the quest-time name of that group: INFERRED. Position = the pack world_x / world_y / world_z, '
                                  'which match the project [x, height, z] order (cf. the Sapphire anchor [131.6, 52.2, 0.5] and Questionable nav [101.8, 48.7, 10.9]); check in the client.', addedBy='E25-D'))
dump(sg, Q + 'spawn-groups-e25d.json')
findings['spawn65646'] = dict(observations=len(obs))

# ---------------------------------------------------------------- 4. findings only
ix = {b['questBattleId']: b for b in json.load(open(Q + '../quest-battles/index.json', encoding='utf-8'))['battles']}
qbf = []
for q, b in ((65592, 55), (65612, 3), (65662, 90), (65886, 40), (65975, 10), (66103, 34), (70127, 5063)):
    sd = json.load(open(Q + 'scenes/%d.json' % q, encoding='utf-8'))
    qb = next(x for x in records[str(q)]['questBattles'] if x['questBattleId'] == b)
    es = (qb.get('entryScenes') or {}).get('scenes') or []
    hit = [dict(sequence=m['sequence'], actorId=m['actor']['id'], confidence=m['confidence'], scenes=[x['scene'] for x in m['scenes']]) for m in sd['interactions']
           if any(x['scene'] in es for x in m['scenes'])]
    qbf.append(dict(questId=q, questBattleId=b, instruction=qb.get('instruction'), luaEntryScenes=es, interactionsPlayingThem=hit,
                    verdict=('entry scene found in an order-dp interaction: the battle entry is there but only at order-dp (measure)' if hit else
                             'entry scene is in no mapped interaction (unused scene / EObj or area trigger not in the map): OPEN')))
findings['questBattleEntries'] = qbf
findings['untypedSteps'] = [dict(questId=q, seq=s, todo=t, why=w) for q, s, t, w in (
    (66053, 2, '返回砂之家', 'step actors are a content-result special (5020000) + residents present: entering the 砂之家 instance; no step rule types it (OPEN)'),
    (66280, 1, '在風精靈暫留地東邊的印記上做「張望」的情感動作', 'emote at an EObj mark + content-result special (5010000): emote-at-EObj is not a rules step type (OPEN)'),
    (66282, 2, '進入砂之家', 'content-result special (5020000): instance entry without a ContentFinderCondition (OPEN)'))]
findings['orderDpListed'] = 'E25-C kept 5 listed quests (65598, 65621, 65659, 65660, 65752) on their installed scene maps; their refined maps need a live check, nothing static remains'
dump(findings, ROOT + '/work/e25d/out/small-gaps.json')
print('counters added', len(findings['counters']['added']), 'open', len(OPEN_COUNTERS), '| npc placements added', len(extra), 'still missing', len(missing),
      '| 65646 observations', len(obs))
