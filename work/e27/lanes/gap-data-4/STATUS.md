# E27 lane gap-data-4: missing data, slice 4 of 6

These are engineering data only. Nothing here was played or observed in the original client. No game, server or listener was started. Git was used read-only. Evidence labels:

- MEASURED: a local sheet row, a decoded client script, or command output.
- INFERRED: a mapping derived from MEASURED facts.
- OPEN: not determined.

## Selection

- Source: `work/codex/arr-base/quest-status.json`, 521 entries.
- Filter: `status == OPEN` and the reason matches `have no scene mapping|has no BNpcName|spawn membership|has no placement|not placed|not in the placement files`. This is the task's four named kinds: no scene mapping; kill target without BNpcName or spawn group; recipient without placement; missing EObj placement.
- Result: 85 entries, sorted by id. Slice = index % 6 == 3, which gives 14 quests.
- K2 `kill requirement OPEN` was not counted. It is a rules gap (work/codex/arr-base/12-kill-k2/spec.md), not missing data.
  - The wider reading would give 100 entries and the slice [65610, 65680, 65751, 65854, 65888, 65975, 66002, 66086, 66196, 66335, 66519, 66601, 66611, 66630, 66882, 67255, 70127].
  - It is recorded in register.json `selection.widerReading` so the integrator can see which ids differ.
- Covered by other lanes (they already contain a definition file):
  - 65854: class-MRD
  - 65975: class-LNC, job-DRG
  - 66098: class-PGL, job-MNK
  - 66585: job-WAR
  - 66605: job-DRG
  - 66617: job-WHM
  - The checker rechecks this against work/e27/lanes.

## Result per quest

"Datum" means the missing item named by the gate. Every quest stays **closed**: its capabilities include ones the front does not serve. FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105, MEASURED).

| quest | gate (missing datum) | found | label | still closed by |
|---|---|---|---|---|
| 65610 剿滅特別行動隊 | BNpcName for event-enemy BNpcBase 724/725/726 (seq 1) | candidates only | OPEN | eobj-interact, event-enemies, order-dp seq 2 |
| 65680 沉默的悲鳴 | seq 4 has no scene | 賈可 1010218 -> scene 18; seq 5 -> 19 only (QB 91) | INFERRED | eobj-interact, quest-battle |
| 65751 朧與鴉 | seq 5 has no scene; QB 97 entry order-dp | 朧 1010618 -> scene 23 = QB 97 entry; 燕 seq 4 -> 20 without QB | INFERRED | eobj-interact, quest-battle, order-dp seq 1/3 |
| 65888 射向深淵的光 | seq 5 has no scene | 可可布奇 1002310 -> scene 15 = QB 42 entry; 可可比格 seq 4 -> [13, 14] | INFERRED | quest-battle, order-dp seq 2 |
| 66005 背叛的代價 | seq 4 has no scene; QB 29 entry order-dp | 索扎伊・拉扎伊 1002647 seq 4 -> 19 = QB 29 entry; seq 3 and seq 4 talks remapped by speaker | INFERRED | quest-battle, order-dp seq 1/2/5 |
| 66260 克拉克希奧的決心 | seq 3 has no scene | 克拉克希奧 1002998 -> scene 4 = QB 57 entry; offer chain [0, 90]; EObj 5/7/9 | INFERRED | quest-battle |
| 66726 大逆不道 | seq 5 has no scene | 咕波洛・叩普 1008277 seq 5 -> 20; seq 6 repeat -> 26 | INFERRED | eobj-interact, event-enemies, instance-duty, K2, order-dp seq 1/6 |
| 69398 浮出水面的犯人 | seq 4 has no scene; QB 13 entry order-dp | 勞倫修斯 1006203 seq 4 -> 8 = QB 13 entry; seq 3 1006201 -> 6 without QB | INFERRED | event-enemies, quest-battle, K2 |
| 65854, 65975, 66098, 66585, 66605, 66617 | - | covered (see above) | - | - |

Totals: 7 of 8 owned quests have their datum resolved (INFERRED), 1 is OPEN (65610), and 6 are covered by other lanes. **0 quests opened.**

## Evidence

