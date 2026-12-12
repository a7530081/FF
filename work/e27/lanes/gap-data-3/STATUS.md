# E27 lane gap-data-3: MISSING DATA, slice 3 of 6

Patch lane. Nothing in the main tree was changed. Everything is in `work/e27/lanes/gap-data-3/`:

- `gap-data-3.patch`: new files only, under `data/original-client/quests/e27-gap-data-3/`. These are 8 per-quest definitions, `register.json` and `check_gap_data_3.py`. `git apply --check work/e27/lanes/gap-data-3/gap-data-3.patch` from the repo root exits 0. sha256 `ad7600b9160c5b23105e1c0f49eb5677784043e4e4f239aee71c5148784796a3`.
- `register.json`: a copy of the register inside the patch, for the integrator. It is inert: `enabled: false` and `register: []`. `blocked[]` gives each quest's remaining open items and its live check.
- `build_gap_data_3.py`: the builder. `check_gap_data_3.py`: the checker source shipped in the patch. `stage/`: a mirror of the new files.

All eight quests stay closed. No quest becomes registrable from this lane. Every correction is INFERRED (static script, sheet and reference evidence). Nothing here was measured in the client.

## Selection

- Source: `work/codex/arr-base/quest-status.json`, 521 entries.
- Group rule: `status == "OPEN"` and the reason matches `/have no scene mapping|has no BNpcName|has no placement|is not in the placement files|not placed/`.
- This gives 75 entries, sorted by id. The slice is index % 6 == 2.
- The size matches the sibling lane gap-data-2, which also reports 75. gap-data-1 uses an equivalent regex.

Group, as index:id:
`0:65583 1:65588 2:65589 3:65610 4:65613 5:65624 6:65628 7:65645 8:65665 9:65680 10:65682 11:65684 12:65690 13:65697 14:65748 15:65751 16:65768 17:65798 18:65800 19:65801 20:65854 21:65855 22:65856 23:65884 24:65885 25:65887 26:65888 27:65889 28:65900 29:65904 30:65950 31:65959 32:65975 33:65991 34:65992 35:65993 36:65994 37:66005 38:66039 39:66047 40:66057 41:66060 42:66086 43:66098 44:66102 45:66103 46:66196 47:66211 48:66218 49:66260 50:66391 51:66412 52:66448 53:66519 54:66572 55:66585 56:66587 57:66601 58:66611 59:66613 60:66614 61:66617 62:66627 63:66629 64:66672 65:66718 66:66726 67:66751 68:66894 69:66992 70:66995 71:69398 72:69407 73:70058 74:70127`

The slice is 13 quests: 65589 65665 65748 65854 65888 65975 66039 66102 66391 66587 66627 66894 70127.

Covered elsewhere, because a per-quest definition already exists in a lane patch:

| quest | covered by |
|---|---|
| 65854 | `class-MRD/01-data-e27-class-MRD.patch` (65854.json), `job-WAR/job-WAR.patch` |
| 65975 | `class-LNC/02-class-lnc-data.patch` |
| 66102 | `class-PGL/class-pgl-data.patch`, `job-MNK/job-MNK.patch` |
| 66587 | `job-WAR/job-WAR.patch` |
| 66627 | `job-SMN/job-SMN-0001-quest-inventory.patch` |

65888 was handled here. class-THM's register lists it as blocked with `definitionFile: null`, and job-BLM lists it only under `prerequisitesOutsideChain`.

## Method

The missing scene mappings were found from static evidence only:

1. **Event chain.** Walk the `IsAcceptEvent` chain of `data/story/scenes/<q>.json` in order and give each accepting (seq, actor) pair the next OnScene number(s).
2. **Speaker keys.** Join the speaker key of each scene's text to the actor names (`TEXT_<quest>_<SPEAKER>_…`).
3. **Sapphire reference.** Where it exists, the Sapphire 3.3 `onTalk` (reference tier, not TC). It is at `work/world-evidence-pack/v2/research_completion/rewards_scripts/normalized/sapphire_quest_methods_all.jsonl`, line 3786 for 65665 and line 7165 for 66391.

The main finding is that the existing order-dp alignments were *shifted*, not only incomplete. The chain reproduces every speaker and join anchor exactly. For example, 65748 has 30 scenes, which equals the 27 accepting pairs plus the offer, the accepted scene and the reward continuation. So the wrong neighbour interactions were corrected as well, not just the missing actor added.

Kill names come from three sources:
- the TC Level row of each script `ENEMYn` define (MEASURED);
- the Sapphire legacy layout twin of the same instance id in `data/original-client/spawns/<T>.json` (reference tier);
- AkuTrack community observations within the Level row radius (`_TW_7_3_verified false`).

Name text is taken verbatim from the TC BNpcName sheet. Target placements missing in definitions-e25d were taken from TC Level rows (Type 8, Object = ENpc), which is MEASURED.

## Per-quest results

