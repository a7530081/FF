"""Writes STATUS.md of lane x-hw-4 from the build output. Usage: python -I -B -X utf8 assemble_status.py <build output root> <lane folder> <patch sha256> <git apply check text>"""
import json
import os
import sys

OUT, LANE, SHA, CHECK = os.path.abspath(sys.argv[1]), os.path.abspath(sys.argv[2]), sys.argv[3], sys.argv[4]
DATA = os.path.join(OUT, 'data', 'original-client', 'quests', 'e27-x-hw-4')
reg = json.load(open(os.path.join(DATA, 'register.json'), encoding='utf-8'))
inv = open(os.path.join(OUT, 'inventory.md'), encoding='utf-8').read()
probe = open(os.path.join(LANE, 'probe-output.txt'), encoding='utf-8').read() if os.path.isfile(os.path.join(LANE, 'probe-output.txt')) else ''
from collections import Counter
kc = Counter(k for x in reg['notRegistered'] for k in x['blockerKinds'])
nreg, nopen = len(reg['quests']), len(reg['notRegistered'])

terr = '\n'.join('| %d | %s | %s | `%s` | %s |' % (t['territoryType'], t['name'], t['territoryName'], t['bg'], ', '.join(map(str, t['neededByQuests'])) or '(scene/duty territory only)') for t in reg['unservedTerritories'])
duty = '\n'.join('| %d | %d %s | %d | %d | %d | %s | %s |' % (d['quest'], d['cfcId'], d['name'], d['instanceContentId'], d['territoryId'], d['levelRequired'], d['contentType'], 'tracked' if d['dutyFileTracked'] else 'absent at HEAD') for d in reg['duties'])
qb = '\n'.join('| %d | %d | %s | %s |' % (x['quest'], x['questBattleId'], 'yes' if x['inQuestBattleSheet'] else 'NO', '; '.join('CFC %d %s (territory %d)' % (h['cfcId'], h['name'], h['territoryType']) for h in x['contentFinderConditionRowsWithContent'])) for x in reg['questBattleIds'])
openrows = '\n'.join('| %d | %s | %s | %s |' % (x['questId'], x['name'], ', '.join(x['blockerKinds']), ' / '.join(x['blockers'])) for x in reg['notRegistered'])

vs = []
for q in [x['questId'] for x in reg['quests']]:
    m = json.load(open(os.path.join(DATA, 'scenes', '%d.json' % q), encoding='utf-8'))
    rows = [i for i in m['interactions'] if i['actor']['listenerKind'] == 'npc']
    n = sum('joined by data' in i['basis'][-1] for i in rows)
    u = sum('no data name join' in i['basis'][-1] for i in rows)
    vs.append('%d %d / %d / %d' % (q, n, u, len(rows) - n - u))
