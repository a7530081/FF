# Blue Mage (青魔道士) restoration spec, TC 7.3

Lane: blue-mage. Date 2026-12-08. Client: Traditional Chinese 7.3.
Machine-readable companions: `spells.json` (124 spells), `carnivale.json` (32 stages, scores, Log, achievements).
Evidence tiers: **T1** local TC sheet / exe / Lua, **T2** official (cached in docs/job-official-guide.md), **T3** community wiki (ConsoleGamesWiki, Whalaqee, Icy Veins snippets), **INF** inferred.
Sheet reads used `tools/job_audit/local_excel.read_sheet` on the TC named_tables/exd export. No schema exists for the Aoz sheets, so column meanings are INF unless a cross-check is noted.

---------------------------------------------------------------------------

## 1. Limited-job rules

| Item | Rule | Tier |
|---|---|---|
| Unlock | Quest 68728 自稱青魔道士的男子 ("Out of the Blue"), issuer 認真的警備兵 (ENpc 1026928, 利姆薩羅敏薩下層甲板, territory 129). Needs MSQ 70058 超越幻想，究極武器 and a DoW/DoM at Lv50. | T1 (quest data, issuer) + T3 (prereq) |
| Unlock rewards | 青魔道士之證 (22747), 喚雨杖 (22746), 真藍裝備箱 (24587), Water Cannon (Action 11385, aozRow 1, learn-type 3 starter). | T3 |
| Level cap | Lv80 (job quest chain ends at Lv80; achievement 魔書中的領悟8). | T1 |
| Allowed content | Overworld, Masked Carnivale, Blue Mage Log duties, preformed or undersized parties, Wolves' Den PvP. Open-world kills grant bonus EXP; no bonus from FATE/levequest. | T3 |
| Barred content | Duty Finder and roulettes, MSQ duties, Duty Support, Trust, Command Missions, deep dungeons, variant/criterion, Ultimate, other PvP, retainer ventures. | T3 |
| Gear | INT-based; no main-stat gear drops, only the job-specific gear and rewards listed in section 4. | T3 |
| Traits | 學習 (Lv1): can learn spells by being the tagger when a monster uses them. 技能效果提高 I-V (Lv10/20/30/40/50): x1.1 to x1.5 on spell effects. | T1 |
| Spellbook limits | Max 24 active spells, 5 saved sets (/bluespellbook preset 1-5); active set cannot be changed in combat or in certain duties. | T2 |

### Job quest chain (26 quests, T1 `data/story/jobquests/BLU.json` + quest sheets)

| Id | TC name | Lv | Issuer | Notes |
|---|---|---|---|---|
| 68728 | 自稱青魔道士的男子 | 50 | 認真的警備兵 | unlock |
| 68729 | 藍色假面誕生 | 1 (first Martyn quest) | 馬丁 (1026932, 拉諾西亞) | gate for totem NPC script JOBAOZ010 (mapping INF) |
| 68730 | 青出於藍 | 10 | 馬丁 | requires LEARNING_LV10 spell (value 114); Lua: use Water Cannon on 淚男子拉圖加, kill Kraken juvenile; SystemTalk tells player to set active set |
| 68731 | 青色吐息 | 20 | 馬丁 | LV20 (113) |
| 68732 | 青雲之志 | 30 | 馬丁 | LV30 (122) |
| 68733 | 晴天霹靂 | 40 | 淚男子拉圖加 | LV40 (116) |
| 68734 | 第二代藍色假面 | 50 | 淚男子拉圖加 | UNLOCK_IMAGE_CONTENTS 695 (Carnivale 26-30 image), LV50 (123); reward 瓦拉其之魂 + 巫術師裝備箱 |
| 68735 | 青更勝於藍 | 50 | 淚男子拉圖加 | instance CFC 635 (Carnivale 25 啟示者); reward 啟示者之杖 |
| 69268 | 蒼藍的新領域 | 50 | 馬丁 | |
| 69269 | 進一步的可能性 | 53 | 馬丁 | LV53 (153); kill 鬥技場維京人偶 |
| 69270 | 挑戰者出現！ | 55 | 馬丁 | |
| 69271 | 在銅鈴銅山大發雷霆之人 | 58 | 馬丁 | LV58 (174) |
| 69272 | 真正的齊格弗里德 | 60 | 馬丁 | LV60 (163) + UNLOCK_AOZ_REPORT 845 (Blue Mage Log); also opens Carnivale 26-30 (CFC unlock col) |
| 69273 | 永別了，初代藍色假面 | 60 | 馬丁 | instance CFC 699; reward 藍色假面 |
| 69525 | 紅蓮模仿者 | 60 | 馬丁 | |
| 69526 | 蒙面鬥將大會與青色頭巾 | 63 | 佩・雅恩荻 (1035095) | |
| 69527 | 挑戰者藍色假面 | 65 | 馬丁 (1035096, 黃金港 628) | |
| 69528 | 探親的黃金頭巾 | 68 | 馬丁 (黃金港) | |
| 69529 | 模仿師格格 | 70 | 馬丁 (黃金港) | opens Carnivale 31; reward 幻象裝備箱 (品級400) |
| 69530 | 青魔法的未來 | 70 | 馬丁 | instance CFC 754; reward 捕食者 |
| 70309 | 拯救客源 | 70 | 馬丁 | |
| 70310 | 霧鬚王的左右手 | 73 | 佩・雅恩荻 | |
| 70311 | 森林裡的強盜 | 75 | 佩・雅恩荻 | |
| 70312 | 鬥技場上的尖銳槍 | 78 | 佩・雅恩荻 | |
| 70313 | 黃金鬥士的誕生 | 80 | 馬丁 | opens Carnivale 32; repeats LEARNING value 192 (Basic Instinct); reward 幻影裝備箱 (品級530) |
| 70314 | 反派之路 | 80 | 馬丁 | instance CFC 948; reward 青瞳 |

Quest unlockParams `REWARD_AOZ_ACTION_LEARNING_LVnn` carry value = `Action.UnlockLink` of a spell (= aozRow + 101, verified for 16 quests; row 124 gives 461). AozActionTransient c3 holds the same quest id for that spell. Community text says these quests **require** the spell be learned (Mind Blast, Glower). Treat the name "teaches" as unverified; the field is stored as `questSpellRequirementC3_INF`.
Quest names in the repo's task data differ from the English-wiki order used in earlier notes (e.g. 68735 is 青更勝於藍 in TC data). Use TC data names.

Server status: 15 of 26 quests runnable (blocked: 6 kill-unbound, 4 territory, 1 other). Martyn, Latool Ja, Lois, Pei Yaendi are quest-gated in `data/original-client/npcs/131.json`.

---------------------------------------------------------------------------

## 2. The 124 spells

Full per-spell data is in `spells.json`. Fields: number, actionId, aozRow, tcName, enName, stars, typeAspectRankTC, flavourTC, tooltipTC (per level bracket), sheet{gcd, cast, recast, cooldownGroup, mp, range, effectRange, castType, aspect, ...}, potency, sharedRecast, learn{...}, flagsC8toC19, learn.teaching.

### Sheet structure (T1)
- `AozAction` row n (1..124): c0 = Action id, c1 = stars (rank).
- `AozActionTransient` row n: c0 type/aspect/rank text, c1 flavour (names the source monster), c2 image id, c3 quest (see section 1), c4 previous quest, **c5 = ContentFinderCondition id when c7 = 4, PlaceName id when c7 = 1**, c6 spell No., c7 learn-type code, c8-c19 status flags (INF: c12 paralysis, c15 stun, c16 sleep, c19 instant death or %HP).
- c7: 1 = open-world monster (33 rows), 2 = no location, totem (13 rows, matches the 13 totems), 3 = starter Water Cannon, 4 = instanced duty (77 rows). Earlier drafts treated c5 as PlaceName for all rows; the CFC check (cfc-check.txt) proved this wrong for c7 = 4. Primals map to the **Extreme** CFC rows (63/64/65/73/78/80) while T3 says Hard also works (disagreement, see section 7).
- Learned state: `Action.UnlockLink` = aozRow + 101 (INF learned-bit; not confirmed against a packet).

### Learning rules
- **T1/T3**: the monster must be tagged by the player and must use the spell; the player must be alive when it dies; being hit is not required.
- Open world, Carnivale and unsynced duties: random chance, roughly 50% for 1 star down to ~5% for 5 stars (T3). Party members share one roll.
- Level-synced instances: 100% (not Carnivale). Mind Blast and Glower are 100% (job quests) (T3).
- Totem spells (13): bought from the totem NPC after meeting the requirement (below), no random drop (T1 shop + T3).
- Teaching monsters and actions: see section 8 (`learn.teaching`).
- Server placement (`learn.serverPlacementINF`): of 124 spells, 36 have a name-matched monster placed in a matching place/duty, 9 placed elsewhere, 5 have a duty file but no matching boss id, 74 absent or unresolved (counts per `placement-summary.txt`). Name join is INF.