| quest | name | missing datum (codex reason) | result | label | key evidence |
|---|---|---|---|---|---|
| 65589 | 第四分隊的危機 | steps [2] no scene; [5] order-dp; kill base 3566 no BNpcName | partly resolved | INFERRED | seq 2: ACTOR2 阿麗亞娜 1009962 → scene 4 (speaker ALIANNE, completes), ACTOR3→5, ACTOR4 第四分隊隊員→6 (CRYSTALSOLDIER00053), ACTOR5→7, ACTOR1→8, ACTOR6→9. The old map 1009963→4 / 1009965→6 was shifted. seq 4 ambient talks 34–38 corrected (1009968→35, 1009969→36). seq 5: 39 confirmed. Kill base 3566 → BNpcName 3179 第六大隊魔導先鋒 at Level rows 5045957/5046029/5046030 (ENEMY3/6/7). AkuTrack ids 844216 (2.0 m), 37838524 (0.0 m) and 37838518 (0.0 m) all show nid 3179. No legacy twin exists. In territory 147 the same base is 3118 第七大隊魔導先鋒, so the binding rests on the instance rows. |
| 65665 | 牢獄之影 | steps [2] no scene (1000512); [1,5] order-dp | resolved | INFERRED | Rescues 1000512→4 (KIKOKUA), 1000513→7 (KIKOKUB), 1000514→10 (KIKOKUC), 1000515→13 (CONJURERA), 1000516→16 (CONJURERB). The old map was shifted by one and gave 負傷的魔道士 scene 16. 1000740 seq 2→18 (CONJURERC, does not count). This matches Sapphire line 3786, except that Sapphire gives Actor6→13, which is treated as a reference slip. seq 1→2 and seq 5→24 are confirmed by Sapphire. |
| 65748 | 月與影 | steps [4] no scene (1010611); [3] order-dp | resolved | INFERRED | Exact chain of 30 scenes: seq 2 → 4–7, seq 3 → 8–14 (佩利姆 1010607 → 8, PERIMUHAURIMU speaker), seq 4 → 15–21 (不可思議的農婦 1010611 → cutscene 15, jobnin30010), then 22 OBORO, 23 TSUBAME, 24 BYAKUBU, 26/27 OBORO reward, 28 BYAKUBU, 29 TSUBAME. The old maps 1010606→8 and 1010607→15 were wrong. Placements from Level: 1010603 → 5327236 (137), 1010607 → 5327240 (137), 1010611 → 5327272 (139), all MEASURED. |
| 65888 | 射向深淵的光 | steps [5] no scene (1002310); [2] order-dp | resolved | INFERRED | seq 5: 可可布奇 1002310 → scene 15, which is the yes_no_battle QUESTBATTLE0 = QB 42 with COCOBUKI speaking. Scene 14 ends 「…請到札爾神祠來…」. So seq 4 (可可比格) is 13+14 only. Then ACTOR6–9 → 16–19 (COCOBYGO/BANI/BEZI/BOHA) and EOBJECT0 2001757 → 20 (empty). seq 2: scholars → 2/4/6 (AKUMAA/B/C), with repeats 3/5/7; the old 1002307→5 was wrong. Scholar placements from Level rows 4009273/4009274/4009276 (145), MEASURED. This conflicts with `quest-battles/index.json`, which records the QB 42 entry as seq 4 / 可可比格 / scene 15; the integrator decides. |
| 66039 | 奪回娜夏孔雀石！ | kill base 187 no BNpcName | resolved | INFERRED | ENEMY0/1/2 = Level rows 3952090/3952281/3952286 (Type 9, base 187, MEASURED). Legacy twin on each: `spawns/140.json:26322/26351/26380` groupKey QST_SUBWIL_095, nid 901. AkuTrack shows nid 901 at 0.0 m and 0.5 m. Name: TC BNpcName 901 = 棱柱礦爬蟲, verbatim (the journal writes 稜). The same base also carries 鏽蝕礦爬蟲 in FATE 356 and nid 276/277 nearby, so the binding is per instance. |
| 66391 | 永遠的海雄旅團 | steps [3] no scene (朗德內爾, 烏・歐德・努恩); [2] order-dp | resolved | INFERRED | seq 3: 維斯凱特 → 51, 朗德內爾 → 53 (repeat 54), 烏・歐德・努恩 → 55/56, 布雷福洛克斯 → 57/58, 夏馬尼・洛馬尼 → 59/61. The speaker keys match the names, and this matches Sapphire line 7165. The old 1006318→53 / 1006319→54 were shifted. seq 2: 三大美味 2002598 → 27 (「吃光了<28>！」); the old 28 is an empty handler. 盛夏的舞者 seq 2 → 29. The Actor2/Actor3 order-dp entries were dropped, because Sapphire has no scenes for them. |
| 66894 | 逝於海中的生命 | steps [3] no scene (corpses); [1] order-dp | open | INFERRED / OPEN | seq 1 confirmed by the chain: ACTOR1 → 2 (+3 after the item), ACTOR0 → 4. seq 2: EOBJECT0 2003590 → 9; the old map gave it 5, the EVENTRANGE0 popup. seq 3: two actors share four empty handlers 12–15, so the numbering is either 12/13 or 12–13/14–15. headScene is left null and the candidates are recorded. |
| 70127 | 皇都伊修加爾德保衛戰 | QB 5063 no entry; steps [2] no scene; [1,3] order-dp | resolved | INFERRED | seq 1: 馬瑟蘭 1006454 → scene 2. Scene 2 has a level gate (< 50 → system talk) and yes_no_battle QUESTBATTLE0 = 5063; then cutscene 3 (bosdra00010). The battle territory is define TERRITORYTYPE0 = 1068 (MEASURED-static; the TerritoryType row is ec045 / r1fd). seq 2: the PC enters TERRITORYTYPE1 155 → scene 9 (cutscene gaiuse60150). seq 3 → 10–22 and finish → 23–31, an exact chain of 32 scenes with speaker anchors. QuestBattle row 5063 is not in the local QuestBattle sheet (OPEN). |

