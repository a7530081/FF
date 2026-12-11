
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
- Enemy action ids for field-learned spells (c7=1, 30 rows: 14 low, 3 medium, 16 unresolved... see table) and for 28 unresolved spells overall.
- Real per-monster immunity flags (not in the TC sheets inspected); exact diminishing-returns rules; real accuracy percentages.
- AOZActionTransient c8-c19 flag order vs briefing flags (likely the same list; not proven).
- AOZContent c6-c8 indexing is now bypassed by the encounter refs, but the raw index semantics are unchanged.

## 14. Teaching table (generated)
