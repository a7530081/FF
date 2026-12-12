# ARC 弓術士 class quests Lv1-15 (plan, data-only; nothing here was run in the client or server)

Labels: MEASURED (file:line / file) = read from a local data file; INFERRED; OPEN. No client behaviour is claimed from code or data. Names are verbatim TC text from `data/original-client/quests/class-ARC-BRD.json` ("class file") and `playable.json` ("PJ").

## 1. Chain (class file `order`, level <= 15) and playable status

Territories (todo text / sheet): 132 格里達尼亞新街 (guild), 148 中央林區, 152 東部林區, 154 北部林區. Every quest: ExpFactor 400, gil 0 unless noted (class file `rewards`). ExpAmount not recovered (class file `expAmountNote`).

| id | TC name | Lv | issuer -> receiver (132) | prerequisite (class file `requirements`) | PJ? tier / caps |
|---|---|---|---|---|---|
| 65717 | 如何加入弓術士行會 | 1 | 艾塞麗娜(1000197, 201.3,-0.0,43.9) -> same | none (class-join dialogue, ClassJobUnlock 5) | YES A / guild-join |
| 65557 | 百步穿楊的弓術士 (start-class variant) | 1 | 艾塞麗娜 -> 呂西安娜(1000200, 209.6,1.0,35.0) | none, StartClassJobId 5 | YES B / scene-zone-move |
| 65667 | 百步穿楊的弓術士 (join variant, alias of 65557) | 1 | 艾塞麗娜 -> 呂西安娜 | 65717 | YES B / scene-zone-move |
| 65755 | 緊繃的弓弦 | 1 | 呂西安娜 -> 呂西安娜 | 65667 (alias 65557, PJ `aliases`) | YES A / none |
| 65582 | 雙眼與單弓 | 5 | 呂西安娜 -> 呂西安娜 | ANY of 65557, 65755 | NO |
| 65603 | 蕾伊・阿里亞珀的弓術訓練 (start variant) | 10 | 呂西安娜 -> 呂西安娜 | ALL of 65582, 65557 | NO |
| 65670 | 蕾伊・阿里亞珀的弓術訓練 (join variant) | 10 | same | ALL of 65582, 65667 | NO |
| 65604 | 西爾瓦爾的弓術訓練 | 15 | 呂西安娜 -> 呂西安娜 | ANY of 65603, 65670 | NO |

(PJ = `data/original-client/quests/playable.json`, 187 quests; ARC members are exactly 65717, 65557, 65667, 65755: MEASURED by listing ids.) The next quest 65606 射向黑暗之箭 is Lv20, outside this scope.

## 2. Per-quest detail

### 65717 如何加入弓術士行會 (Lv1)
- Single `guild-join-dialogue` step with 艾塞麗娜. Scene 0 return is `{"result": 7}` = Lua call index of the YesNo, not the wire value (guild-join-results.json note; event_flow.py:78 `GUILD_JOIN_RESULT = 1`).
- STALE: `playable-batch2-blocked.json` still lists 65717 as blocked "GUILD_JOIN_RESULT is the constant 7 (THM)"; event_flow.py:78-106 now answers 1 for every class and PJ lists it tier A. The blocked file is an older snapshot (INFERRED; not regenerated).
- Rewards: none. Live evidence: none (OPEN).

### 65557 百步穿楊的弓術士 (Lv1, start variant) / 65667 (join variant)
- Steps: accept(艾塞麗娜) -> talk 「和呂西安娜對話」 -> kill -> report 「和弓術士行會的呂西安娜對話」 (seq 255). 65667 has no kill step in PJ (structure dispatch; class file lists only accept + report), reward 風化短弓 x1 (itemId 1889, = ARC starter weapon).
- 65557 kill step (seq 2), 3 todos, kills 3 each (todo text `使用弓術討伐…`):
  | todo | BNpcName id (PJ `kills`) | name | qty | spawn availability in our dataset (`data/original-client/spawns/<terr>.json`, tier legacy_layout_candidate, MEASURED by counting `ambient` groups) |
  |---|---|---|---|---|
  | 1 | 37 | 松鼠 | 3 | 148: 26 spawns Lv1-2; 154: 32 Lv1-2 |
  | 2 | 49 | 花甲蟲 | 3 | 134: 27, 135: 50, 140: 31, 148: 41 (Lv1-4), 154: 45 |
  | 3 | 47 | 叢林魔菇 | 3 | 148: 35 Lv3-4; none in 154 |
  Name evidence: 37 and 49 only "pack-reference candidate" + legacy layout group (class file `bnpcNameLabel: unknown`, `killTargetsBound: false`); 47 is INFERRED (ConditionType 1 value read as BNpcName id). Rule check: AGENTS.md requires BNpcName bound with placement evidence; these 3 rest on Sapphire legacy layout (OPEN: not client-layout evidence).
