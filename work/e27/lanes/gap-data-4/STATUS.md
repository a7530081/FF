# E27 patch lane gap-data-4: MISSING DATA, slice 4 of 6

Engineering data only. Nothing here was observed in the client, and no quest is opened. No game, server or listener was started. Git was used read-only.

Labels:
- **MEASURED**: sheet row, decoded client script, or file:line.
- **INFERRED**: derived from MEASURED facts.
- **OPEN**: not determined.

## Deliverables (all in this folder)

- **`gap-data-4.patch`**: a new-files-only unified diff (8 files) under `data/original-client/quests/e27-gap-data-4/`.
  - `65680.json 65751.json 65991.json 66047.json 66412.json 66992.json`: each is the full definitions-e25d record with the lane corrections, plus a provenance block `e27-gap-data-4` (gatesBefore, gatesReplaced, gatesAdded, changes, tiling, stillClosed).
  - `check_gap_data_4.py`: the checker.
  - `register.json`: the integrator merge list (selection, quests, open, covered, crossLane, tiling).
- **`build_gap_data_4.py`**: the lane-local builder. Every edit and its basis are written here.
- **`make_patch.py`**: writes the patch from `stage2/`.
- **`test_mutations.py`**: 18 negative mutations.
- **`stage2/`**: the current staged tree.
- **`stage/` is SUPERSEDED.** It is the first build, made with a different slice predicate, and the commit f353b0fe carries its old patch. It is kept only because this lane deletes nothing. Do not merge it.

## Selection (MEASURED, work/codex/arr-base/quest-status.json)

The predicate is the same as gap-data-1/2/5, so the six slices partition one list. An entry is in the group when:
- `status != 等實機`, and
- the reason matches `/no scene mapping|no BNpcName|not placed|spawn group|placement|without/i`.

That gives 75 entries. Sorted by id, the entries with index % 6 == 3 are 12 quests: 65610 65680 65751 65855 65889 65991 66047 66103 66412 66601 66629 66992.

My first build used an 85-entry predicate. Like gap-data-6, it also counted `spawn membership`. The quests it selected are owned by other lanes; see "Cross-lane clues".

## Per-quest results

| Quest | Missing datum | Result | Label | Gates now |
|---|---|---|---|---|
| 65680 沉默的悲鳴 | seq 4 had no scene | seq 4 賈可 1010218 → 18: JACKE_000_110..113 "你來了啊…" and journal SEQ_04; SEQ_4 has no IsAcceptEvent branch (single target). seq 5 1010218 → 19 only, with YesNoQuestBattle QB 91. seq 3 re-tiled: EObj 2004861 → 12/13, 斯瓦爾辛特 1010199 → 14 (SWARSYNT_000_080), 1010301 → 15, EObj 2004860 → 16/17 | INFERRED (tiling of 24 scenes) | 3: the no-scene gate is restated, a gate says seq-3 completion is undetermined, and a gate says QB 91 entry must be measured |
| 65751 朧與鴉 | seq 5 had no scene | seq 5 朧 1010618 → 23 (YesNoQuestBattle QB 97, SEQ_5/ACTOR3). 燕 seq 4 → 20 only; the generator attached prompt 23 to 燕 by proximity | INFERRED (tiling of 33 scenes; OBORO and TSUBAME speakers agree) | 3: the no-scene gate and the QB-97 gate are restated; order-dp [1, 3] is kept |
| 65991 創造現實的魔紋 | kill BNpcBase 39 had no BNpcName | 962 海岸蛞蝓. Candidates (kill-binding candidates.json @186bee62, Garland T3): 39 樹生蛞蝓 z34, 188 腐生蛞蝓 z54, 962 海岸蛞蝓 z30, 4046 德拉瓦尼亞蛞蝓 z2000. TerritoryType 134 PlaceName = 30 中拉諾西亞 (MEASURED). e25d 65938 binds base 39 in territory 134 to 962 (pack-reference). The second kill entry pointed at Level 4260926 again; it now points at 4260927 (Lua ENEMY3; Level Object 39, T134; MEASURED) | name INFERRED; Level rows MEASURED | 2: the name gate is restated (check the nameplate); order-dp [4] is kept |
| 66047 英雄之卵 | seq 2 had no scene | seq 2: EObj 2001690 → 6/7 and 2001691 → 8/9 (speech cutscenes); 贊特海爾 1001029 → 10/11 (ZANTHAEL_000_130 + YesNo 作戰指揮室, then cutscene 11); unnamed ACTOR6-9 and ACTOR23 → empty 12-15 and 29; officers → 30/31/32. seq 1: 不滅隊軍官 → 3 (was missing), 雙蛇黨軍官 → 4, 黑渦團軍官 → 5 (FLAME, SERPENT and STORM speakers) | INFERRED (tiling of 38 scenes) | 1: the no-scene gate is restated |
| 66412 寂靜的葬送 | seq 2 and seq 4 had no scene | Corpses at seq 2: 1006345-48 → 11/13/15/17. Corpses at seq 4: 1006349 → 36, 1006344 → 38, 1006350 → 48, 1006351 → 50. Each corpse has a 2-scene unit; the head is the first scene and both scenes are empty. 不耐煩的車夫 at seq 4 → 47 (NPCB). Tiling anchors: 26/47/73 NPCB, 27/52 NpcTrade, 61 ELUNED reward | INFERRED (tiling of 74 scenes) | 2: the no-scene gate is restated; order-dp [1] is kept. Its only capability (hand-over) is served, so only the gates keep it closed |
| 66992 絕不倒下 | seq 2 had no scene | seq 2 赫利・博爾達 1009282 → 4 (HOARYBOULDER_000_070 + YesNoQuestBattle QB 89; IsAcceptDirectorResult accepts only at SEQ_2). seq 1 敏菲利亞 → 3 only (MINFILIA_100_030) | INFERRED (tiling of 28 scenes) | 3: the no-scene gate is restated, a QB 89 entry gate is added, and order-dp [1] is kept |
| 65610 剿滅特別行動隊 | BNpcName of event enemies 724/725/726 | **OPEN**, no definition file. Candidates in PlaceName 63 庫爾札斯中央高地 (= TerritoryType 155): 1989 神秘的襲擊者, 3182 憎恨異端者, 5214 像是旅行商人的男子 (724), 5215 像是護衛的男子 (725). No local sheet links these names to the enemies | OPEN | unchanged |
| 65855, 65889, 66103, 66601, 66629 | covered | Definitions exist in other lanes: class-MRD and job-WAR (65855), job-BLM (65889), class-PGL and job-MNK (66103), job-MNK (66601), job-SMN (66629) | covered | — |

