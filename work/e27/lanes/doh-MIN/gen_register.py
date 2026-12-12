"""Lane doh-MIN generator (NOT part of the patch): builds register.json and the per-quest definition files into stage/ from project data + sheets."""
import json, sys
from pathlib import Path
LANE = Path('D:/Download/remake/work/e27/lanes/doh-MIN')
MYDIR = LANE / 'stage/data/original-client/quests/e27-doh-MIN'
sys.path.insert(0, str(MYDIR))
import check_doh_min as C
root = Path('D:/Download/remake')
served, _ = C.served_capabilities(root)
sh = C.Sheets(root, True); assert sh.ok, sh.reason
fs = {q: C.facts(root, q) for q in C.IDS}
sf = C.sheet_facts(sh, [fs[q] for q in C.IDS])
jq = {c['id']: c for c in C.jload(root / 'data/story/jobquests/MIN.json')['chain']}

def lj(x): return json.loads(json.dumps(x, ensure_ascii=False))

# --------------------------------------------------------------- codex comparison (live-computed in codex_cmp.py; results fixed here)
CODEX = {
 "packs": ["work/codex/systems/gathering (gathering.patch, out/points.json, spec.md)", "work/codex/systems/crafting (crafting.patch, out/recipes.json, spec.md)"],
 "applyOrderRef": "work/codex/systems/handoff/apply-order.md rows 6 (crafting) and 8 (gathering)",
 "dataMatchesSheets": {"gathering": "MEASURED: all 3 sample points (30012, 30013, 32843) equal the local GatheringPoint/GatheringPointBase/GatheringItem/Item/GatheringType rows (base, territory, type, level, place, Count, Type, bonus, slot -> gatherRow -> item, names); 0 differences",
                       "crafting": "MEASURED: sample recipes 1, 2, 3 equal the local Recipe/CraftType rows (CraftType, result, quantity, ingredient item/amount lists); 0 differences",
                       "headers": "ClassJob 16 = 採掘師/MIN, CraftType rows 0..7 = 木工..烹調 (no MIN row), GatheringType 0 = 採掘, 1 = 碎石 (MEASURED)"},
 "mismatchesAndGaps": [
  {"id": "G1", "kind": "coverage", "text": "MEASURED: none of the 3 gathering samples is a point that yields a MIN class-quest item. 32843 (territory 134, base 654, 採掘, bonus 108) holds only 重建用的鐵礦 (slot 0); 30012/30013 are 採伐 (BTN). The 11 quest items sit on other bases (see quests[].gathering). The extractor takes a hard-coded id set, so extending it is a one-line change; suggestedGatheringSamples lists one real point per item."},
  {"id": "G2", "kind": "rule-gap", "text": "MEASURED (gathering.patch Open): the tool check is node.Type != toolType (GatheringType 0..5); no ClassJob appears anywhere in the pack, so 'MIN may open 採掘/碎石 nodes, BTN 採伐/割草' is not enforced. Mapping MIN -> {0, 1} is INFERRED (GatheringType names 採掘/碎石 and the MIN tools 十字鎬/碎石錘 in the Item sheet; no local sheet links ClassJob to GatheringType)."},
  {"id": "G3", "kind": "rule-gap", "text": "MEASURED (gathering.patch Open signature: visit, point, instance, territory, toolType, remaining): no gathering-level / class-level input although GatheringPointBase.GatheringLevel exists. 銅礦 (quest 66135, Lv1) is only on bases 153/154 with GatheringLevel 5 and GatheringItemLevel row 1: whether a Lv1 MIN can open them is OPEN (live)."},
  {"id": "G4", "kind": "scope", "text": "MEASURED: 玄鐵礦 (quest 66182) has exactly one placed real point in this sheet, GatheringPoint 31010 (territory 155, base 222, Type 2, Count 6; the other two bases 418/432 only have territory-1 template rows). Type 2 != the pack's ordinary Type 1 ('普通點'): the pack states special/hidden visibility is not covered, and the quest text says the 未知的礦脈 appears only briefly at Eorzea 1 AM. Hidden-node appearance/visibility = OPEN."},
  {"id": "G5", "kind": "scope", "text": "MEASURED: repo has no gathering node placement (no coordinates for any GatheringPoint; the sheet has none): the pack's host-supplied 'instance' has no data source. Without nodes no MIN class quest of Lv5+ can progress. OPEN (layout export for gathering objects not located in the indices I read)."},
  {"id": "C1", "kind": "cross-link", "text": "MEASURED: Codex crafting sample recipe 1 (青銅錠) consumes 2 銅礦 (5106) and sample recipe 3 (變種劍) consumes 骨片 (5432) - the same items MIN quests 66135 and 66136 ask for. So gather output -> bag -> (a) NpcTrade hand-over, (b) crafting is one shared inventory path; the crafting rule only deducts NQ bag materials ('HQ materials are not deducted'), while the quest ToDo counts NQ_OR_HQ (GetNumOfItems filter NQ_OR_HQ, lua-static). An HQ stack would count for the quest but not for crafting: OPEN whether gathering can yield HQ items in this route."},
  {"id": "C2", "kind": "none", "text": "MEASURED: MIN has no crafting rows: CraftType 0..7 are the eight DoH crafts; the pack's craftType is a CraftType row (spec says it is not a ClassJob id). Nothing in the crafting pack applies to MIN beyond C1."},
  {"id": "P1", "kind": "project-gap", "text": "MEASURED: 65728 (guild join) has Quest.ClassJobUnlock = 0 and ClassJob 16 UnlockQuest = 0 (sheet rows), unlike THM 65719 (ClassJobUnlock 7). The class entry is shown by 66133's reward scene (ScreenImage UNLOCK_IMAGE_CLASS_MIN; questParams CLASSJOB 16). The rules host reads ClassJobUnlock from the join quest (ClientQuests.cs QuestDef.ClassJobUnlock), so joining 65728 grants nothing for MIN. Which event actually adds ClassJob 16 is OPEN (no code path found; not tested)."}],
 "suggestedGatheringSamples": {}}
