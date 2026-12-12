# E27 blocker lane blk-msq-missing

This is a patch lane. Nothing in the main tree was changed. Everything is in `work/e27/lanes/blk-msq-missing/`. Nothing was run in the client or the server, and no game, server, listener or install was started. Every scene binding is INFERRED.

## Files

- `blk-msq-missing.patch` adds 14 new files under `data/original-client/quests/e27-blk-msq-missing/`:
  - three main-story definitions: `66053.json`, `66280.json`, `66282.json`;
  - eight definitions-e25d copies with the kill names bound: `65610`, `65801`, `65855`, `66601`, `66611`, `66613`, `66617`, `66629`;
  - `reexamine-34.json`;
  - an inert `register.json` (`enabled: false`, `register: []`);
  - `check_blk_msq_missing.py`.
- Check: `git apply --check work/e27/lanes/blk-msq-missing/blk-msq-missing.patch` exits 0.
- Patch sha256: `38c36761a076c82ddaf00ab78dfd91a54c4fee07d9cd2bbf536fd3cd6ad94331`. The builder rewrites the patch, so recompute the hash after any rerun.
- `build_blk_msq_missing.py` is the builder. `stage/` mirrors the new files. `register.json` is a copy for the integrator.

## Why the three MSQ quests had no definition (MEASURED)

`work/e25d/tools/build_playable_e25d.py:466` skips every record with `completeness.stepsTyped == false`. In `work/quest-data/cache/records.json` that is the case for all three quests:

- 66053 seq 2: listener 5020000, typed `unknown`;
- 66280 seq 1: listener 5010000, typed `unknown`;
- 66282 seq 2: listener 5020000, typed `unknown`.

These are the only two `unknown` steps with 5020000 among the 521 records. Both are "enter 砂之家" steps. Neither quest has a QuestBattle or instance row, so they are typed `enter-area` and not `quest-battle` / `instance-entry`. This follows the 70127 precedent: an `enter-territory` interaction plus the ToDo area row.

## Definitions

Same keys as `definitions-e25d.json` entries, plus `e27` and per-interaction `e27.basis`.

| quest | steps → scenes | key evidence |
|---|---|---|
| 66053 陰雲籠罩 Lv34 | seq0 雅・修朵拉 → 0, 1<br>seq1 爾・阿夏 1003281 → 2<br>seq2 enter territory 212 → 3 (completes); ambient: 緊張的居民 → 4, 擔心的居民 → 5, 1007688 → 6, 1007689 → 7<br>seq3 諾拉克希亞 1007467 → 8 (cutscenes 246 / 98 / 247)<br>seq255 伊琉德 → 9 (menu, choice 3 → reward), then 10 (cutscene 248) | 11 scenes = 2 + 8 accepting pairs + 1 continuation: an exact chain from the listener rows plus the IsAcceptEvent order. Sapphire 3.3 ManFst313 agrees on every scene: `sapphire_quest_methods_all.jsonl:3240-3263` (onTalk, onEnterTerritory, Scene00009Return result(0) == 1 → Scene00010) |
| 66280 蠻神拉姆 Lv24 | seq0 科姆希奧 → 0, 1 (cutscene 242)<br>seq1 use-emote 22 張望 at EObj 2001957 指定地點 (Level 4269047) → 3 (completes); ACTOR1 5010000 in range 4323294 → 2 (empty); ACTOR2..4 → 4, 5, 6<br>seq255 沃爾賽勒 → 7 (NpcTrade 2000596 ×1), then 8 (reward); ACTOR2..4 → 9, 10, 11 | 12 scenes = 2 + 9 pairs + 1 continuation, an exact chain. Sapphire GaiUsa402 at :4928-4953: onEmote(EmoteLookout) Seq1 → Scene00003 → SeqFinish; Scene00001Return setUI8BH(1) |
| 66282 從森林歸來 Lv24 | seq0 沃爾賽勒 → 0, 1<br>seq1 塔塔露 → 2<br>seq2 enter territory 212 → 3 (cutscene 96)<br>seq255 敏菲利亞 → 4 | 5 scenes. The client script has **no IsAcceptEvent hook**, so seq 2 rests on the listener row and Sapphire GaiUsa404 at :6435-6446 (onEnterTerritory Seq2 → Scene00003 → SeqFinish) |

Evidence tiers for the definitions:

