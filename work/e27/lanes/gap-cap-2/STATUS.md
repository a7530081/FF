# Lane gap-cap-2: quests waiting for a capability, slice 2 of 4

Date 2026-12-12, base HEAD 70a50a6. Patch lane: nothing outside work/e27/lanes/gap-cap-2/ was created or changed. No game, server or listener was started; no archive was rescanned; read-only git only.

## Deliverable
- `gap-cap-2.patch` (sha256 68183c63db2bf15efdbae9c65b4ae39025a3b8368003db51f031ebd22473ca32): 18 NEW files, all under `data/original-client/quests/e27-gap-cap-2/`. `git apply --check work/e27/lanes/gap-cap-2/gap-cap-2.patch` from the repo root: rc 0.
  - `<id>.json` x14: registration objects (definitions-e25d.json quest object, steps unchanged) plus an `e27` block: `status: closed`, `registrable: false`, `requiresCapabilities` (the exact unserved tokens), capability derivation with reasons, MEASURED Quest-sheet listeners and script parameters, resolved placements, event-enemy members, the verification checks, `open` items and `shortestMeasurement`.
  - `66079.findings.json`, `66105.findings.json`: findings only (both are already in playable.json; a second definition would collide, do NOT merge).
  - `register.json`: slice filter, the 21 ids, covered quests, entries, input hashes, served-capability lists read at build time.
  - `gap_cap_2.py`: generator and checker. `check --root <repo> [--dir <dir>]` re-derives every checkable fact from the TC sheets (EXH sha256 against the R10 schema header hash, physical column offset/type per field) and fails on any difference; `check --selftest` corrupts copies (quest name, issuer name, issuer position, capability list, kill name) and every mutation must be detected.
- Inertness: the data is not read by anything. The loaders open named files (playable.json, definitions-e25*.json, trial/<id>.json by OF_QUEST_TRIAL, scenes/<id>.json); the only recursive enumerations in src/tests are Geometry.Checks (state/conversion-cache) and JobEngine.Checks (data/jobs); Python only lists quests/scenes. Sibling folders e27-a/b/c/job-*/class-* already coexist the same way. Every entry has `registrable: false`, and the checker asserts each file keeps at least one token outside the served set.

## Slice (exact filter)
Source work/codex/arr-base/quest-status.json (521 entries). Filter: `status == 'OPEN'` and reason contains `等待前端能力` or `能力清單缺` (84 entries), sorted by quest id, take index % 4 == 1 -> 21 ids: 65584 65620 65646 65681 65781 65899 65917 65956 65983 66079 66105 66274 66345 66386 66538 66594 66616 66624 66633 66897 69409. Sibling folders present: gap-cap-1, gap-cap-3, gap-cap-4 (other slices), gap-order-1/2/5 and gap-data-2 (not read; same quest ids can overlap, e.g. order-dp scene bindings).

## Covered by another lane (definition file exists there; not duplicated)
- 65584 class-CNJ (e27-class-CNJ/65584.json; that lane also found the missing eobj-interact token for it)
- 66594 job-PLD, 66616 job-WHM, 66624 job-BRD, 66633 job-SCH (each has its own `<id>.json`; 66633 is also in playable.json)
- Lanes that only list blockers or register inventories, no definition for these ids (so not "covered"): msq-a (65781, 65983), msq-b (66274), msq-c (66386, 66538, 69409, STATUS lists only), msq2x-24-25 (65620, 65899, 65956), msq2x-21-23 (66897), qb-1/qb-2/qb-4 (battle data for QB12, QB35, QB92 and others), duty-1/2/3 (duty data cfc 4, 15, 59-61, 72, 79, untracked files in the working tree: referenced, not depended on).

## Per-quest result
Columns: required tokens = capability tokens that stay unserved; +token = token added to the definition list; checks = sheet checks pass/fail. RESOLVED = every non-capability datum verified against the sheets, no OPEN item. Everything else counts as open.

