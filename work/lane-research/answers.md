# Lane research: evidenced original FFXIV behaviour (client TC 7.3)

Tiers: T1 local sheet/exe/Lua, T2 official guide, T3 community wiki / formula reference, T4 open-source emulator (reference only), T5 forum/anecdote/memory.
Local sheets read with `tools/job_audit/local_excel.read_sheet` (EXDSchema yml only used for column names). Helper: `work/lane-research/_lib.py`.
Web: Lodestone / 灰機 Wiki / Allagan Studies tables were NOT readable with the fetch tool (JS-rendered or blocked). Almost all web facts here are T3 from consolegameswiki, GitHub data repos, and one Google-Doc export of the Allagan Studies "Math Wizard" guide (5.0). Items marked **GAP** need either a human screenshot from the real TC client or a different source.
Nothing here was run in game; no project file other than work/lane-research was written.

Short version of what is solid:
- ParamGrow T1 columns (TC 7.3, 202 rows): Col0 ExpToNext, Col1 MpModifier (=10000 at every level), Col2 BaseSpeed (= SUB level mod), Col3 LevelModifier (= DIV level mod), Col6 ScaledQuestXP, Col7 HpModifier (**NOT** the player "level HP"; see Q1), others in `ParamGrow.yml`.
- Status 43 衰弱 / 44 瀕死 descriptions, Sprint / Return / Teleport Action rows, ClassJob modifiers and Tribe modifiers are T1 (below).
- Level-HP / MAIN level-mod tables for levels 1-49 are **not found** anywhere reachable. Exact expected HP at Lv1-49 therefore cannot be given as fact (Q1).

---

## 1. Player max HP / MP

### MP (T1 + T3)
- ParamGrow.MpModifier = 10000 for every level 1-100 (T1, `ParamGrow` Col1). Since 5.0 max MP is a fixed 10,000 for every combat job at every level (T3 consolegameswiki Stats: "Patch 5.0 set the MP cap to 10,000 for all levels and made action costs fixed"). So a Lv1 THM has 10,000 MP in the original, not a level-scaled value. (Our client shows 8400 -> 10000 steps; the original shows 10000 at all times, with action costs fixed.)