Totals:
- 6 data resolved, all INFERRED.
- 1 OPEN.
- 5 covered.
- 0 opened.

Every quest stays closed. Each one either needs a capability the front does not serve (eobj-interact, quest-battle, event-enemies) or keeps a non-empty gate list. No measurement gate was dropped. Each "no scene mapping" gate was restated as `e27 gap-data-4: … INFERRED …; measure in the client first`.

The checker requires the gates to equal the e25d gates with the logged replacements, plus prefixed additions. The list must be non-empty.

## Tiling method (INFERRED)

The tiling assigns scenes to the IsAcceptEvent true branches in script order:
- An NPC branch gets one handler.
- A guarded EObj or collect target gets two handlers.
- A seq without a branch is a single implicit target.

The units must cover every decoded scene exactly once, in ascending order. Speaker keys and text keys are the anchors.

The checker recomputes this from `data/story/scenes/<id>.json` with `work/e25c/tools/ev_order.py`. It verifies:
- that the units cover every scene;
- that the branch order equals the script;
- that every lane interaction plays only scenes inside its own unit.

This is static evidence only. Which handler of a 2-scene unit plays first was not measured.

## Cross-lane clues (no files; owned by other lanes)

These are findings from my first build, which used the 85-entry predicate. They are in `register.json` under `crossLane`:
- 65888 (gap-data-3): seq 5 可可布奇 → scene 15, QB 42.
- 66005 (gap-data-2): seq 4 索扎伊・拉扎伊 → 19, QB 29.
- 66260 (gap-data-2): seq 3 克拉克希奧 → 4, QB 57. Scene 90 is the accept scene.
- 66726 (gap-data-1): seq 5 咕波洛・叩普 → 20.
- 69398 (gap-data-6): seq 4 勞倫修斯 → 8, QB 13.

## Merge notes

- This lane does not replace the `scenes/<id>.json` scene maps. SceneDocs reads only those files, so the integrator must apply the same interaction changes there.
- Do not add any of these quests to playable.json.

## Commands run (HEAD f353b0fe)

```
P=work/original-client-study/venv/Scripts/python.exe -I -B -X utf8
$P work/e27/lanes/gap-data-4/build_gap_data_4.py --repo-root D:/Download/remake --out D:/Download/remake/work/e27/lanes/gap-data-4/stage2
$P .../stage2/data/original-client/quests/e27-gap-data-4/check_gap_data_4.py --defs <that folder> --repo-root D:/Download/remake   -> 0 error(s)
$P work/e27/lanes/gap-data-4/make_patch.py                                  -> 8 files
(scratch, outside repo) git init + git apply gap-data-4.patch; checker on the applied copy -> 0 error(s)
$P work/e27/lanes/gap-data-4/test_mutations.py <applied folder> <scratch>  -> 18/18 PASS
git apply --check -v work/e27/lanes/gap-data-4/gap-data-4.patch (repo root) -> exit 0
```

Read-only sources:
- definitions-e25d.json
- data/story/scenes/*.json
- quest text sheets, Quest, ENpcResident, EObjName, BNpcName, Level, TerritoryType and PlaceName (named_tables/exd)
- `git show 186bee62:work/codex/kill-binding/candidates.json` (clue only)
- src/Reimagined.Runs/ClientQuests.cs (FrontServedCapabilities)

## Shortest live measurements

1. **65610**: accept the quest and reach seq 1 at 巨石丘 (T155, near [-376, 230, 302]). Target each spawned enemy and read its nameplate. Log the BNpcBase from the spawn packet.
2. **65680**: at seq 3, use EObj 2004861 and talk to 斯瓦爾辛特. Watch which handler (12, 13 or 14) the client requests and when the seq advances. At seq 4, talk to 賈可 at 小麥酒港 and confirm handler 18. At seq 5, confirm that handler 19 shows the QB 91 prompt.
3. **65751**: at seq 5, talk to 朧 at 愚者瀑布 and confirm handler 23 with the QB 97 prompt.
4. **66992**: at seq 2, talk to 赫利・博爾達 east of 喪靈鐘 and confirm handler 4 with the QB 89 prompt.
5. **66047**: at seq 2, talk to 贊特海爾 and confirm handlers 10 → 11. Use EObj 2001690 and 2001691 and confirm 6 → 7 and 8 → 9.
6. **66412**: at seq 2 or seq 4, use one corpse and note which handler of its unit (for example 11 or 12) is requested.
7. **65991**: at seq 3 (T134 near [1, 24.5, 195]), read the slug nameplate. The expected name is 海岸蛞蝓.

## FINAL (2026-12-12)

Integration-ready output is in `FINAL/` (patch regenerated against HEAD 26eea7f6, register.json, HOOKS.md, READY.md). Read FINAL/READY.md first.