### Totems (13) and shop (T1 Achievement ids, T3 item names)
Totem NPC 異男子嘎希加 (ENpc 1026925/1026957); shop SpecialShop 1769933, each slot gated by an Achievement. Items are 天青圖騰・<spell>, free per T3 (price column unresolved; Item.PriceMid = 2000).

| Item | Spell | Gate (Achievement) |
|---|---|---|
| 23310 | 破防 | 2199 learn 5 spells |
| 23312 | 非凡防禦 | 2244 learn 10 |
| 25012 | 純白微風 | 2244 learn 10 |
| 23311 | 融合 | 2200 learn 20 |
| 23313 | 月之笛 | 2205 Carnivale 3 (10 stages) |
| 23314 | 死亡宣告 | 2207 Carnivale 5 (20 stages) |
| 28643 | 復仇衝擊 | 2447 learn 50 |
| 28644 | 天使低語 | 2449 Carnivale 7 (30 stages) |
| 32867 | 天使的點心 | 2725 BLU Lv70 |
| 32868 | 龍之力 | 2726 learn 100 |
| 32869 | 馬特拉魔法飛彈 | 2726 learn 100 |
| 40477 | 魔法吐息 | 3316 BLU Lv80 |
| 40478 | 力場 | 3317 learn 120 |

Disagreement: Whalaqee page says White Wind needs 20 and Dragon Force 120; T1 shop data says 10 and 100. T1 wins.
Entrance NPC 天青鬥場的導覽員 (1026926/1028432), host 天青鬥場的主持人 (1029495). None of 嘎希加 or 導覽員 is placed in our NPC files; `data/story/scenes/custom/ctsetcaozgaheelja_00565.json` exists.

### Cooldown groups (T1 tooltips / Action sheet)
Group 58 = GCD. Shared recast groups: Off-guard + Peculiar Light (5); Feather Rain + Eruption (2); Mountain Buster + Shock Strike (6); Glass Dance + Veil of the Whorl (9); Quasar + J Kick (7); Being Mortal + Apokalypsis (21); Both Ends + Nightbloom (19); Candy Cane + Magic Hammer (10); Chelonian Gate + Ruby Dynamics + The Rose of Destruction (4); Angel's Snack + Dragon Force + Matra Magic (16); Level 5 Death + Ultravibration (17); Phantom Flurry (18); Surpanakha (14/71, 4 charges, +50% per charge up to 3 tiers within 3 s).

### Table (generated)
See bottom of this file.

---------------------------------------------------------------------------

## 3. Spellbook, active set, mechanics

### Storage
- Client addons (T1 exe strings): AOZNotebook (0x1ff00b8), AOZNotebookPresetList (0x1ff00c8), AOZActiveSetInputString (0x1ff00e0), AOZContentBriefing, AOZContentResult, AOZContentScoreBonus, AOZNotebookFilterSettings; `AOZNOTE.DAT` string at 0x204e918, referenced at RVA 0x7cb265 (function 0x7cb240): presets and filter settings appear **client-side file storage** (INF).
- Learned state: probably the Action UnlockLink bit set (INF), delivered by the unlock bitmask packet already needed for other UnlockLink content.
- `_ImageActionLearnedAOZ` ref at 0x1450825/0x1450977. OpenAozContentBriefing at 0x1960479.
- No AOZ-specific client-zone send opcode was found statically in those regions; `data/original-client/opcodes-tc-7.3.json` has none named AOZ. Set-active-spells opcode, preset opcode and learn notification are **UNK** (MS/REF/UNK: all UNK). Cheaper route per docs/original-client-protocol.md: runtime logging stub in the client, or checking ActorControl categories in `work/original-client-study/e3_acs_live.json`.

### Active set rules (T2/T3)
24 slots, 5 presets; cannot change in combat or in some duties (Carnivale lets you change before entry); every spell in the active set is a normal hotbar Action. BLU does not use the regular Duty Finder.

### Aetherial Mimicry (乙太複製)
Requires a non-self player target. Role of target decides buff: tank (防護 status 2124), DPS (進攻 2125), healer (療傷 2126). Crit/DH or healing +20% and defence up. Augments Pom Cure, Gobskin, Cactguard, Exuviation, Stotram, Angel's Snack, Dragon Force, Matra Magic, Devour, Chelonian Gate, Schiltron among others. Owner decision: AI party members count as players for Mimicry targeting (labelled 改編); cast Mimicry only when a party AI member exists (section 11).

### Statuses (T1 Status sheet)
狂戰士化 1718 (Waxing Nocturne, +50% damage, +30% move speed, 15 s); 狂戰士化的副作用 1727 (Waning Nocturne, 15 s, no actions); 超硬化 1722 (Diamondback); 非凡防禦 1719 (Mighty Guard); 意志薄弱 2127 (Brush with Death, 600 s); 乙太複製 2124/2125/2126; 攻擊準備 2118 (Whistle); 蓄力 1716 (Bristle); 穿甲散彈強化 2130; 冷霧 2493 / 冰霧 2494; 玄結界 2496 / 玄天武水壁 2497; 斷罪飛翔 3640 / 完美神的祝福 3641.

### Unique mechanics
- **Moon Flute**: 15 s Waxing Nocturne then 15 s Waning lockout. Burst with high-potency spells during Waxing; end with Being Mortal, or Apokalypsis if stationary (T3 snippet). Phantom Flurry snapshot trick (Icy Veins snippet, T3).
- **Diamondback** (超硬化): invuln but cannot move/act; use as defensive.
- **Mighty Guard**: toggle, +damage taken reduction, lowers damage dealt.
- **Final Sting** (potency 2000) and **Self-destruct** (1500, 1800 under Toad Oil): leave the caster incapacitated and apply Brush with Death (意志薄弱, 600 s); usable only when not already under it; Self-destruct also needs no Brush with Death.
- **Level 5 Petrify / Level 5 Death**: affect enemies whose level is a multiple of 5; no effect on higher-level enemies; accuracy about 90% for L5 Death on non-immune (T3).
- **Missile, Tail Screw, Doom**: lower hit rate and ineffective vs higher level; Doom about 33%, Tail Screw about 10% (T3). **Launcher**: 50/30/20/10% current HP, no effect on higher level. **Dimensional Shift**: 30% HP. **Ultravibration**: freeze/petrify target dies, partial immunity.
- Boss immunity list for instant-death and %HP spells: UNK.

---------------------------------------------------------------------------

## 4. Blue-only content

### Masked Carnivale (天青鬥場, territory 796)
32 stages, solo, 1-3 acts, level sync 50 (stages 1-25), 60 (26-30), 70 (31), 80 (32).
Stage CFC ids: 610, 612-635 (1-25), 695-699 (26-30), 754 (31), 948 (32); InstanceContent 35001-35032.
Gates: 26-30 need quest 69272, 31 needs 69529, 32 needs 70313 (CFC col46, T1). Gate quest 68734 unlocks the stage 26 briefing image (UNLOCK_IMAGE_CONTENTS 695).
First clear rewards (AOZContent c0-c2, T1): stages 1-5 give 3000 gil/50 seals/40 poetics; stages 6-24 and 26-29 give 5000/100/80; stages 25, 30, 31, 32 give 10000/200/160. Time targets (standard/ideal) are in carnivale.json.
Bonus scores: AOZScore, 34 rows with TC names/conditions/points. Briefing enemy rows: AOZContentBriefingBNpc, 63 rows.
Enemy lists per stage in carnivale.json (`enemiesT1`) are now T1 (see section 9); the earlier EN-name join was replaced. AOZContent c6-c8 act indexing unresolved (c12-c14 look like per-act type codes; types 2/3 reproduce T3 bosses via AOZBoss). TC naming quirks: Typhon = 杜彭 (3046), Left/Right Claw swapped between TC and EN, Azulmagia = 啟示者, Epilogi = 艾匹羅基.
Weekly Carnivale targets (AOZWeeklyReward rows 1-3): 3000/100/80, 5000/150/120, 10000/300/240 gil/seals/poetics; reset Tuesday 08:00 GMT.