### HP formula (T3)
Structure (Allagan Studies "Math Wizard" 5.0, Google-Doc export, level 80 version; T3):
`HP = floor(LevelHP * JobHP/100) + floor((VIT - LevelMAIN) * K)`
- 5.0/Lv80: K = 22.1 non-tank, 31.5 tank. 4.x/Lv70: K = 21.5 (akhmorning stormblood page, T3).
- 7.x constants from xiv-gear-planner `xivconstants.ts` (T3, https://raw.githubusercontent.com/xiv-gear-planner/gear-planner/master/packages/xivmath/src/xivconstants.ts), fields `baseMainStat`(MAIN), `baseSubStat`(SUB), `levelDiv`(DIV), `hp`(LevelHP), `hpScalar` (K tank / other):

| Lv | MAIN | SUB | DIV | LevelHP | K tank | K other |
|---|---|---|---|---|---|---|
| 50 | 202 | 341 | 341 | 1400 | 15.5 | 11.2 |
| 60 | 218 | 354 | 600 | 1500 | 17.5 | 12.9 |
| 70 | 292 | 364 | 900 | 1700 | 18.8 | 14.0 |
| 80 | 340 | 380 | 1300 | 2000 | 26.6 | 18.8 |
| 90 | 390 | 400 | 1900 | 3000 | 34.6 | 24.3 |
| 100 | 440 | 420 | 2780 | 4000 | 43 | 30.1 |

  Disagreement: 5.0 doc gives K 22.1/31.5 at Lv80; the 7.x planner gives 18.8/26.6 at Lv80. The planner table is the 7.x one (its file says values are verified for DT); the 5.0 doc is older. Use planner values for 7.x.
- Planner table starts at Lv50 (`HARD_MIN_LEVEL` 50). **GAP: MAIN, LevelHP and K for levels 1-49 are not in any source I could read.** SUB and DIV for 1-50 are T1 (below), and they match the planner at Lv50 (341/341).
- Local ParamGrow Col7 "HpModifier" (T1): 18 (Lv1), 34 (5), 35 (6), 48 (10), 95 (20), 192 (30), 419 (40), 927 (50), 1767 (60), 2275 (70), 3121 (80), 3661 (90), 4205 (100). It differs from the planner LevelHP (Lv50 927 vs 1400), so it is not the player LevelHP. It tracks ordinary monster HP (the Mappy modes Lv10 192, Lv30 780, Lv40 1601 are about 4x Col7 for Lv10/20/30/40), so it is probably an NPC/monster HP scale; **interpretation is INFERRED, not confirmed**. Do not use as player HP.
- T1 SUB = DIV for Lv1-50: Lv1 56, 5 65, 6 68, 10 78, 15 96, 20 116, 30 173, 40 244, 50 341 (Col2 = Col3 through Lv50, diverge from 51: 51 342/366).

### Job and race modifiers (T1)
ClassJob `ModifierHitPoints` (7.3 TC): GLA 130, PGL 105, MRD 135, LNC 110, ARC 100, CNJ 100, THM 100, ACN 100 (jobs: PLD 140, WAR 145, DRK 140, GNB 140, MNK 110, DRG 115, WHM 105, BLM 105, SMN 105, SCH 105, ...). Other modifiers: ClassJob `ModifierVitality` GLA 100, MRD 100, LNC 100, ARC 95, CNJ 95, THM 95; `ModifierIntelligence` THM 105, ACN 105, BLM 115; `ModifierMind` CNJ 105, WHM 115.
Tribe sheet (T1): per-tribe deltas to a base of 20 per stat: e.g. Midlander STR+2 DEX-1 VIT 0 INT+3 MND-1; Highlander STR+3 VIT+2 INT-2; Wildwood DEX+3 VIT-1 INT+2; Duskwight INT+3 MND+1 VIT-1; Plainsfolk DEX+3 INT+2 VIT-1 STR-1; Dunesfolk MND+3 VIT-2 DEX+1 INT+2; Seeker DEX+3 STR+2 VIT 0 INT-1; Keeper MND+3 VIT-2 DEX+2 INT+1; Sea Wolf VIT+3 STR+2 INT-2; Hellsguard VIT+3 MND+2 DEX-2. Matches consolegameswiki Starting Attributes (T3: Midlander 22/19/20/23/19 etc.; Hrothgar rows exist there but 7.3 TC Tribe sheet has Viera/Hrothgar rows 13-16).
Attribute formula (T3, Allagan 5.0): `stat = floor(LevelMAIN * JobMod/100) + TribeMod + traits`.

### Expected HP for starting classes (best derivation, NOT confirmed)
Using the formula with Lv50 inputs (T3) and naked Midlander (VIT mod 0):
- GLA Lv50: floor(1400*1.30)=1820 + floor((floor(202*1.00)+0-202)*15.5)=0 -> **1820** naked; Highlander (+2 VIT) +31 = 1851. Gear VIT adds 15.5 HP per point (tank), 11.2 for non-tank.
- THM/CNJ/ARC/ACN Lv50 (VIT mod 95): VIT = floor(202*0.95)=191; HP = 1400 + floor((191-202)*11.2) = **1277** naked (CNJ/THM/ARC/ACN, JobHP 100).
- LNC Lv50 (110): 1540 + (202-202)*11.2 = 1540; PGL (105): 1470 + floor((floor(202*0.95)... PGL VIT mod 95 -> -123) = 1347. MRD (135) 1890.
- **Lv1-49: GAP.** Only the end points are guessable: community memory (T5, unverified) of LevelHP at Lv1 = 86. If that were true, naked Lv1 THM ~ 86 - small VIT term = ~80-90 and starter-gear Lv1 ~ 100-130. This is NOT evidence; the owner's TC client shows the real value on the character status window and that screenshot is the fastest way to calibrate. Recommendation: do not tune from our current 100 (Lv6 town) / 1000 (field); both numbers are our own, and the formula says a Lv6 starter should be roughly 4-7x a Lv1 value, not equal.
- Kawari (T4, stats.rs): `hp = 100 + HpModifier + (VIT - base_vit)*(LevelModifier/100)*JobHP` with base_vit = BaseSpeed*VitMod. Its own comments say it is "fairly low compared to retail" at 1-50. Reference only; do not copy. Using it as an interim: Lv6 THM naked ~ 100+35+0 = 135 (this explains "about 100" values in prior work).
- Sources disagree/outdated: 5.0 doc vs 7.x planner (K); Lv<50 unknown.

---

## 2. Damage formula and field monster HP

### Direct damage (T3: Allagan Studies Math Wizard 5.0 guide export, structure unchanged since)
```
D1 = floor( floor(Potency * f(ATK) * f(DET) / 100) / 1000 )
D2 = floor( floor( floor( D1 * f(TNC) / 1000 ) * f(WD) / 100 ) * Trait / 100 )
D3 = floor( floor( D2 * CRIT? / 1000 ) * DH? / 100 )      CRIT? = 1000 or f(CRIT); DH? = 100 or 125
D  = floor( D3 * rand[95,105] / 100 )  then buffs multiply
f(ATK)  = floor( slope * (AP - LevelMAIN) / LevelMAIN ) + 100      slope = 75 for Lv 1-50 (all non-tank), tank Lv50 56 (planner mainStatPowerMod 56 tank / 75 other at Lv50)
f(DET)  = floor( 130 * (DET - LevelMAIN) / LevelDIV + 1000 )       (DET baseline = LevelMAIN, so 1000 for naked)
f(TNC)  = 1000 for non-tanks (floor(100*(TNC-SUB)/DIV+1000) tanks)
f(WD)   = floor( LevelMAIN * JobAttr / 1000 + WeaponDamage )       (JobAttr per job; casters/healers about 115, tanks 100-105; UNVERIFIED which value for THM)
Trait   = 130 (Maim and Mend II for casters/healers, planner `traitMulti` 1.3, T3); ranged 120; melee none
Auto-attack: f(AUTO) = floor( (floor(LevelMAIN*JobAttr/1000) + WD) * Delay/3 ); potency 110 melee, 100 ranged (T3).
```
Dawntrail changes: main stat slope above Lv50 is the planner `mainStatPowerMod` table (Lv60 114 / 91 tank, Lv70 125/105, Lv80 165/115, Lv90 195/156, Lv100 237/190); that is T3 and only relevant above Lv50. Lv1-50 branch stayed 75/other (planner Lv50: 75). Baseline stats at Lv100: main stat base = job modifier * 4.4 (T3 junyeopn.github.io/blog/docs/ffxivtheory; consistent with LevelMAIN 440).
**Per-hit damage example (derived, not observed):** Lv1 THM: INT = floor(20*1.05)+tribe(Midlander +3) = 24 (needs LevelMAIN(1)=20, T5 memory). f(ATK)=floor(75*4/20)+100=115; Stone potency 150 -> D1 = 172; f(WD)=floor(20*1.05+WD) with starter staff WD unknown (~4-6) -> ~8; D2 = 172*8/100 = 13, Trait x1.3 only at the level the trait is learned (Lv/trait table not read). So Lv1 Stone is roughly 15-30 damage. Weapon WD for starter gear: **GAP** (Item sheet column mapping not resolved; schema mismatch for Item and ItemAction in this repo's EXDSchema copy).
Lv50 THM at-level: INT ~280, LevelMAIN 202: f(ATK)=floor(75*78/202)+100=128; Fire/Blizzard potency ~180: D1~230; f(WD)=floor(202*1.15/... = 23)+WD(~50) = ~73; D2~168; x1.3 trait ~218 per hit, crit/DH extra. Estimates only.

### Ordinary field monster HP (T3-observation, as in work/lane-batch2-prep/out/hp-v3.md)
- No TC sheet contains per-monster HP (the pack README confirms: BNpcBase has no HP/ATK/DEF; BNpcGrow etc. not in TC snapshot).
- Cross-check: hp-v3.md table (Mappy modes: Lv1 44, 2 51, 3 59, 4 68, 5 91, 6 108, 10 192, 20 413, 30 780, 40 1601, 50 2589) is the only data I found; I could not find an independent T2/T3 source (searches return FFXI). So it stays "observation_cluster". Ratio to local ParamGrow Col7 is ~2.4 (Lv1 44/18), 2.7 (Lv5 91/34), 4.0 (Lv10 192/48), 4.35 (Lv20), 4.06 (Lv30), 3.8 (Lv40), 2.8 (Lv50) - not a clean constant, so Col7 is not a direct predictor.
- At-level kill time in the original (derived, T5-quality): Lv1 mob 44 HP vs ~15-30 per Stone/Fast Blade-class hit = 2-4 hits (about 5-10 s with a 2.5 s GCD plus cast); Lv10 192 HP vs ~60-100 per hit (starter gear + a few levels) = 3-4 hits; Lv30/Lv50 780/2589 HP vs ~120-220 per hit = 5-12 GCDs (12-30 s). I found no source stating original kill times; these come from the formula plus the observed HP and must be calibrated by a live measurement. The earlier project choice of 1350 HP at Lv1 (30x observed) is an `implementation_choice`; the original has Lv1 monsters at 44.

---

## 3. EXP per kill and EXP to next

- ExpToNext (T1, ParamGrow Col0; identical to the xivapi datamining CSV and consolegameswiki): Lv1 300, 2 450, 3 630, 4 970, 5 1440, 6 1940, 7 3000, 8 3920, 9 4970, 10 5900, 11 7430, 12 8620, 13 10200, 14 11300, 15 13100, 16 15200, 17 17400, 18 19600, 19 21900, 20 24300, 21 27400, 22 30600, 23 33900, 24 37300, 25 40800, 26 49200, 27 54600, 28 61900, 29 65600, 30 68400, 31 74000, 32 82700, 33 88700, 34 95000, 35 102000, 36 113000, 37 121000, 38 133000, 39 142000, 40 155000, 41 163000, 42 171000, 43 179000, 44 187000, 45 195000, 46 214000, 47 229000, 48 244000, 49 259000, 50 421000 (row N = EXP to go N -> N+1). Beyond: 60 1,387,000; 70 2,923,000; 80 5,992,000; 90 13,278,000; 100 29,023,000. Wiki cumulative: Lv25 301,770; Lv50 3,589,670 (T3).
- Base EXP per kill by monster level, level-difference table, chain: **GAP**. No such column in ParamGrow (checked all 15 columns); no T2/T3 source readable. Only fragments (T5): forum thread "Exp Bonuses" (https://forum.square-enix.com/ffxiv/threads/105558-Exp-Bonuses) shows "356 exp (+58%)" for one kill, estimates of ~1000 EXP per kill in Brayflox's Longstop dungeon-level mobs. The FFXI chain table (20/25/30/40/50%) returned by searches is FFXI and must not be used.
- Chain bonus: in FFXIV a chain counter/timer bar exists beside the EXP bar (qualitative only, T5); percent per chain level and window not found.
- Bonuses (T3 consolegameswiki EXP): Rested +50% (kills, FATE, craft, gather), fills only in sanctuaries, full in 7 days (Kawari constant 604800 s, T4, agrees). Well Fed food +3% for 30 min (some event meals +4%). Armoury bonus +100% at Lv1-89 for classes below your highest combat class. Bonuses are additive on top of base (100% + 100% armoury) x 10% = +20%. Mentor +50% to Lv90, FC Heat of Battle +5/10/15%, Squadron manual +15%, Brand-new Ring +30% to Lv30. A "level-discrepancy penalty" exists for much lower monsters (no numbers found).
- Local evidence that our TC client expects: chat shows "獲得了 270 點經驗值" for a Lv11 THM (our server's number; not original).

---

## 4. Natural regeneration

- **Mostly GAP.** Numbers I could source:
  - T3 consolegameswiki MP page: MP regenerates "slowly in and out of combat"; server tick 3 s (T5 forum, old).
  - Allagan Studies FAQ/Params (5.0, T3): "2% MP per tick in combat, or 200 MP" (10,000 MP pool); out-of-combat MP per tick is 600 in a pre-7.0 guide (T3/T5, old, one Google Doc, not verified); healers gain with Piety (Piety was removed in 7.0, merged into MND/none; not confirmed by fetched source).
  - HP: our own E20 measurement used +10% max HP every 3 s out of combat and +1% in combat (marked MEASURED/INFERRED in docs, i.e. our rule, not original). I found no source for the original HP tick; commonly cited (T5 memory, unverified): out of combat HP regen is large per 3 s tick, in combat about 1%/tick.
  - Sitting (`/sit`): no source found that /sit speeds regen in FFXIV (it does not in my memory, T5). Sanctuary / inn effect on regen: not found (the sanctuary affects rested EXP only).
- Black Mage 7.x (T3 consolegameswiki Umbral Ice): Umbral Ice no longer increases MP regen; instead each Ice spell hit restores MP: 2500 / 5000 / 10000 at UI I / II / III, and Ice spells cost 0 in Umbral Ice. 7.2 removed the 15 s element timer (search snippet). Astral Fire: normal MP recovery stops (icy-veins guide / forum, T3/T5, not confirmed in 7.x wiki). Pre-7.0 (6.x): UI gave extra regen tick (3000/4500/6000 per tick per guide, T5 old). Because the client we target is 7.3 TC, use the 7.x behaviour: THM base-class Ice spell effect should be checked against the TC Action sheet descriptions (not done here).

---

## 5. Death / KO

- Weakness 衰弱 = Status **43**, Brink of Death 瀕死 = Status **44** (T1, Status sheet; same row ids as ours). Descriptions in TC 7.3 (T1): 43 "身體很虛弱，力量、靈巧、智力、精神均降低25%"; 44 "...均降低50%" (STR, DEX, INT, MND only; no HP loss). Both StatusCategory 2 (detrimental), CanStatusOff False, CanDispel False, IsPermanent False, MaxStacks 0, Icon 215010/215011. A third status id **455 生命衰弱** exists (T1, not examined).
- Duration (T3 consolegameswiki Weakness/Brink pages): **100 s** (was 120 s before 4.0), consistent with our INFERRED 100 s. Pre-4.0 numbers (15% / 30% incl. max HP) are obsolete.
- Escalation (T3): dying while Weakness is active and being raised gives Brink of Death. Healer Limit Break 3 revive: no escalation, only resets duration (Gamer-Escape/action description in TC GeneralAction 3: "以此復活時，身上本沒有衰弱狀態的隊員不會被附加衰弱狀態，身上已有衰弱狀態的隊員其衰弱的持續時間會重置回最大值", T1).
- Raise (T3 consolegameswiki Resurrect): Raise status lasts 1 minute; target gets accept/wait/decline prompt (timeout not stated, **GAP**); accepted raise: 20% max HP (MP after a few seconds), 5 s Transcendent, and the player is moved to the caster. Status 148 復活 and 1140 復活 exist (T1; 1755 限制復活 = Raise limiter). Our auto-accept (改編) is therefore a deviation: the original shows an accept dialog.
- Durability (T3 consolegameswiki Gear Durability): 2% per KO. (Condition percent; no duty/area exceptions found.)
- Return dialog, default home point per new character, duty wipe/return-to-start, enmity on death: **GAP** (consolegameswiki Death/Home Point pages 404). T3 snippet: Return in a duty goes to the start point of that location. Kawari (T4) gives default homepoint by starting town as Limsa 8 / Gridania 2 / Ul'dah 9 (Aetheryte row ids; ClassJob StartingTown T1: GLA 3 (Ul'dah), PGL 3, MRD 1 (Limsa), LNC 2 (Gridania), ARC 2, CNJ 2, THM 3, ACN 1; so the 1..3 mapping is 1 Limsa, 2 Gridania, 3 Ul'dah).
- Enmity on death: not found; standard behaviour (T5 memory) is monsters drop aggro, then reset and return.

---

## 6. Aetheryte attunement, Aethernet, teleport, Return

- Teleport (T1): Action 5 傳送 `Cast100ms` 50 = **5.0 s**, no recast; ActionCategory 11; `CanUseWhileMounted` true. Return (T1): Action 6 返回 cast **5.0 s**, `Recast100ms` 9000 = **900 s**, CooldownGroup 57; matches wiki (T3: 900 s overworld, no cooldown in instanced duties/PvP, learned on attuning the starting-city aetheryte, free of gil, cannot be used in combat).
- GeneralAction 8 返回 UnlockLink 1, GeneralAction 7 傳送 UnlockLink 4 (T1; unlock links = UnlockLink ids, Teleport learned on attuning the second major aetheryte per T3 wiki).
- Cost (T3 wiki): depends on number of zones crossed; no published numeric formula; old 999 cap removed in Endwalker. Discounts: favored destinations 50% (up to 3, 4 with companion app), own estate 25%, friend's 50%, Priority Aetheryte Pass 40%. Free: one-time passcode destination, Aetheryte Ticket, party-member free teleport. **GAP: numeric cost formula and the exact TC cost table** (TC client computes it; Aetheryte sheet has no cost column; the cost is in Warp-type sheets not read).
- Attunement cast time, interruption, messages: **GAP** (T3: attuning a main aetheryte adds it to Teleport; shards add to Aethernet; message "You have attuned yourself to all the Aethernet shards in Gridania.").
- Home point: Aetheryte interaction menu; Kawari default 8/2/9 by start city (T4).

---

## 7. Sprint, mounts, swim

- Sprint (T1): Action 3 衝刺 `Recast100ms` 600 = 60 s, CooldownGroup 56 (GeneralAction 4 Recast 56). TC description (T1): "戰鬥中的持續時間：10秒 非戰鬥中的持續時間：20秒 ※PvP任務內無法使用." Status 50 衝刺 (also 481/1342/1548 variants), description "移動速度提高", CanStatusOff False. Speed +30% (T3 consolegameswiki Sprint); on expiry Jog +20% out of combat, removed when enmity generated (T3); Sprint is removed by mounting, teleport, Return, entering a duty (T3). Applies in towns (no restriction found).
- Mount (T1): Action 4 坐騎 cast 1.0 s (`Cast100ms` 10), `CanUseWhileMounted` false. Mount sheet columns include `BaseMotionSpeed_Run/Walk` (0 in rows seen) and `FlyingCondition`/`IsFlying`; speed percent values are **not** in the sheet rows I read.
- Mount speed unlock (T1): `MountSpeed` sheet is 61 rows `{Quest, Unknown0, Unknown1}` mapping quest ids to speed steps (e.g. row 1 quest 66260 -> 353; row 3 66391; row 4 66503; row 5/6 66393). Wiki (T3 Mount_Speed 403/no numbers): ground enhancement I via MSQ quests, II via Riding Maps; flight needs "The Ultimate Weapon"; dive "In Soroban We Trust"; flying is faster than the fastest ground speed. Percent numbers (ground, flying) and swim/dive speeds: **GAP** (T5 memory: base ground mount +20%... unverified, do not use).

---

## 8. Item use

- Potion HP (T3 consolegameswiki Potion): recast **25 s**, HP +32% max (cap 160) NQ, HQ +40% (cap 200), HQ recast shows 22 s on the infobox.
- Stat medicines (T3): 270 s HQ / 300 s NQ recast (Gemdraught example, 30 s duration; NQ +8% cap 284, HQ +10% cap 355 at Lv100 grade).
- Food (T3 consolegameswiki Food): Well Fed 30 min; second serving extends to max 60 min (some Meat and Mead 90 min cap); only one meal at a time; each meal has its own percent and per-stat Max; +3% EXP bonus at all levels (event meals +4%). Status 48 進食 and 49 強化藥 exist in TC (T1; CanStatusOff False, both StatusCategory 1).
- Item use animation lock / use while casting: **GAP** (T5: ~0.7 s oGCD-class lock; items cannot be used while casting, are usable in combat).

---

## 9. Shops

- Gil cap 999,999,999 per character (T3 consolegameswiki Gil).
- Buyback: size and expiry **GAP** (T5 memory only: the NPC keeps the last sold items until you leave the shop). Sell price: HQ / durability / spiritbond effects **GAP**. Local Item sheet has price columns (PriceMid = buy, PriceLow = sell; HQ sale rule unknown).

---

## 10. Cancelling statuses by right-click

- T3: players can remove "most positive statuses" by right-click or `/statusoff`.
- T1 Status sheet (4380 rows, `CanStatusOff` column): 1295 rows true. Category 1 (beneficial): 924 flagged True vs 1476 not flagged; examples `衝刺` 50, `進食` 48, `強化藥` 49, `衰弱` 43, `瀕死` 44 all have CanStatusOff **False**, but in the real client food/Sprint are removable. So the CanStatusOff column alone is not the right-click predicate (it looks like a distinct permission, e.g. for statuses that normally are non-removable but flagged removable). Our current rule ("CanStatusOff true OR beneficial and not permanent") is consistent with these; IsPermanent+beneficial rows are only removable when CanStatusOff (e.g. 潛行 47 is permanent and CanStatusOff False).
- Detrimental (category 2) are not removable; 衰弱/瀕死 are not (T1 CanStatusOff False; T3 pages say they just expire). Limit of 30 statuses per target (T3).
- Exceptions/need confirmation in-client: Sprint, food, and role actions.

---

## 11. Guild join / class change

- T3: after reaching Lv10 on a first class (Disciple of War/Magic) the other guilds open; the class quest at Lv10 of the first class... (consolegameswiki Guild). Jobs: PLD, MNK, WAR, DRG, BRD, WHM, BLM need their base class at Lv30 plus a class quest, then equip the soul crystal / weapon (T3 Job page). Level shared between class and job.
- T1 ClassJob: PLD UnlockQuest 66591, Prerequisite 66596; MNK 66597 / 66602; WAR 66585 / 66590; DRG 66603 / 66608; BRD 66621 / 66626; WHM 66615 / 66620; BLM 66609 / 66614 (quest ids; first quest per job; Prerequisite is the ClassJob's job quest chain precondition). Classes have no UnlockQuest and `StartingTown` is only meaningful for them.
- Receptionist menu states and armoury-chest behaviour on class change: **GAP** (T3 Armoury Chest page only says unused gear is kept there). Cross-class actions were removed in 4.0 (T3).

---

## 12. Duty / Duty Support

- Level Sync (T3 Level_Sync): automatic when above the duty level, downward only; actions above the synced level are unavailable except role actions; HP/damage/healing scaled; item level sync caps gear (e.g. class Lv50 cap ilvl 130); materia ignored when synced down; Duty Support: level sync cannot be disabled, NPCs match the minimum level.
- Time limit: dungeons 90 min (T2/T3 Lodestone listing via snippet; Gamer Escape Ghimlyt Dark 90 min). Loot: coffers appear after bosses (T3); with Duty Support there is no rolling against other players and fewer drops (T3). Regular enemies give no EXP in dungeons; EXP is given on boss kills (T3).
- Exit countdown after completion, Duty Complete banner, solo chest handling: **GAP** (T5 memory: 15 min countdown; unverified).

---

## Adaptations to re-check (docs/original-client-play.md E19-E20)

| Item (marked in the doc) | Finding | Tier |
|---|---|---|
| Monster HP rule original-front-monster-hp-v2 (implementation_choice, 15 s x DPS) | Original Lv1 mobs have ~44 HP (Mappy mode) vs our 1111; Lv1 THM hit roughly 15-30 per cast so ~2-4 casts. v2/v3 are design choices; no TC sheet carries HP. Keep as implementation_choice. | T3/T5 |
| player-choice-target-v1 | Behaviour choice; nothing to verify in sheets. | n/a |
| Shop sell by container+slot (INFERRED) | No source; check in client. | - |
| Buyback 10 stacks, cleared on zone change (INFERRED) | Size/expiry **not confirmed**; original list expiry unknown. | GAP |
| Status removal rule (INFERRED, bridge test) | Consistent with Status sheet: 衰弱/瀕死 CanStatusOff False; beneficial ones removable in real client although the flag is False. | T1+T3 |
| Mount speed link quests "UnlockLink" (改編) | Real mapping is `MountSpeed` sheet (Quest -> Unknown0/Unknown1); consider using it directly. | T1 |
| Trait.Quest marked at level (改編) | Not examined. | - |
| Flight enabled for all ARR fields (TEST AID) | 5.3 enabled ARR flight (T3), still needs "The Ultimate Weapon" quest / aether currents; a test aid, keep flagged. | T3 |
| Rest regen +10% HP/3 s out of combat, +1% in combat (MEASURED our rule / INFERRED) | Original HP/MP tick sizes **not found**; MP: 2% (200) per 3 s in combat in 5.0 guides; keep as implementation_choice. | T3/T5 gap |
| Combat MP +200 not added (implementation_choice) | In 7.x THM/BLM regen is via Ice spell hits (2500/5000/10000), not time, so not adding is defensible; non-BLM jobs get ~2%/3 s (T3 5.0). | T3 |
| Return point: ACS 507 (REFERENCE) | Return cast 5 s, recast 900 s, home point unaffected; T1. | T1 |
| Raise: auto-accept, Weakness 43 (改編) | Original shows accept/wait/decline prompt (Raise lasts 1 min), accepted raise = 20% HP, Transcendent 5 s; Weakness 43 for 100 s (T3). Dialog timeout not found. | T3 |
| Weakness 100 s (INFERRED) | Confirmed 100 s (T3). Stat penalty now implemented? Original: STR/DEX/INT/MND -25% / -50% (T1). | T1/T3 |
| Durability loss (改編, OPEN) | 2% per KO (T3). | T3 |
| Default return point by start city 8/2/9 (Kawari) | T4 only; 1/2/3 mapping from ClassJob StartingTown T1 is consistent. | T4 |
| Item recast ACS 16 {58,0,2500}, potion 25 s HQ -10% (INFERRED) | 25 s NQ confirmed; HQ about 22 s (infobox) = -12%, close. HP 32% cap 160 / HQ 40% cap 200 (T3). | T3 |
| Food repeat extension (cap two durations from now) | T3: two servings -> 60 min, cap 90 min with Meat and Mead. Our cap is roughly right. | T3 |
| 暴擊/耐力/直擊 +1 food stats no combat value (gap) | Food gives % of stat with a max cap (T3). | T3 |
| Sprint 10 s/20 s, +30% | T1+T3 confirmed. | T1 |
| Quest availability SUPPORTED_CAPABILITIES (D) / weapon class change OPEN (E) | Class change by equipping weapon/soul crystal confirmed (T3). | T3 |
| Duty name blank, timer, chest (F) | 90 min timer, chest after boss (T3); completion sequence not found. | T3 gap |

## Could not find (sources checked)
- Level HP / MAIN level-mod for Lv1-49; actual starting HP; (checked: akhmorning levelmods (JS), Google docs 1OpfKYmf (5.0), planner xivconstants (Lv50+), consolegameswiki Stats/Starting_Attributes/Vitality, local ParamGrow Col7 = not player HP).
- Base EXP per kill, level-difference table, chain percentages (checked consolegameswiki EXP/Experience_Points, forum Exp Bonuses, xivapi ParamGrow).
- Regen tick sizes, aetheryte attune cast time, teleport gil formula, Return/death dialogs, raise dialog timeout, default home point (consolegameswiki Death/Home_Point pages 404; Lodestone/灰機 not reachable).
- Mount speed percentages, swim speed, item animation lock, buyback size/expiry, HQ/condition sell price, guild receptionist menus, duty-complete sequence.
