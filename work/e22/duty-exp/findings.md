# Duty-completion EXP in local TC 7.3 sheets (2026-12-08)

## Method / column layout
- Reader: tools/job_audit/local_excel.py read_sheet(TABLES,"InstanceContent") with no schema (schema loader
  fails on array fields). Physical-offset column index == EXDSchema field index after flattening arrays
  (schema copy: state/test-work/story-schemas/InstanceContent.yml; also xivdev/EXDSchema, T3).
- Layout used (uint32 cols 0-11, uint16 cols 12+): 0 NewPlayerBonusGil, 1 NewPlayerBonusExp, 2 FinalBossExp,
  3 Unknown0, 4-8 BossExp[0..4], 9 InstanceClearExp, 10 InstanceClearGil, 11 InstanceContentRewardItem,
  12 NewPlayerBonusA, 13 NewPlayerBonusB, 14-16 FinalBossCurrencyA/B/C, 17-31 BossCurrencyA/B/C[5].
- CFC -> IC link: CFC Content column (physical Column54) = InstanceContent row id; IC Column47 links back to
  the CFC row (4->IC4, 2->IC2, 3->IC3, 56->IC20001, 66->IC20011). Verified both directions (T1).

## Raw values (T1, local sheet)
| CFC | IC | Name | BossExp[0..2] | FinalBossExp | ClearExp | ClearGil | NPB Gil/Exp | Unk0 | RewardItem |
|---|---|---|---|---|---|---|---|---|---|
| 4 (ter 1036) | 4 | 沙斯塔夏溶洞 | 3525,3525,3525 | 12925 | 23500 | 400 | 2500/2100 | 18800 | 6 |
| 2 (ter 1037) | 2 | 塔姆・塔拉墓園 | 3680,3680,3680 | 13480 | 24500 | 400 | 2600/2200 | 19600 | 78 |
| 3 (ter 1038) | 3 | 銅鈴銅山 | 6060,10610 | 13640 | 30300 | 400 | 2700/2700 | 24200 | 0 |
| 56 | 20001 | 伊弗利特討伐戰 | none | 174 | 0 | 0 | 1500/90 | 0 | 0 |
| 66 | 20011 | 莫古XII世殲滅戰 | none | 1170 | 0 | 0 | 0/0 | 0 | 29 (NPBA 60, FinalBossCurrencyA 12) |
All BossCurrencyA/B/C are 0 for all five. Sastasha has a 3rd BossExp slot filled (3 EXP-awarding kills).

## Interpretation
- Dungeon: ClearExp (col 9) is the total of BossExp[] + FinalBossExp. Sastasha 3*3525+12925=23500 exactly;
  Tam-Tara 24520 vs 24500 and Copperbell 30310 vs 30300 (rounding, T1). Per-boss EXP is awarded at each boss
  kill; the final-boss share is FinalBossExp. InstanceClearGil 400 is gil on clear.
- Web cross-check (T3, consolegameswiki Sastasha): Base EXP 31,290; Denn 17,234; Madison 4,700 (x2 fights);
  Chopper 4,656. Ratio to local sheet = 4/3 (12925*4/3=17233, 3525*4/3=4700, 23500*4/3=31333~31290).
  So sheet values are the base before a x1.333 multiplier (source of multiplier unknown; INF = a global
  EXP-rate / level-scaling factor applied by the client or server, or the wiki uses a newer sheet).
- Chopper 4,656 differs from 3525*4/3=4700 by 44 (wiki figure may be a per-fight rounding; unresolved).
- Trials (CFC 56, 66): FinalBossExp is small (174 / 1170) and ClearExp is 0; these are the EXP for the
  trial's single kill at the fixed level, not a dungeon-style total. Moogle XII (IC20011) also carries
  FinalBossCurrencyA=12 (likely tomestone/currency item; which currency not resolved, INF) and RewardItem 29.
- Unknown0 (col 3) is ~0.8*ClearExp for 4 and 2 (18800/23500=0.8, 19600/24500=0.8) and 0.8 for 3
  (24200/30300=0.80); likely a reduced-rate/other-scenario total (INF, meaning unconfirmed).
- NewPlayerBonusExp/Gil are the first-clear-for-new-player (Mentor/roulette-style bonus) figures (INF).

## Confidence
- Column positions and values: T1. FinalBossExp/BossExp/ClearExp meaning: T1 arithmetic + T3 wiki match.
- x1.333 multiplier, Unknown0, NewPlayerBonus*, currency identity: INF/unknown.

## Remaining unknowns
- Whether a 4/3 factor exists in-game for these duties at Lv15-17 (reproduce with client EXP-gain log).
- Which currency FinalBossCurrencyA=12 and InstanceContentRewardItem rows (6, 78, 29) pay; read
  InstanceContentRewardItem sheet if needed (not read here).
- Recommended use: take ClearExp as the "base completion EXP", split by BossExp/FinalBossExp, apply the
  measured multiplier after confirming in client.
