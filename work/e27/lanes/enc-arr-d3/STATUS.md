# enc-arr-d3 STATUS (2026-12-12/13)

Patch `enc-arr-d3.patch` (8 new files, LF, `git apply --check` from the repo root passes at HEAD 182ae008): `data/original-client/encounters/e28-arr-d3/cfc-{9,11,12,13,58}.json`, builder and checker in `tools/e28/enc_arr_d3/`, `tests/E28EncArrD3/test_enc_arr_d3.py`.

## Scope mapping (sheet names only)
The task names do not all match TC rows. CFC 9 = 古代遺跡喀恩埋沒聖堂 (1267, Lv35), CFC 12 = 流沙迷宮樵鳴洞 (1303, Lv38; Cutter's Cry), CFC 11 = 對龍城塞石衛塔 (1042, Lv41), CFC 13 = 山中戰線澤梅爾要塞 (171, Lv44), CFC 58 = 迦樓羅討伐戰 (1047). 「天然要害」 is the prefix of 沙斯塔夏溶洞 (Lv15, out of range) and 「奧拉姆地下靈殿」 matches no TC row (地下靈殿 is 塔姆・塔拉墓園 Lv16; 黃金谷 Lv47 is above the range). None of those were authored.

## Per duty (MEASURED unless stated)
| CFC | bosses (BNpcName, verbatim) | ability source | timeline |
|---|---|---|---|
| 9 | 1567 巨齒牛頭魔, 1569 聖堂守護者, 1570 審判化身 (final = InstanceContent Column38 1570) | bossmodreborn/bossmod_original D081-D083, ids 42229-42248 all named in the TC sheet | OPEN (TrivialPhase) -> 改編 cooldown fallback; Mortal Ray/platform and verge sequence notes INFERRED |
| 12 | 1585 靈蟻禁軍公主, 1589 巨型地道蠕蟲, 1590 奇美拉 (final = Column38 1590) | bossmodreborn D091-D093, ids 44226-44245 (7.3 rework, named in sheet); the pre-rework bossmod_original D09 file and cactbot ids 450/5A2 were NOT used | worm: BottomlessDesert -> 7 pillars 0.9 s apart -> Earthbreak INFERRED; rest OPEN |
| 11 | 1677 丘都尤都, 1678 柯西切, 1680 足枷冰龍 (final = Column38 1680) | bossmod D101-D103 (1461/14535/1455 bases agree with the dataset) | Typhoon line speed INFERRED; rest OPEN |
| 13 | 1397 全視之眼, 1415 陶拉德, 1396 巴特拉爾 (final = Column38 1396) | none usable: the only modules are the 7.4 rework, ids 45567-45583 are blank rows in the TC sheet | web-sourced, to verify (consolegameswiki Dzemael page): ability names/effects only; action ids, bases, Taulurd/Batraal placement OPEN; fallback = auto-attack only |
| 58 | 1644 迦樓羅 (+ adds 剛羽 238/688, 石塔 237 x4) | bossmod T03GarudaN ids 656-667 all named | phase order and HP thresholds web-sourced, to verify (consolegameswiki The_Howling_Eye); intervals OPEN |

Cross-checks run by the builder: bossmod OID equals a dataset BNpcBase for the same BNpcName in every case (18298/18300/18302, 18683/18687/18688, 1461/14535/1455, 239) = MEASURED agreement, identity for TW INFERRED; legacy boss placements lie within 25 m of the module arena centre for the 9/11 bosses that have centres (1.0-11.8 m). Sheet cast vs bossmod comment disagreement is recorded per ability: 42244 邊緣結界 sheet 4.0 s vs bossmodreborn 2.2 s (sheet wins). Trash: 47/30/54/33/5 packs (legacy and observed families kept apart, single-linkage 12 m INFERRED); trash abilities are OPEN (monster-skills.json has none of these names) -> auto-attack 870 only. HP: no observation exists for any of these bosses (stats_monster_hp_* and Kawari planmap checked, ints compared as strings); fallback = monster-hp-v3 maxHp at level x5 (mid) / x9 (final), 改編 implementation_choice. Loot rows: loot.json dungeonSources filtered by cfc (community Global data, probabilities not TC-verified); 58 has none. Exp/gil columns from InstanceContent (meaning INFERRED, same mapping as cfc-11.json).

## Web (identification only)
ffxiv.gamerescape.com returned 403. https://ffxiv.consolegameswiki.com/wiki/Dzemael_Darkhold (ability names/effects, pre-7.4 differences, no cast times) and https://ffxiv.consolegameswiki.com/wiki/The_Howling_Eye (Garuda phases; no cast times, no Satin Plume/Monolith text). All adopted as web-sourced, to verify. No local path or private data was sent.

## Ran
- Builder against the real sheets/zip into a scratch tree, then checker `--selftest`: 5 files, 0 issues, 8/8 negative controls; unittest 2/2 OK in a scratch copy (tools/job_audit/local_excel.py + schemas + the 5 encounter datasets). `git apply --check` passed.
- Not run: any .NET, server, game, run-suites, tools/job_audit/check_enemy_names.py. Nothing seen in the client.

## OPEN
Death-to-clear trigger and chest/exit flow (duty lanes); all timers outside the listed INFERRED/web items; 13 pre-rework ids/bases/placements; 12 and 171 7.3 positions (loader spawns legacy ambient only); trash abilities; boss HP; client nameplate text.