- Rewards 65557: 紅燜皮皮拉魚 x5 (itemId 4657), systemReward QuestRewardOther 21 (name unresolved); unlockParams HOW_TO_CLASS_CHANGE 10, UNLOCK_IMAGE_MONSTER_NOTE 32, HOW_TO_MONSTER_NOTE 45 (tutorial prompts). No action unlock (class file jobQuest.unlockActions empty).
- Caps: scene-zone-move (batch2-blocked said "seq 1 scene 1 fade-out without fade-in (zone move, M3 unmeasured)" for 65557 seq 1 and 65667 seq 255: MEASURED text; later served by front per FrontServedCapabilities).
- Live evidence: none found in docs/original-client-play.md (grep for 65557/65755/65717/65667 returns no ARC quest-run record). work/e26/live/intro.md sec.4 (line ~100) is an optional TEST PLAN for creating an ARC at 格里達尼亞, not a result. work/e26/specs/wp-level-bridge.md:55,66 gives an OFFLINE simulation (script, not client): ARC chain with the same three targets as LNC, Lv4 reached at kill 7/3/3 (lowest/highest/mean spawn) and Lv6-8 after quest 2 -> MEASURED-static only.

### 65755 緊繃的弓弦 (Lv1)
- accept(呂西安娜) -> kill (same 3 targets x3, todo idx 0-2: 松鼠 37, 花甲蟲 49, 叢林魔菇 47) -> report. Reward gil 115. Journal text: 「裝備上已獲得的弓，去和呂西安娜談談」.
- Caps none (tier A). Same BNpcName evidence gap as 65557. Live evidence: none.

### 65582 雙眼與單弓 (Lv5)  -- NOT in PJ
- Steps: accept(呂西安娜) -> seq1 interact-eobj 「使用強力射擊破壞弓術用的靶子」 x6 (todo UI8AL max 6, 格里達尼亞新街; EObj ids 2000925-2000931, 2000934 = 8 candidates, name 弓術用的靶子) -> seq2 talk 「向呂西安娜報告」 -> seq3 kill 奧猴(BNpcName 5) x8 and 小食腐獸(32) x8 in 154 北部林區 -> seq255 report (cutscene scene 10).
- Spawns (154): 奧猴 50 spawns Lv5-9; 小食腐獸 28 spawns Lv6-8 (MEASURED counts). Both names INFERRED from ConditionType 1.
- Reward: 楓木短弓 (1891) + choice of 訂製束腰衣 / 鞣革眼罩 / 鞣革半指護手 / 紅銅衝鋒項環 / 亞拉戈錫幣 (class file `optionalItems`).
- Blockers (class file `completeness.missing`): scene dispatch incomplete (client scripts do not say which scene plays per interaction; the 8 EObjs map to candidateHeadScene pairs 1/2, 11/12 ... 19/20 in coverage-arr.json), EObj actors have no Level-sheet position (`placementLabel: unknown`; todo areaLevelRows give only a 304 m radius circle per EObj group), interact-eobj not in PJ selection (`selection.excludes`), and doc 3366: "ARC 65582 order-dp" = first blocker is order-dp scene mapping (docs/original-client-play.md:3366, 3377 lists 65582 among first quests to measure live in work/e25c/live-scene-list.md).
- Live evidence: none. Needs `eobj-interact` capability (not in FrontServedCapabilities, ClientQuests.cs:101: guild-join, scene-zone-move, hand-over, cutscene).