### Blue Mage Log
Unlock: quest 69272 plus (T3) learning the quest-required spell. Needs Lv60. T3 wording "69271 vs 69272" disagrees; T1 quest sheet puts UNLOCK_AOZ_REPORT 845 on 69272.
AOZReport has 122 entries (162 rows total): c0 = CFC id, c1 type (1 dungeon 63, 2 trial 29, 3 raid 18, 4 alliance 12), c2 = log index. Requires full all-BLU party (T3).
Rewards (AOZReportReward, T1): first clear 1200 gil/300 seals/30 poetics (dungeon, trial) or 2000/500/50 (raid); repeat 60/10/30 and 100/15/50. T3 lists 1200/30/60 and 2000/50/100 (column order differs).
Weekly Log rewards (AOZWeeklyReward rows 4-9): 3000/200/150 and 10000/400/300.
Owner decision: Log duties are challengeable with AI companions satisfying the party rule; recommended design in section 11 (companions take ordinary jobs).

### Achievements and titles (T1 ids)
學海無涯 (spell counts 5/10/20/30/40/50/80/100/120), 魔書中的領悟 1-8 (BLU levels), 假面狂歡 1-7, 青之完美 2211, 青磷之青 2450, 青之純粹 2727, 黃金之青 3318, 魔書記錄者, all-BLU-party primal/savage achievements 2454-2476 and 2729-2739. Titles/Mirage items not resolved to rows.

---------------------------------------------------------------------------

## 5. Automation proposal ("best output from owned skills")

AI companions are never BLU (T3 rule; Duty Support/Trust barred). The player is the only BLU; the rotation engine works from the active set.

1. **Set selection**: auto-fill option builds a 24-spell set from learned spells by tier.
   - Mandatory: Water Cannon-line filler (best ST spell by potency per GCD), one best AoE, Moon Flute, Whistle/Bristle/Tingle (buff package), Off-guard/Peculiar Light (debuff), one self-heal (White Wind/Pom Cure), Mighty Guard, Diamondback (emergency), Mimicry only if an AI party member exists.
   - ST tier: highest potency-per-GCD learned spells first (Sonic Boom filler, Surpanakha, Mountain Buster/Shock Strike, J Kick/Quasar, Phantom Flurry); AoE tier: Glass Dance, Feather Rain/Eruption, Mountain Buster, Ruby Dynamics etc. by target count.
   - Respect shared recast groups: never put two spells of one group when a better pair exists; list in section 2.
2. **Moon Flute burst**: cast at the start of a combat window; during 15 s Waxing only use highest-potency spells and Surpanakha charges; follow with Waning lockout (no actions) planned around movement; end Waxing with Being Mortal (or Apokalypsis if stationary).
3. **Safety rules**: never auto-use Final Sting, Self-destruct, or Transfusion unless explicitly allowed by the owner (leaves caster incapacitated and applies 600 s Brush with Death); do not use Level 5 Death/Petrify, Missile, Doom, Tail Screw, Launcher against bosses or higher-level targets; check level multiple of 5; Diamondback only as manual or emergency (HP < threshold).
4. **Learn mode**: when hunting for unlearned spells, rotation must keep the player alive and not kill the teaching monster before it uses the spell; auto-rotation should pause damage when only the teaching monster remains and the spell not yet seen. In single-player instanced duties the learn chance is 100% when the duty is level-synced (decision: keep original 100%/random rules; AI companions do not roll).
5. **Preset handling**: five presets; auto-fill writes into a preset but never replaces without confirmation.

Existing docs/auto-rotation-design.md has only a placeholder BLU line (終有一死 > Sonic Boom).

---------------------------------------------------------------------------

## 6. Implementation gap list (dependency order)

Already in repo: generated BLU actions `data/jobs/generated/blu/` (excluded from JobData), job-quest chain data `data/story/jobquests/BLU.json`, BLU quest scenes, `data/jobs/reference/blu-spells.json` (older, bogus placeNameTC), `tools/job_audit/build_blu_spells.py`.

1. Lift the BLU gate in `src/Reimagined.Runs/JobData.cs` (currently "limited job BLU excluded") with a limited-job flag, level cap 80, barred-content rules.
2. Spell table in server: use spells.json (124 rows) as the data source; learn state bitset (UnlockLink-based) persisted per character.
3. Learn hook: on monster action, tag-owner alive check, roll by stars (50%..5%) or 100% when level-synced; send unlock notice. Requires monster action id mapping (learn.teaching, section 8) and monster placement (74 of 124 teaching monsters not placed).
4. Active-set storage and set/preset packets; opcodes UNK, need runtime logging stub (see section 3).
5. Rules: spell effects per tooltip (potency, statuses 1718/1727/2127 etc.), shared recast groups, Moon Flute, Final Sting/Self-destruct, instant-death rules and boss immunities.
6. Totem NPC (嘎希加) and Carnivale entrance NPC placement; SpecialShop 1769933 with achievement gating; achievements.
7. Carnivale instances (32 stages, acts, bonus score, time ranks, rewards); stage enemies need verified BNpcName/encounter data (current list INF).
8. Blue Mage Log (122 duties, rewards) after owner decision on single-player party rule.
9. Automation (section 5), auto-fill set option, preset UI.
10. Remaining job quest gaps (11 non-runnable: kill-unbound 6, territory 4, other 1).

---------------------------------------------------------------------------

## 7. Disagreements and unknowns

Disagreements:
- Stage 6 first-clear reward: T1 5000/100/80, T3 wiki 3000/50/40. T1 used.
- White Wind and Dragon Force totem thresholds: T1 10 and 100 vs Whalaqee 20 and 120. T1 used.
- Blue Mage Log unlock quest: 69271 vs 69272 (T1 puts the unlock param on 69272).
- Left Claw / Right Claw swapped between TC and EN.
- Primal learn sources: T1 CFC points to Extreme duty, T3 says Hard also works.
- Log rewards column order between T1 and T3.

Unknowns (UNK):
- Opcodes/handlers for active set, presets, learn notification (anchors in section 3).
- Field-monster teaching action ids (section 8, 13).
- Totem price column.
- Boss immunity list for instant-death/%HP spells.
- AOZContent c6-c8 act indexing, AOZArrangement; briefing flags c14-c24 vs spell flags c8-c19.
- Accurate learn percentages (T3 approximations only).
- Titles and Mirage reward rows.

Process notes: static exe probing used capstone and pefile (pip-installed into work/lane-blu/pylib in the first pass; folder deleted in the follow-up, venv work/original-client-study/venv is the sanctioned tool). No game or server launched, no commits, nothing written outside work/lane-blu/.

---------------------------------------------------------------------------


---------------------------------------------------------------------------

## 8. Teaching monsters and teaching actions (follow-up, 2026-12-08)

Method (per spell, `learn.teaching` in spells.json): (1) T1 learn type and c5 (CFC or PlaceName) fix the expected territory; (2) all Action rows with the same TC name (excluding the player row) are candidates; (3) each candidate is scored by evidence-pack joins: cactbot timeline (territory + EN source monster + action id), cactbot zone join, Aho triggers, BossMod explicit caster rows (territory + BNpcName id); (4) effect-shape match against the BLU row (CastType, EffectRange, Aspect, AttackType, XAxisModifier, 0-5); (5) name alone is never accepted.
Confidence: **high** = territory match and boss/EN name match and effect match >= 3; **medium** = territory or name match with effect >= 3; **low** = no zone evidence, only a unique non-player same-name row or the top effect-shape match (<=3 rows) - INF; **unresolved** = nothing usable; **n/a** = starter or totem spells (14).

Result (124 spells): n/a 14, high 21, medium 32, low 29, unresolved 28. 34 spells have both a TC-verified teaching monster (BNpcName id plus local TC name) and an action id at high/medium confidence. The remaining high/medium rows list the EN monster only (mostly primals/raids whose TC BNpcName ids are not placed in our data).
Server presence: 36 spells have a teaching monster placed in a matching place/duty; 24 have the chosen action id inside our duty boss data (`data/original-client/duties`, `work/lane-duty-data*`). Field monsters (c7=1) have no per-monster ability data anywhere locally; the enemy action ids for those are low/unresolved and need the monster AI source that main plans (not available in the TC sheets).
Web: ConsoleGamesWiki Missile page (T3) names Enkidu (Battle in the Big Keep) and Guardian (Sigmascape V3.0) as sources, consistent with the table. No web source lists enemy action ids per spell, so the remainder stays open. This lane could not confirm raw ability ids for open-world monsters.
Full per-spell table: `teach-table.md`; machine-readable in spells.json (`learn.teaching.sources[]`, `teachingActionIds`, `confidence`, `serverHasMonster`, `serverHasAbilityInDutyData`).

## 9. Carnivale enemy lists (fixed)