Evidence labels:
- **MEASURED**: TC sheet rows (Level, ENpcResident, EObjName, BNpcName, TerritoryType) and decoded script defines and scene bodies.
- **INFERRED**: scene-to-actor alignment (chain + speaker + Sapphire reference) and kill-name bindings (reference layout + community observation).
- **OPEN**: listed below and in each file's `e27.open`.

## What was run

All Python ran as `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`.

- Read-only exploration of quest-status.json, the definitions, the scene maps, `data/story/scenes`, the spawns, kill-bindings, enemy-bindings, the Sapphire jsonl, the AkuTrack gz (one pass) and the TC exd sheets via `tools/job_audit/local_excel.py`. Scratch scripts are in the session scratchpad, outside the repo.
- `build_gap_data_3.py` → stage, patch and register.
- `stage/.../check_gap_data_3.py --root D:/Download/remake --data-dir stage/...`: 8 definitions, 101 e27 interactions, 0 errors.
- A mutation test on a scratch copy produced 4 expected errors: wrong actor name, wrong scene speaker, wrong basis speaker, and a 稜/棱 name swap.
- `git apply --check work/e27/lanes/gap-data-3/gap-data-3.patch` exits 0. Only read-only git was used. No game, server, listener or installs.
- After applying, run: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-3/check_gap_data_3.py`.

## Open items and the shortest live measurement

| quest | open | shortest live check |
|---|---|---|
| 65589 | seq 3/4 event-enemy spawn and K2 counting (capability event-enemies) | seq 2: talk to 阿麗亞娜 1009962 (Level 5045511), see scene 4 and seq → 3. seq 4: nameplate of the enemy at Level 5045957 (expected 第六大隊魔導先鋒). |
| 65665 | which event action precedes each rescue (EVENT_ACTION_SEARCH=1 vs 26); QB at seq 4 | seq 2: talk to 1000512 and 1000515, see scenes 4 / 13 and UI8AL +1 each; note the cast-bar action. |
| 65748 | none beyond the live confirmation | seq 3: 1010607 → scene 8; seq 4: 1010611 (Level 5327272, territory 139) → cutscene jobnin30010, seq → 5. |
| 65888 | EObj 2001757 has no Level row and no EObjName; QB 42; disagreement with quest-battles/index.json entry | seq 4: hand-over to 可可比格 ends after scene 14 with no prompt; seq 5: 可可布奇 1002310 (Level 4009278) shows the QB 42 yes/no prompt. |
| 66039 | eobj-triggered spawn and UI8AH count of 2 (capabilities eobj-interact / event-enemies) | seq 1: interact with 2001368, read the spawned enemy's nameplate (expected 棱柱礦爬蟲). |
| 66391 | per-hero flags (Sapphire UI8BH/BL/CH/CL) are reference only | seq 3: talk to 朗德內爾 twice (expect 53 then 54); seq 2: 三大美味 → scene 27. |
| 66894 | corpse scene numbering 12/13 vs 12–13/14–15; event action 16 vs 17 | seq 3: send 12 / 13 for 1008684 / 1008685, check the client plays them and UI8AL reaches 2, seq → 255. |
| 70127 | QuestBattle 5063 row and content; seq 2 → 3 trigger (battle result or scene 9) | seq 1: talk to 馬瑟蘭, see the yes/no prompt (scene 2) and whether cutscene 3 plays before or after the move to 1068. |

Top open item: QuestBattle 5063 (70127). The local QuestBattle sheet has no row for it and the battle has no enemy data. Its entry is now known from static data: scene 2 and territory 1068.

## FINAL (2026-12-12)

Integration-ready output is in `FINAL/` (patch regenerated against HEAD 26eea7f6, register.json, HOOKS.md, READY.md). Read FINAL/READY.md first.