| 65620 | 冷若霜雪的冰神濕婆 | e27-gap-cap-2/65620.json | instance-duty | - | 24/0 | RESOLVED (data verified; closed on capability) |
| 65646 | 擊滅粉碎團 | e27-gap-cap-2/65646.json | eobj-interact, event-enemies | - | 29/0 | OPEN (5) |
| 65681 | 以命換金 | e27-gap-cap-2/65681.json | eobj-interact, quest-battle | +eobj-interact | 19/0 | OPEN (5) |
| 65781 | 挑戰沙斯塔夏之人 | e27-gap-cap-2/65781.json | instance-duty | - | 24/0 | RESOLVED (data verified; closed on capability) |
| 65899 | 艾奧傑亞的支柱 | e27-gap-cap-2/65899.json | instance-duty | - | 26/0 | OPEN (1) |
| 65917 | 調查飛行的魔物 | e27-gap-cap-2/65917.json | eobj-interact, event-enemies | +eobj-interact | 22/0 | OPEN (1) |
| 65956 | 塔塔露的憂鬱 | e27-gap-cap-2/65956.json | eobj-interact | - | 22/0 | RESOLVED (data verified; closed on capability) |
| 65983 | 大樹之蔭下蠢動的黑暗 | e27-gap-cap-2/65983.json | eobj-interact, quest-battle | - | 20/0 | OPEN (2) |
| 66079 | 海詞石窟的潛伏者 | findings only (in playable.json) | eobj-interact, quest-battle | - | 18/0 | RESOLVED (data verified; closed on capability) |
| 66105 | 冒險者入門 | findings only (in playable.json) | attune | - | 19/0 | OPEN (2) |
| 66274 | 穿針引線 | e27-gap-cap-2/66274.json | eobj-interact, event-enemies | +eobj-interact | 37/0 | OPEN (8) |
| 66345 | 泰蛋討伐勇武傳 | e27-gap-cap-2/66345.json | eobj-interact, event-enemies | +eobj-interact | 37/0 | OPEN (6) |
| 66386 | 人的命運，酒的命運 | e27-gap-cap-2/66386.json | eobj-interact, event-enemies | +eobj-interact | 25/0 | OPEN (2) |
| 66538 | 另一類軍禮 | e27-gap-cap-2/66538.json | eobj-interact, event-enemies | +eobj-interact | 29/0 | OPEN (4) |
| 66897 | 決戰利姆薩・羅敏薩 | e27-gap-cap-2/66897.json | instance-duty | - | 18/0 | RESOLVED (data verified; closed on capability) |
| 69409 | 南方堡死戰 | e27-gap-cap-2/69409.json | instance-duty | - | 20/0 | OPEN (2) |

Result: 5 resolved (65620, 65781, 65956, 66079, 66897; 66079 as findings only), 11 open, 5 covered elsewhere. 389 sheet checks pass, 0 fail.

## What the checks cover (all MEASURED = read from the installed TC sheets)
Quest.Name, Id, IssuerStart, TargetEnd, PreviousQuest, ClassJobLevel; ENpcResident.Singular for every issuer/receiver/target; Level rows (Type 8 / 9 / 45, Object, Territory, position within 0.01); BNpcName.Singular for every kill (names verbatim); EObjName; Quest listener rows (ConditionType 3 event enemies with spawn/despawn seq; EObj listeners; the 5000000 range listener); ContentFinderCondition.Name and TerritoryType; INSTANCEDUNGEON script argument and Quest.InstanceContent to InstanceContent.ContentFinderCondition; QuestBattle.Quest links; capability re-derivation. Evidence labels: MEASURED (sheet row), INFERRED (named in the open items), OPEN (needs the client).