for q in C.CHAIN:
    ri = fs[q]['ritem0']
    if not ri: continue
    first = next((p for row in sf['gathering'][ri] for p in row['points']), None)
    if first: CODEX['suggestedGatheringSamples'][str(ri)] = {"name": sf['items'][ri]['Name'], "pointId": first['id'], "territory": first['territory'], "place": first['place']}

# --------------------------------------------------------------- per-quest records
HINT = {}  # journal text kept verbatim in the register
status, quests, definitions, servable = {}, [], {}, []
for q in C.IDS:
    f = fs[q]
    caps, blk = C.classify(f, served, status)
    ok = all(c in served for c in caps) and not blk
    status[q] = ok
    extra = []
    if q in C.OUT_OF_RANGE:
        ok = False
        blk.append(("out-of-range", "Lv50 Heavensward hand-off: previous 65964 and territory 418 (伊修加爾德) are outside the ARR chain (jobquests/MIN.json runnable.category = %s: %s)" % (jq[q]['runnable']['category'], jq[q]['runnable']['reason'])))
        blk.append(("event-item-trade", "seq with NpcTrade mode EVENT: event item %s %s (行會密函) from 琳內特, handed to the 福爾唐家的騎士 in 伊修加爾德 (territory not built)" % (f['eventItem0'], '採掘師行會的密函')))
    if ok: servable.append(q)
    ri = None; gath = None; ruse = None
    if f['ritem0']:
        it = sf['items'][f['ritem0']]
        ri = {"define": "RITEM0", "itemId": f['ritem0'], "name": it['Name'], "qty": f['ritemQty'], "stackSize": it['StackSize'], "hqCounts": True,
              "qtySource": "MEASURED lua-static data/story/scenes/%d.json hooks.GetTodoArgs: GetNumOfItems(RITEM0, NUM_OF_ITEMS_FILTER_NQ_OR_HQ, ...) vs %d (also the journal text)" % (q, f['ritemQty']),
              "consumed": True, "consumedSource": "INFERRED from NpcTrade mode NORMAL (the trade window removes the offered stack); not observed in a client"}
        gath = lj(sf['gathering'][f['ritem0']])
        ruse = sf['recipeUse'][f['ritem0']]
    jt = [t for t in f['journal'] if '挖掘' in t or '採集' in t]
    rec = {"questId": q, "name": f['name'], "nativeId": f['nativeId'], "level": f['level'], "previous": f['previous'], "previousJoin": f['previousJoin'],
           "issuer": f['issuer'], "target": f['target'], "capabilitiesNeeded": caps,
           "status": "servable" if ok else "blocked", "definitionFile": "%d.json" % q,
           "requiredItem": ri, "gathering": gath, "recipeUse": ruse, "journalLocation": jt,
           "rewards": f['rewards'], "blockers": [{"kind": k, "details": v} for k, v in blk]}
    quests.append(rec)
    # ---- definition file
    todos = f['todos']; sm = f['sceneMap'] or {}
    acc = (sm.get('accept') or {}).get('scenes') or [0]
    turn = (sm.get('turnIn') or {}).get('scene')
    smsteps = {s['todoIndex']: s for s in sm.get('steps', [])}
    if q == C.GUILD:
        steps = [{"seq": 0, "type": "guild-join-dialogue", "targetEnpc": [dict(f['issuer'], evidence="client-sheet")], "todos": [], "kills": [],
                  "scenes": [{"scene": 0, "offer": False, "accepted": False, "reward": False, "completed": False}],
                  "interactions": [{"actorId": f['issuer']['enpcBaseId'], "actorName": f['issuer']['name'], "trigger": "talk-issuer", "headScene": 0, "confidence": "join",
                                    "playPlan": [{"scene": 0, "playAfter": None, "when": None}], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                  "targetEobj": [], "areaRows": [], "journalText": None}]
        sceneDispatch = "incomplete"
        scn0 = C.jload(root / ("data/story/scenes/%d.json" % q))
        rets = [json.dumps(st['args'], ensure_ascii=False) for sc in scn0['scenes'] if sc['scene'] == 0 for st in sc['steps'] if st['kind'] == 'return']
        guild_join = {"sceneReturns": rets, "yesNoGuard": "0 <= p1:GetClassLevel(CLASS_JOB_MINER)",
                      "evidence": "client-lua-static data/story/scenes/65728.json scene 0 (same shape as data/original-client/quests/guild-join-results.json entries; event_flow.guild_join_result answers the YesNo boolean 1 for every class, so no entry there is needed)",
                      "classJobUnlockInSheet": 0, "note": "Quest.ClassJobUnlock = 0 (MEASURED sheet row 65728) unlike THM 65719 = 7: joining 65728 does not admit ClassJob 16 by the rules host's ClassJobUnlock path (OPEN, see register.openQuestions)"}
    else:
        steps = [{"seq": 0, "type": "accept", "targetEnpc": [dict(f['issuer'], evidence="client-sheet")], "todos": [], "kills": [],
                  "scenes": [{"scene": s, "offer": True, "accepted": True, "reward": False, "completed": False} for s in acc],
                  "interactions": [{"actorId": f['issuer']['enpcBaseId'], "actorName": f['issuer']['name'], "trigger": "talk-issuer", "headScene": acc[0], "confidence": "structure",
                                    "playPlan": [{"scene": s, "playAfter": None, "when": None} for s in acc], "hasCutscene": False, "handsOverItems": False, "tradeItems": [], "startsQuestBattle": None, "completesStep": True}],
                  "targetEobj": [], "areaRows": [], "journalText": None}]
        groups = {}
        for t in todos: groups.setdefault(t['completesSeq'], []).append(t)
        for seq in sorted(groups, key=lambda s: (s == 255, s)):
            ts = groups[seq]
            hand = any('交給' in t['text'] for t in ts)
            typ = 'report' if seq == 255 else ('deliver-item' if hand else 'talk')
            interactions = []
            for t in ts:
                s = smsteps.get(t['index']) or {}
                scenes = list(s.get('scenes') or [])
                basis = s.get('basis') or ('structure' if seq == 255 else None)
                if seq == 255 and turn is not None and turn not in scenes:
                    scenes = scenes + [turn]
                if seq == 255 and hand:
                    scenes = [x for x in f['tradeScenes'] if x not in scenes] + scenes   # trade window scene(s) of this quest come before the reward scene
                if seq == 255 and not scenes:
                    scenes = list(f['tradeScenes']) + ([turn] if turn is not None else [])
                npcid = t['targets'][0] if t['targets'] else None
                tr = ([{"define": "RITEM0", "itemId": f['ritem0'], "name": sf['items'][f['ritem0']]['Name'], "qty": f['ritemQty'], "inventory": True}] if (hand and f['ritem0']) else [])
                interactions.append({"actorId": npcid, "actorName": f['target']['name'] if npcid == f['target']['enpcBaseId'] else next((x for x in [f['issuer']] if x['enpcBaseId'] == npcid), {"name": None})['name'],
                                     "trigger": "talk", "headScene": scenes[0] if scenes else None, "confidence": basis or "unmapped",
                                     "playPlan": [{"scene": sc, "playAfter": None, "when": None} for sc in scenes], "tradeScenes": [x for x in f['tradeScenes'] if x in scenes],
                                     "hasCutscene": False, "handsOverItems": hand, "tradeItems": tr, "startsQuestBattle": None, "completesStep": True, "todoText": t['text']})
            steps.append({"seq": seq, "type": typ, "targetEnpc": [], "todos": [{"index": t['index'], "text": t['text'], "qty": 1} for t in ts], "kills": [], "scenes": [],
                          "interactions": interactions, "targetEobj": [], "areaRows": [], "journalText": None})
        sceneDispatch = (sm.get('basis') or 'incomplete')
    gates = []
    for k, v in blk: gates.append("%s: %s" % (k, v))
    if q != C.GUILD and sceneDispatch not in ('structure',): gates.append("scene order: %s basis (scene-map.json); steps are mapped by speaker/order alone - measure in the client first" % sceneDispatch)
    definitions[q] = {
        "schema": "e27-doh-MIN-definition/1",
        "status": ("servable-data: no served capability missing; inert until registered (nothing reads this folder)" if ok else "inert: blocked, capability not served; kept so the item requirement and step shape are recorded"),
        "questId": q, "name": f['name'], "nativeId": f['nativeId'], "level": f['level'], "genre": f['genre'], "groups": ["class:MIN"],
        "requirements": {"categoryName": f['category']['name'], "categoryId": f['category']['id'], "startClassJobId": None, "classJobRequired": f['classJobRequired'],
                         "previous": f['previous'], "previousJoin": f['previousJoin'], "evidence": "client-sheet"},
        "issuer": dict(f['issuer'], evidence="client-sheet"), "receiver": dict(f['target'], evidence="client-sheet"),
        "steps": steps,
        "rewards": {"gil": f['rewards']['gil'], "expFactor": f['rewards']['expFactor'], "expAmount": None, "items": f['rewards']['items'],
                    "optionalItems": f['rewards']['optionalItems'], "systemRewards": [], "unlockParams": f['rewards']['unlockParams'], "evidence": "client-sheet"},
        "sceneDispatch": sceneDispatch, "clientEvidenceComplete": False, "routeOrder": None, "questBattles": [], "instances": [],
        "capabilities": caps, "tier": "B" if ok else "C", "sceneMapFile": None,
        "sceneMapSource": "data/story/quests/scene-map.json quests.%d + data/story/scenes/%d.json (no scenes/%d.json in data/original-client/quests/scenes: not generated by this lane)" % (q, q, q),
        "requiredItems": [ri] if ri else [], "gates": gates}
    if q == C.GUILD: definitions[q]["guildJoin"] = guild_join

# --------------------------------------------------------------- register
reg = {"schema": "e27-doh-MIN-register/1", "lane": "doh-MIN",
       "status": "INERT: nothing here is read by the front or the rules host; definition files stay inert until an integrator registers them (servable[] lists the only two that could be)",
       "labels": "MEASURED = project data file / installed TC sheet row read by check_doh_min.py; INFERRED; OPEN",
       "servedCapabilities": sorted(served),
       "servedSource": "src/Reimagined.Runs/ClientQuests.cs FrontServedCapabilities == work/original-client-run/event_flow.py SUPPORTED_CAPABILITIES; hand-over also needs OF_QUEST_ALLOW_HANDOVER=1",
       "classJob": {"id": 16, "name": sf['classJob']['Name'], "abbr": sf['classJob']['Abbreviation'], "unlockQuest": sf['classJob']['UnlockQuest']},
       "scope": "65728 guild join + the 12 class quests of data/story/jobquests/MIN.json up to Lv50 (66133..66182) + 67616 (Lv50 Heavensward hand-off, listed as the boundary)",
       "servable": servable, "quests": quests, "codexComparison": CODEX,
       "openQuestions": [
        "Which event grants ClassJob 16 (MIN)? 65728 ClassJobUnlock = 0 and ClassJob.UnlockQuest = 0 (MEASURED); 66133 reward scene shows UNLOCK_IMAGE_CLASS_MIN.",
        "Does NpcTrade mode NORMAL with a bag item use the same answer carrier as the measured event-item trade (cancel = [], confirm = [1], docs/original-client-play.md:4458)? Is the stack removed by the server or by the client?",
        "Can a Lv1 MIN open the GatheringLevel 5 銅礦 nodes (GatheringItemLevel row 1)? Which equipped tool is required (採掘 type 0 vs 碎石 type 1)?",
        "Where are the gathering nodes (placement/coordinates) in the installed client layout, and how does the client request a node (Talk 766 / own opcode)?",
        "66182 玄鐵礦: hidden point 31010 (Type 2, Count 6) appears at Eorzea 1 AM: visibility trigger and 山岳之相 (Action) interaction are unmeasured.",
        "Scene order of the speaker-join / inferred-order steps (66139, 66142, 66179-66182), and which scene is the trade window vs the reward (tradeScenes are MEASURED lua-static, their order is not)."]}
(MYDIR).mkdir(parents=True, exist_ok=True)
for q, d in definitions.items():
    (MYDIR / ('%d.json' % q)).write_text(json.dumps(d, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
(MYDIR / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf8', newline='\n')
print('servable', servable, 'definitions', len(definitions))
