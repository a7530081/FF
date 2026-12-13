"""E27 lane doh-FSH: writes register.json from fsh-data.json + the sheets (the checker re-derives every blocker and fails when this file is stale).
run: python -I -B -X utf8 gen_register.py [--root REPO]"""

if __name__ == "__main__":
    import json, sys
    from pathlib import Path
    HERE = Path(__file__).resolve().parent
    sys.path.insert(0, str(HERE))
    import fsh_data as F
    import check_doh_fsh as C

    root = F.REPO
    data = C.jl(HERE / 'fsh-data.json')
    a, b, cs = C.served(root)
    if not a or a != b:
        raise ValueError("served capabilities missing or inconsistent")
    ct = F.table('CraftType', ['Name']); gt = F.table('GatheringType', ['Name']); gb = F.table('GatheringPointBase', ['GatheringType'])
    cj = F.table('ClassJob', ['Abbreviation', 'DohDolJobIndex'], set(range(8, 19)))
    quests = []
    for qid in data['scope']['quests']:
        q = data['quests'][str(qid)]; q['_id'] = qid
        d = C.derive(q, data, root, cs) if qid not in (66670, 66643) else {}
        entry = {'questId': qid, 'name': q['name'], 'level': q['level'], 'previous': q['previous'], 'status': 'servable' if not d else 'blocked',
                 'definitionFile': ('%d.json' % qid) if not d else None, 'sceneMapFile': ('scenes/%d.json' % qid) if not d else None,
                 'blockers': [{'kind': k, 'details': v} for k, v in sorted(d.items())]}
        quests.append(entry)
    reg = {'schema': 'e27-doh-FSH-register/1', 'lane': 'doh-FSH',
           'status': 'INERT: nothing here is read by the front or the rules host until the integrator merges the two definition files into playable.json',
           'labels': 'MEASURED = project data file / installed TC sheet row read by check_doh_fsh.py or fsh_data.py; INFERRED; OPEN',
           'classNameNote': 'the task text says 捕魚人; the installed TC ClassJob row 18 (FSH, Fisher) and JournalGenre 173 say 漁師 (MEASURED fsh-data.json classJob); 漁師 is used verbatim',
           'servedCapabilities': sorted(a), 'servable': [x['questId'] for x in quests if x['status'] == 'servable'],
           'integration': {
               'merge': [{'questId': 66670, 'into': 'data/original-client/quests/playable.json quests[]', 'from': 'e27-doh-FSH/66670.json .quest', 'sceneMap': 'e27-doh-FSH/scenes/66670.json -> data/original-client/quests/scenes/66670.json'},
                         {'questId': 66643, 'into': 'data/original-client/quests/playable.json quests[]', 'from': 'e27-doh-FSH/66643.json .quest', 'sceneMap': 'e27-doh-FSH/scenes/66643.json -> data/original-client/quests/scenes/66643.json'}],
               'preconditions': [
                   'OF_DOH=1 exposes FSH 18 and the class-category filter only in the test model. Class grant remains OPEN; Quest.ClassJobUnlock of 66670 is 0 in the sheet (MEASURED fsh-data.json), the class comes from 66643 QuestParam CLASSJOB 18 (MEASURED), no handler for that param exists (OPEN)',
                   'group "class:FSH" is a new group name (playable.json groups of existing entries are class:<family>); whether any reader switches on the group is OPEN',
                   'the two scene maps are hand-built by the structure rule of scene_mapper.py (INFERRED); scene_mapper records.json has no 漁師 quest. A live session must confirm: 66670 scene 0 on Talk to 恩・恩姆莉加 plays the join dialogue and a YesNo answer 1 completes it; 66643 scene 0 offer, scene 2 reward at 希希蒲',
                   '66643 grants 風化釣竿 2571 x1 and 沙蠶 2585 x99 (MEASURED reward rows; both in items.json); reward-slot / bag-full behaviour is the same as every other quest reward',
                   'the 66670 scene Lua calls GetClassLevel(CLASS_JOB_BLACKSMITH) (decoded literally, MEASURED data/story/scenes/66670.json); read as a copy-paste guard that is true for any character, INFERRED'],
               'switches': 'none: the files are read by nothing; after merge both quests are offered through the existing guild-join / cutscene-free path with no new OF_* switch'},
           'quests': quests,
           'chainOutOfScope': data['scope']['excluded'],
           'codexReview': {
               'packs': ['work/codex/systems/crafting (recipes 1,2,3)', 'work/codex/systems/gathering (points 30012, 30013, 32843)'],
               'rowsMatchSheets': 'MEASURED by check_doh_fsh.py: every pack row equals the sheet (Recipe CraftType/ItemResult/AmountResult, GatheringPoint Base/Territory/PlaceName/Type)',
               'gatheringTypeNames': {str(k): v['Name'] for k, v in gt.items()},
               'gatheringPointBaseTypesPresent': sorted({v['GatheringType'] for v in gb.values()}),
               'craftTypeNames': {str(k): v['Name'] for k, v in ct.items()},
               'dohDolJobIndex': {v['Abbreviation']: v['DohDolJobIndex'] for v in cj.values()},
               'mismatches': [
                   {'id': 'FSH-1', 'text': 'The gathering pack models GatheringPoint -> GatheringPointBase -> GatheringItem only. 漁師 fish are not there: GatheringPointBase has no GatheringType 4 row and every fish of the class quests has 0 GatheringItem and 0 Recipe rows; they live in FishingSpot (Item[0..9], territory, place, level) and FishParameter. The pack cannot represent 漁師 at all (MEASURED sheets).'},
                   {'id': 'FSH-2', 'text': 'GatheringType rows 4 and 5 both read ●銛 in the TC sheet, so the sheet gives no distinct fishing type name; the pack passes typeName through (a type-5 spearfishing point would print ●銛) (MEASURED).'},
                   {'id': 'FSH-3', 'text': 'DohDolJobIndex collides across categories: FSH 2 = ARM 2 (CraftType 2 甲冑) and CRP/MIN 0, BSM/BTN 1; only ClassJobCategory (32 gatherer, 33 crafter) separates them. The crafting spec correctly says craftType is not a ClassJob id; any tool-class -> type rule keyed on DohDolJobIndex alone would map FSH to 甲冑 (values MEASURED, the risk INFERRED).'},
                   {'id': 'FSH-4', 'text': 'The gathering spec asks the host for a tool category, but no source for rods and bait exists in the pack: rods are Item rows with ClassJobCategory 19 (漁師) / classJobUse 18 (items.json 2571), bait is a separate Item class (2585) (MEASURED); nothing models bait, bite or hook.'},
                   {'id': 'FSH-5', 'text': 'Both packs ship samples of other classes only (鍛造 recipes, 採伐/採掘 points): no 漁師 sample, so the class is untested by Codex (MEASURED pack contents).'}]}}
    (HERE / 'register.json').write_text(json.dumps(reg, ensure_ascii=False, indent=1) + '\n', encoding='utf-8', newline='\n')
    print('register ok; servable', reg['servable'])