## Findings worth the integrator's attention
1. definitions-e25d capability lists miss tokens. Added (superset, the definition token is never dropped): eobj-interact for 65681, 65917, 66274, 66345, 66386, 66538. 65681, 65983 and 66079 have a quest-battle step but `questBattles: []` in the definition; the QuestBattle sheet links them (QB92, QB12, QB35).
2. 65899 lists three duties (CFC 59/60/61) via Quest.InstanceContent 20004-20006 (MEASURED) but has no instance-entry step. The instance-duty token is kept conservatively (INFERRED that no duty entry is needed to complete the quest).
3. spawn-groups-e25d.json is missing event-enemy members that the Quest sheet lists: 66345 Level rows 4291279, 4291283, 4291284 and 66538 Level row 4300145. Data fix needed before event-enemies opens.
4. Definition kill rows that look duplicated (65917, 66345, 66538) are distinct Level-row members (the Quest listeners list them: 65917 3838969/3838970 quantity 2 matches ToDoQty 2; 66345 five members).
5. Placements the definition left empty are resolved from the Level sheet (the only row with that Object): 65681 窮困潦倒的少年 (ENpc 1010228, Level 5107149, territory 138; Quest script ACTOR names it), 65956 塔塔露 (ENpc 1010979, Level 5607484, territory 156), 65983 EObj 2001836 (Level 4188702, territory 148; Quest listener names it). EObj 2004908 (65681 seq 1) has no Level row (it exists only in data/original-client/npcs/138.json instance 5110334): stays OPEN.
6. Kill name pairings marked pack-reference / legacy layout / INFERRED stay INFERRED and are listed as OPEN (the Level row gives only the BNpcBase): 65646 (海月水母, 哥布林賭徒), 66274, 66345, 66386, 66538, 65917.

## What was run
- `gap_cap_2.py build --root D:/Download/remake --out <scratch>` then `check` on the scratch output: TOTAL pass 389 fail 0.
- After `git apply` of the patch into an empty scratch repo outside this repo: `check --root D:/Download/remake --dir <that folder>`: pass 389 fail 0; `--selftest`: all 5 mutations detected.
- `git apply --check work/e27/lanes/gap-cap-2/gap-cap-2.patch` from the repo root: rc 0.
- Python: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8. Inputs read: quest-status.json, definitions-e25d.json, data-ready-e25d.json, spawn-groups-e25d.json, kill-bindings-e25d.json, scenes/<id>.json, npcs/<territory>.json, named_tables exd (Quest, Level, ENpcResident, BNpcName, EObjName, ContentFinderCondition, InstanceContent, QuestBattle), event_flow.py and ClientQuests.cs (served lists, read only).
- Not run: any .NET suite, run-suites.sh, the game.

## Details per quest (registered tokens, resolved placements, OPEN items, shortest live measurement)
### 65620 冷若霜雪的冰神濕婆 (registration file)
- tokens: definition ['instance-duty'] -> tagged ['instance-duty']; required (unserved) ['instance-duty']
- SHORTEST [instance-duty]: quest 65620 seq 4/5: enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).

### 65646 擊滅粉碎團 (registration file)
- tokens: definition ['eobj-interact', 'event-enemies', 'hand-over'] -> tagged ['eobj-interact', 'event-enemies', 'hand-over']; required (unserved) ['eobj-interact', 'event-enemies']
- OPEN kill-name:seq2:563: seq 2 kill '海月水母': BNpcName 563 paired with BNpcBase 324 by 'legacy layout spawn group 135.ambient.563.324 (data/original' (INFERRED; the Level row names only the BNpcBase)
- OPEN kill-name:seq6:3099: seq 6 kill '哥布林賭徒': BNpcName 3099 paired with BNpcBase 769 by 'INFERRED' (INFERRED; the Level row names only the BNpcBase)
- OPEN scene-order:seq8:1010197: seq 8 佩利姆・哈烏利姆 (1010197): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq8:1010207: seq 8 unnamed actor (1010207): scene binding confidence order-dp (order alone)
- OPEN field-observation:seq6: seq 6: the enemy is placed only by a field observation (no Level row): members 0, observations 6
- SHORTEST [eobj-interact]: quest 65646 seq 7: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 65646 seq (no step; see the duty-without-entry-step item): stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 哥布林賭徒, 海月水母), (2) the packet that follows its death, (3) the despawn at seq 255.