carnivale.json stages now carry `enemiesT1`: BNpcName ids and TC names per act from the TW sheets AOZContent -> AOZArrangement / AOZBoss (evidence pack `client_carnivale_encounter_refs_tw`, 149 rows, names re-read from the local BNpcName sheet because the pack's own name text is garbled). This replaces the earlier EN-name join (the mis-hits are gone: stage 6 is 鬥場卡托布雷帕斯 / 鬥場曼德拉草 / 鬥場之眼, the "Cherry Bomb" hit is replaced by 鬥場微炸彈 / 鬥場冰雪炸彈 / 鬥場炸彈 / 鬥場炸彈之母). Each enemy has the AOZContentBriefingBNpc flags (T1) `vulnerable` / `immuneOrNotShown`, `enduranceRaw` and per-element `damageResistanceRaw`. Acts: 1-3 per stage as in the sheet. EN names are kept only as `enemiesT3EnglishNamesForReference`.
AOZArrangement is read through the evidence pack (the local reader cannot read the subrow sheet directly).
Carnivale-only rule (T1 data, INF reading): all 25 Carnivale boss briefing rows are marked vulnerable to Sleep, Bind, Heavy and Flat/Death; 24 to Stun and Petrification; 23 to Paralysis; Interruption 11; Blind 12; Slow 15. So Carnivale bosses are not immune the way regular boss content is; the pack states scope "Carnivale briefing only, not universal".

## 10. Spell failure and immunity rules

### 10.1 Quoted TC conditions (T1, spell tooltips)
- 5級石化 (14): 令自身前方扇形範圍內等級為5的倍數的敵人陷入石化狀態, 持續時間 20秒, 命中率較低, 目標等級高於自身等級時無效.
- 5級致死一擊 (67): 令自身周圍等級為5的倍數的敵人陷入無法戰鬥狀態, 命中率較低, 目標等級高於自身等級時無效; shares recast with 超振動.
- 超振動 (92): 令凍結或石化狀態中的敵人必定陷入無法戰鬥狀態, 對部分敵人無效, 目標等級高於自身等級時無效.
- 飛彈 (35): 給予目標等同其當前HP50%的傷害, 命中率較低, 目標等級高於自身等級時無效.
- 甩尾 (40): 令目標的HP降至個位數, 命中率較低, 目標等級高於自身等級時無效.
- 死亡宣告 (42): 死亡宣告狀態 15秒後陷入無法戰鬥, 命中率較低, 目標等級高於自身等級時無效.
- 火箭砲 (68): 當前HP 50%/30%/20%/10% damage, 目標等級高於自身等級時無效 (no "命中率較低" text).
- 空間轉換 (115): 當前HP 30% damage, 目標等級高於自身等級時無效 (no accuracy text).
- 雷電咆哮 (34): freeze bonus and 解除凍結 "對特定敵人無效".
- 水脈詛咒 (98), 大迴旋 (106): knockback "目標身中部分弱化效果或處於非戰鬥狀態時無效".
- 防禦指示 (61): "對部分攻擊無效".
- 必滅之炎 (121): 目標處於非戰鬥狀態時無效.
- 生成外設 (101): stun duration shrinks on repeated use on the same target in a short time until it has no effect (the only explicit diminishing-returns text found).
- Status spells with durations: 精神衝擊/怒視/高壓電流/深淵貫穿 paralysis (30/6/15/30 s), 橡果炸彈 sleep 30 s, 嘰嘰喳喳 sleep 40 s, 臭氣 poison+bind-type set 15 s with interrupt, 噴墨 blind 30 s, 4星噸 heavy 40% 30 s, 逆流 heavy 40% 10 s (not stackable with other heavy), 黑騎士之旅 bind 20 s, 白騎士之旅 slow 20 s. All 124 tooltips are in spells.json (`tooltipTC`).

### 10.2 Rule set derived
| Rule | Tier |
|---|---|
| Level rule: instant-death, %HP, Doom, Missile, Tail Screw, Launcher, Dimensional Shift, Level 5 Petrify/Death and Ultravibration fail when target level > caster level. | T1 |
| Level 5 spells additionally require the target level to be a multiple of 5. | T1 |
| Low accuracy applies to Missile, Tail Screw, Doom, Level 5 Death, Level 5 Petrify (tooltip text). Approximate numbers: Missile ~67% (T3 ConsoleGamesWiki), Level 5 Death ~90% on non-immune, Doom ~33%, Tail Screw ~10% (T3 snippets, unverified). Launcher and Dimensional Shift carry no accuracy text, so treat as always hitting when not immune/over-level. | T1 text / T3 numbers |
| One shared instant-death immunity flag: a monster immune to instant death is immune to Missile, Doom, Tail Screw (T3 ConsoleGamesWiki). Level 5 Death and Ultravibration use their own wording; model them with the same flag plus the level rule. | T3 |
| Regular boss content (dungeon/trial/raid/alliance bosses, FATE bosses, notorious monsters, deep-dungeon bosses) is immune to instant death/%HP (T3: HW FATE bosses immune to Doom and Missile, user reports) and, by long-standing community behavior, to stun, sleep, bind, heavy, slow, paralysis-type control. A few trial/raid bosses are deliberately vulnerable (Zu, Twintania adds to Level 5 Death per Icy Veins). Treat as per-monster override list. | T3 / INF |
| Carnivale stages use the per-enemy AOZContentBriefingBNpc flags (T1 table in carnivale.json) instead of the regular rule; bosses there are vulnerable. | T1 |
| Per-monster immunity flag in the sheets: not found. BNpcBase columns 0-25, Status columns 0-35, and the evidence pack contain no enemy immunity or resist field (BNpcBase and Status were inspected; column meaning of booleans is unknown). Only per-monster weakness lists exist for deep dungeons (monsterdex_behavior, T3 community, e.g. weakness_flags Stun/Heavy/Sleep/Bind/Slow). Result: UNK for open-world monsters; use class defaults. | UNK |
| Diminishing returns / resistance after repeated crowd control: only Peripheral Synthesis has explicit text (T1). Other control: no verified retail rule found (web search negative). The server already implements `ControlImmuneUntil` = 4x the stun time after a stun (Kit.cs) and a 7.5 s window after ice control (Casting.cs); keep as a labelled adaptation rule (INF). | T1 / INF |
| Sleep and paralysis-type statuses end on damage (sleep) - retail behavior known from play; not quoted from sheets. | INF |
| Knockback spells fail against targets under "部分弱化效果" or out of combat (T1 text); the immunity list of those weakened effects is UNK. | T1 / UNK |

### 10.3 General enemy status-immunity model for the server (all jobs)
Applies to Sleep, Repose, Leg Sweep, Low Blow, Head Graze interrupt, Bind, Heavy, Slow, Stun, Paralysis, Blind, Silence, knockbacks and instant-death spells.
1. Each monster definition gets `statusImmunity` flags: stun, sleep, bind, heavy, slow, paralysis, blind, silence, interrupt, knockback, flat-death (instant death/%HP/Doom), petrify. Defaults by class: `boss` (IsBoss in our definitions) = all true (except where encounter data marks a vulnerability, e.g. the Carnivale briefing flags); `elite/notorious/FATE boss` = same as boss; `normal` = all false; encounter files can override per monster.
2. Level rule check for flat-death/%HP/level spells before the accuracy roll; accuracy roll with the numbers in 10.2 (config values, flagged INF).
3. After a hard control (stun, sleep, bind, paralysis) a monster gets a resist window; use the existing `ControlImmuneUntil` convention and keep the numbers as config.
4. Sleep breaks on damage; 防禦/ grade rules unaffected.
5. Interrupt: normal casters interruptible; boss casts are not unless flagged (Carnivale `Interruption` flag shows which Carnivale bosses can be interrupted).
6. Log a failure reason string per refusal ("target-control-immune", "target-level-higher", "accuracy-miss") so the automation and UI can explain.
Automation consequence: the rotation must not select instant-death/%HP/Doom spells against bosses, higher-level targets, or non-multiple-of-5 level targets for Level 5 spells; and may treat them as high-value openers against normal monsters at or below the player's level.

## 11. Single-player decisions (owner, 2026-12-08)

- AI party members count as players for Aetherial Mimicry targeting and for party-requirement checks (adaptation, label it 改編). Mimicry then follows the target's role: tank/healer/DPS AI member gives 防護/療傷/進攻.
- Blue Mage Log duties become challengeable with the owner's BLU plus AI companions satisfying the party rule. Recommendation: **companions take ordinary jobs** (tank, healer, two DPS for 4-person dungeons, 8-person for trials/raids), because the encounters are tuned for a full group, the original "all-BLU" rule exists only to force every player to bring blue spells and has no function when the party is AI, and AI companions already use the shared job rules. They never learn BLU spells and never use BLU kit. Alternative (solo-tuned with companions absent) was rejected: it requires re-tuning 122 duties' HP and mechanics and loses the role structure that Mimicry and healing spells depend on. Learn rule: 100% when synced/undersized applies to the player only; companions never roll. First-clear rewards use the original Log reward table (carnivale.json `blueMageLog`). Everything here is labelled adaptation; original rule is all-BLU party.
- Companions are never BLU (kept) and BLU stays barred from Duty Support / Trust.

## 12. Updated dependency-ordered implementation list

1. Lift BLU gate in JobData (limited-job flag, cap 80, barred-content table).
2. Spell table from spells.json; learn-state bits via UnlockLink; persistence.
3. Combat status/immunity layer (section 10.3) - needed by many BLU spells and all jobs' crowd control.
4. Teaching hook: monster action event -> tagged-alive check -> roll -> unlock. Needs teaching action ids (spells.json `teachingActionIds`, 21 high + 32 medium + 29 low) and monsters carrying those abilities; 74 of 124 teaching monsters still not placed, 100 of 124 spells lack the ability in our duty data.
5. Active set / preset storage and UI messages (opcodes UNK, runtime logging stub).
6. Spell effect implementations per tooltip (shared groups, Moon Flute, Final Sting, etc.).
7. Totem NPC + SpecialShop gating by Achievement; entrance NPC; achievements.
8. Carnivale instances using `enemiesT1` per act (BNpcName ids and flags); scoring; rewards.
9. Blue Mage Log duties with AI party (section 11).
10. Automation (section 5 + 10.3) and auto-fill set; remaining quest-chain blockers.

## 13. Remaining unknowns after the follow-up
- Enemy action ids for field-learned spells (c7=1, 33 rows: 3 medium, 14 low, 16 unresolved) and for 28 unresolved spells overall.
- Real per-monster immunity flags (not in the TC sheets inspected); exact diminishing-returns rules; real accuracy percentages.
- AOZActionTransient c8-c19 flag order vs briefing flags (likely the same list; not proven).
- AOZContent c6-c8 indexing is now bypassed by the encounter refs, but the raw index semantics are unchanged.

## 14. Teaching table (generated)

| No | TC name | conf | enemy action id(s) | TC monster(s) | srv monster | srv ability |
|---|---|---|---|---|---|---|
| 1 | 水槍 | n/a | - | starter spell | - | - |
| 2 | 火炎放射 | low | 12925,31501 | EN only: Gobmachine G-VI, Magitek Gunship | N | N |
| 3 | 水紋吐息 | medium | 3133 | 奧爾特羅斯(3047) | N | N |
| 4 | 狂亂 | unresolved |  | EN only: Zu | N | N |
| 5 | 鑽頭砲 | unresolved |  | 魔導先鋒強化型(8138) | Y | N |
| 6 | 高壓電流 | low | 1447 | 自衛系統(1459) | N | N |
| 7 | 若隱若現 | unresolved |  | EN only: Flame Sergeant Dalvag, Dantalion | N | N |
| 8 | 最終刺針 | medium | 919 | 巨齒牛頭魔(1567), 殺手胡蜂(8134) | Y | N |
| 9 | 苦悶之歌 | low | 1486 | EN only: Siren | N | N |
| 10 | 怒視 | medium | 629 | 數幣巨人(1533) | N | N |
| 11 | 平原震裂 | low | 1682,14765,28148 | EN only: Clay Golem, Sandstone Golem | N | N |
| 12 | 怒髮衝冠 | unresolved |  | 狂野疣豬(16) | Y | N |
| 13 | 純白微風 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 14 | 5級石化 | low | 29710 | EN only: Manor Sentry | N | N |
| 15 | 鋒利菜刀 | medium | 945 | 提燈怪王(1547) | N | N |
| 16 | 冰棘屏障 | medium | 859 | 莊園的總管(427), 小頑童(21) | Y | Y |
| 17 | 吸血 | unresolved |  | EN only: Attic Bat, Sand Bat | N | N |
| 18 | 橡果炸彈 | unresolved |  | 幼體樹妖(128) | Y | N |
| 19 | 投彈 | unresolved |  | 哥布林漁師(367), 哥布林賭徒(3099) | Y | N |
| 20 | 破防 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 21 | 自爆 | unresolved |  | 滑行炸彈(8135) | Y | N |
| 22 | 融合 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 23 | 拍掌 | unresolved |  | 盧恩族烘鷗手(351) | Y | N |
| 24 | 投擲沙丁魚 | low | 573 | 碧企鵝(341) | Y | N |
| 25 | 鼻息 | unresolved |  | EN only: Typhon | N | N |
| 26 | 4星噸 | medium | 3131 | 奧爾特羅斯(3047) | N | N |
| 27 | 詭異視線 | medium | 1072 | 阿難塔波嘉(1696) | N | N |
| 28 | 臭氣 | low | 15074 | 套索花(238), 臭套索花(2057) | Y | N |
| 29 | 超硬化 | unresolved |  | EN only: Cuca Fera | N | N |
| 30 | 非凡防禦 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 31 | 滑舌 | unresolved |  | 笑蟾蜍(217) | Y | N |
| 32 | 油性分泌物 | unresolved |  | 癡笑巨蟾蜍(8136) | Y | N |
| 33 | 冰凍咆哮 | medium | 1104 | 奇美拉(1590) | N | N |
| 34 | 雷電咆哮 | medium | 1442 | 奇美拉(1590) | N | N |
| 35 | 飛彈 | low | 10093,10122 | EN only: Enkidu, Guardian | N | N |
| 36 | 千根針 | unresolved |  | 仙人掌怪舞蹈家(8137) | Y | N |
| 37 | 噴墨 | low | 3069 | EN only: Kraken | N | N |
| 38 | 火投槍 | low | 3212,39869 | EN only: Frumious Koheel Ja | N | N |
| 39 | 月之笛 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 40 | 甩尾 | medium | 3060 | EN only: Karlabos, Reflection of Karlabos | N | N |
| 41 | 精神衝擊 | medium | 987 | 主宰者 加爾梵斯(73) | Y | Y |
| 42 | 死亡宣告 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 43 | 驚奇光 | low | 982 | 水棲蠑螈(1286), 靜水泥沼蠑螈(8139) | Y | Y |
| 44 | 飛翎雨 | medium | 1550 | 迦樓羅(1644) | N | N |
| 45 | 噴發 | medium | 1677 | 伊弗利特(1185) | N | N |
| 46 | 山崩 | high | 1464 | EN only: Titan | N | N |
| 47 | 轟雷 | low | 19361,19392,19393 | EN only: Ramuh | N | N |
| 48 | 冰雪亂舞 | high | 3039 | EN only: Shiva | N | N |
| 49 | 水神的面紗 | high | 2165 | EN only: Leviathan | N | N |
| 50 | 高山氣流 | low | 4505 | EN only: Griffin, True Griffin | N | N |
| 51 | 萬變水波 | high | 4848 | EN only: Living Liquid, Shikigami of the Undertow | N | N |
| 52 | 狂風暴雪 | low | 4500 | EN only: Lone Yeti, Slate Yeti | N | N |
| 53 | 生物電 | low | 4546,7094,7161 | EN only: Conodont, Hikagiri | N | N |
| 54 | 寒光 | low | 3644,3709,5836,4052 | EN only: Faust, Sturm Doll | N | N |
| 55 | 深淵貫穿 | unresolved |  | 永世珍本(3930) | Y | N |
| 56 | 嘰嘰喳喳 | low | 32637,39080,42974 | EN only: Paissa | N | N |
| 57 | 怪音波 | low | 10961 | EN only: Enkidu, Empuse | N | N |
| 58 | 澎澎療傷 | medium | 29212 | 善王莫古爾・莫古XII世(725), 茸茸之癒 庫普洛・奇普(720) | Y | Y |
| 59 | 哥布防禦 | unresolved |  | EN only: Alexandrian Hider, Alexandrian Slider | N | N |
| 60 | 魔法錘 | low | 8980 | EN only: Apanda, Epilogi | N | N |
| 61 | 防禦指示 | unresolved |  | EN only: Queen Hawk | N | N |
| 62 | 蛙腿 | low | 4461 | EN only: Poroggo | N | N |
| 63 | 音爆 | unresolved |  | EN only: Zu, Anzu | N | N |
| 64 | 口笛 | unresolved |  | EN only: Dhalmel, Jhammel | N | N |
| 65 | 白騎士之旅 | medium | 4152 | EN only: White Knight | N | Y |
| 66 | 黑騎士之旅 | medium | 4153 | EN only: Black Knight | N | Y |
| 67 | 5級致死一擊 | low | 3787 | EN only: Page 64 | N | N |
| 68 | 火箭砲 | high | 7356 | 武裝重甲(5562) | Y | Y |
| 69 | 永恆射線 | unresolved |  | EN only: The Manipulator | N | N |
| 70 | 仙人盾 | unresolved |  | EN only: Sabotender Guardia | N | N |
| 71 | 復仇衝擊 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 72 | 天使低語 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 73 | 蛻皮 | low | 1897,7077,19270 | EN only: Abalathian Wamoura, Wamoura | N | N |
| 74 | 逆流 | medium | 3894 | 琅妲巫龍(3452) | N | Y |
| 75 | 捕食 | medium | 1454 | 神杖巨蛇(1466) | N | N |
| 76 | 小窺伺探測 | medium | 6541 | EN only: Mechanoscribe, Arena Scribe | N | N |
| 77 | 乙太複製 | unresolved |  | EN only: Ghrah Luminary | N | N |
| 78 | 穿甲散彈 | medium | 3739 | 羅波那(3660) | Y | Y |
| 79 | 類星體 | low | 6791 | EN only: Sophia | N | N |
| 80 | 正義飛踢 | medium | 5974 | EN only: Brute Justice | N | N |
| 81 | 魚叉三段 | low | 8596,12329,13364 | EN only: Ebisu Catfish | N | N |
| 82 | 霹靂霹靂 | low | 8597,12330 | EN only: Ebisu Catfish | N | N |
| 83 | 掀地板之術 | low | 7837 | EN only: Dojun-maru | N | N |
| 84 | 冷霧 | medium | 12609 | 霧龍(7672) | Y | Y |
| 85 | 讚歌 | high | 9347,9374 | 吉祥天女(6385) | Y | Y |
| 86 | 聖光射線 | high | 10410 | 魔列車(7127) | N | N |
| 87 | 污泥潑灑 | medium | 12604 | EN only: Tokkapchi | N | N |
| 88 | 天使的點心 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 89 | 玄結界 | unresolved |  | EN only: Genbu | N | N |
| 90 | 鬥靈彈 | high | 8174 | EN only: Ivon Coeurlfist | N | N |
| 91 | 鬥爭本能 | unresolved |  | 高階夸爾(9911) | Y | N |
| 92 | 超振動 | low | 8701,13674,42907 | EN only: Kongamato | N | N |
| 93 | 冰焰 | high | 9185 | EN only: Alte Roite | N | N |
| 94 | 芥末炸彈 | high | 12935 | EN only: Omega | N | N |
| 95 | 龍之力 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 96 | 乙太火花 | unresolved |  | EN only: Salt Dhruva | N | N |
| 97 | 水力吸引 | high | 9809 | 凱爾派(6907) | Y | Y |
| 98 | 水脈詛咒 | unresolved |  | EN only: Sai Taisui | N | N |
| 99 | 陸行鳥隕石 | unresolved |  | EN only: Courser Chocobo | N | N |
| 100 | 馬特拉魔法飛彈 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 101 | 生成外設 | medium | 12912 | EN only: Omega | N | N |
| 102 | 如意大旋風 | medium | 11176,11177,11182,11183 | EN only: Qitian Dasheng | N | N |
| 103 | 鬼宿腳 | high | 12849,12851 | EN only: Suzaku | N | N |
| 104 | 月下彼岸花 | high | 11246,11440 | 月讀(7225) | Y | Y |
| 105 | 哥布林拳 | medium | 17488 | EN only: Hobgoblin, Hobgoblin Guard | N | N |
| 106 | 大迴旋 | medium | 15591 | 大犰狳(8252) | Y | Y |
| 107 | 刺陣 | low | 17959,27773,34795 | EN only: Long-tailed Armadillo | N | N |
| 108 | 補水 | low | 16776,34794 | EN only: Slippery Armadillo, Pack Armadillo | N | Y |
| 109 | 魔法吐息 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 110 | 獸魂的憤怒 | high | 20994 | 幻光狂戰士(9511) | Y | Y |
| 111 | 玩泥球 | medium | 21634 | 土泥人(9735) | Y | Y |
| 112 | 大掃除 | unresolved |  | 宮殿的隱者(9041) | Y | N |
| 113 | 紅寶石電圈 | high | 19104 | EN only: The Ruby Weapon | N | N |
| 114 | 魔之符文 | high | 15707 | 緹坦妮雅(8361) | Y | Y |
| 115 | 空間轉換 | high | 15772 | EN only: Eden Prime | N | N |
| 116 | 加強信音 | high | 15642 | 得到寬恕的猥褻(8262) | Y | Y |
| 117 | 力場 | n/a | - | totem purchase (no teaching monster required) | - | - |
| 118 | 斷罪飛翔 | medium | 16572 | 無瑕靈君(8353) | Y | Y |
| 119 | 激射眼 | medium | 19271 | 伊甸之約(9813) | N | N |
| 120 | 糖果手杖 | high | 8857 | 美眼 因克・佐恩(8141) | Y | Y |
| 121 | 必滅之炎 | high | 18265 | 盧格斯(9046) | Y | N |
| 122 | 咕嚕咕嚕 | medium | 22923,22924 | 水滴精(9738) | Y | Y |
| 123 | 默示錄 | medium | 15575 | 至大災獸(8210) | Y | Y |
| 124 | 終有一死 | high | 15697 | 緹坦妮雅(8361) | Y | Y |

## Spell table (generated from spells.json)

Columns: No | TC name | Action id | stars | type/aspect | learn source (c7: 1 field place, 2 totem, 3 starter, 4 duty/CFC) | server placement INF.

| No | TC name | Action | * | type/aspect | learn source | server INF |
|---|---|---|---|---|---|---|
| 1 | 水槍 | 11385 | 1 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★ | starter;  | absent-or-unresolved |
| 2 | 火炎放射 | 11402 | 4 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★★★★ | duty: 紛爭要地布雷福洛克斯野營地; Gobmachine G-VI,Magitek Gunship,Omega | placed-elsewhere |
| 3 | 水紋吐息 | 11390 | 4 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★★ | duty: 艾瑪姬娜杯鬥技大會決賽; Ultros,Leviathan | placed-elsewhere |
| 4 | 狂亂 | 11389 | 3 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★ | duty: 領航明燈天狼星燈塔; Zu | absent-or-unresolved |
| 5 | 鑽頭砲 | 11398 | 2 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★★ | field: 北薩納蘭; Magitek Vanguard H-2,Magitek Vanguard H-1,Magitek  | placed-in-matching |
| 6 | 高壓電流 | 11387 | 4 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★★★ | duty: 巴哈姆特大迷宮 邂逅之章1; ADS,Bestial Node | absent-or-unresolved |
| 7 | 若隱若現 | 11401 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 北薩納蘭; Flame Sergeant Dalvag,Dantalion,Phantom Knight,Baa | absent-or-unresolved |
| 8 | 最終刺針 | 11407 | 2 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★★ | field: 中拉諾西亞; Killer Wespe,Temple Bee | placed-in-matching |
| 9 | 苦悶之歌 | 11386 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 領航明燈天狼星燈塔; Siren | absent-or-unresolved |
| 10 | 怒視 | 11404 | 4 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★★★ | duty: 毒霧洞窟黃金谷; Coincounter | absent-or-unresolved |
| 11 | 平原震裂 | 11391 | 2 | 攻擊類型：魔法 / 攻擊屬性：土 / 評級：★★ | duty: 騷亂坑道銅鈴銅山; Clay Golem,Sandstone Golem,Basalt Golem,Gogmagolem | absent-or-unresolved |
| 12 | 怒髮衝冠 | 11393 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | field: 黑衣森林東部林區; Angry Sow,Wild Boar | placed-in-matching |
| 13 | 純白微風 | 11406 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 25012);  | absent-or-unresolved |
| 14 | 5級石化 | 11414 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 名門府邸靜語莊園; Manor Sentry | duty-file-only |
| 15 | 鋒利菜刀 | 11400 | 4 | 攻擊類型：物理斬擊 / 攻擊屬性：無 / 評級：★★★★ | duty: 神靈聖域放浪神古神殿; Tonberry King | absent-or-unresolved |
| 16 | 冰棘屏障 | 11418 | 1 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★ | field: 黑衣森林中央林區; Trickster Imp,Vandalous Imp,Manor Jester,Azulmagia | placed-in-matching |
| 17 | 吸血 | 11395 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 拉諾西亞低地; Attic Bat,Sand Bat | placed-elsewhere |
| 18 | 橡果炸彈 | 11392 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 黑衣森林北部林區; Treant Sapling | placed-in-matching |
| 19 | 投彈 | 11396 | 2 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★★ | field: 中拉諾西亞; Goblin Fisher,Goblin Gambler,Goblin Glider,Goblin  | placed-in-matching |
| 20 | 破防 | 11411 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | totem (item 23310);  | absent-or-unresolved |
| 21 | 自爆 | 11408 | 1 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★ | field: 西薩納蘭; Glide Bomb,Cherry Bomb | placed-in-matching |
| 22 | 融合 | 11409 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | totem (item 23311);  | absent-or-unresolved |
| 23 | 拍掌 | 11403 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | field: 東拉諾西亞; Qiqirn Shellsweeper,Qiqirn Eggdigger,Qiqirn Gullro | placed-in-matching |
| 24 | 投擲沙丁魚 | 11423 | 1 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★ | field: 東拉諾西亞; Apkallu | placed-in-matching |
| 25 | 鼻息 | 11383 | 4 | 攻擊類型：魔法 / 攻擊屬性：風 / 評級：★★★★ | duty: 艾瑪姬娜杯鬥技大會決賽; Typhon | absent-or-unresolved |
| 26 | 4星噸 | 11384 | 4 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★ | duty: 艾瑪姬娜杯鬥技大會決賽; Ultros | absent-or-unresolved |
| 27 | 詭異視線 | 11399 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 邪教駐地無限城古堡; Denizen of the Dark,Anantaboga,Bibliolater | absent-or-unresolved |
| 28 | 臭氣 | 11388 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | field: 黑衣森林中央林區; Stroper,Halitostroper,Morbol,Reflective Rebekkah | placed-in-matching |
| 29 | 超硬化 | 11424 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 激戰城塞石衛塔; Cuca Fera | absent-or-unresolved |
| 30 | 非凡防禦 | 11417 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | totem (item 23312);  | absent-or-unresolved |
| 31 | 滑舌 | 11412 | 4 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★ | field: 西薩納蘭; Toxic Toad,Laughing Toad,Gigantoad,Bone Nix | placed-in-matching |
| 32 | 油性分泌物 | 11410 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | field: 西薩納蘭; Giggling Gigantoad | placed-in-matching |
| 33 | 冰凍咆哮 | 11419 | 2 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★★ | duty: 流沙迷宮樵鳴洞; Chimera,Dhorme Chimera,Apademak,Azulmagia | absent-or-unresolved |
| 34 | 雷電咆哮 | 11420 | 2 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★ | duty: 流沙迷宮樵鳴洞; Chimera,Dhorme Chimera,Apademak,Azulmagia | absent-or-unresolved |
| 35 | 飛彈 | 11405 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 真 吉爾伽美什殲滅戰; Enkidu,Guardian | absent-or-unresolved |
| 36 | 千根針 | 11397 | 4 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★★★★ | field: 南薩納蘭; Sabotender Bailaor,Sabotender Desertor | placed-in-matching |
| 37 | 噴墨 | 11422 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 逆轉要害沙斯塔夏溶洞; Kraken | absent-or-unresolved |
| 38 | 火投槍 | 11425 | 3 | 攻擊類型：物理突刺 / 攻擊屬性：火 / 評級：★★★ | duty: 武裝聖域放浪神古神殿; Frumious Koheel Ja | absent-or-unresolved |
| 39 | 月之笛 | 11415 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | totem (item 23313);  | absent-or-unresolved |
| 40 | 甩尾 | 11413 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 逆轉要害沙斯塔夏溶洞; Karlabos,Reflection of Karlabos,Crag Claw,Clay Cla | absent-or-unresolved |
| 41 | 精神衝擊 | 11394 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | duty: 地下靈殿塔姆・塔拉墓園; Galvanth the Dominator | placed-in-matching |
| 42 | 死亡宣告 | 11416 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | totem (item 23314);  | absent-or-unresolved |
| 43 | 驚奇光 | 11421 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | field: 摩杜納; Lentic Mudpuppy,Loch Nanka,Surf Eft,Hellbender | placed-in-matching |
| 44 | 飛翎雨 | 11426 | 5 | 攻擊類型：魔法 / 攻擊屬性：風 / 評級：★★★★★ | duty: 極 迦樓羅殲滅戰; Garuda | placed-elsewhere |
| 45 | 噴發 | 11427 | 5 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★★★★★ | duty: 極 伊弗利特殲滅戰; Ifrit | placed-elsewhere |
| 46 | 山崩 | 11428 | 5 | 攻擊類型：物理打擊 / 攻擊屬性：土 / 評級：★★★★★ | duty: 極 泰坦殲滅戰; Titan | placed-elsewhere |
| 47 | 轟雷 | 11429 | 5 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★★★★ | duty: 極 拉姆殲滅戰; Ramuh | placed-elsewhere |
| 48 | 冰雪亂舞 | 11430 | 5 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★★★★★ | duty: 極 濕婆殲滅戰; Shiva | placed-elsewhere |
| 49 | 水神的面紗 | 11431 | 5 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★★★ | duty: 極 利維坦殲滅戰; Leviathan | placed-elsewhere |
| 50 | 高山氣流 | 18295 | 2 | 攻擊類型：魔法 / 攻擊屬性：風 / 評級：★★ | duty: 冰雪廢堡暮衛塔; Griffin,True Griffin,Opinicus | absent-or-unresolved |
| 51 | 萬變水波 | 18296 | 3 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★ | duty: 亞歷山大機神城 啟動之章3; Living Liquid,Shikigami of the Undertow | absent-or-unresolved |
| 52 | 狂風暴雪 | 18297 | 4 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★★★★ | field: 庫爾札斯西部高地; Lone Yeti,Slate Yeti,Yeti | absent-or-unresolved |
| 53 | 生物電 | 18298 | 2 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★ | field: 阿巴拉提亞雲海; Conodont,Hikagiri | absent-or-unresolved |
| 54 | 寒光 | 18299 | 2 | 攻擊類型：物理斬擊 / 攻擊屬性：無 / 評級：★★ | duty: 亞歷山大機神城 啟動之章1; Faust,Sturm Doll,Jagd Doll | absent-or-unresolved |
| 55 | 深淵貫穿 | 18300 | 4 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★★★★ | duty: 學識寶庫迦巴勒幻想圖書館; Arch Demon,Ash,The Everliving Bibliotaph | placed-in-matching |
| 56 | 嘰嘰喳喳 | 18301 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 阿巴拉提亞雲海; Paissa | absent-or-unresolved |
| 57 | 怪音波 | 18302 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | field: 魔大陸阿濟茲拉; Enkidu,Empuse,Arioch | absent-or-unresolved |
| 58 | 澎澎療傷 | 18303 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 善王莫古爾・莫古XII世殲滅戰; Furryfoot Kupli Kipp | placed-in-matching |
| 59 | 哥布防禦 | 18304 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | field: 德拉瓦尼亞河谷地; Alexandrian Hider,Alexandrian Slider | absent-or-unresolved |
| 60 | 魔法錘 | 18305 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 秘本寶庫迦巴勒幻想圖書館; Apanda,Epilogi | absent-or-unresolved |
| 61 | 防禦指示 | 18306 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | duty: 草木庭園聖茉夏娜植物園; Queen Hawk | absent-or-unresolved |
| 62 | 蛙腿 | 18307 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 德拉瓦尼亞河谷地; Poroggo | absent-or-unresolved |
| 63 | 音爆 | 18308 | 4 | 攻擊類型：魔法 / 攻擊屬性：風 / 評級：★★★★ | duty: 領航明燈天狼星燈塔; Zu,Anzu | absent-or-unresolved |
| 64 | 口笛 | 18309 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | field: 阿巴拉提亞雲海; Dhalmel,Jhammel | absent-or-unresolved |
| 65 | 白騎士之旅 | 18310 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 聖教中樞伊修加爾德教皇廳; White Knight | duty-file-only |
| 66 | 黑騎士之旅 | 18311 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 聖教中樞伊修加爾德教皇廳; Black Knight | duty-file-only |
| 67 | 5級致死一擊 | 18312 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 學識寶庫迦巴勒幻想圖書館; Page 64 | duty-file-only |
| 68 | 火箭砲 | 18313 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 堅牢鐵壁巴埃薩長城; Lethal Weapon,Armored Weapon,Doman Armored Weapon | placed-in-matching |
| 69 | 永恆射線 | 18314 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 亞歷山大機神城 啟動之章4; The Manipulator | absent-or-unresolved |
| 70 | 仙人盾 | 18315 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | duty: 甦醒遺跡喀恩埋沒聖堂; Sabotender Guardia | absent-or-unresolved |
| 71 | 復仇衝擊 | 18316 | 2 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★ | totem (item 28643);  | absent-or-unresolved |
| 72 | 天使低語 | 18317 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | totem (item 28644);  | absent-or-unresolved |
| 73 | 蛻皮 | 18318 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | field: 阿巴拉提亞雲海; Abalathian Wamoura,Wamoura | absent-or-unresolved |
| 74 | 逆流 | 18319 | 3 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★★ | duty: 邪龍王座龍巢神殿; Cloud Wyvern | duty-file-only |
| 75 | 捕食 | 18320 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | duty: 巴哈姆特大迷宮 邂逅之章1; Decaying Gourmand,Nullchu | absent-or-unresolved |
| 76 | 小窺伺探測 | 18321 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 秘本寶庫迦巴勒幻想圖書館; Mechanoscribe,Arena Scribe | absent-or-unresolved |
| 77 | 乙太複製 | 18322 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 地脈靈燈天狼星燈塔; Ghrah Luminary | absent-or-unresolved |
| 78 | 穿甲散彈 | 18323 | 5 | 攻擊類型：魔法 / 攻擊屬性：土 / 評級：★★★★★ | duty: 真 羅波那殲滅戰; Ravana | placed-in-matching |
| 79 | 類星體 | 18324 | 5 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★★ | duty: 女神索菲亞殲滅戰; Sophia | absent-or-unresolved |
| 80 | 正義飛踢 | 18325 | 5 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★★ | duty: 亞歷山大機神城 律動之章4; Brute Justice | absent-or-unresolved |
| 81 | 魚叉三段 | 23264 | 1 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★ | field: 延夏; Ebisu Catfish | absent-or-unresolved |
| 82 | 霹靂霹靂 | 23265 | 2 | 攻擊類型：魔法 / 攻擊屬性：雷 / 評級：★★ | field: 延夏; Ebisu Catfish | absent-or-unresolved |
| 83 | 掀地板之術 | 23266 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 惡黨孤城黃金閣; Dojun-maru | absent-or-unresolved |
| 84 | 冷霧 | 23267 | 4 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★★★★ | duty: 死亡大地終末焦土; Mist Dragon | placed-in-matching |
| 85 | 讚歌 | 23269 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 吉祥天女殲滅戰; Lakshmi | placed-in-matching |
| 86 | 聖光射線 | 23270 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 歐米茄時空狹縫 西格瑪幻境1; Phantom Train | absent-or-unresolved |
| 87 | 污泥潑灑 | 23271 | 1 | 攻擊類型：魔法 / 攻擊屬性：土 / 評級：★ | duty: 污染庭園聖茉夏娜植物園; Tokkapchi | absent-or-unresolved |
| 88 | 天使的點心 | 23272 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 32867);  | absent-or-unresolved |
| 89 | 玄結界 | 23273 | 4 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★★ | duty: 紅玉火山獄之蓋; Genbu | absent-or-unresolved |
| 90 | 鬥靈彈 | 23275 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 修行古剎星導寺; Ivon Coeurlfist | absent-or-unresolved |
| 91 | 鬥爭本能 | 23276 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | field: 拉諾西亞高地; Master Coeurl,Coeurl Smriti | placed-in-matching |
| 92 | 超振動 | 23277 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 基拉巴尼亞山區; Kongamato | absent-or-unresolved |
| 93 | 冰焰 | 23278 | 2 | 攻擊類型：魔法 / 攻擊屬性：冰 / 評級：★★ | duty: 歐米茄時空狹縫 德爾塔幻境1; Alte Roite | absent-or-unresolved |
| 94 | 芥末炸彈 | 23279 | 4 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★★★★ | duty: 歐米茄時空狹縫 阿爾法幻境3; Omega | absent-or-unresolved |
| 95 | 龍之力 | 23280 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 32868);  | absent-or-unresolved |
| 96 | 乙太火花 | 23281 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 基拉巴尼亞湖區; Salt Dhruva | absent-or-unresolved |
| 97 | 水力吸引 | 23282 | 4 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★★ | duty: 沉沒神殿斯卡拉遺跡; Kelpie | placed-in-matching |
| 98 | 水脈詛咒 | 23283 | 2 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★ | duty: 風水靈廟岩燕廟; Sai Taisui | absent-or-unresolved |
| 99 | 陸行鳥隕石 | 23284 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 德拉瓦尼亞山麓地; Courser Chocobo | absent-or-unresolved |
| 100 | 馬特拉魔法飛彈 | 23285 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 32869);  | absent-or-unresolved |
| 101 | 生成外設 | 23286 | 4 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★ | duty: 歐米茄時空狹縫 阿爾法幻境3; Omega | absent-or-unresolved |
| 102 | 如意大旋風 | 23287 | 5 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★★ | duty: 風水靈廟岩燕廟; Qitian Dasheng | absent-or-unresolved |
| 103 | 鬼宿腳 | 23288 | 5 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★★ | duty: 朱雀征魂戰; Suzaku | absent-or-unresolved |
| 104 | 月下彼岸花 | 23290 | 5 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★★ | duty: 月讀殲滅戰; Tsukuyomi | placed-in-matching |
| 105 | 哥布林拳 | 34563 | 1 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★ | field: 珂露西亞島; Hobgoblin,Hobgoblin Guard | absent-or-unresolved |
| 106 | 大迴旋 | 34564 | 2 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★ | duty: 避暑離宮馬利卡大井; Greater Armadillo | placed-in-matching |
| 107 | 刺陣 | 34565 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 安穆・艾蘭; Long-tailed Armadillo | absent-or-unresolved |
| 108 | 補水 | 34566 | 1 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★ | field: 安穆・艾蘭; Slippery Armadillo,Pack Armadillo | absent-or-unresolved |
| 109 | 魔法吐息 | 34567 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 40477);  | absent-or-unresolved |
| 110 | 獸魂的憤怒 | 34568 | 4 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★★ | duty: 漆黑決戰諾弗蘭特; Spectral Berserker | placed-in-matching |
| 111 | 玩泥球 | 34569 | 2 | 攻擊類型：魔法 / 攻擊屬性：土 / 評級：★★ | duty: 魔術工坊瑪托雅工作室; Mudman | placed-in-matching |
| 112 | 大掃除 | 34570 | 3 | 攻擊類型：物理打擊 / 攻擊屬性：無 / 評級：★★★ | duty: 魔法宮殿宇宙宮; Seeker of Solitude | placed-in-matching |
| 113 | 紅寶石電圈 | 34571 | 4 | 攻擊類型：物理斬擊 / 攻擊屬性：無 / 評級：★★★★ | duty: 紅寶石武器破壞作戰; The Ruby Weapon | absent-or-unresolved |
| 114 | 魔之符文 | 34572 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 緹坦妮雅殲滅戰; Titania | placed-in-matching |
| 115 | 空間轉換 | 34573 | 4 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★ | duty: 伊甸希望樂園 覺醒之章1; Eden Prime | absent-or-unresolved |
| 116 | 加強信音 | 34574 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 偽造天界格魯格火山; Forgiven Obscenity | placed-in-matching |
| 117 | 力場 | 34575 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | totem (item 40478); Sephirot | absent-or-unresolved |
| 118 | 斷罪飛翔 | 34576 | 3 | 攻擊類型：物理突刺 / 攻擊屬性：無 / 評級：★★★ | duty: 無瑕靈君殲滅戰; Innocence | placed-in-matching |
| 119 | 激射眼 | 34577 | 3 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★ | duty: 伊甸希望樂園 再生之章4; Eden's Promise | absent-or-unresolved |
| 120 | 糖果手杖 | 34578 | 2 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★ | duty: 水妖幻園多恩美格禁園; Aenc Thon, Lord of the Lingering Gaze | placed-in-matching |
| 121 | 必滅之炎 | 34579 | 3 | 攻擊類型：魔法 / 攻擊屬性：火 / 評級：★★★ | duty: 魔法宮殿宇宙宮; Lugus | placed-in-matching |
| 122 | 咕嚕咕嚕 | 34580 | 5 | 攻擊類型：魔法 / 攻擊屬性：水 / 評級：★★★★★ | duty: 魔術工坊瑪托雅工作室; Nixie | placed-in-matching |
| 123 | 默示錄 | 34581 | 5 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★★ | duty: 終末幻想亞馬烏羅提; Therion | placed-in-matching |
| 124 | 終有一死 | 34582 | 5 | 攻擊類型：魔法 / 攻擊屬性：無 / 評級：★★★★★ | duty: 緹坦妮雅殲滅戰; Titania | placed-in-matching |
