# Lane blk-duty-bosses STATUS (2026-12-12, HEAD 10037f07)

Scope: the 13 of 17 2.0 required duties without a confirmed final boss in the review (work/e26/review/codex-round2-review.md:13): CFC 58, 15, 16, 830, 27, 32, 72, 77, 79, 59, 60, 61, 84. CFC 57 was added because its tracked `duties/cfc-57.json` also has `bosses: []`. Inputs were work/e26/plan/duty-bosses.md and lanes duty-1, duty-2 and duty-3. work/codex/takeover2 has no folder for this lane. Nothing in the main tree was touched.

## Patch
`blk-duty-bosses.patch` has 16 NEW files. `git apply --check` from the repo root passes.
- `data/original-client/duties/blk-duty-bosses/boss-<cfc>.json` (14 files). Each holds a `bosses` array in the loader shape (`role` mid|final, `bnpcNameId`, `tcName`), in boss order. Each boss also carries credit bases (ModelChara, rank), observation clusters, legacy groups and layout rows, web identification, BossMod refs, `rejectedForDeathCredit`, `notSequenced`, objectives and `open`. Every file has `registered:false`, `clear.trigger:"OPEN"` and `finalDeathBinding:null`.
- `tools/duty_audit/check_blk_duty_bosses.py` is the checker. It enforces these rules:
  - tcName equals BNpcName Column0, and the CFC name equals ContentFinderCondition Column0.
  - A credit base exists, is not ModelChara 480, and has rank 2 for a final or 6 for a mid boss.
  - Each credit base is observed for that name in cfc-N.json.
  - placeNameId equals TerritoryType Column9.
  - The Garland id decodes to the boss's name id, and the zone flag agrees with the sheet.
  - Objective texts equal InstanceContentTextData.
  - The loader filter holds, there is exactly one final and it comes last, and the inert state holds.
- `tests/BlkDutyBosses/test_blk_duty_bosses.py` has 17 tests: clean data, the loader shape, the helper and legacy rejection lists, the recorded same-text rows, and 13 negative mutations. One mutation rebinds 72 to 2505: the name rule alone does not catch it, but the observed-base and web-decode checks do.
- The lane folder also holds `build.py`, which regenerates the data (`build.py OUT_ROOT`, read-only inputs), and `survey.py`. Neither is in the patch.

## Result (boss order; final last)
| CFC | duty (TC) | sequence (BNpcName, credit base) | final verdict |
|---|---|---|---|
| 57 | 泰坦討伐戰 | final 1801 泰坦 / 246 | confirmed |
| 58 | 迦樓羅討伐戰 | final 1644 迦樓羅 / 239 | confirmed |
| 15 | 神兵要塞帝國南方堡 | mid 557 魔導死神改 / 14538 -> mid 2116 魔導先鋒強襲型 / 14541 -> final 2118 莉維亞・薩斯・尤尼烏斯 / 14542 | confirmed |
| 16 | 最終決戰天幕魔導城 | mid 2134 魔導巨兵二型 / 14450 -> mid 2135 尼祿・托爾・斯卡艾瓦 / 14451 -> final 2136 蓋烏斯・范・巴艾薩 / 14453 | confirmed |
| 27 | 凜冽洞天披雪大冰壁 | mid 3038 冰錐萬迪爾 / 3335 -> mid 3040 雪人 / 14711 -> final 3044 芬里爾 / 14713 | confirmed |
| 32 | 幻龍殘骸密約之塔 | mid 3369 獨爪妖禽 / 14631 -> mid 3373 魔導砲艇 / 3688 -> final 3374 幻龍米德加爾特 / 14634 | confirmed (nameplate may show ???) |
| 830 | 究極武器破壞作戰 | final 2137 究極武器 / 14592 (phase-1 body 14587 rejected) | confirmed-name-local; terminal body INFERRED |
| 72 | 真 利維坦殲滅戰 | final 2550 利維坦 / 2663, 2695 | confirmed (conflict resolved to 2550) |
| 77 | 真 拉姆殲滅戰 | final 2832 拉姆 / 2987 | confirmed |
| 79 | 真 濕婆殲滅戰 | final 2994 濕婆 / 3100 | confirmed |
| 59 | 真 伊弗利特殲滅戰 | final 1185 伊弗利特 / 209 | confirmed (copies share base) |
| 60 | 真 泰坦殲滅戰 | final 1801 泰坦 / 247 | confirmed |
| 61 | 真 迦樓羅殲滅戰 | final 1644 迦樓羅 / 242 | confirmed |
| 84 | 那布里亞勒斯討伐戰 | final 3287 那布里亞勒斯 / 3649 | confirmed |

