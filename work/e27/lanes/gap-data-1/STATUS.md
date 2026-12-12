# E27 patch lane gap-data-1: MISSING DATA, slice 1 of 6

## Deliverables (this folder only)

- `gap-data-1.patch`: new files only, under `data/original-client/quests/e27-gap-data-1/`:
  - `{65690,65885,65950,65994,66086,66218,66572,66726,69407}.json`: the `definitions-e25d.json` entry with the found data written in (kill `bnpcNameId`/`name`, added or corrected `interactions`, `questBattles`, `receiver` placement) and an `e27` block: `resolved[]` (each with evidence labels), `corrections[]` (before/after against e25d), `remainingGates`, `open`, `missingCapabilities`, `liveCheck`, `status` (`held`, or `superseded` for 66572), `registrable: false`.
  - `register.json`: integrator merge list. `register: []` (none of these quests can be registered: each still needs a capability the front does not serve), `held[]` x9, `covered[]` x4, and the selection rule.
  - `check_gap_data_1.py`: checks every resolved item against the installed TC sheets (see "Checker").
- `build_gap_data_1.py`: regenerates `stage/` and the patch from the e25d definitions, the Level sheet and the decoded scripts.
- `check_gap_data_1.py`: lane copy of the checker. Run the staged copy, or pass `--dir`.
- `register.json`: copy of the register.
- `stage/`: what the patch creates.

## Selection

Source: `work/codex/arr-base/quest-status.json` (521 entries). The MISSING DATA group is `status != 等實機` with a reason that matches `/no scene mapping|no BNpcName|not placed|spawn group|placement|without/i`. That gives 75 entries. Sorted by id, index % 6 == 0 gives 13 quests. The regex is my reading of the group. Other gap-data lanes may draw the line differently.

Covered by other lanes, which already ship a per-quest definition file. Not redone here:
65583 (`class-LNC/02-class-lnc-data.patch`), 65628 (`class-CNJ/class-CNJ.patch`), 65800 (`job-PLD/job-PLD.patch`), 66614 (`job-BLM/0001-...patch`).
Other lanes only list blockers for 65885 (class-THM), 65950 and 66218 (msq-a notRegistered), 65994 (class-ACN), and 66726 and 69407 (msq-c). They have no definition file for these quests, so this lane handles them.

## Per-quest result

Front-served capabilities are {cutscene, guild-join, hand-over, scene-zone-move} (MEASURED: HEAD `work/original-client-run/event_flow.py:370`). Every quest stays closed. "Resolved" means the missing datum named in the Codex reason now has a source.

