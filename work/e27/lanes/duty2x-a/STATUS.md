# Lane duty2x-a STATUS (2026-12-12, HEAD f353b0fe)

Scope: 2.1-2.3 dungeons CFC 17-25. Patch split is INFERRED: no local patch field; web (consolegameswiki Patch_2.1/2.2/2.3) lists 2.1 = Pharos Sirius, Copperbell Hard, Haukke Hard; 2.2 = Lost City of Amdapor, Halatali Hard, Brayflox Hard; 2.3 = Hullbreaker Isle, Tam-Tara Hard, Stone Vigil Hard. It matches the sheet item-level tiers 48/55/70 and the CFC order 17-25. 2.4+ (CFC 26, 28...) belongs to lane duty2x-b; no overlap. Nothing in the main tree was touched.

## Patch
`duty2x-a.patch`: 12 NEW files, all under `data/original-client/duties/e27-2x-a/` (`git apply --check` from repo root: OK). `duty-17..25.json`, `register.json`, `check_e27_2x_a.py`, `test_check_e27_2x_a.py`. Rebuild script (not in patch, needs the 1.7 GB evidence DB): `build_e27_2x_a.py --repo --db --out`.

## Switches
All inert. Every file: `registered:false`, `enabled:false`, `completion.finalDeathBinding:null`, `clearSequence:[]`. MEASURED inertness: `DutyCatalog.Load` (src/Reimagined.Runs/ClientDuties.cs:24-30) reads `duties/index.json` and only the files it names; `duty_flow.py:139` opens `cfc-<n>.json`; tools/check_duty_data.py goes through index.json. Nothing enumerates the folder. Files are named `duty-N.json`, not `cfc-N.json`.

## Result
| CFC | TC name | patch | party/lv/ilvl | final boss (BNpcName) | state |
|---|---|---|---|---|---|
| 17 | 領航明燈天狼星燈塔 | 2.1 | 4, Lv50, ilvl 48 | 2265 賽蓮, base 2287 (rank 2) | registered-inert, name confirmed |
| 18 | 騷亂坑道銅鈴銅山 | 2.1 | 4, 50, 48 | 2289 復仇者 烏拉諾斯, base 2386 | registered-inert, confirmed |
| 19 | 惡靈府邸靜語莊園 | 2.1 | 4, 50, 48 | 2346 哈利卡納蘇斯, base 2419 | registered-inert, confirmed |
| 20 | 紛爭要地布雷福洛克斯野營地 | 2.2 | 4, 50, 55 | 2547 6號哥布林坦克, base 2796 | registered-inert, candidate |
| 21 | 劍鬥領域日影地修練所 | 2.2 | 4, 50, 55 | none: IC link 1197 conflicts | held |
| 22 | 腐壞遺跡無限城市街古跡 | 2.2 | 4, 50, 55 | 2564 迪亞布羅斯, base 2684 | registered-inert, confirmed |
| 23 | 財寶傳說破艦島 | 2.3 | 4, 50, 70 | 2904 克拉肯 (last objective = arms and tentacles) | held |
| 24 | 慘劇靈殿塔姆・塔拉墓園 | 2.3 | 4, 50, 70 | 2860 雄壯的阿維爾, base 3059 | registered-inert, candidate |
| 25 | 激戰城塞石衛塔 | 2.3 | 4, 50, 70 | 2774 吉魯維伽諾斯 (name only) | held |

Counts: 6 registered-inert (4 confirmed name, 2 candidate), 3 held. Party 4 = 1 tank/1 healer/1 melee/1 ranged (role order INFERRED); level sync 50, item-level sync 110, 90 min, undersized allowed; NPC companions fill (no Duty Support row exists: `dawn: []`).

Unlock (Quest sheet `InstanceContentUnlock`, MEASURED; all require 70058): 17 = 66744 魅惑航路的歌聲; 18 = 66752 逝於銅鈴銅山; 19 = 66751 食人莊園; 20 = 66947 再次陷入困境的盟友; 21 = 66946 挑戰日影地修練所 (also requires CFC 7 cleared); 22 = 66925 腐朽魔都. Defined by gap-unlock-1 / gap-data-2 / gap-unlock-2: referenced only, not redefined. 23/24/25: a full Quest sheet scan finds no `InstanceContentUnlock`; entry quests 67062 霧過天晴破艦島, 67060 靈殿昏暗的深處, 67061 夙願得償 (INSTANCEDUNGEON param, data/original-client/quests/unlocks.json; prev 70058). Not defined by any lane (grep). Clear-gated: 66745 照亮航路的藍星 has `InstanceContent[0]=17`; its seq/result are OPEN (no local definition).

## Evidence labels
- MEASURED: CFC row values via catalogue/duties.json; InstanceContent columns (Column34-47, Column38 boss link), InstanceContentTextData rows 39..40 ranges; BNpcName text, BNpcBase ModelChara/rank, ModelChara rows (re-read by the checker); Quest sheet names, PreviousQuest, InstanceContentUnlock, InstanceContent[0]; legacy Sapphire layout instance ids/positions, BossMod module metadata, Lodestone boss order, quest objective marker rows (evidence DB, read-only, stored in the files).
- INFERRED: patch split; IC Column38 = final boss (holds for 17/18/19/22 where objective text agrees; 0 for 23-25; wrong-looking for 21); 6號哥布林坦克 = Lodestone "Gobmachine G-VI"; role order; objective vs speech split of text rows; hard-mode entry via quests.
- OPEN: see below.
- Evidence tier: all bases/placements are legacy Sapphire layout rows (old repository), 0 native BattleNPC, 0 mappy rows, 0 ACT sessions for these 9 territories, no encounter file under data/original-client/spawns/encounters. Weaker than duty-1/duty-2 observed bases. No layout rows at all for 365 (CFC 25). BossMod NameID is reference only (it gives 2259 for Zu on base 2292).
- Traps recorded: 賽蓮 rows 1417/2265, 哈利卡納蘇斯 2346/5633; helper 434 carrying 2265/2547 rejected; 19: 阿芒迪娜女士 2917 (base 2420, same group and ModelChara 18) rejected as credited body; objective texts differ from sheet names (復仇者烏拉諾斯 vs 復仇者 烏拉諾斯; 卡托佈雷帕斯 vs 卡托布雷帕斯): display always from BNpcName.

## OPEN
All nine: death -> duty clear trigger; arrival PopRange; coffers, clear banner, exit and return-reward flow; whether the nameplate shows the sheet name; ContentTodo (subrow sheet, not read). 21: final actor (穆穆艾珀 2602 vs gladiator group) and what 1197 means. 23: single clear event (arms/tentacles vs Kraken). 24: native confirmation of the final. 25: base and placement. 23-25: how Duty Finder unlocks them. 17: 66745 steps.

## Ran
- `build_e27_2x_a.py` (python -I -B -X utf8, read-only; output in scratch).
- `check_e27_2x_a.py`: 9 files, 0 issues, Quest sheet checked. `test_check_e27_2x_a.py`: 15 tests OK (clean data, states, 12 negative mutations incl. helper-as-final, held-with-final, name/rank/IC link/text/party/quest mutations).
- `git apply --check` from repo root: OK.
- Not run: .NET, run-suites, check_enemy_names.py (does not read duties/), any game or server.

## Shortest live measurement
In a duty run of 17 (then 18, 19, 22): log the actor Name/Base/spawn id at the last boss death and whether the clear banner and exit appear; for 21, 23 and 25 first record which actor's death ends the fight. For 23-25 note how the duty becomes selectable.