### 65681 以命換金 (registration file)
- tokens: definition ['quest-battle', 'scene-zone-move'] -> tagged ['eobj-interact', 'quest-battle', 'scene-zone-move']; required (unserved) ['eobj-interact', 'quest-battle']
- placement resolved: enpc 1010228 窮困潦倒的少年 Level row 5107149 territory 138 pos [594.188, 43.894, 303.792] [MEASURED Level row with Object == ENpcBase (the only one in the sheet); binding MEASURED Quest script ACTOR argument names this ENpcBase]
- OPEN eobj-unplaced:2004908: EObj 2004908 seq 1: 0 Level rows (type 45)
- OPEN scene-order:seq1:2004908: seq 1 unnamed actor (2004908): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:1010230: seq 1 unnamed actor (1010230): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:1010218: seq 1 賈可 (1010218): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq2:5020000: seq 2 unnamed actor (5020000): scene binding confidence order-dp (order alone)
- SHORTEST [eobj-interact]: quest 65681 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [quest-battle]: quest 65681 seq 1/2: reach the quest-battle prompt; watch the answer after Yes and the director packets (0x8006) (procedure work/e26/specs/wp-quest-battle.md).

### 65781 挑戰沙斯塔夏之人 (registration file)
- tokens: definition ['instance-duty'] -> tagged ['instance-duty']; required (unserved) ['instance-duty']
- SHORTEST [instance-duty]: quest 65781 seq 4: enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).

### 65899 艾奧傑亞的支柱 (registration file)
- tokens: definition ['cutscene', 'instance-duty'] -> tagged ['cutscene', 'instance-duty']; required (unserved) ['instance-duty']
- OPEN duty-without-entry-step: instances are listed in the definition but no step is instance-entry; the quest may complete without entering a duty
- SHORTEST [instance-duty]: quest 65899 seq (no step; see the duty-without-entry-step item): enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).

### 65917 調查飛行的魔物 (registration file)
- tokens: definition ['event-enemies'] -> tagged ['eobj-interact', 'event-enemies']; required (unserved) ['eobj-interact', 'event-enemies']
- placement resolved: eobj 2001006 猛禽的蛋 Level row 3838947 territory 148 pos [99.678, -15.718, 193.019] [MEASURED Level row with Object == EObj base (the only one in the sheet); binding MEASURED Quest listener names this EObj]
- OPEN kill-name:seq1:590: seq 1 kill '北方兀鷲': BNpcName 590 paired with BNpcBase 12 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- SHORTEST [eobj-interact]: quest 65917 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 65917 seq (no step; see the duty-without-entry-step item): stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 北方兀鷲), (2) the packet that follows its death, (3) the despawn at seq 255.

### 65956 塔塔露的憂鬱 (registration file)
- tokens: definition ['eobj-interact'] -> tagged ['eobj-interact']; required (unserved) ['eobj-interact']
- placement resolved: enpc 1010979 塔塔露 Level row 5607484 territory 156 pos [27.043, 32.412, -697.352] [MEASURED Level row with Object == ENpcBase (the only one in the sheet); binding MEASURED Quest script ACTOR argument names this ENpcBase]
- SHORTEST [eobj-interact]: quest 65956 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).