| Quest | Missing datum (Codex) | Found | Label | Still closed by |
|---|---|---|---|---|
| 65690 黑市商人之死 (ROG 30) | BNpcName for bases 3570/3569/3571 | 3570 and 3569 → 3153 斷罪黨的甲板員; 3571 → 3154 斷罪黨的船醫. The kill list is rebuilt to the 5 listener rows (Level 5110345/346/348/349/352); e25d had duplicates and lacked 5110346/5110349 | INFERRED (MEASURED listener + Level rows + BNpcName text; AkuTrack obs 39936804/39936805/30661900/39936803 at the exact Level positions; 5110346 unobserved, base pairing only) | eobj-interact, event-enemies; steps 2 and 4 order-dp; kill-count rule |
| 65885 凋零之危 (THM 10) | BNpcName for bases 166/1238 | both → 1177 蜥蜴人破壞者 | INFERRED (Sapphire QST_CLSTHM101_001 at the same instance ids, as class-THM found, plus AkuTrack 14705873 at the exact position of Level 4074136 and 8326866 within 0.03 m of 4184412) | eobj-interact, event-enemies; step 5 order-dp; ToDo 3 qty 5 rule |
| 65950 烈火中的勝利號 (MSQ 14) | step 3 scene | 吉姆托塔 (listener 3, seq 3) → scene 5, an empty handler; completes ToDo 2 (location 3766655 = his Level row) | INFERRED alignment (MEASURED listeners L0..L6 map exactly onto scenes 1..8 with one battle-prompt pair; scene 7 anchored by speaker) | eobj-interact, quest-battle (QB24); what the empty scene shows is OPEN |
| 65994 淒慘的臨檢戰術 (ACN 15) | BNpcName for bases 317/318 | both → 1107 賊眉鼠眼的無賴 | INFERRED (Sapphire QST_ClsAcn150 + AkuTrack 2445340/17269002 at the exact Level positions 4261265/4261272) | eobj-interact, event-enemies, quest-battle; QB51 entry order-dp; steps 1 and 3 order-dp; K2 |
| 66086 大霸王樹下 (MSQ 4) | step 1 scene | 穿袍子的少女 1003996 (listener 0) → scene 2, which holds the QB37 prompt. e25d gave scene 2 to EObj 2001853, which now has scene 3 (empty, order-dp). Also added QB37 to `questBattles` (e25d list was empty) | INFERRED, confidence join (MEASURED: scene 2 talk shows the name "(-穿袍子的少女-)", ENpcResident 1003996 = 穿袍子的少女, ToDo 0 location 3970361 = her Level row) | quest-battle (QB37) |
| 66218 前行之路（不滅隊） (GC 20) | step 2 scene | 飛空艇乘務員 1004887 (listener 4) → scene 5, which holds the QB47 prompt. QB47 removed from 不滅隊軍官 scene 4 (seq 1) and from 黑渦團軍官 scene 12 (seq 2): e25d put the battle on the wrong NPCs | INFERRED, order-exact (MEASURED: listeners 0-3 ↔ scenes 1-4 and 8-11 ↔ 9-12 by speaker, so 4-7 fill 5-8 exactly; ToDo 1 location 4126792 = 1004887's Level row) | quest-battle (QB47) |
| 66572 賢者行軍行動 (Lv49, mount) | issuer and receiver placement | Issuer: none exists. The Quest row has IssuerStart 1034221, IssuerLocation 0, JournalGenre 0, and ENpcResident 1034221 has an empty name. The ToDo text reads 本任務已經過調整 建議放棄本任務. Same-name row 70057 has the same previous quest 66058 and a placed issuer (1006690, Level 4259225). Receiver 1006578 is placed at Level 4265821, territory 140 | MEASURED issuer facts; INFERRED "superseded by 70057"; receiver INFERRED (only Level row of 1006578) | status `superseded`; not an MSQ/class row; the playable quest is 70057 (not in this slice) |
| 66726 大逆不道 (MSQ 50) | step 5 scene | 咕波洛・叩普 1008277 (listener 31, the only ENpc of seq 5) → scene 20, the "put your hand on 結界邊緣" line. ToDo 4 location 4491865 = its Level row | INFERRED by content, kept at order-dp (5 listeners for 8 scenes between anchors 17 and 26, so the count does not fix it) | eobj-interact, event-enemies, instance-duty; steps 1, 5 and 6 order-dp; K2 |
| 69407 另一類軍裝 (Lv45) | BNpcName for base 55 | 55 → 1809 第五大隊劍鬥士 | INFERRED (MEASURED: quest text SEQ_01 SeString lists BNpcName 1813/1812/1811 → 軍裝, then 1809/1810 → 頭盔; listener 61 is 1810, so the unnamed listener 55 is 1809; corroborated by AkuTrack pair 55↔1809 (108 obs in 156) and Sapphire ambient 156.ambient.1809.55) | eobj-interact (e25d capability list); item-drop rule is server policy |

Result: all 9 missing data now have a source (9 resolved, 0 still open in this group). None is registrable: each needs at least one unserved capability, and 6 keep scene-order gates.

## Corrections to existing data (for the integrator)

- `definitions-e25d.json` 65690 seq 1 kills: [(3570,5110345)x2, (3569,5110348)x2, (3571,5110352)] should be the five listener rows 5110345, 5110346, 5110348, 5110349 and 5110352.
- `scenes/66086.json`: the QB37 prompt (scene 2) belongs to ENpc 1003996, not EObj 2001853.
- `scenes/66218.json`: the QB47 prompt scenes are 5 (listener 4, 1004887) and 13 (listener 12, range Level 4126799), not 4+5 (1004883) or 12+13 (1004885). As it stands, the e25d map would start the battle from the wrong NPC.
- `scenes/65950.json`: listener 3 (1002237, seq 3) owns scene 5. It is not unused.
- `scenes/66726.json`: scene 9 was given to 1008276 at seq 3, but its text is the arrival line ("已經到了咕波"), so the seq 3/4 escort layout is unreliable (OPEN). Seq 5 is fixed above.

## Checker

Run (read-only):
```
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 data/original-client/quests/e27-gap-data-1/check_gap_data_1.py [--observations]
```
It reads the Level, ENpcResident and BNpcName sheets (`tools/job_audit/local_excel.py`, unnamed columns), the Quest sheet (`tools/story/_msq_schema.py` with `state/test-work/story-schemas/04c6c083...Quest.yml`, the schema that `work/lane-jobquests/build_jobquests.py` uses; the tracked Quest.yml copies do not match the 1525-column EXH), the per-quest text sheets (`tools/store/exdio.py`), `data/story/scenes/<q>.json`, and with `--observations` the AkuTrack rows.

## What I ran

- `build_gap_data_1.py`: slice [65583, 65628, 65690, 65800, 65885, 65950, 65994, 66086, 66218, 66572, 66614, 66726, 69407]; covered 4; written 9.
- Staged checker: `checked 16 items in 9 records` OK. With `--observations`: `+ 8 observations` OK.
- Negative test (scratch copy, mutated name / listener index / text refs / superseding id): 5 FAIL lines, exit 1.
- `git apply --check work/e27/lanes/gap-data-1/gap-data-1.patch` from the repo root: OK, 11 new files, nothing written.
- Scratch experiments ran outside the repo (session scratchpad). No game, server, listener, install or git write.

## OPEN, with the shortest live measurement

1. 66086 step 1: talk to 穿袍子的少女 at Level 3970361 (territory 141). Watch: scene 2 plays and the QB37 prompt appears; the quest sequence before and after the prompt.
2. 66218 step 2: talk to 飛空艇乘務員 at 地平 (Level 4126792). Watch: scene 5 and the QB47 prompt; whether entering range 4126799 alone also prompts (scene 13).
3. 65950 step 3: after QB24, talk to 吉姆托塔. Watch: the event-start scene number (expected 5, empty) and the next sequence (expected 4).
4. 66726 step 5: talk to 咕波洛・叩普 at Level 4491865. Watch: the scene number (expected 20).
5. 65690 step 1: at range Level 5110339 (撒拉奧斯的遺骸), count the spawned enemies and read their nameplates (斷罪黨的甲板員 x4, 斷罪黨的船醫 x1 expected). Watch whether the step needs all five kills.
6. 65994 step 2 and 65885 step 4: read the nameplates (賊眉鼠眼的無賴; 蜥蜴人破壞者) and the counter rule.
7. 69407 step 1: kill a 第五大隊劍鬥士 in 156 and check that ToDo 1 rises.

## FINAL (2026-12-12)

Integration-ready output is in `FINAL/` (patch regenerated against HEAD 26eea7f6, register.json, HOOKS.md, READY.md). Read FINAL/READY.md first.