### 65603 / 65670 蕾伊・阿里亞珀的弓術訓練 (Lv10)  -- NOT in PJ
- Steps: accept(呂西安娜) -> talk 蕾伊・阿里亞珀 (1000199, 132, 211.2,0.0,28.6) -> interact-eobj 「使用強力射擊破壞中央林區的弓術用的靶子」 x6 in 148 (EObj 2000936-2000940, 2001171, 2001173, 2001174; 65670 uses 2000955-2000959, 2001175, 2001177, 2001178) -> talk 蕾伊 -> kill 樹生蛞蝓(39) x8 + 兀鷲(12) x8 in 152 東部林區 -> talk 蕾伊 -> report 呂西安娜. Journal: 「…使用「強力射擊」破壞掉設定在中央林區的6個…」
- Spawns (152): 樹生蛞蝓 18 spawns Lv10-12; 兀鷲 16 spawns Lv11-13. Names INFERRED.
- Reward: 白羽楓木短弓 (1893) + choice 鞣革皮甲 / 青銅角盔 / 草布弓術手套 / 硬革戰靴(65670: 3772) ... (class file). unlockParams: UNLOCK_IMAGE_CLASS_CANGE 22, UNLOCK_CHECK_CLASS_START 6, HOW_TO_GEAR_SET 38, UNLOCK_IMAGE_GEAR_SET 29.
- Blockers: scenes [1, 26, 29] mapped by more than one step (ambiguous), dispatch incomplete, EObj/other actors without Level position, interact-eobj. The 65603/65670 pair differs only in prerequisites (65557 vs 65667) and EObj ids.
- Live evidence: none.

### 65604 西爾瓦爾的弓術訓練 (Lv15)  -- NOT in PJ
- Steps: accept -> talk 西爾瓦爾 (1000204, 132, 226.3,2.0,29.1) -> interact-eobj 「使用強力射擊破壞東部林區的弓術用的靶子」 x6 in 152 (EObj 2000941-2000946 + 2001179, 2001180) -> talk 西爾瓦爾 -> wait-at-location 「在北部林區的指定地點」 (154, EObj 指定地點 2000962) -> talk 西爾瓦爾 -> QUEST BATTLE -> report (scene 31, reward scene with `learn` ACTION_KIND_NORMAL = skill taught, INFERRED to be 後躍射擊).
- Quest battle: QuestBattle id 6 ("QUESTBATTLE0"), territory 228, entry scene [28]; layout rows INIT_POP_01..12 + camp rows (BNpcBase 1426/1427/1451/1453/1454, positions from pack, label pack-reference), INIT_P_POP_MIRAUDONT 1454 at (354.4,-6.8,43.6), POP_RANGE_MIRAUDONT_MOVE; enemy action candidate DEF_ACTION_WATERA = 中水花 (actionId 1016) with owner/schedule/probability UNKNOWN (class file questBattles). Territory 228 name was not looked up here (OPEN). docs/original-client-play.md:3018 lists 65604 as the first quest battle on the ARC chain; no TC client enemy layout exists (only Sapphire legacy layout, AkuTrack agrees); battle behaviour never complete (`battleBehaviourComplete` never true).
- Reward: 梣木短弓 (1895) + choices 棉布短袖罩衣 / 狩獵帽 / 硬革半指護手 / 硬革尖頭靴 ...; skill: 後躍射擊 (112, Lv15, `unlockLink 65604`, ARC.json progression `actions`).
- Blockers: interact-eobj + wait-at-location (not served), quest battle (tier D / M4 QuestBattleRun capability, wp-quest-battle spec), enemy names/behaviour, scene-map gaps. OF_QUEST_LOCK_INTERIM (Program.cs:207-212, evidence/jobs/quest-lock-interim.json) does not list 65604 (MEASURED by search: no hit for 65604/65582/65603), because no implemented ARC action is gated behind it.
- Live evidence: none.

## 3. Quest-gated skills in Lv1-15 (from `data/original-client/progression/ARC.json` `actions`)
Only one: 後躍射擊 (112, Lv15, recast 30 s, range 15) via 65604. Everything else is level-only: 強力射擊 97 L1, 直線射擊 98 L2, 猛者強擊 101 L4, 毒咬箭 100 L6, 傷腿 7554 L6 (role), 內丹 7541 L8 (role), 傷足 7553 L10 (role), 失血箭 110 L12 (2 charges). Trait 17 強力射擊效果提高 at L2 (value 0 in sheet extract). Later quest gates (not in scope): 風蝕箭 113 L30 (65612), BRD songs 66621-66626.

## 4. Auto rotation at Lv1-15: server vs original

Active planner: spec rotations `data/jobs/spec-rotations/arc.json` via `src/Reimagined.Combat/SpecRotation.cs`, default on (OF_SPEC_ROTATION; docs/original-client-play.md:2609-2620), derived from `derived-rotations.json` ARC.L1..L15. Fallback: `RoleRotation.PlanDamageLoop` (outline-v1, `data/jobs/curated/arc.kit.json` autoRotation). Kit levelBindings (MEASURED, arc.kit.json): 97, 98, 100, 106, 110, 113, 7541 (as ranged.second_wind), 36974; `arc.raging_strikes` is "tactical" in curated/arc.json.

