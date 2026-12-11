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

Full per-spell data is in `spells.json`. Fields: number, actionId, aozRow, tcName, enName, stars, typeAspectRankTC, flavourTC, tooltipTC (per level bracket), sheet{gcd, cast, recast, cooldownGroup, mp, range, effectRange, castType, aspect, ...}, potency, sharedRecast, learn{...}, flagsC8toC19, enemyActionCandidatesINF.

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
- Enemy teaching action ids are not extracted. `enemyActionCandidatesINF` lists Action rows with the same TC name; unresolved. Source monster names are T3 English joined to TC BNpcName ids through the Global EN list (INF, mis-hits generic names).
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
Requires a non-self player target. Role of target decides buff: tank (防護 status 2124), DPS (進攻 2125), healer (療傷 2126). Crit/DH or healing +20% and defence up. Augments Pom Cure, Gobskin, Cactguard, Exuviation, Stotram, Angel's Snack, Dragon Force, Matra Magic, Devour, Chelonian Gate, Schiltron among others. **Single-player conflict**: no human second player and AI companions cannot be BLU; use an AI companion as the Mimicry target (target role decides buff) or skip it. Decision for automation: only cast Mimicry when a party AI member exists.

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
Enemy lists per stage in carnivale.json are **INF**: derived from T3 English names joined through the Global EN BNpcName list; mis-hits are expected (Catoblepas 2598, Mandragora 107, Cherry Bomb 11521 likely generic). AOZContent c6-c8 act indexing unresolved (c12-c14 look like per-act type codes; types 2/3 reproduce T3 bosses via AOZBoss). TC naming quirks: Typhon = 杜彭 (3046), Left/Right Claw swapped between TC and EN, Azulmagia = 啟示者, Epilogi = 艾匹羅基.
Weekly Carnivale targets (AOZWeeklyReward rows 1-3): 3000/100/80, 5000/150/120, 10000/300/240 gil/seals/poetics; reset Tuesday 08:00 GMT.

### Blue Mage Log
Unlock: quest 69272 plus (T3) learning the quest-required spell. Needs Lv60. T3 wording "69271 vs 69272" disagrees; T1 quest sheet puts UNLOCK_AOZ_REPORT 845 on 69272.
AOZReport has 122 entries (162 rows total): c0 = CFC id, c1 type (1 dungeon 63, 2 trial 29, 3 raid 18, 4 alliance 12), c2 = log index. Requires full all-BLU party (T3).
Rewards (AOZReportReward, T1): first clear 1200 gil/300 seals/30 poetics (dungeon, trial) or 2000/500/50 (raid); repeat 60/10/30 and 100/15/50. T3 lists 1200/30/60 and 2000/50/100 (column order differs).
Weekly Log rewards (AOZWeeklyReward rows 4-9): 3000/200/150 and 10000/400/300.
**Single-player conflict**: Log duties need an all-BLU party; AI companions cannot be BLU. Options for this project: (a) disable Log, (b) allow Log duties with a solo BLU and scaled-down encounter, flagged as an adaptation. Needs owner decision.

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
3. Learn hook: on monster action, tag-owner alive check, roll by stars (50%..5%) or 100% when level-synced; send unlock notice. Requires monster action id mapping (enemyActionCandidatesINF) and monster placement (74 of 124 teaching monsters not placed).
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
- Teaching enemy action ids per spell.
- Totem price column.
- Boss immunity list for instant-death/%HP spells.
- AOZContent c6-c8 act indexing, AOZArrangement; briefing flags c14-c24 vs spell flags c8-c19.
- Accurate learn percentages (T3 approximations only).
- Titles and Mirage reward rows.

Process notes: capstone and pefile were pip-installed into work/lane-blu/pylib for static exe probing. No game or server was launched, no commits made, nothing written outside work/lane-blu/.

---------------------------------------------------------------------------

## Spell table (generated from spells.json)

Columns: No | TC name | Action id | stars | type/aspect | learn source (c7: 1 field place, 2 totem, 3 starter, 4 duty/CFC) | server placement INF.

