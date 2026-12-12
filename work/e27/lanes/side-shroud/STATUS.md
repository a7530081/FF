# Lane side-shroud: 2.0 side quests in the Black Shroud regions and Gridania (Lv <= 50)

Date 2026-12-12. Patch lane. Only this folder was written in the main tree. No game, server or listener was started. No archive was rescanned. Read-only git only. Labels: MEASURED (file / sheet row) / INFERRED / OPEN.

## Deliverable

- `side-shroud.patch` (sha256 bf0f5d0682bdde135e8fd7c1947006d0e21237d85381aaea84a4b835918fcc50): 134 NEW files, all under `data/original-client/quests/e27-side-shroud/`. `git apply --check work/e27/lanes/side-shroud/side-shroud.patch` from the repo root: rc 0, writes nothing. Applying it in an empty scratch dir gave files identical to the generator output (modulo CR from local autocrlf).
  - `<questId>.json` x127: per-quest definition (schema `e27-side-quest/1`).
  - `register.json`: default-off list (schema `e27-side-register/1`). `quests` = 24 self-served quests, all `registerNow:false`. `blocked` = 102, each with its codes. `alreadyPlayable` = [65575].
  - `inventory.json`: selection rule, counts, hub grouping, blocker code counts, out-of-lane list (381 quests).
  - `overlaps.json`: snapshot of which other lane folders mention a quest id (a clue only).
  - `tools/`: `build_side_shroud.py` (generator), `check_side_shroud.py` (checker), `_sheets.py` (validated sheet reader), `scan_overlaps.py`.
- No hook, no shared list or existing source is touched. Nothing reads the folder: MEASURED loaders are `ClientQuests.cs:177` (playable.json only), `QuestHost`/`Program.cs:177` (playable.json path), `QuestTrial.cs:17` (`quests/trial`), `tests/Reimagined.Quests.Checks/Program.cs:773` (top-level numeric `*.json` only, `GetFiles(dir, "*.json")`); a grep of src, tests, work/original-client-run and tools found no recursive reader of `data/original-client/quests`. So merging changes no game behaviour.

## Switches

None. Every file is inert until an integrator copies entries from `register.json` into a playable-shaped list. All entries are `registerNow:false` with the gates G1..G4 in the file. The register is a capability screen, not a claim that a quest can be played.

## Selection (MEASURED rule, recomputed by the checker)

`data/story/quests-index.json` (local Quest sheet): expansion 新生艾奧傑亞, section 支線任務 (so not MSQ, not class/job, not festival, tribe, grand company or chronicle), issuer territory in 132, 133, 183 (格里達尼亞), 148, 152, 153, 154 (黑衣森林各區) or 204 (神勇隊司令室, issuer of 66544/66545), ClassJobLevel[0] <= 50. The one Lv60 quest of the genre (67818) is excluded by level.

| hub (issuer territory) | quests | self-served | self-served and chain ready (the total row counts 65575, already playable) |
|---|---|---|---|
| 格里達尼亞新街 (132, 183) | 17 | 7 | 7 |
| 格里達尼亞舊街 (133) | 11 | 5 | 4 |
| 神勇隊司令室 (204) | 2 | 0 | 0 |
| 黑衣森林中央林區 (148) | 21 | 2 | 2 |
| 黑衣森林東部林區 (152) | 14 | 2 | 1 |
| 黑衣森林南部林區 (153) | 24 | 2 | 0 |
| 黑衣森林北部林區 (154; includes the 9 黃道武器 quests) | 38 | 6 | 2 |
| total | 127 | 24 | 16 (15 + the already playable 65575) |

Genres: 支線任務：黑衣森林 117 (118 rows of the genre in these territories minus 67818 at Lv60), 黃道武器 9, 死者宮殿 1 (67206); 117 + 9 + 1 = 127.

## Result

| item | count |
|---|---|
| quests resolved into a definition file (name verbatim from the Quest sheet, rewards read from the sheet) | 127 |
| self-served (no blocker of its own), registered default-off | 24 |
| of these, every previous quest also served or playable (chainReady) | 15 |
| already in playable.json | 1 (65575) |
| blocked, with codes | 102 |
| kill targets: bound in kill-bindings | 0 of 95 |
| kill rows by spawn-dataset readiness (not bindings): spawn group in spawns/{132,133,148,152,153,154}.json plus a single candidate name 24, spawn group plus several candidate names 9, candidate name only 1, nothing 61 | 95 |

Blocker codes (a quest can carry several). B-KILL-UNBOUND is counted per enemy row (95 rows; 16 quests have only this blocker). Every other count is per quest. B-EOBJ 50 (EObj interaction, not a served capability), B-LOCATION 15 (area circle / event range steps), B-UNLOCK 12, B-EVENTITEM-DROP 10 (event item from a kill), B-RELIC-SYSTEM 9 (黃道武器 chain), B-LEVE 4, B-QUESTLOCK 4, B-INSTANCE 3, B-PLACEMENT 3 (ENpc 1010464, 1005879, 1005576 in no npcs/<T>.json), B-EMOTE-STEP 1, B-GC 1, B-EVENTITEM 1.