| Lv | server (spec-rotations/arc.json) | original grants | match |
|---|---|---|---|
| 1 | st: 強力射擊 | 強力射擊 | yes |
| 2-3 | st: 直線射擊 if proc:hawkseye else 強力射擊; solo: 強力射擊 | +直線射擊 (proc only; cost type 102) | yes |
| 4-5 | + ogcd 猛者強擊 (when: []) | +猛者強擊 | yes, but see M1 |
| 6-9 | st: 毒咬箭 if DoT absent, proc, filler; solo: 強力射擊 only (L6-9) | +毒咬箭, 傷腿 | see M2, M3 |
| 8-9 | same | +內丹 (kit: use at self hp<50%) | yes |
| 10-11 | solo list includes 毒咬箭 again | +傷足 | see M2, M3 |
| 12-14 | + ogcd 失血箭 (solo: only 失血箭, no 猛者強擊, no DoT) | +失血箭 (2 charges, rec 15 s) | see M2 |
| 15 | same as 12 | +後躍射擊 | M4 |

Mismatches / open points:
- M1 猛者強擊: spec ogcd has `when: []` (fires on cooldown against any target); `data/jobs/rotations/arc.json` ARC.b1.burst.1 (sourced S2/S3) holds it for target.ttk >= 20 s. MEASURED difference; which one the planner follows at runtime is not checked (no code run).
- M2 毒咬箭 gate: rotations/arc.json b2 requires `target.ttk>=15s` (derived breakeven, 100+15n>160); spec st entry has only `status.target absent` (no ttk), and `solo` lists are inconsistent across brackets (no DoT at L6-9, DoT at L10-11, none at L12-14: derived oracle output, `basis: null`). Possible wasted DoTs on short fights or missing DoT on solo mobs; not verified in play.
- M3 傷腿 (7554, L6) / 傷足 (7553, L10): role actions "tactical, kept for a later engine slice" (curated/arc.json); not cast. 內丹 is cast (OK). These are utility; original auto rotation would not need them, flag as intentional non-use.
- M4 後躍射擊 (112, L15): not implemented in the engine ("not in the draft pool", curated/arc.json) and therefore never used; the quest gate 65604 is not enforced anywhere. Utility only; decide whether to list it as owned-but-unused.
- M5 trait 強力射擊效果提高 (id 17, L2): curated arc.kit.json `traits` list only 18 (L20) and 20 (L40). Whether 17 changes potency and is applied via level-bound potency is OPEN.
- M6 鷹眼 (HawksEye) proc: sheet says 強力射擊 20% chance from L2 (rotations/arc.json b1 note, S2); engine proc rate and status id 3861 mapping not verified (openQuestions in rotations/arc.json: status id unverified).
- M7 Wide-volley/AoE rows (aoe lists) at L1-15 are just the single-target list (aoeMinTargets null); correct since 連珠箭 106 starts at L18 (INFERRED fine).
- Combat pacing evidence (MEASURED live, docs/original-client-play.md:2097): e20-xarc ARC Lv1 vs Lv1 kills 13.1/14.6/12.0/10.1/12.2 s; e19c-xarc 9.6 s mean (2031, slightly below 10 s target). No live record exists for ARC at Lv5-15 vs 奧猴/小食腐獸/樹生蛞蝓/兀鷲.

## 5. What blocks full ARC Lv1-15 and suggested order
1. Run the live test for 65717 -> 65557 -> 65755 (already tier A/B, front-served; no ARC live record). Verify displayed BNpcName of 松鼠/花甲蟲/叢林魔菇 in client (AGENTS.md; run tools/job_audit/check_enemy_names.py after generation).
2. 65582 / 65603 / 65670: need `eobj-interact` support and EObj placement (弓術用的靶子 ids above; positions unknown), plus order-dp scene mapping measured live (work/e25c/live-scene-list.md). Kill targets 奧猴/小食腐獸 (154), 樹生蛞蝓/兀鷲 (152) have spawn data.
3. 65604: eobj + wait-at-location + quest battle 6 (territory 228) + reward scene 31 teaching 後躍射擊.
4. Rotation: settle M1/M2 (ttk gates), decide on 後躍射擊/傷腿/傷足 non-use.
Never claim playable from this file: no scene, kill credit or reward here was observed in the client.
