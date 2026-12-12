# Lane doh-FSH (漁師 / FSH class quests Lv1-50 + Codex crafting/gathering pack review) - STATUS

Date 2026-12-12. Patch lane: nothing in the main tree outside `work/e27/lanes/doh-FSH/` was touched. Nothing was run in the game or a server; no client behaviour is claimed.
Labels: MEASURED = read from a project data file (file) or an installed TC sheet row by the scripts in the patch; INFERRED; OPEN.
Name: the task text says 捕魚人; the installed TC says 漁師 (ClassJob 18, abbr FSH, NameEnglish Fisher, JournalGenre 173 漁師任務). 漁師 is used verbatim.

## Deliverable
- `doh-FSH.patch` - 11 NEW files under `data/original-client/quests/e27-doh-FSH/`. `git apply --check` from the repo root: OK. Applied into a scratch dir (plain `git apply`): 8 tests OK.
- `stage/` - the exact tree the patch was built from (canonical source of the scripts; regenerate with the commands below).
- Files: `register.json` (merge instructions, per-quest blockers, Codex review), `fsh-data.json` (measured chain / trade / item-source data), `66670.json` + `66643.json` (playable.json-shaped definitions, field `quest`), `scenes/66670.json` + `scenes/66643.json` (scene maps), `fsh_data.py`, `gen_definitions.py`, `gen_register.py`, `check_doh_fsh.py`, `test_check_doh_fsh.py`.
- Switches: none. Nothing reads these files; they are inert until the integrator merges the two `quest` objects into `playable.json` and copies the scene maps to `data/original-client/quests/scenes/` (see `register.json` integration.merge / preconditions). Shared lists were not edited.

## Scope result (13 quests = 66670 + the chain 66643..66654; 67621 回歸故鄉 is Lv50 but expansion 蒼天伊修加爾德, excluded; MEASURED data/story/quests/quests/67621.json)
| quest | Lv | result |
|---|---|---|
| 66670 如何加入漁師行會 | 1 | SERVABLE (guild-join, shape of 65719). Quest.ClassJobUnlock = 0 (MEASURED), so the guild-join unlocks no class. |
| 66643 代理漁頭希希蒲 | 1 | SERVABLE (accept at 恩・恩姆莉加 1000859, report at 希希蒲 1000857, both placed in npcs/129.json; reward 風化釣竿 2571 x1, 沙蠶 2585 x99; capabilities []). |
| 66644 弱小的魚與挑戰者 5 x 羅敏薩鯷魚 4870 / 66645 因地投餌 3 x 海港鯡 4874 / 66646 魚中公主 1 x 公主鱒 4930 / 66647 銀光閃閃 5 x 海神刀 4882 / 66648 欺瞞的擬餌 5 x 暖水鱒 4955 / 66649 善用食物鏈 1 x 黑鯰魚 4963 / 66650 夜晚的釣線 10 x 滿月沙丁魚 4898 / 66651 魚游熱砂 1 x 沙鯰魚 5033 / 66652 雨中垂釣 5 x 求雨魚 4905 / 66653 雲破魚現 5 x 破雲飛魚 5040 / 66654 網倉大危機 1 x 馬茲拉雅槍魚 4917 | 5..50 | BLOCKED (11 quests, levels 1,5,10,...,50 per fsh-data.json). Counts, NQ-or-HQ flag false and the receiving NPC/seq are MEASURED from the decoded Lua trade hook `GetNpcTradeItemInfo` (data/story/scenes/<id>.json hooks); the journal "N條" text agrees for 66644/45/46 (checker). |

Blockers (register.json derives them from the data; the checker fails if they go stale):
1. `real-item-trade` (all 11): the hand-over is an inventory Item x N (RITEM, via `GetListenItems` / `NpcTrade` mode NORMAL), not an EventItem. `ClientQuests.HandOver` (ClientQuests.cs:549-563) neither checks nor removes inventory; no precedent in playable.json / trade-multi.json. Authoring these as "hand-over" would let the quest pass without any fish.
2. `fish-acquisition` (all 11): all 11 fish have 0 Recipe rows and 0 GatheringItem rows (MEASURED); they exist only in FishingSpot (Item[0..9]) / FishParameter. No fishing system exists in src/ or the front (checker greps). Only 羅敏薩鯷魚 4870 and 公主鱒 4930 have a placed seller in shops.json: shop 262210, 荷拉斯菲斯 魚商, territory 128 (price 7 / 10); purchasable route INFERRED, shop serving by the front not verified. FishingSpot row 1 for 4870 has territory 0 (empty row), recorded separately and never used as a source.
3. `no-scene-map` (all 11): `scenes/666{44..54}.json` do not exist and scene_mapper's records.json has no 漁師 quest. Not hand-aligned (66647/50/52/53/54 have multi-NPC step chains, order-dp unknown).
4. `class-category` (all 11): Quest.ClassJobCategory0 = 19 (漁師); `ClientQuests.CategoryJobs` has no 漁師 key (ClientQuests.cs:358/367) so the rule would admit every job, and `ClassJobIds` has no FSH.
5. `step-chain` (66647, 50, 51, 52, 53, 54) and `cross-territory` (66651 -> 146 南薩納蘭 烏・葛洛姆麗; 66653 -> 155 菲米尼南). 66654 also plays NCUT_EVENT_001 (cutscene 149), a served capability, not a blocker by itself.