### 65983 大樹之蔭下蠢動的黑暗 (registration file)
- tokens: definition ['cutscene', 'eobj-interact', 'hand-over', 'quest-battle'] -> tagged ['cutscene', 'eobj-interact', 'hand-over', 'quest-battle']; required (unserved) ['eobj-interact', 'quest-battle']
- placement resolved: eobj 2001836 (no EObjName) Level row 4188702 territory 148 pos [-303.502, 21.899, 127.409] [MEASURED Level row with Object == EObj base (the only one in the sheet); binding MEASURED Quest listener names this EObj]
- OPEN scene-order:seq2:2001836: seq 2 unnamed actor (2001836): scene binding confidence order-dp (order alone)
- OPEN no-scene:seq3: seq 3 has no scene mapping
- SHORTEST [eobj-interact]: quest 65983 seq 2: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [quest-battle]: quest 65983 seq 2/3: reach the quest-battle prompt; watch the answer after Yes and the director packets (0x8006) (procedure work/e26/specs/wp-quest-battle.md).

### 66079 海詞石窟的潛伏者 (findings only)
- tokens: definition ['eobj-interact', 'quest-battle'] -> tagged ['eobj-interact', 'quest-battle']; required (unserved) ['eobj-interact', 'quest-battle']
- OPEN in-playable: already in playable.json; this file is findings only, do NOT merge
- SHORTEST [eobj-interact]: quest 66079 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [quest-battle]: quest 66079 seq 1/2: reach the quest-battle prompt; watch the answer after Yes and the director packets (0x8006) (procedure work/e26/specs/wp-quest-battle.md).

### 66105 冒險者入門 (findings only)
- tokens: definition ['attune'] -> tagged ['attune']; required (unserved) ['attune']
- OPEN scene-order:seq1:1001286: seq 1 伽伽魯納 (1001286): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:1003908: seq 1 塞塞羅加 (1003908): scene binding confidence order-dp (order alone)
- OPEN in-playable: already in playable.json; this file is findings only, do NOT merge
- SHORTEST [attune]: quest 66105 seq 1: touch the aetheryte named in the ToDo; watch whether the client sends the attune event and whether the step advances.

### 66274 穿針引線 (registration file)
- tokens: definition ['event-enemies'] -> tagged ['eobj-interact', 'event-enemies']; required (unserved) ['eobj-interact', 'event-enemies']
- OPEN scene-order:seq1:2001949: seq 1 指定地點 (2001949): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:2001950: seq 1 指定地點 (2001950): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:2001951: seq 1 指定地點 (2001951): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:2001952: seq 1 指定地點 (2001952): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:2001953: seq 1 指定地點 (2001953): scene binding confidence order-dp (order alone)
- OPEN kill-name:seq1:57: seq 1 kill '第三大隊十夫長': BNpcName 57 paired with BNpcBase 55 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- OPEN kill-name:seq1:58: seq 1 kill '第三大隊繩鬥士': BNpcName 58 paired with BNpcBase 61 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- OPEN kill-name:seq1:61: seq 1 kill '第三大隊旗手': BNpcName 61 paired with BNpcBase 64 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- SHORTEST [eobj-interact]: quest 66274 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 66274 seq 1: stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 第三大隊十夫長, 第三大隊旗手, 第三大隊繩鬥士), (2) the packet that follows its death, (3) the despawn at seq 255.

### 66345 泰蛋討伐勇武傳 (registration file)
- tokens: definition ['event-enemies'] -> tagged ['eobj-interact', 'event-enemies']; required (unserved) ['eobj-interact', 'event-enemies']
- OPEN spawn-group-missing:4291279: event-enemy member Level row 4291279 (BNpcBase 2239, spawn seq 1) is in the Quest sheet but missing from spawn-groups-e25d.json
- OPEN spawn-group-missing:4291283: event-enemy member Level row 4291283 (BNpcBase 2239, spawn seq 1) is in the Quest sheet but missing from spawn-groups-e25d.json
- OPEN spawn-group-missing:4291284: event-enemy member Level row 4291284 (BNpcBase 2239, spawn seq 1) is in the Quest sheet but missing from spawn-groups-e25d.json
- OPEN scene-order:seq1:2002033: seq 1 老鼠的巢穴 (2002033): scene binding confidence order-dp (order alone)
- OPEN kill-name:seq1:417: seq 1 kill '碼頭溝鼠': BNpcName 417 paired with BNpcBase 2239 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- OPEN kill-name:seq1:678: seq 1 kill '溝鼠王': BNpcName 678 paired with BNpcBase 2240 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- SHORTEST [eobj-interact]: quest 66345 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 66345 seq 1: stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 溝鼠王, 碼頭溝鼠), (2) the packet that follows its death, (3) the despawn at seq 255.

