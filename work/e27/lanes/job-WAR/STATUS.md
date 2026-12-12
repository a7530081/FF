# Lane job-WAR: WAR 戰士 job quests Lv30-50 (+ upstream 斧術士 Lv20/25 prerequisites)

HEAD 8c857ec. Nothing in the main tree was touched; only this folder was written. Labels: MEASURED (file read), INFERRED, OPEN.

## Result
Patch `job-WAR.patch` (14 new files, `git apply --check` from repo root: OK). Everything is inert: definitions are closed proposals, `register.json` ships `enabled:false` and `playableAdds: []`.
**No chain quest can be registered today (MEASURED):** every one of the 11 needs a capability that `QuestCatalog.FrontServedCapabilities` (ClientQuests.cs:105 = cutscene, guild-join, hand-over, scene-zone-move) does not contain. The valid result for "needs only served capabilities" is therefore the empty set; the blockers are listed exactly instead.

## Files in the patch
- `data/original-client/quests/e27-job-WAR/<id>.json` x11: 65853, 65854, 65855, 66585, 66586, 66587, 66588, 66589, 66590, 66121, 66655. Same step shape as definitions-e25d.json plus an `e27JobWar` block (closed, capabilities needed/served/missing, `blockers[]` with label, quest-battle summaries, kill bindings, range-trigger rows, data-ready event enemies).
- `.../inventory.json`: id, TC name, level, issuer/receiver, steps/todos/NPCs/kills/EObj, rewards, caps, blocker kinds; external prerequisites 66049 and 66219/66220/66221 (already in playable.json, no file).
- `.../register.json`: `waitingForCapability` = event-enemies [65853 65855 66586 66587 66588 66589], quest-battle [65853 65854 65855 66585 66590], eobj-interact [65855 66121 66585 66655], instance-duty [66655].
- `tools/e27-job-war/check_job_war.py`: reads repo data only. Checks names/levels/previous vs class-MRD-WAR.json and definitions-e25d.json, reward actions vs progression/MRD.json questGated, served-capability list vs ClientQuests.cs, register consistency, no shadowing of playable.json, 66585 job-unlock reward. Switch: none (not wired anywhere). Negative test (tampered copy) fails as intended.
- Not in patch (lane folder): `build_lane.py` (regenerates the data from repo files, writes only to a given scratch stage dir), `job-WAR.patch`.

## Chain (MEASURED class-MRD-WAR.json, definitions-e25d.json)
| id | name | Lv | prev | issuer -> receiver | steps (types) | battle | reward |
|---|---|---|---|---|---|---|---|
| 65853 | 移動山脈庫加塔 | 20 | 65852 | 威爾恩茲恩 -> same | talk x7 incl. 內達爾德, 法爾修緹姆; kill 禿鷲 x4 via EObj interact | QB 26 | 業火戰斧 + choice |
| 65854 | 突破阻隔 | 25 | 65853 | same | talk, EObj, report | QB 27 | 雷暴戰斧 + choice |
| 65855 | 斬斷宿怨之日 | 30 | 65854 | 威爾恩茲恩; 西蓋爾德 (135) | 3 EObj searches (event enemy BNpcBase 9, no BNpcName), cargo EObj, QB entry via EObj 2001661 | QB 28 (庫加塔 ref. boss) | 白鋼刺柄雙刃斧 + choice, action 戰慄 (40) |
| 66585 | 責任與使命 (**job unlock**) | 30 | 65855 AND 66049 | 威爾恩茲恩 -> 居里斯・高吉 (137) | talk 索爾克維布 (137), investigate 神秘的魔人, QB, report | QB 66 | OtherReward 12 戰士之證, UNLOCK_IMAGE_CLASS 56, HOW_TO_JOB 94, UNLOCK_IMAGE_JOBCHANGE 1207 |
| 66586 | 破壁 | 35 | 66585 | 居里斯・高吉 | talk 烏・葛洛姆麗 / 烏・庫巴・提亞, kill 巨型沙蠕蟲 (event enemy), report | none | action 原初之魂 (49), systemReward 249 |
| 66587 | 原始熔岩 | 40 | 66586 | same | talk 葡萄酒港自警團團長, kill 草速龍 x5 + 興奮的鷂鷹 x3, 2 more talks | none | action 秘銀暴風 (16462) |
| 66588 | 英雄巡禮 | 45 | 66587 | same | 3 event enemies 無管角石 / 翡翠火焰蜥蜴 / 海奎特, then 紅螳螂 | none | none (ExpFactor 200) |
| 66589 | 較量 | 45 | 66588 | same | event enemy 博爾頓 (聖人淚) | none | action 鋼鐵旋風 (51) |
| 66590 | 頂級戰士 | 50 | 66589 | same | talk 自警團團長 x2, QB, report | QB 67 | 勇戰胸甲, 猛戰裝備箱（品級90）, action 戰嚎 (52) |
| 66121 | 傳說中的戰技 | 50 | 66590, 65964 | same | talks, investigate x2, 4 EObj relic pickups | none | gil 1479 |
| 66655 | 復甦的上古武器（勇悍斧） | 50 | 66590, 66241 | 蓋羅爾特 | 19 steps: EObj, hand-overs, 4 duties (cfc 74, 14, 75, 59 ...), kills | none | 勇悍斧 (relic weapon) |
Prerequisite 66049 青葉的思考 (Lv20, any of 66219/66220/66221 -> each needs 66216/66217/66218): already in playable.json (cutscene only); outside the WAR chain.