## What the two definitions are (honest labels)
- Definition fields: MEASURED from data/story/quests/quests/<id>.json and the Level rows; shape = the existing playable.json entries 65719 (guild join) and 65557 (accept + report); the checker requires the same key set, served capabilities only, and equal NPC/Level placements.
- Scene maps: **hand-built** by the structure rule of scene_mapper.py (QuestOffer scene -> accept step, QuestReward scene -> report step, single dialogue scene -> guild join), label INFERRED. `gen_definitions.py --selftest` re-runs the same code on 65557 and requires equality with the existing scenes/65557.json on returns, speakers, talkLines and the offer/accepted/reward/completed flags: OK. Not produced by scene_mapper.py, so the integrator should regenerate them with it if they prefer.
- 66670's Lua checks `GetClassLevel(CLASS_JOB_BLACKSMITH)` (decoded literally, MEASURED); read as an always-true guard, INFERRED. Its speaker NNMULIKA has no name join in the decoded data; the issuer 恩・恩姆莉加 comes from the Quest sheet.

## Codex pack review (work/codex/systems/crafting and gathering; register.json codexReview)
Sample rows equal the sheets (MEASURED, checker re-reads Recipe 1-3 and GatheringPoint 30012/30013/32843). FSH-specific mismatches / gaps:
- FSH-1: the gathering pack models GatheringPoint -> GatheringPointBase -> GatheringItem only; GatheringPointBase has no GatheringType 4 row and no fish has a GatheringItem row. 漁師 cannot be expressed.
- FSH-2: GatheringType rows 4 and 5 both read ●銛 in the TC sheet, no distinct fishing name; the pack passes typeName through.
- FSH-3: DohDolJobIndex collides across categories (FSH 2 = ARM 2 甲冑 = a GatheringType-2 index; CRP/MIN 0, BSM/BTN 1); only ClassJobCategory 32 vs 33 separates them. Values MEASURED, risk INFERRED.
- FSH-4: no model for rods / bait (rods = Item with ClassJobCategory 19, e.g. 2571 classJobUse 18; bait = separate Item class, e.g. 2585).
- FSH-5: both packs ship samples of other classes only (鍛造, 採伐/採掘).
Rule packs themselves (crafting.patch / gathering.patch C#) were read only for these class/type mappings; their .NET checks were not run.

## What I ran
- `fsh_data.py`, `gen_definitions.py`, `gen_register.py` (venv python -I -B -X utf8, read-only on the repo and the install tables; outputs only in `stage/`).
- `check_doh_fsh.py --root D:/Download/remake` with sheets and with `--no-sheets`: servable [66670, 66643]; errors 0. Sheets: ENpcResident names of the 5 guild NPCs, ClassJob 8..18, CraftType, GatheringType, GatheringPointBase types, Codex pack rows (EXH sha256 vs R10 schema as in the Codex extractors).
- `unittest` (8 tests: register agreement, sheets + packs, fish are not crafted/gathered, stale register rejected, blocked quest with a definition rejected, unserved capability rejected, generator selftest on 65557, generator determinism) in `stage/` and in a scratch dir after `git apply`: OK. `git apply --check` on the repo root: OK.
- Not run: .NET build/tests (no C# touched; the definitions were not loaded by `QuestCatalog` - OPEN), the writer's suites, any game or server. The checker greps the working tree (event_flow.py, ClientQuests.cs); if the writer adds a capability or a fishing system it will fail on purpose - regenerate with `gen_register.py`.
  Regenerate: from `stage/data/original-client/quests/e27-doh-FSH/`: `python -I -B -X utf8 fsh_data.py --root <repo>`, `gen_definitions.py --root <repo> --out .`, `gen_register.py --root <repo>`; test with `E27_ROOT=<repo> python -I -B -X utf8 -m unittest discover -s . -p test_check_doh_fsh.py`.

## Questions only a live session can answer
1. Does a Talk to 恩・恩姆莉加 (1000859) play 66670 scene 0 and does YesNo answer 1 complete it; is 66643 offered afterwards and does scene 2 at 希希蒲 pay 風化釣竿 + 沙蠶 x99?
2. How does the client switch to the 漁師 class (66643 QuestParam CLASSJOB 18 has no handler in our code; ClassJobIds has no FSH)?
3. Does the client's NpcTrade window list inventory Items for RITEM quests and what answer does it send; can the server consume N fish (needs an inventory-aware hand-over, not the EventItem one)?
4. Do `group: class:FSH` (new group name) and the empty `capabilities` list pass the playable.json readers (QuestCatalog.LoadCore) - never loaded here.