Rewards (MEASURED, direct read of the local Quest sheet; item names from Item): gil, ExpFactor, fixed items, optional items (with count and HQ flag), currency, tomestone, reputation, emote, action, system and instance unlocks. All four fields were cross-checked against the story data files with 0 mismatches. EXP amount per quest = floor(ExpFactor x ScaledQuestXP[L] x QuestExpModifier[L] / 100) with L = ClassJobLevel[0] (columns MEASURED in quest-exp.json, formula shape INFERRED, same as ClientQuests.cs:272). Sum over the 127 quests: 70383 gil, 218917 original EXP. The meaning of ItemRewardType (fixed vs choose-one) is OPEN; the raw value is stored.

## Evidence labels

- MEASURED: quest ids, names, levels, issuers, ToDo texts, targets, previous quests, locks, reward columns, scene methods (client-lua-static), ENpc placement membership in `data/original-client/npcs/*.json`, BNpcName names of candidates (all candidate names equal the BNpcName sheet; 0 mismatches).
- INFERRED: step kind of a ToDo (from target kind and text), hand-over = a scene with NpcTrade, the Zodiac dependence on relic items (genre based), EXP formula shape, class category 戰鬥精英 魔法導師 not restricted by `ClientQuests.CategoryJobs` (16 quests; the rules do not restrict an unknown name).
- OPEN: scene-to-step mapping (the scene mapper was not run, gate G1); who grants the event item of a hand-over quest and the trade-window counter (G3, wp-handover-eobj.md); placement of kill targets (G2); ItemRewardType meaning; whether quest-gated ENpc spawns fire (G4).

## Overlaps with other lanes (clues from a text scan, not ownership)

64 of the 127 ids are mentioned by another lane folder: open-chocobo (mentions 21), c5-sys-leves (35, the leve unlock quests), gap-unlock-1/2 (6), open-levequest, open-guildhest, open-retainer, open-dye, open-materia, c5-sys-achievements, duty2x-c, gap-order-*, gap-cap-*. Three quests also have a definition file in another lane's patch (MEASURED from the patch file lists): 66236 (gap-order-1), 67096 (gap-order-6), 66925 (gap-unlock-2). Mine mark all three blocked (B-UNLOCK / B-INSTANCE side effects), so no double registration. Merge at most one definition per quest. The per-quest `otherLaneMentions` lists them. The leve-unlock quests (65756, 65757, 65979, 65980) and the Gridania-region duty/chocobo/retainer unlock quests are blocked here by B-LEVE / B-UNLOCK / B-INSTANCE and belong to those lanes. `open-*` and `c5-sys-*` rules apply when they close.

## What was run

- `build_side_shroud.py --out-root <scratch>` (also reads data/original-client/spawns/{132,133,148,152,153,154}.json; sheets: Quest, Item, BNpcName, EXH sha256 and offset/type validated against the R10 schema by `_sheets.table`).
- `check_side_shroud.py --dir <folder> --regen --selftest`: 2719 static checks, 0 failed; regeneration byte-identical; 9 of 9 mutations caught (register now, blocked quest registered, blockers dropped, renamed quest, invented id, broken reward cross-check, unserved capability, default-on, wrong count).
- `scan_overlaps.py` once, to produce `overlaps.json` (the generator reads that file, so the build is deterministic).
- `git apply --check` in the repo root, and a scratch apply compared with `diff -r --strip-trailing-cr`.
- Not run: the .NET rules, the front, any client session. The lane checker was also run against the files applied in a scratch dir (static, --regen, --selftest: ALL PASS; the regen compare ignores CR). The copy in tools/ was not executed from the applied tree because it needs the repo root. Nothing here proves client behaviour.

## Shortest live measurements for the open items

1. G3: accept 65560 (強人所難) at 芙・密芭斯 in 格里達尼亞新街 and watch whether the client already holds 約恩娜的密函 (event item 2000079) and whether the NpcTrade window opens at 帕內爾. One quest answers the event-item seeding question for the 9 pure hand-over quests.
2. G1: play 65585 (衛士所等待的人, talk only) and 65537 (招募冒險者) to confirm the scene order mapping on the simplest chain.
3. G2: 16 quests are blocked only by the kill binding, and for 9 of them every enemy row has a spawn-dataset group (tier legacy_layout_candidate, from `data/original-client/spawns/<T>.json`) plus one candidate name. A spawn group is not placement evidence, so the rows stay open. Shortest check: take one (for example 65561 除鼠作業, 松鼠 in 黑衣森林中央林區) and see whether defeating the field 松鼠 credits the ToDo count in the client; if it does, the kill-binding builder can promote that tier for the other 8.

Top open item: the 95 kill-target rows have no kill-bindings entry (33 of them have a spawn-dataset group and candidate name, which is not placement evidence); this alone blocks 16 otherwise servable side quests. 50 quests need EObj interaction, which no served capability handles.