VERD = '; '.join(vs)
text = f'''# E27 lane x-hw-4: Heavensward main story (蒼天), slice 4 of 4 (stations 105-138, 67769 to 67895)

Engineering data only. Nothing was played in the original client. No game, server or listener was started; git was used read-only. Labels: MEASURED (file:line, sheet row, command output), INFERRED, OPEN.

## Result in four lines

- Scope: stations **105-138** of the 138-quest Expansion 1 main story, 34 quests, 67769 藏悲痛於心中 to 67895 命運的止境 (all Lv60; JournalGenre 4 龍詩戰爭終章 x15 = 67769-67783, genre 5 龍詩戰爭尾聲 x19 = 67877-67895). None is in playable.json or definitions-e25d.json (MEASURED).
- **{nreg} quests registered** (new definition + scene-map files): 67886 靈魂繼承者 and 67891 路易索瓦的得意門生. Each needs only talk/report steps in served territories, and no assigned scene ends faded out; every dispatch is derived from data (see section 3), none was played. 67889 四國會談 and 67892 出人意料的幫手 were registrable by count/name but are kept OPEN by the fade rule (section 3b).
- **{nopen} stay OPEN**, each with its exact blockers in `register.json` `notRegistered` (checker-verified): scene dispatch not derivable {kc['scene-dispatch']}x, closed capability {kc['unserved-capability']}x, unserved territory {kc['unserved-territory']}x, duty {kc['instance-duty']}x, quest battle {kc['quest-battle']}x, scene feature {kc['scene-feature']}x, objective {kc['objective']}x (a quest can have several).
- **Territories not served by our server (17 TerritoryType rows, listed once in section 5)**: the Ishgard/Coerthas west and Dravania rows 397, 419, 433, 398, 400, 428, 463, plus duty/event rows. 397 庫爾札斯西部高地 alone blocks 8 quests. Walking the slice from its start stops at st105 (67769, territory 397/463).

## 1. Order and slice

- **Order (MEASURED):** Quest rows with Expansion 1, JournalGenre 3/4/5, present in ScenarioTree, sorted by (ScenarioTree.Column6, id) = 138 quests. `build_x_hw_4.py` reads the installed TC sheets (Quest, ScenarioTree) directly and asserts that the order, names, levels and PreviousQuest of all 34 slice quests equal the projections in data/story/quests/quests. Same method and result as work/codex/hw-base/routes/main.json (that file's 138 ids are identical; only used as a cross-check, the order was re-derived).
- **Split (INFERRED convention):** `divmod(138, 4)` gives sizes 35, 35, 34, 34, the first slices take the extra quest (same rule as lane x-hw-3, work/e27/lanes/x-hw-3/build_xhw3.py:58-61). Slice 4 = positions 105-138. Previous slice's last quest: **{reg['slice']['previousSliceLast']}** (position 104, the last quest of slice 3).
- **Chain (MEASURED, checked):** inside the slice each quest's PreviousQuest is exactly the station before it (join "all"). Stations 105-119 are genre 4 (67769 to 67783), then 67877 requires 67783, genre 5.
- Station numbers are 1-based positions in the 138-order. They are not the ARR station numbers of work/e26/plan/msq-c.md.

## 2. Patch

`0001-e27-x-hw-4.patch`: NEW files only, sha256 `{SHA}`. `git apply --check` from the repo root: **{CHECK}**.

| File | Content |
|---|---|
| `data/original-client/quests/e27-x-hw-4/{{67886,67891}}.json` | Playable-entry-shaped definitions (shape of work/e25c/tools/build_playable_e25c.py plan(), validated against playable.json entries). `needsTestGrant` and `prerequisitesInList` set; `order` NOT set (the integrator sets it); extra key `e27` with status and sources. |
| `.../scenes/{{67886,67891}}.json` | NEW scene maps in schema original-client-quest-scenes/1 (SceneDocs reads only `quests/scenes/<id>.json`, so the integrator copies them). |
| `.../register.json` | `quests[]` ({nreg}), `installed[]` (0), `notRegistered[]` (30 with `blockerKinds` and `blockers`), `unservedTerritories[]` (17 TerritoryType rows from the sheets), `duties[]` (5), `questBattleIds[]` (3), `merge` steps. |
| `tools/original-client/quests/e27_x_hw_4/{{core,check,test_check}}.py` | The data logic (core.py), the read-only checker and 19 plain-assert checks (11 negative mutations). Same folder convention as lanes msq2x-21-23 and x-hw-3. |

**Switches / inertness:** no switch is added; the folder is inert until merged. MEASURED by the checker and test (`inert`): no `.cs` or `.py` under src/ or work/original-client-run/ names `e27-x-hw-4`. Once merged, the quests need `OF_SCENES_NEW=1` like the other post-2.0 quests (their multi-target steps have empty `scenes[]` that are filled from `interactions[]` only in that mode, event_flow.py QuestPlans).

**Merge steps** (also in register.json `merge`): append the two files to playable.json and set `order`; copy `scenes/<id>.json` to `data/original-client/quests/scenes/`; run `check.py --merged` and `test_check.py`. Regenerating playable.json from definitions-e25d.json drops the merge.

**Hazards for the integrator (MEASURED by reading, not by running the client):**
- Confidence values are `structure` (QuestOffer/QuestReward scene) and `order-exact` (SceneDocs rank 2, scene_flow.py SceneDocs.interaction). No rank below 2 is used.
- `sceneDispatch` is `inferred` (an existing playable.json value; no value `order-exact` exists there). `groups` is `['msq:heavensward']` by analogy with the `msq:<city>` strings of lane msq2x-21-23 (x-hw-3 registers no definition with a group, so no sibling value exists); INFERRED naming.
- `readiness.mappedForPlay` is true but `mappedButUnconfirmed` is true: no scene was observed.
- 67891 and 67886 have previous quests that are not in the list (a duty and a quest battle): grants `67890` (for 67891) and `67885` (67886).
- `todos[].counter` is `UI8AL`/`counterMax 0` as in the ARR talk steps; the Lua counter of these quests was not read (INFERRED).
- Level: the front refuses a quest while mirror level < 60 (event_flow.py _available); the level ramp to 60 is OPEN as in msq-c.

## 3. Evidence for the registrations (67886, 67891)

**Method (core.py `validate_alignment`)** - all MEASURED-static, nothing run in the client:
1. Slots are the Quest sheet listener rows (projection `objectives.sequences`, in row order; cross-checked against work/codex/hw-base/abilities/quests.json raw rows: same actor ids, same spawn sequences for every row of the four quests).
2. Candidate scenes are the decoded script's scenes (data/story/scenes/<id>.json) that have talk lines and are neither QuestOffer nor QuestAccepted, in numeric order. Cutscene-only and empty scenes are not candidates.
3. **Rows == candidate scenes in count, paired in order** - this is exactly the mapper's own `order-exact` rule (work/lane-scenes/scene_mapper.py header). Where the IsAcceptEvent hook lists the same rows (same count, actor values and sequences: 67886, 67891, 67892) that is recorded as extra corroboration; for 67889 the hook omits the two middle rows (it lists 4 of 6) and the rows still equal the scenes (6 = 6).
4. Every pair is checked against the scene's speaker keys: a key whose script.speakers entry is joined by data to the row's name = `name`; a scene whose only keys have no data join = `unjoined` (order only); named speakers that exclude the row = `conflict` (none occurs). Counts (name / unjoined / conflict over all rows incl. chatter): {VERD}.
5. The seq-255 target must land on the scene that calls QuestReward (structure). Accept = scenes 0 (QuestOffer) and 1 (QuestAccepted) (structure).
6. The scene-record constructor (`core.scene_record`) equals 4381 of 4566 HEAD records of role offer/accepted/reward/talk/empty-handler without trade scenes (the differences are speaker keys and fade flags of the older decoder; none of the four quests' assigned scenes contains popup_message, log_message, yes_no, equip, trade, staff_roll or gimmick; MEASURED by the checker's blocker rules).

| Quest | Steps / dispatch (seq: actor -> scene, confidence) | Weakest link (INFERRED) | OPEN |
|---|---|---|---|
| 67891 路易索瓦的得意門生 | accept 阿爾菲諾 (152, Level 6471038) scenes 0/1; R 阿莉塞 (351, 6472113) scene 7 (structure, QuestReward); 12 chatter rows scenes 2-6, 8-14 | none: both completing scenes are structural | reward item 管弦樂琴樂譜：永遠的離別; nothing else |
| 67886 靈魂繼承者 | accept 阿爾菲諾 (146) 0/1; seq 1 阿莉塞 (146) scene 5; seq 2 帕帕力莫 (146) scene 7; seq 3 阿爾菲諾 (351) scene 10; R 阿爾菲諾 (351) scene 16 (structure) | scene 7 mixes PAPALYMO (no data join) with ALPHINAUD/YDA/GUNDOBALD: order only | cutscene scenes 11 (after scene 10?) and 17 (after the reward) unassigned; reward item 迷你穆恩布瑞達; 25 chatter rows recorded only |

Rules probe against the HEAD rules (`git archive HEAD src` of commit f353b0fe into scratch, the lane dotnet; `git diff --stat f353b0fe 6c1f9cba -- src data/original-client/quests work/original-client-run` is empty, so it is also the rules of 6c1f9cba; uncommitted working-tree edits of the writer agent are not covered; 0 warnings, 0 errors; `smoke-dotnet/`, output in `probe-output.txt`): QuestCatalog.Load accepts the two entries; AcceptBlock gives `prerequisite` before the previous quest, `level` at Lv59, `ok` at Lv60; Talk on the wrong NPC gives `wrong-npc`; the talk targets advance the sequence (67886 1 -> 2 -> 3 -> 255); completing at the receiver is `ok`. `Reachable` is False for all (previous quests not installed), as expected. This is engineering output, not client behaviour.

```
{probe.strip()}
```

## 3b. Fade rule and why 67889 and 67892 are OPEN (MEASURED on the decoded scripts; client behaviour not observed)

Rule (core.blockers, enforced by check.py and one negative test): a quest is not talk-only if (a) an assigned scene ends with a FadeOut (its last `fade` step), and the next scene number is a cutscene scene that the dispatch leaves undispatched (shape of msq-c st122 66056, a stall); or (b) an assigned scene fades out without a fade-in (the mapper's needsFadeOrZoneMove, build_playable_e25c.py:179 -> capability scene-zone-move); or (c) the quest has TERRITORYTYPE params. HEAD precedent: 2 of 842 played scenes in playable.json have shape (a), 99 end in FadeOut with no undispatched cutscene after.

| Quest | assigned scene (fade flags) | undispatched cutscene | POPRANGE / TERRITORYTYPE | decision |
|---|---|---|---|---|
| 67891 | 0, 1, 7: fadeOutWithoutFadeIn False, scene 7 has FadeOut+FadeIn pairs, last fade FadeOut with no cutscene scene in the script | none | none / none | registered |
| 67886 | 0, 1, 5, 7, 10, 16: fadeOutWithoutFadeIn False; scene 7 ends FadeOut but scene 8 is a talk scene | 11 (follows scene 10, which has no fade), 17 (follows the reward) | POPRANGE0/1 (the decoded scenes do not reference POPRANGE; role unknown) / none | registered; cutscenes 11, 17 and the POPRANGE role OPEN (live check below) |
| 67892 | scene 1 (accepted) ends FadeOut; scene 3 hasFade False | 2 (follows scene 1) and 4 | POPRANGE0/1 / none | OPEN: scene 1 ends faded out, cutscene 2 not dispatched |
| 67889 | scene 4 ends FadeOut | 5 (follows scene 4) | POPRANGE0 / none | OPEN: scene 4 ends faded out, cutscene 5 not dispatched; also 4 choice reward items (蒼天蛋奶酒, 嫩炒蛋, 煙燻肉蛋醬拌麵, 亞拉戈銀幣) and no choice window |

The dispatch of both OPEN quests is otherwise derived the same way as 67886 (rows == scenes; speaker-name checked), recorded in `register.json` `notRegistered[].blockers`. If the live check shows the front plays an unassigned cutscene after a FadeOut correctly, remove the rule hit and register them.

## 4. Inventory of the 34 quests

Columns: station = 1-based position in the 138-order; steps = seq:kind[targets] (R = seq 255 report; kinds from ToDo target roles: `talk` ENpc target, `area` Level type 51 marker, `interact-eobj`, `kill`, `standby`, `deliver-item`, `equip-objective`); territories with `*` are not served (no data/original-client/npcs/<t>.json, MEASURED); caps = capabilities the quest needs (closed ones in bold; served set = guild-join, scene-zone-move, hand-over, cutscene = ClientQuests.cs:101 and event_flow.py:370 at HEAD). `cutscene` appears when the script has PlayCutScene; a served capability alone does not make a quest registrable here (the cutscene scenes are not dispatched).

{inv}
Per-quest NPC placements (Level rows) and the blocker texts are in `register.json` and the table in section 6.

## 5. Not served by our server (once per slice)

TerritoryType rows read from the installed sheets (Name = PlaceName, territoryName = TerritoryType.Name, Bg = TerritoryType.Bg); "needed by" = the quest issuer, receiver or a ToDo Level row is in that territory.

| TerritoryType | PlaceName | Name | Bg | needed by |
|---|---|---|---|---|
{terr}

Served territories used by this slice (MEASURED, npcs files exist): 132, 133, 146, 152, 155, 156, 180, 205, 212, 351, 395, 418. (Presence of an npcs file is the same proxy as work/codex/hw-base/abilities/audit.py; it says nothing about field geometry or client behaviour.)

Duties (all 5 CFC rows re-read from ContentFinderCondition; names equal the quest projection; no `data/original-client/duties/cfc-<id>.json` is tracked for them at HEAD; an untracked cfc-60.json exists in the working tree):

| quest | CFC | IC | territory | Lv | type | duty file |
|---|---|---|---|---|---|---|
{duty}

The three "quest battle" ids are NOT QuestBattle sheet rows (MEASURED: id absent from the QuestBattle sheet). They are InstanceContent ids that ContentFinderCondition rows carry in their Content column, so they run through the duty path (confirms the xrev-蒼天-a review item C4; re-checked here from the sheets):

| quest | QUESTBATTLE0 arg | in QuestBattle sheet | ContentFinderCondition row with Content = arg |
|---|---|---|---|
{qb}

## 6. OPEN quests and exact blockers (30)

Source of truth is `register.json`; the checker recomputes every row. "scene-dispatch" means rows, hook entries and candidate scenes do not agree in count (so no mapping is invented). Closest to registrable: 67779 (only territory 398), 67880 (only closed capability eobj-interact: four 指定地點 area ToDos), 67893 (only dispatch: 14 rows, 15 candidate scenes, 13 hook entries).

| id | TC name | kinds | blockers |
|---|---|---|---|
{openrows}

## 7. Clues re-checked (never used as data)

- work/codex/hw-base/routes/main.json: same 138 ids in the same order as the sheet derivation (MEASURED equality of the last 34). abilities/quests.json: listener rows used only as a cross-check of the projection (ids, spawn sequences equal for the four registered quests). `02-post-definitions` (hw-post-definitions.json) is a disabled proposal with `unresolved` steps and no scene dispatch; nothing was copied from it, and every name and id in this lane comes from the local projections and sheets.
- work/e27/lanes/xrev-蒼天-a/REVIEW-FOR-CODEX.md C4 (QUESTBATTLE0 5001/5003/5004 are InstanceContent ids of CFC 167/194/222): reconfirmed from the sheets, section 5.
- Overlap: no other lane's register.json lists a slice-4 id (checker scan of work/e27/lanes/*/register.json and data/original-client/quests/e27-*/register.json). Neighbour lane x-hw-3 has the same slice rule.

## 8. What I ran / did not run

Placement note: the lane's checker and tests live under tools/original-client/quests/e27_x_hw_4/ (new files, same convention as lanes msq2x-21-23 and x-hw-3); data is only under data/original-client/quests/e27-x-hw-4/. The lane folder's stale core_hook.py and core_scene.py were tracked at HEAD (another process committed them); they are deleted in the working tree, delete them in the commit. `smoke-dotnet/Smoke.csproj` only resolves when placed beside an archived `src/` (`git archive HEAD src`), as in lane msq2x-21-23.

Ran (Python = work/original-client-study/venv/Scripts/python.exe -I -B -X utf8; scratch = the session scratchpad):
1. `build_x_hw_4.py D:/Download/remake <scratch>/out`: order check against the Quest/ScenarioTree sheets, facts, blockers, 2 definitions + 2 scene maps, register.json, inventory.md, tools copy. All asserts passed.
2. `check.py` on the build tree: 0 problems. `test_check.py`: **20 checks, 0 failed** (12 negatives, one of them the fade rule for 67892 and 67889: name, head scene, confidence, swapped scenes, scene record, blocked quest registered, registrable quest listed OPEN, false blocker, missing and spurious territory, reordered slice; plus post-merge, inert, constructor and overlap checks).
3. The patch was applied with `git apply` into an empty directory and the checker (0 problems) and tests (20 checks, 0 failed) re-run there.
4. .NET rules probe (section 3).
5. `git apply --check` from the repo root: {CHECK}.

Not run: the game, any server or listener, work/e14/run-suites.sh, the repo's own suites, tools/job_audit/check_enemy_names.py (no enemy appears in the registered quests). No web access (all sources are local).

## 9. Shortest live measurements for what is unresolved

1. 67891 (simplest): `questgrant 67890`, character at Lv60, OF_SCENES_NEW=1: 阿爾菲諾 at 黑衣森林東部林區 (territory 152) offers it (scene 0/1); talk 阿莉塞 in 石之家 (351) and check that scene 7 plays the reward, the item 管弦樂琴樂譜：永遠的離別 and 848 gil arrive. Also see which chatter scene plays when talking to 伊達 first.
2. 67892 and 67889 (OPEN): after accepting, does the screen stay black after the accept scene (67892 scene 1) or after 寂靜的魔道士 (67889 scene 4)? The original plays cutscene 2 / 5 there. 67886: do cutscenes 11 and 17 play by themselves, and what do POPRANGE0/1 trigger?
3. 67886: grant 67885; the seq-2 talk in 67886 (帕帕力莫, scene 7) is the weakest mapping: confirm the scene that plays is the 21-line one with 帕帕力莫, 阿爾菲諾, 伊達, 古恩德巴爾德.
4. Territory 397/419/433/398/400: whether the server needs a field before any of the {kc['unserved-territory']} quests that reference them can run; unserved rows are listed in section 5.
'''
open(os.path.join(LANE, 'STATUS.md'), 'w', encoding='utf-8', newline='\n').write(text)
print('STATUS.md written', len(text))