- **MEASURED** (sheets re-read through `tools/job_audit/local_excel.py`):
  - Quest sheet: name; level Column1477; gil Column1389; previous Column1462; for 66282 the item Column1392 = 30362 with count Column1418 = 33.
  - ENpcResident names. The names of 1007651/1007652/1007653/1007688/1007689 are empty, and are kept empty.
  - EObjName 2001957 = 指定地點; Emote 22 = 張望; EventItem 2000596 = 風精靈族的親筆信.
  - Every Level row: placement, area row 10107832 / 10107837 / 4323366, and range 4323294 (Type 49).
  - 1007686 and 1007687 have no Level row. Their placement is the client layout (`data/original-client/npcs/140.json`, instances 4333411 / 4333412, layer QST_ENPC_010).
- **INFERRED:**
  - all scene bindings;
  - the 66280 grant of 2000596 on accept (UI8BH = 1). Source: client GetEventItems reads UI8BH, and the reference sets it;
  - typing 66053 seq 3 as talk (records say `investigate`).
- **OPEN** (each file's `e27.open`):
  - 66280: which event carries the emote, the EObj event or the player range event. The existing use-emote rule expects an ENpc target.
  - 66053: an EVENT_ACTION_SEARCH action before scene 8.
  - 66053: re-offering the talk after menu choices 1 and 2.
  - 66282: Tataru's only Level row is 3985698 in territory 140, while the ToDo says 砂之家.
  - 66282: seq 2 has no client hook.
- Capabilities:
  - 66053: cutscene, eobj-interact;
  - 66280: cutscene, emote, hand-over. No new token: the hand-over rule does not hold event items (`src/Reimagined.Runs/ClientQuests.cs:551`), so the letter is recorded as `e27.eventItemGrant` (UI8BH = 1 after accept, INFERRED);
  - 66282: cutscene, eobj-interact.
- Shape: `routeOrder` is the plan() int, the first-route index (uldah: 66280 → 67, 66282 → 68, 66053 → 112). The per-route indices are in `e27.routeOrderByRoute`. `areaRows` pass the records rows (levelId / levelType). `sceneMapFile` is `scenes/<id>.json`, and `e27.sceneMapNote` says that the interactions here supersede that map. The checker compares the key sets and types with e25d entries that have the same step types.

## Re-examination of the 34 (`reexamine-34.json`)

Codex `takeover2/missing-34` and `gap-definitions` were used as clue data only.

| result | quests |
|---|---|
| RESOLVED-INFERRED (11) | 66053, 66280, 66282 (definitions above); kill names 65610, 65801, 65855, 66601, 66611, 66613, 66617, 66629 |
| PARTLY (10) | 65592, 65662, 65886, 65975, 66103, 70127 (QB entry CANDIDATE); 65800, 65854, 65889 (single-candidate scene gap); 66098 (kill name done by class-PGL, seq 4 scene OPEN) |
| OPEN (13) | 65583, 65612, 65628, 65684, 65887, 65992, 66102, 66585, 66587, 66614, 66627, 66894, 70058 |

**Kill names.** Each name is bound per Level row, from the script `ENEMYn` define. Sources:

- TC Level row, Type 9, Object = BNpcBase (MEASURED);
- the legacy twin in `data/original-client/spawns/<T>.json` (Sapphire tier);
- AkuTrack observations within the row radius (community).

The text comes verbatim from TC BNpcName.

| quest | bindings | sources |
|---|---|---|
| 65610 | 5034793 / 94 / 95 / 5034803 / 04 → 3182 憎恨異端者 | AkuTrack only (0.0–4.5 m); the same bases carry 650/651/652 and 2228–2230 elsewhere |
| 65801 | → 929 鉗蠍幫節欲術士 / 974 不法之徒弓術士 / 1304 鉗蠍幫寬容術士 | twin and AkuTrack |
| 65855 | 3631814 / 16 / 18 → 1315 牲畜暴君 / 965 平原闊步龍 / 1316 巨型啄牛魔鳥 | see note below |
| 66601 | → 674 品行不端的傭兵 / 675 目光敏銳的傭兵 / 676 輝鱗人傭兵 | 674 rests on the twin only |
| 66611 | seq 7: 4308522 → 242 惡精靈 | twin, and AkuTrack at 0.5 m |
| 66613 | → 2041 深空守衛 / 2042 深空巫師 | twin only, no AkuTrack |
| 66617 | 4306638 → 2043 and 4306639 → 2044, both 慍怒元精 | two rows with the same text |
| 66629 | → 2052 受雇的格鬥士 / 2053 受雇的弓術士 | twin and AkuTrack |

65610 note: the 3182 sightings are 0.0–7.1 m from the rows. The same bases also show 1989 神秘的襲擊者 in territory 155, but every such sighting is more than 400 m away. gap-data-4 lists 5214 像是旅行商人的男子 / 5215 像是護衛的男子 as candidates with no local link to these rows (`work/e27/lanes/gap-data-4/STATUS.md:42`). The binding is INFERRED and rests on community sightings only.

65855 note: the listener value is 9, but those Level rows carry Object 12 / 2 / 179. The definition uses the row objects. Whether 9 is a base or a type code is OPEN.

65684 stays **OPEN**:

- there is no twin and no AkuTrack sighting for Level 5110359–61 (bases 2864–2866, territory 135);
- the Garland candidates gap-data-6 lists disagree (`work/e27/lanes/gap-data-6/STATUS.md:38`).

**Quest-battle entries.** The prompt scenes were found by `YesNoQuestBattle` define (MEASURED-static):

| quest | prompt | status |
|---|---|---|
| 65592 QB55 | scene 10 | actor/seq OPEN: seq 4 EOBJECT1 or seq 5 EOBJECT2/3 |
| 65662 QB90 | scene 13 (speaker VKEBBE) | which 維・凱碧 event is OPEN |
| 65886 QB40 | scene 13 | already bound in the main tree, `src/Reimagined.Runs/ClassAdvance.cs:39` (EntryScenes [13], seq 4 EObj 2001470) |
| 65975 QB10 | scene 7 | the map has it under seq 2 ACTOR2 1000450 (order-dp) with `startsQuestBattle` null: a data fix |
| 66103 QB34 | scene 8 | ACTOR1 哈蒙 (map) vs EOBJECT0 (IsAcceptEvent order) |
| 65612 QB3 | none | **OPEN**: no client scene prompts QUESTBATTLE1 |
| 70127 | — | gap-data-3 binds the entry (scene 2). Codex notes 5063 is an InstanceContent (CFC 885, territory 1068), not a QuestBattle row |

**Scene gaps.** For every gap seq the file names:

- each unmapped actor (define, id, verbatim name);
- any lane FINAL binding for it. The check looks for an interaction with that actorId and a headScene;
- the unassigned scenes.

No lane FINAL definition binds any of the unmapped actors.

- 70127 seq 2 is kept as gap-data-3 resolved it.
- Three gaps have exactly one unmapped actor and one unassigned empty handler. They are CANDIDATE by elimination:
  - 65800 seq 5 阿爾迪斯 → scene 8;
  - 65854 seq 2 索爾克維布 → scene 3;
  - 65889 seq 4 ACTOR9 → scene 25. The hook lists ACTOR9 under seq 3, so this one needs a client check.
- In the other 14, including 66894 seq 3, every unassigned scene is an empty handler: it has no speaker key and no cutscene, so static data cannot choose among them. The exact missing datum is the OnScene number the server sends for that actor.

The "exact chain" shortcut is not reliable. Counting IsAcceptEvent pairs alone is not a chain, because talk listeners are often missing from the hook. For example, 70058 and 66103 show "extra 0", yet the pairs misalign: 70058's reward scene 36 lands on seq 7 ACTOR5, and 66103's scenes 3–5 disagree with the speakers. Their gaps were therefore left OPEN.

## What was run

All Python ran as `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.

- Read-only exploration: records, scene maps, `data/story/scenes`, definitions-e25d, lane FINAL patches, Sapphire jsonl, AkuTrack gz, spawns and the TC sheets. Scratch scripts are in the session scratchpad.
- `build_blk_msq_missing.py` produced 3 MSQ definitions, 8 kill-name definitions and 34 re-examined entries.
- The checker run with `--root D:/Download/remake --data-dir <stage>` gave 0 errors: 23 interactions, 33 kill rows in the re-examination, and 28 kill bindings in the definitions.
- Mutation test on a scratch copy: 8 mutations, all caught, exit 1. The mutations were:
  - a wrong ENpc name;
  - a similar-glyph BNpcName swap;
  - a reused scene;
  - a dict `routeOrder`;
  - an enabled register;
  - an invented name for an empty-named NPC;
  - a missing `sceneDispatch`;
  - a missing `levelType` in an area row.
- `git apply --check` exits 0 from the repo root.
- A real `git apply` in an empty scratch repo outside the tree, followed by the checker on the applied copy, gave 0 errors. The files match `stage/` except for CRLF.
- Only read-only git was used in the repo.
- **No web lookup was attempted.** It may still discriminate the OPEN items: the 65684 names (3 local candidates 3185 / 2686 / 3020), what starts QuestBattle 3 in 65612, and the QB prompt actors. Every bound fact here is local.
- The checker pins the 34 ids instead of re-deriving them from v2, so it keeps working after v2 is regenerated.

After apply, run: `python -I -B -X utf8 data/original-client/quests/e27-blk-msq-missing/check_blk_msq_missing.py`