Verdicts:
- `confirmed-name; base-to-territory from local legacy/observation only (web place shared)` is used for 57, 58, 59, 60, 61, 72, 77 and 79. The Garland place is shared with other territories, so the web cannot separate normal from hard.
- Each boss records `sameTextRows`, and `rejectedForDeathCredit` lists the helpers and legacy bases, taken from both the observation clusters and the legacy groups.
- The "0 native BattleNPC" claim and the 60 ACT death are quoted from Codex native-audit and from duty-bosses.md. They were not re-read (`quotedNotReread`).

"confirmed" requires three things:
1. The TC name row text matches (MEASURED).
2. The credit base is observed in this territory with that name id (MEASURED, duties/cfc-N.json observation clusters).
3. An independent web identification decodes to the same name id, with a Garland zone equal to the territory's PlaceName (TerritoryType Column9).

It is a name/base identification only. The death-to-clear trigger is not confirmed.

## Evidence
MEASURED, from local data read by build.py and re-read by the checker:
- BNpcName texts, and BNpcBase Column3/Column10 for every credit and rejected base.
- TerritoryType Column9. PlaceName 260/430/404/418/1334/361/359/357/1363/1399/1390/457/477.
- InstanceContentTextData objectives:
  - 15: 33500-33505, 到達/突破中央交叉路 -> 第五封鎖區 -> 到達閱兵場 -> 打倒莉維亞.
  - 16: 32910-32915, 軍團長室 -> 斯卡艾瓦研究室 -> 斜行升降機 -> 打倒蓋烏斯・范・巴艾薩.
  - 27: 6800-6804, ending 打倒芬里爾.
  - 32: 7500-7503, ending 打倒???.
- Observation clusters and legacy groups come from duties/cfc-N.json. Sapphire legacy rows come from sapphire_legacy_layouts:
  - 57 4039257, 58 4246177, 60 4145873, 61 4261623, 77 4712010, 79 4738615 (name 0).
  - 72 4600253/4600405, and 59 3292760 plus 3640608-15.
- Lodestone boss order (local table) is Wandil, Yeti, Fenrir for 27 and Einhander, Magitek Gunship, Midgardsormr for 32.
- BossMod modules (reference only): D131-133 for 15, D141-143 for 16, D261-263 for 27 and D291-293 for 32.

Rank pattern (MEASURED on these 14 duties): every final credit base is rank 2, and every mid boss is rank 6. The checker enforces it.

Correction to duty-1 STATUS: the trial InstanceContent rows are not the CFC ids.
- CFC 57 and 58 are IC rows 20002 and 20003, and 59/60/61 are 20004-20006. Column38 is 0 there.
- Column38 is also 0 for all 14 duties here, read through each cfc file's instanceContentRow. 16 is IC 86 and 830 is IC 20082.
- duty-1 read IC rows 57 and 58 (6089 保鑣 and 6910). Rows 59-61 give 玄武/究極神獸/齊天大聖. These belong to other contents.

