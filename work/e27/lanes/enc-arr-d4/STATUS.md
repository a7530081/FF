# STATUS: enc-arr-d4 (2026-12-13, HEAD aea32d93 at the last apply check)

## Scope (INFERRED mapping; the task labels match no local row)
- 帝國南方堡外圍激戰: no duty row has that name. CFC 15 神兵要塞帝國南方堡 (territory 1043) is taken. The quest text that mentions an assault force from 帝國南方堡 (quests/definitions-e25d.json journal line, 艾德爾斯坦 step) has `startsQuestBattle: null` in the checked steps; the 艾莉娜・羅阿耶 battle in work/e26/plan/questbattle-enemies.md line 2176 is the QuestBattle with 帝國南方堡 reinforcements, and belongs to the enc-arr-qb lane. Not covered here.
- 最終決戰天幕魔導城 = CFC 16 verbatim (1044). 國防聯軍 appears locally only as the Grand Company (npcs/132.json), not as a duty; "final trials" read as CFC 830 究極武器破壞作戰 (Ultima Weapon) and the 2.x extreme trials 59/60/61 (真 伊弗利特/泰坦/迦樓羅殲滅戰) and 77 (真 拉姆殲滅戰). "Remaining required" read as duties whose `duties/cfc-N.json` has `bosses: []` and a BossMod module: 27, 32.
- Deliberately NOT authored (siblings own them): 56 伊弗利特討伐戰 (enc-arr-d1), 57 泰坦討伐戰 (enc-arr-d2), 58 迦樓羅討伐戰 (enc-arr-d3). An earlier draft of this lane had them; they were removed so there is no duplicate. Also not done: 72 (name conflict), 79/84 (no BossMod module).

## Patch (13 new files, LF, `git apply --check` rc 0; sha256 in READY.md)
`data/original-client/encounters/e28-arr-d4/{15,16,27,32,59,60,61,77,830,index}.json`, `tools/e28/build_enc_arr_d4.py`, `tools/e28/check_enc_arr_d4.py`, `tests/E28EncArrD4/test_enc_arr_d4.py`. Per duty: `bosses[]` (order, role, name id and text, `creditBases`, `placements`, `hp`, `abilities[]` 240 rows in total, `actors[]`, `adds`, `timeline[]`, `phases[]`, `fallback.bodies[]`, `winCondition`), `trashPacks[]` (dungeons), `observedOnly[]`, `excludedActors[]`, `speech`, `coffers`, `clear`, `open[]`. Schema is this lane's own (`e28/encounter`); the repo has no `data/original-client/encounters/` folder, the sibling lanes use the same folder pattern with their own keys (d1: `fallbackRotation`, x2-d2: `x_d2`); keys were not aligned.

## Fallback rotation (rewritten after review)
`fallback.bodies[]`: one body per BossMod module (CFC 830 has two, bases 14587 and 14592). `entries` hold only rows whose caster is the boss (parent casts and boss no-cast cleaves); helper rows are folded under `resolvesWith` using the stem rule plus an explicit parent-to-helper map (`FALLBACK_LINKS`, e.g. PrototypeLaserAlpha -> IronKissAlpha1/2, ThermobaricStrike -> ThermobaricCharge, MagitekRay* -> MagitekRayAOE*). `conditionalEntries` keep enrage, wipe, one-shot, summon and add-death rows with trigger OPEN (Ultima, Gaius VeniVidiVici and Enrage, Titan EarthenFury and GraniteSepulchre, Ifrit Hellfire, Black Eft RequestAssistance). `actorCasts` list casts of other actors (Heirsbane, Terminus Est, Granite Gaol, Burst, Ultima Titan/Garuda/Ifrit rows) with no timing. Intervals: max(TC recast, 8.0 s); first use 8.0 s; both implementation_choice. Checker assertions: boss-only caster, no enrage/wipe row in the rotation, helper links kept, 830 bodies not merged, conditional triggers OPEN; four of the 16 negative controls test exactly these.

## Evidence per kind of entry
| Entry | Label | Source |
|---|---|---|
| boss/trash/add names | MEASURED | BNpcName Column0 verbatim (re-read by the checker) |
| credit bases, ModelChara, rank | MEASURED sheet row; role INFERRED | BNpcBase Column3/Column10; equal to blk-duty-bosses boss-N.json and the duty-1/2/3 final-body bindings (checker) |
| ability name, cast, recast, range, castType, omen | MEASURED | TC Action sheet (tools/story/_msq_schema + state/test-work/story-schemas/Action.yml) |
| ability existence, caster, shape, add notes | INFERRED | BossMod (commit 6e74941cb3, Global) comments with file:line URL per row; BossMod cast equals the TC cast on all 240 rows (`castMatchesTc`) |
| timeline CFC 60 only | INFERRED | cactbot titan-hm.txt (commit 9cbe9dd2), line URL per entry |
| phase thresholds Livia 18% (CFC 15), Gaius 5% (CFC 16) | web-sourced, to verify | https://ffxiv.consolegameswiki.com/wiki/Castrum_Meridianum and /The_Praetorium (read once, 2026-12-12). consolegameswiki is not on the task's list of named sites (Gamer Escape returned HTTP 403 for both pages), so an integrator may drop these two thresholds; the fallback never enters a phase without a percent |
| HP | OPEN; CFC 60 observedMaxHp 349333 INFERRED | no boss HP in the three tables checked (v5-runtime npc_hp_position_observations, tables/mappy_actor_observations, spawns/encounters/*.hp.json); runtime_stats not read; 349333 is a public ACT log value (Global 2024, territory 293) joined by work/e26/plan/duty-bosses.md row 60 |
| rotation order with no timeline | 改編 fallback | auto-attack plus listed boss abilities on cooldown |
| clear trigger, helper cast delays, chest pools, name plates in client | OPEN | none |

work/e28/live3.md: opened and grepped for territories 1043-1048, the CFC ids and every boss name here (莉維亞, 蓋烏斯, 尼祿, 伊弗利特, 泰坦, 迦樓羅, 究極武器, 魔導巨兵). No hit. The only match (line 80) is a stele quest-battle prompt for a different quest. So no entry here is MEASURED-live.

Trash positions are legacy (Sapphire 3.3) rows only; observed 7.3 centroids exist in spawns/encounters/1043.json (22 candidate groups, e.g. base 14538 at about 15.9, 70.2, -39.8) and 1044.json (22 groups, e.g. 14450 at 189.6, 76.0, -0.5) and are not merged into the packs. 27 and 32 have only `observedOnly[]` centroids.

## What I ran
Builder (`--root <repo> --out <scratch>`, scratch outside the repo; rebuild identical); checker `--selftest` (9 encounters, 0 issues, 16/16 negative controls caught); unittest (6 OK; venv python -I -B -X utf8); `git apply --check` from the repo root rc 0; path collision grep against every lane patch: none. Not run: game, listeners, dotnet, run-suites, suite/run.py. All engineering evidence; nothing was seen in the client.