All MEASURED facts come from data/story/scenes/<id>.json, the decoded client Lua (IsAcceptEvent / IsAcceptDirectorResult, scene steps, QUESTBATTLE0 define). Text is from the TC quest text sheets read through tools/story/_msq_schema.py (named_tables exd quest/NNN/<native>), which is the same text as nj4h96/tables/quest.

The method is the event order of IsAcceptEvent true branches: an NPC takes 1 scene, an EObj takes 2. A sequence with a single target has no branch and takes 1 scene. Each mapping is anchored on the speaker key of the Talk text define and the line content.

**Systematic generator error found.** In 6 quests the generator (`weak:battle-prompt-by-proximity`) chained the YesNoQuestBattle prompt onto the previous sequence's actor. That left the real entry actor unmapped, which is what produced "steps [n] have no scene mapping".

Per quest:

- **65680.**
  - SEQ_04 journal: "前往…小麥酒港與賈可會合".
  - Scene 18 JACKE_000_110 "你來了啊……" through 113 "你趁現在去準備一下吧". Scene 19 JACKE_000_120 "準備好了？" plus YesNoQuestBattle, QUESTBATTLE0 = 91.
  - SEQ_4 has no IsAcceptEvent branch (single target).
  - All 24 scenes are used exactly once.
- **65751.**
  - The order fits all 33 scenes. Speakers: OBORO in 5/9/15/19/29/31; TSUBAME in 2/6/10/16/20/24/30/32.
  - SEQ_5 ACTOR3 (朧 at 愚者瀑布) is scene 23, YesNoQuestBattle, QB 97.
  - Journal SEQ_06: "遭到了鴉的襲擊".
- **65888.**
  - Scene 15 COCOBUKI_000_93 "那麼開始挑戰「咒術的深淵：隱藏篇章」吧" plus YesNoQuestBattle, QB 42.
  - SEQ_5: ACTOR6-9 -> 16-19 (COCOBYGO / COCOBANI / COCOBEZI / COCOBOHA); EOBJECT0 -> 20/21.
- **66005.**
  - Scene 19 SOZAIRARZAI_000_30 "快去救救他！" plus YesNoQuestBattle, QB 29.
  - Scene 11 EYRIMHUS_000_25 ends seq 3. Journal SEQ_04: "據…艾利姆斯所言，現在還有同伴留在裡面".
  - Remapped:
    - seq 2 1002650 -> 9 (was 11)
    - seq 3 1002644 -> 13
    - seq 3 1002648 -> 14 (was [17, 19])
    - seq 3 1002647 -> 17
    - seq 4 1002648 -> 20
    - seq 4 1002644 -> 23
  - Removed: seq 3 1002649 and 1002650. Their generator scenes have other speakers, and their own scenes are OPEN.
- **66260.**
  - Scene 90 = KOMUXIO_000_000 plus QuestAccepted, so it belongs to the offer chain, not to EObj 2000983.
  - The order 0/90, 2, 3, 4 (QB 57), 5/6, 7/8, 9/10, 11 is exact.
  - QB 57 belongs to the quest (quest-battles/57.json).
- **66726.**
  - Scene 20 KUPLOKOPP_000_030/031 "你把手放在<28>上咕波！" is the seq-6 ToDo "將手放在<28>上". Scene 26 repeats 031.
  - Removed: generator order-dp EObj 2003057 at seq 7 (scene 20) and seq 8 (scene 26). Their own scenes are OPEN; the pattern suggests the empty scenes 30 and 33.
- **69398.**
  - IsAcceptDirectorResult accepts the QUEST_BATTLE_1 result only at SEQ_4.
  - The order is exact for scenes 2-11. Scene 8 = YesNoQuestBattle, QB 13.
- **65610 (OPEN).**
  - No local sheet links Level, BNpcBase and BNpcName.
  - TerritoryType 155 has PlaceName 63 = 庫爾札斯中央高地 (MEASURED).
  - Garland T3 candidates in that zone (INFERRED, work/codex/kill-binding/candidates.json at 186bee62): 1989 神秘的襲擊者, 3182 憎恨異端者 (all three bases), 5214 像是旅行商人的男子 (724), 5215 像是護衛的男子 (725).
  - The 650/651/652 pairs are 摩杜納 (PlaceName 67) layout reuse.
  - This is not unique, so no name is bound.

