# duty2x-c lane (2026-12-12): 2.x extreme/story trials and raid entry tiers

Patch: `duty2x-c.patch` (19 NEW files, none touch existing files; `git apply --check` from the repo root passes). `register.json` here is a copy of the data-folder one. Data folder: `data/original-client/duties/e27-2x-c/`.

## Files in the patch
- `cfc-{63,64,65,67,68,73,74,75,76,78,80,81,82,85}.json`: 14 trials. Party size / roles (ContentMemberType row), level, item level, time limit, quest links (unlock reward / objective / listed), boss name candidates (BNpcName id + verbatim TC text + same-text rows), bases with ModelChara / rank / helper flag, clear data (quest advance only), explicit OPEN list.
- `raid-entries.json`: 20 raid entries (CFC 92-111: Crystal Tower x3, Binding/Second/Final Coil, Second Coil Savage): registration facts, quest links, boss NAME candidates only (no boss bound).
- `register.json`, `build_e27_2x_c.py` (generator, reads local data only), `check_e27_2x_c.py` (checker, `--selftest`), `test_e27_2x_c.py`.
- Excluded on purpose (already defined elsewhere): CFC 6,8,11,15,16,27,32,57-61,72,77,79,84,830 (lanes duty-1/2/3), 1-4,56,66 (existing `cfc-N.json`).

## Switches
Inert: every file has `registered=false`, `enabled=false`, `clear.trigger="OPEN"`, `finalDeathBinding=null`; the checker fails if any changes. Nothing reads the folder. Not named so a `cfc-N.json` index loader must ignore the subfolder (unchecked).

## Results (trials)
| CFC | Duty (TC) | Name row | Base | Verdict |
|---|---|---|---|---|
| 63 極 伊弗利特 | 295 | 1185 伊弗利特 (also 9288) | 211 (MC 304 rank 2); 434, 2312 helpers | name corroborated (aggro + BossMod Ex4Ifrit + Sapphire) |
| 64 極 泰坦 | 296 | 1801 泰坦 (also 8350) | 248 (MC 306) | corroborated |
| 65 極 迦樓羅 | 297 | 1644 迦樓羅 (also 7893, 9287) | 245 (MC 303); 434/1573/1574 helpers | corroborated |
| 68 究極幻想 究極武器 | 348 | 2137 究極武器 | 2319 (MC 307) | corroborated |
| 74 死化奇美拉 | 368 | 2162 | 1699 (MC 197) | corroborated (aggro + Sapphire) |
| 75 海德拉 | 369 | 2161 | 1697 (MC 247) | corroborated |
| 76 吉爾伽美什 | 366 | 2665 (also 7573, 7577) | 2823 (MC 636); 2930 rank 0, 2931 helper | corroborated; Enkidu 2666 is an add |
| 78 極 拉姆 | 375 | 2832 (also 9281) | 2990 (MC 345); 2991 helper | corroborated |
| 67 極王莫古爾 | 364 | 2752 | 236 (MC 8) | final OPEN (Lodestone lists 8 bosses, role of 2752 not tied) |
| 73 極 利維坦 | 359 | 2550 (also 2505, 8486) | 2802/2804 identical MC 305 | HELD, same conflict as CFC 72 |
| 80 極 濕婆 | 378 | 2994 only from aggro list | none (legacy rows have name 0) | OPEN |
| 81 艾瑪姬娜杯 | 142 | 3046 杜彭, 3047 奧爾特羅斯 | none | OPEN (two bosses, order unknown) |
| 82 奧汀 | 394 | 887 only from aggro list | none | OPEN |
| 85 真 吉爾伽美什 | 396 | 2665, 3304 恩奇都 | none | OPEN |

Counts: 14 trials registered inert; boss name corroborated 8, name-only/OPEN 6; unique non-helper rank-2 base candidate 9 (8 corroborated + 67), ambiguous 1 (73); base none 4.
Quest clear sequence copied from quest projection (content-result todo 5010000 in the duty territory), MEASURED: 63 [66733 seq3, 66845 seq1, 67206 seq4], 64 [66732 seq3, 66845 seq1, 67206 seq4], 65 [66731 seq2, 66845 seq1, 67206 seq4], 68 [66844 seq2], 74/75 (ten 復甦的上古武器 quests, seq4 / seq12), 76 [66854 seq6], 78 [67066 seq3], 80 [65626 seq3], 81 [65740 seq4], 82 [65969 seq2], 85 [66038 seq4]. Unlock by quest reward (`rewards.instanceContentUnlock`): 67 (66948), 73 (66949). 66845 and 67206 list three duties each (not mapped to a single duty order beyond their INSTANCEDUNGEON#).
Raids: 20 entries, 4 unlock by quest reward (93 via 66695, 98 via 66849, 103 via 67095, 107 via 65579), 3 listed via Quest.InstanceContent (97, 101, 110), 92/102/111 reference-only quests (66034 etc.), 10 with no quest link (OPEN). 24-player Crystal Tower: 3 parties x 8 (sheet roles 1/2/3/2 per party, order INFERRED); coil entries 8 players 2/2/2/2. Boss names listed per entry from BossMod NameID / aggro list (verbatim TC text) as candidates only; final boss of each turn OPEN.

## Evidence labels
- MEASURED: CFC row (name, territory, instance row, item level, member type, level), ContentMemberType row, BNpcName text, BNpcBase -> ModelChara / rank (all re-read by the checker), quest links and todos in `data/story/{quests,msq}/quests/*.json`.
- INFERRED: role order tank/healer/melee/ranged, which actor is the final boss, "quest-objective means unlock", renumbered bases for TC 7.3 (Sapphire 3.3 legacy layout counts are legacy tier), Odin/Gilgamesh/Chimera/Hydra being "2.x" (selection = level-50 trial/raid CFC rows, patch number not read).
- OPEN: death -> clear trigger (all), native placement (0 known), arrival PopRange, chest / clear image / exit / return reward, win BGM row (InstanceContent not re-read), DawnContent/Duty Finder listing, ilvl gate behaviour, 67 which of the 8 Lodestone bosses ends the fight, 73 body 2802 vs 2804, 80/82/85/81 bases.
- Sources: evidence pack `tw_duty_catalog`, `boss_aggro_distances`, `bossmod_all_modules`, `sapphire_legacy_layouts`, `stats_lodestone_duty_boss_references_global` (references are unverified for TW runtime); `mappy_actor_observations` has no rows for these territories; no per-trial observation clusters were available, so placement stays OPEN.

## Ran
Python venv `-I -B -X utf8` with `E27_REPO=D:/Download/remake` against a scratch copy of the new files (outside the repo): checker 14 trials + 20 raid entries, 0 issues; `--selftest` 8/8 negative controls detected; unittest 3/3 OK. `git apply --check` OK. Not run: .NET, game, servers, run-suites, repo-wide check_enemy_names.py (it does not scan duties/), the in-repo (applied) path of the checker (repo root derived from its location, untested after apply).

## Shortest live measurements
1. At each trial's final death record the actor Name/Base/spawn id and the quest step change (start with 73, 67, 80).
2. Open Duty Finder in the TC client and note whether 63-65, 74-76, 78, 80-82, 85 and raids 93-110 list and gate on item level.
3. Nameplate text and clear image/sound/chest/exit/return reward for one corroborated trial (63).
