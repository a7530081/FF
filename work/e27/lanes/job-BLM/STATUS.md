# Lane job-BLM: 黑魔道士 job quests Lv30-50 (2.0 line)

Result: inventory + closed per-quest definitions + checker. **Nothing is registerable**: 0 of 9 quests have every capability served by the front AND a reachable prerequisite chain. register.json is intentionally empty.

## Files
- `0001-job-BLM-quest-definitions-and-checker.patch` (new files only, `git apply --check` from repo root = OK, 11 files):
  - `data/original-client/quests/e27-job-BLM/{65889,66609,66610,66611,66612,66613,66614,66659,67214}.json` : each = the `definitions-e25d.json` plan() entry verbatim (playable.json shape) + an `e27` block (role, unlocks, unserved capabilities, coded blockers with evidence labels).
  - `data/original-client/quests/e27-job-BLM/register.json` : `register: []`, `alreadyInPlayableJson`, `conditional` (67214), `closed`, `prerequisitesOutsideChain`.
  - `tools/e27/check_job_blm.py` : static checker (see below).
- Switches: none. Files are inert; nothing reads the folder. Do not merge anything into playable.json/definitions.

## Inventory (MEASURED from class-THM-BLM.json, definitions-e25d.json, playable-blocked*.json; names verified against the installed TC BNpcName sheet by read-only `local_excel`)
Chain: 65888 (Lv25 THM, QB42) -> 65889 (Lv30 THM) -> **66609 job unlock** -> 66610 -> 66611 -> 66612 -> 66613 -> 66614 -> {66659 relic, 67214}. 66609 also needs 66049; 67214 also needs 65964; 66659 also needs 66241.

| id | TC name | Lv | issuer -> receiver | steps (types) | rewards incl. actions | unserved caps |
|---|---|---|---|---|---|---|
| 65889 | 膽小之人的勇氣 | 30 | 可可布奇(130) -> 可可布奇 | accept, deliver-item (情報書 to 蓋布哈德/福爾克琳德/巴斯伏・蓋瑟), talk x2, kill 茉門的傳教魔(BNpcName 1213, base 1239, terr 140), talk x2, **QB43**, report | 白銀咒杖; choose 棉絨外袍/改良型棉絨馬褲/棉絨手套/巨蟾蜍革長靴/亞拉戈銀幣; action 魔法護盾 157 | event-enemies, quest-battle |
| 66609 | 罪人的低語，命運的神諭 | 30 | 雅雅凱(130) -> 菈菈伊(131) | accept, kill (虛無裂痕 EObj 2002533, base 305 -> 2038 深空之魂 x3), interact-eobj 2002429, talk 雅雅凱, report | action 魔泉 158; 黑魔道士之證 (otherReward 16, soul crystal 4548); unlock images 60/10/94/1207 | eobj-interact, event-enemies |
| 66610 | 預言的時刻，獻祭的鮮血 | 35 | 菈菈伊 -> 菈菈伊 | accept, kill (EObj 2002534, base 21 -> 2039 深空頑鬼 x3, terr 146), interact-eobj 2002430, report | action 大暴雪 154 | eobj-interact, event-enemies |
| 66611 | 他鄉的知己，異族的友人 | 40 | 菈菈伊 -> 卡扎古・春(145) | 11 steps: talk 卡扎古・春 / 德佐爾・梅羅克 / 韃札, two kill+interact-eobj rounds (base 182 = 惡精靈 242, terr 140), report | action 冰寒 159 | eobj-interact, event-enemies |
| 66612 | 勸誘的迷霧，陰沉的門扉 | 45 | 卡扎古・春 -> 卡扎古・春 | accept, interact-eobj 長滿苔蘚的石碑 2002433 (terr 153), talk 韃札, talk 德佐爾・梅羅克, report; **QB73** reached outside any step | action 大雷電 153; trait 雷電精通 171 (system reward 171) | eobj-interact, quest-battle |
| 66613 | 求索的旅途，綢繆的出路 | 45 | 卡扎古・春 -> 卡扎古・春 | accept, interact-eobj x3 sites (贊拉克側翼陣/鳥人軍採伐所/武伽瑪羅武裝礦山), talk, kill 札爾神祠 (base 1935 x2, 1936 x3, **no BNpcName**), interact-eobj, report | none (黑魔道士裝束 item not in reward list) | eobj-interact, event-enemies |
| 66614 | 黑魔的引導，法師的真實 | 50 | 卡扎古・春 -> 卡扎古・春 | accept, talk 菈菈伊, enter-area 納爾神祠 (EObj 2002438), talk x3, **QB74** (boss 巴巴妥司 2100), report | 黑術長衣 3226, 黑巫裝備箱（品級90）20649; action 火光 162 | eobj-interact, quest-battle |
| 66659 | 復甦的上古武器（星塵杖） | 50 | 蓋羅爾特(154) -> 蓋羅爾特 | 19 steps incl. 6 duties (cfc 74,14,75,59,61,60), 7 deliver-item, kill 武伽瑪羅採石員/受施者/祭司 x8 | 星塵杖 2140 | eobj-interact, instance-duty |
| 67214 | 塵封的禁書，黑色的秘術 | 50 | 菈菈伊 -> 菈菈伊 | accept, talk (納爾神祠), talk (札爾神祠), report | gil 1090 | none (already in playable.json, tier A) |