WEB (identification only; no private data in queries). The Garland Tools mob JSON uses id = BNpcBase*10^10 + BNpcName and z = PlaceName. That reading is INFERRED, but it holds for every id fetched.
- https://www.garlandtools.org/db/doc/mob/en/2/2390000001644.json and .../2420000001644.json: Garuda, z 361.
- .../2460000001801.json and .../2470000001801.json: Titan, z 359.
- .../2090000001185.json: Ifrit, z 357.
- .../29870000002832.json: Ramuh, z 1363.
- .../31000000002994.json: Shiva, z 1399.
- .../36490000003287.json: Nabriales, z 1390.
- .../14380000002118.json: Livia Sas Junius, z 260.
- .../14410000002136.json: Gaius Van Baelsar, z 430.
- .../26630000002550.json: Leviathan, z 1334.
- Search https://www.garlandtools.org/api/search.php?text=<name>&lang=en&type=mob:
  - Leviathan: only 2550, on bases 2663 and 2802, plus tail 2551. There is no 2505.
  - Black Eft: 18820000000557, z 260.
  - Magitek Vanguard: 18830000002116 F-1, z 260.
  - Colossus: 19720000002134 Mark II, z 430, and 18840000002117 Rubricatus, z 260.
  - Nero tol Scaeva: 14370000002135, z 430.
  - Wandil: 33350000003038. Yeti: 33380000003040. Fenrir: 33420000003044. All at z 404.
  - Einhander: 36860000003369. Magitek Gunship: 36880000003373. Midgardsormr: 36900000003374. All at z 418.
  - Ultima Weapon: 19740000002137 at z 430 and 23190000002137 at z 477. 477 belongs to territory 348, not 1048 (place 457), so the web gives no 1048 match.
- Garland gives HTTP 404 for 26630000002505, 26950000002550, 145420000002118 and 30440000003044. Garland keeps legacy bases. The 7.3 credit bases (145xx) come from local observation, not from the web.
- Gamer Escape was not used (Cloudflare blocks fetches, per memory note). No other site was needed.

INFERRED:
- The terminal body: 830 14592 (phase 2) and 72 2663 vs 2695.
- Mid-boss order for 15 and 16 (objective rooms plus BossMod numbering plus layers mboss_02/03).
- 59's eight-point 209 ring as Crimson Cyclone copies.
- Garland id and zone decoding.
- For shared places (361 = 294/297/834/1047, 359 = 293/296/954/1046, 357 = 292/295/592/1045, 1334 = 281/359), the web cannot separate normal from hard. The base-to-territory link comes from local legacy and observation.

Resolved conflicts:
- **72**: the name is 2550. Local observation puts it on bodies 2663 (9 rows) and 2695 (4), and the aggro list says 2550. Garland has only 2550. 2505 (the BossMod label) appears in 281 only on ModelChara 480 helper 2765, so it is rejected. Base 2802 is not observed in 281.
- **15**: 2117 魔導巨兵改 (legacy 1884, mboss_01; Garland z 260) has no 7.3 observation and no BossMod module, so it is left out of the sequence (notSequenced, OPEN).
- **27**: 3220 北境短尾雕 (BossMod D260, rank 3) is not on the Lodestone list, so it is left out.

OPEN:
- The death -> duty clear trigger for all 14.
- The spawn id of the final actor at death.
- 830: whether the clear follows the 14592 death or the scripted 究極魔法 ending.
- 32: the nameplate text.
- 84: which arena holds the final.
- 59: the main body vs the copies (same base).
- 15: ModelChara 0 on 557 bodies.
- 72: which body ends the fight.
- Placement is legacy or observation only: there are 0 native BattleNPC placements.

## Ran
- survey.py and build.py (read-only).
- `git apply --check` from the repo root: OK.
- In scratch (a `git archive HEAD` subset with the patch applied): checker 14 checked, 0 issues; tests 17/17 OK.
- The combined apply with the duty-1/2/3 and duty2x-a/b/c FINAL patches passes, and the checks pass on that tree.

Not run: the game, any server, .NET, run-suites, tools/job_audit/check_enemy_names.py. That script does not read duties/; this checker applies the same name rule.