## Findings worth integrator attention
1. MEASURED: definitions-e25d.json drops `action`, `otherReward`, `unlockParams` from `rewards` for these quests; class-MRD-WAR.json carries them (戰慄 40, 原初之魂 49, 秘銀暴風 16462, 鋼鐵旋風 51, 戰嚎 52, 戰士之證). The lane files restore them (field list in `rewardFieldsRepairedFromClassJson`). Any catalog built from definitions-e25d.json loses these grants. All five agree with progression/MRD.json `questGated`.
2. MEASURED: no server code handles Quest.OtherReward / the job change from 66585 (grep of src and work/original-client-run for otherReward: no hit). Job unlock is a blocker independent of capabilities.
3. The client refuses quest-gated actions until a client-side quest-completed flag is set; the packet that sets it is UNKNOWN (progression/MRD.json clientGates note). Applies to all five granting quests.
4. Optional-reward choice window (65853, 65854, 65855): no capability exists. OPEN.
5. Enemy names: step kills carry TC BNpcName verbatim from kill-bindings-e25d.json; tiers are mostly T3 community pairing (INFERRED), 紅螳螂 is T1 (TC quest text). 65855's three search events have BNpcBase 9 with no BNpcName (name stays unbound; do not invent). Quest-battle enemy names (QB 26/27/28/66/67) are reference candidates only.
6. Quest battles 26/27/28/66/67: entry alignment is order-dp only, win/lose are 改編 proposals, no enemy-action source, time-limit unit INFERRED minutes.
7. EObj targets in 65853/65855/66121/66655 etc. have no placement in the definitions (evidence unknown); I did not search for them (OPEN, lane-sized follow-up).
8. 66588 and 66589 are `data-ready` (every data gate passes, only waiting for `event-enemies`), the closest to registrable once that capability is served and live-verified; 66586/66587 follow after their order-dp scene mapping is measured.

## Ran / not run
Ran: build_lane.py (stage in scratch), checker on the staged files: OK; negative test on a tampered copy: FAIL as expected; `git apply --check job-WAR.patch` from repo root: OK.
Not run: .NET build/tests, any game/server/listener, run-suites, live client. No claim about client behaviour. EXP amounts remain null (ParamGrow formula not recovered).

## Questions only a live session can answer
- Scene order for the order-dp steps (65855 seq 1/2/6, 66585 seq 1/2, 66586 seq 1, 66587 seq 1/3, 66590 seq 1/2, 66121 seq 2/3).
- Does 66585's reward scene play and how does the client switch to 戰士 (job-change flag packet)?
- What sets the quest-gated action flag for 戰慄 and the other four actions.
- Event-enemy spawn/despawn trigger for 66586-66589 range rows (serverEffect "none" in range-triggers.json).
