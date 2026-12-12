# Lane class-THM (THM class quests Lv5-30) - STATUS

Date 2026-12-12. Patch lane: nothing in the main tree was edited; everything is in this folder.
Labels: MEASURED = read from a project data file (file) or an installed TC sheet row by `check_class_thm.py` in this session; INFERRED; OPEN.
Nothing was run in the game or a server; no client behaviour is claimed.

## Result in one paragraph
Zero of the seven THM class quests Lv5-30 (65883 迫近之危, 65884/65885 凋零之危, 65886 狂猛之危, 65887 圍困之危, 65888 射向深淵的光, 65889 膽小之人的勇氣) need only served capabilities, so the patch ships NO per-quest definition file (`servable: []`). It ships a register with the exact blockers (data rows, Level/EObj/NPC ids), a checker that derives those blockers from the data and fails when the register goes stale, and tests. Lv30 66609 (BLM job quest, Lv30) is not a THM class quest and is not covered.

## Files (all NEW; `git apply --check class-THM.patch` passes from the repo root)
- `data/original-client/quests/e27-class-THM/register.json` - served capability list (parsed from event_flow.py), per-quest status/blockers/kill spawn sources/exact blocker text, Codex verification.
- `data/original-client/quests/e27-class-THM/check_class_thm.py` - checker (read-only; `--root`, `--no-sheets`, `--json`).
- `data/original-client/quests/e27-class-THM/test_check_class_thm.py` - 8 unittest tests.
- `gen_register.py` (this folder, not in the patch): how register.json was generated from the data.
Switches: none. Nothing reads these files at runtime; they are inert until someone registers a definition file under `e27-class-THM/<questId>.json` (the checker then requires that quest to be derived servable).

## Blockers per quest (details with row ids are in register.json `exact`)
| quest | Lv | blockers (kind) |
|---|---|---|
| 65883 | 5 | EObj 2001468/2001469 click (eobj-interact); event enemy BNpcBase 12 @Level 4002289 = 盤旋兀鷲 1216 only as quest-layer group, no ambient spawn (event-enemies); 法法弗諾 1002027 only a Level row 2826866 (event-npc); hand-over 2000415; seq 2 order-dp |
| 65884 | 10 | seq 2 kill 水蜥 289 is servable alone (spawns/141.json ambient, 12 points, Lv10); seq 4 two event enemies BNpcBase 166/1238 (Level 4074126/4184413) with no BNpcName; EObj 2001511/2001498 裝甲運兵車, 2001759 unknown; hand-over 2000416/2000417; order-dp 1,3,5 |
| 65885 | 10 | same as 65884 with Level 4074136/4184412, EObj 2001512/2001499, 2001760 unknown; hand-over is the seq 255 report (2000418/2000419) |
| 65886 | 15 | emote (哭泣 x3 distinct merchants 1002300/1/2, ToDo qty 5 / counterMax 3); wait EObj 2001470 Level 4009272 (145); quest battle 40; order-dp 2,3. Unlocks 崩潰 156 |
| 65887 | 20 | investigate 3 corpses (1002322-24) with no scene map; EObj 2001472 (starts QB 41), 2001474; hand-over; QB 41 entry order-dp |
| 65888 | 25 | 3 scholars 1002307-09 with no placement; 2 hand-overs; QB 42; seq 5 no scene map, EObj 2001757 unknown |
| 65889 | 30 | 3-NPC hand-over (1004070/1004096/1004094, no placements); kill 茉門的傳教魔 1213 only as quest-layer group (Lv28); QB 43; seq 4/5 unmapped. Unlocks 魔法護盾 157 |

Closed capability switches (station-trial.json capabilitySwitch): eobj-interact OF_QUEST_EOBJ, quest-battle OF_QUEST_BATTLE, event-enemies OF_QUEST_EVENT_ENEMIES, emote OF_QUEST_EMOTE; hand-over needs OF_QUEST_ALLOW_HANDOVER (+ OF_QUEST_TRADE_MULTI for multi-NPC).

## New findings
- MEASURED (spawns/145.json separate.legacyQuest + Level rows): the open BNpcName for 65884/65885 seq 4 has a local candidate. Groups QST_CLSTHM100_001 / QST_CLSTHM101_001 hold the same instance ids as the Level rows (distance 0) and give BNpcName 1177 蜥蜴人破壞者 (sheet row 1177 = 蜥蜴人破壞者; rows 1214/1215/1220 carry the same text). The layer is Sapphire 3.3 = INFERRED; the Level rows themselves carry no BNpcName (MEASURED). Same technique as the 65883 binding.
- MEASURED: Emote sheet row 10 = 哭泣 (only local candidate for 65886 seq 2; emote id vs row id and the packet are OPEN).
- MEASURED: 65885's report trade items are 2000418/2000419, different from 65884's 2000416/2000417.
- MEASURED: 65889 kill 1213 has spawn data only in a Lv28 quest-layer group (spawns/140.json), not an ambient group.

## Codex verification (work/codex/arr-base/round2-fixes/jobs)
- starter.patch plan THM 65881: CHECKS OUT (issuer 雅雅凱 1002279, mentor 可可比格 1001709, receiver 可可布奇 1001708, scenes 0/3/4, hunts 262 [140,141], 632 [141], 318 [141], join 65880, follow 65882) against playable.json, class-THM-BLM.json, spawns and the BNpcName sheet.
- advance THM 65883-65886: prior quests, join mode, siblings, 65884 items, Level rows, 崩潰 156 agree. Corrections: (1) 65885 report goal has Items [] but the native report scene 11 is a trade of 2000418 + 2000419; (2) 65883 omits the seq 3 wait EObj 2001469 (Level 4002293); (3) 65886 'wait-at-location Action 11' and the cry action number have no source in the files I read (OPEN); (4) the BNpcName Codex leaves open for 65884/65885 has the candidate above.

## What I ran
- `check_class_thm.py --root D:/Download/remake`: "servable quests: none; errors: 0" with sheets (BNpcName, ENpcResident, Level, Emote read via tools/job_audit/local_excel.py, read-only).
- `unittest discover` on the applied patch (applied into a scratch dir with `git apply`, E27_ROOT pointing to the checkout): 8 tests OK.
- `git apply --check work/e27/lanes/class-THM/class-THM.patch`: OK.
Not run: .NET build/tests (no C# touched), any game/server, the writer's suites.
Caveat: the checker reads `SUPPORTED_CAPABILITIES` from the working-tree event_flow.py; when the writer adds a served capability the register's `servedCapabilities` check fails on purpose - regenerate with gen_register.py (re-derives blockers).

## Questions only a live session can answer
1. Does the client send an emote packet for 哭泣 (id 10?) with a target actor, and does the quest listener row with questUInt8A 2 react? (65886 seq 2)
2. Scene order for the order-dp steps (65883 seq 2; 65884 seq 1/3/5; 65886 seq 2/3) and EObj click carrier (select-only vs Talk 766).
3. Event enemy respawn/count rule: 65884/65885 ask 5 kills from 2 placements.
4. QB 40-43 entry and exit (spec covers only QB 37/18/15/29).