Prerequisites outside the chain: 66049 青葉的思考 (Lv20, in playable tier B), 65964 希望的燈火 (Lv50, in playable tier B), 65888 (closed, QB42), **66241 傳說中的武器工匠: not typed anywhere in the project** (TC Quest sheet row exists; actors 1005021, 羅薇娜 1001304, 蓋羅爾特 1003075). The whole THM class chain below it (65886 QB40 -> 65887 QB41 -> 65888 QB42 -> 65889 QB43) is closed too (work/e26/plan/class-THM.md).

## Why closed (top blockers, all MEASURED from generator gates unless tagged)
1. Prerequisite chain: four consecutive quest battles (QB40-43) before 66609 can be offered; no quest-battle capability served (ClientQuests.cs:105 serves only guild-join, scene-zone-move, hand-over, cutscene).
2. eobj-interact and event-enemies unserved for 66609-66611, 66613 (Void-rift interact/kill/inscribe pattern, repeated 7 times).
3. order-dp scenes everywhere (no client measurement of which scene plays which interaction).
4. Enemy names: base 1935/1936 (66613) and the second kill row of 66611 (base 182) have no BNpcName; 66609/66610 pairings 305->2038, 21->2039 are INFERRED (text verified, pairing is legacy Garland/Sapphire). Left unbound.
5. QB43/73/74: entries unplaced (order-dp / no scene), behaviour REF-candidate only (questbattle-enemies.md).
6. 66659 needs duties and relic item state; 66241 is untyped.
7. Job unlock effect (ClassJobUnlock/soul crystal) is not served on this route; BLM actions are keyed to 66609/66612 in data/jobs/blackmage-v31.json:69,706,1347 and the interim lock rule (OF_QUEST_LOCK_INTERIM, per class-THM.md section 3) INFERRED treats them owned while the quest is unreachable. Not run.

## Checker (`tools/e27/check_job_blm.py [--root R] [--data DIR] [--names]`)
Verifies: every definition body equals definitions-e25d.json; name/level/unlock action match class-THM-BLM.json; unserved capabilities and the served set match ClientQuests.cs; every closed quest has labelled blockers; reachability (Reachable() model) agrees with register.json (a registered quest must be reachable and fully served; a reachable one must be registered); optional `--names` compares 11 kill BNpcName ids with the TC sheet.
Ran (against a staged copy in scratch, before the patch is applied): PASS, `registered: []`; names: 11 rows PASS. Negative test (66610 force-registered): 2 FAIL as intended. After the integrator applies the patch, rerun with no `--data`.

## Not run / cannot run
No .NET build, no suites, no game or server, no client. All client behaviour OPEN. Unmeasured: which scene each order-dp interaction plays; Void-rift EObj interaction/kill-count flow; QB43/73/74 entry and waves; 魔泉 etc. grant timing; whether the client shows the 黑魔道士 job change after 66609.

## Questions only a live session can answer
- Does 66609 completion deliver the job (soul crystal, job change prompt) without server support beyond the Quest sheet reward, and what does the client need (unlockParams 60/10/94/1207)?
- Scene-order measurements for 66609 steps 2-3, 66610 step 2, 66611 steps 2-8, 66612 steps 1-3, 66613 steps 1/3/4, 66614 steps 2-3 (QB74 entry).
- Real BNpcName shown for base 1935/1936 and 66611's second kill (compare 深空守衛 2041 / 深空巫師 2042 / 惡精靈 242 only as candidates).