Remaining INFERRED observations, not applied:

- 65680 seq 3: the generator gives 斯瓦爾辛特 1010199 scene 13, a cutscene, and the unnamed 1010301 scene 14, which carries SWARSYNT_000_080. The order suggests 13 = EOBJECT0 wait cutscene, 14 = 斯瓦爾辛特, 15 = 1010301.
- 65888 seq 2: the scholar keys AKUMAA/B/C have no name join.

## Patch

`gap-data-4.patch` adds 9 NEW files under `data/original-client/quests/e27-gap-data-4/` and modifies nothing:

- 7 per-quest definitions. Each is the definitions-e25d record with:
  - its lane interactions (`confidence: order-exact`, `e27Basis` with label INFERRED, the IsAcceptEvent branch, basis and checker expectations);
  - the gates updated;
  - `questBattles[].e27Entry`;
  - a provenance block `e27-gap-data-4` (before/after per change, gates before/dropped, still-closed reason).
- `register.json`: selection (regex, slice, wider reading), quests, open, covered.
- `check_gap_data_4.py`: the checker. Its coverage is listed in its docstring.

**Merge notes.**
- Nothing in src/ or the front reads this folder, so it is inert.
- To use it: replace the quest's record in playable or definitions with the file, **and** apply the same interaction changes to `data/original-client/quests/scenes/<id>.json`. SceneDocs reads only the scene map, and this lane does not ship scene-map copies.
- Regenerating from definitions-e25d drops these changes.
- Do not merge any of these as playable until quest-battle (and the other listed capabilities) are served.

## What I ran

All commands used the repo read-only; scratch was C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/gd4.

1. Read-only analysis of quest-status.json, definitions-e25d.json, scenes/<id>.json, data/story/scenes/<id>.json, the quest text sheets, quest-battles/<id>.json, and the kill-binding candidates (git show 186bee62).
2. `python -I -B -X utf8 work/e27/lanes/gap-data-4/build_gap_data_4.py --repo-root D:/Download/remake --out work/e27/lanes/gap-data-4/stage`
3. `python ... make_patch.py`, then `git apply --check -v work/e27/lanes/gap-data-4/gap-data-4.patch` from the repo root: 9 files, exit 0, HEAD 5525a4fe (MEASURED).
4. `git apply` into an empty scratch repo, then `check_gap_data_4.py --defs <scratch copy> --repo-root D:/Download/remake`: 0 errors (MEASURED).
5. `test_mutations.py <scratch copy> <scratch>/mut`: 13 negative mutations, each caught (MEASURED). They cover head scene, actor name, QB id, branch, gates, quest name, an unlogged e25d change, QB expectation, speaker, selection, a 65610 candidate, opening a quest, and a scene conflict.

Not run: the game, any server, run-suites.sh, the .NET rules, tools/job_audit/check_enemy_names.py (no enemy name was bound).

## Shortest live measurements (OPEN)

1. **65610 seq 1 (BNpcName).** Accept 65610 and go to 巨石丘 (territory 155, near [-376, 230, 302]). Target each of the 5 spawned enemies and read the nameplate (1989 神秘的襲擊者 / 3182 憎恨異端者 / 5214 / 5215). Record BNpcBase/BNpcName from the spawn packet.
2. **QB entries (all INFERRED).** For one quest, e.g. 69398 seq 4: talk to 勞倫修斯 1006203. Watch whether the client plays scene 8 with the YesNoQuestBattle prompt for QB 13, and whether the seq-3 talk to 1006201 (scene 6) plays no prompt. The same check applies to 65751 seq 5 (scene 23), 65888 seq 5 (15), 66005 seq 4 (19), 66260 seq 3 (4) and 65680 seq 5 (19).
3. **66260 accept.** After the offer (scene 0), check that scene 90 (QuestAccepted) is the accept scene.
4. **66005 seq 3** unnamed 1002649 / 1002650, and **66726 seq 7/8** EObj 2003057: which scene the client requests when they are interacted with.