### 66386 人的命運，酒的命運 (registration file)
- tokens: definition ['event-enemies', 'hand-over'] -> tagged ['eobj-interact', 'event-enemies', 'hand-over']; required (unserved) ['eobj-interact', 'event-enemies']
- OPEN scene-order:seq2:2002062: seq 2 指定地點 (2002062): scene binding confidence order-dp (order alone)
- OPEN kill-name:seq2:2002: seq 2 kill '謝茲姆': BNpcName 2002 paired with BNpcBase 1910 by 'pack-reference' (INFERRED; the Level row names only the BNpcBase)
- SHORTEST [eobj-interact]: quest 66386 seq 2: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 66386 seq 2: stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 謝茲姆), (2) the packet that follows its death, (3) the despawn at seq 255.

### 66538 另一類軍禮 (registration file)
- tokens: definition ['event-enemies'] -> tagged ['eobj-interact', 'event-enemies']; required (unserved) ['eobj-interact', 'event-enemies']
- placement resolved: eobj 2002546 指定地點 Level row 4325071 territory 156 pos [-502.741, -1.714, -470.709] [MEASURED Level row with Object == EObj base (the only one in the sheet); binding MEASURED Quest listener names this EObj]
- OPEN spawn-group-missing:4300145: event-enemy member Level row 4300145 (BNpcBase 55, spawn seq 1) is in the Quest sheet but missing from spawn-groups-e25d.json
- OPEN scene-order:seq1:2002238: seq 1 指定地點 (2002238): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq1:2002546: seq 1 指定地點 (2002546): scene binding confidence order-dp (order alone)
- OPEN kill-name:seq1:1809: seq 1 kill '第五大隊劍鬥士': BNpcName 1809 paired with BNpcBase 55 by 'legacy layout spawn group 156.ambient.1809.55 (data/original' (INFERRED; the Level row names only the BNpcBase)
- SHORTEST [eobj-interact]: quest 66538 seq 1: with the quest active walk to the EObj position(s) and click; capture the raw IPC line from the click to the next server packet and the SCENEPROBE start line (procedure work/e26/live/eobj-install.md, OF_SCENE_PROBE=1).
- SHORTEST [event-enemies]: quest 66538 seq 1: stand at the listed Level-row position(s), watch (1) whether the client spawns the enemy at all (name tag text must equal 第五大隊劍鬥士), (2) the packet that follows its death, (3) the despawn at seq 255.

### 66897 決戰利姆薩・羅敏薩 (registration file)
- tokens: definition ['instance-duty'] -> tagged ['instance-duty']; required (unserved) ['instance-duty']
- SHORTEST [instance-duty]: quest 66897 seq 1: enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).

### 69409 南方堡死戰 (registration file)
- tokens: definition ['instance-duty'] -> tagged ['instance-duty']; required (unserved) ['instance-duty']
- OPEN scene-order:seq1:1006646: seq 1 艾德爾斯坦 (1006646): scene binding confidence order-dp (order alone)
- OPEN scene-order:seq2:1006662: seq 2 unnamed actor (1006662): scene binding confidence order-dp (order alone)
- SHORTEST [instance-duty]: quest 69409 seq 2: enter the duty from the quest NPC or Duty Finder; watch the duty entry packet and what ends the fight (duty lane contract data/original-client/duties/result-contracts/<cfc>.json).
