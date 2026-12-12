# e27 lane doh-LTW (TC 皮革師 = ClassJob 12, CraftType 4 皮革)

Patch lane: only this folder was written. ENGINEERING CHECK ONLY: nothing was run in a client or against a server.
Name note: 製革匠 is not a TC string. Verbatim TC: ClassJob 12 皮革師 (LTW, Leatherworker), CraftType 4 皮革, quest genre 皮革師任務 (167).

## Result
`doh-LTW.patch` (plain `git apply`, 14 NEW files, no edit of any shared list; `git apply --check` from the repo root OK; also applied into an empty scratch dir and checker + tests run there: issues 0, 9/9 tests OK).
- `data/original-client/quests/e27-doh-LTW/register.json` (inert). `quests` is EMPTY on purpose: no quest is gate-free. `defined` 9, `blocked` 4, `beyond50` 9, `itemGraph` (63 items: recipe tree by RecipeLookup + leaf sources), `guildJoinProposal`, `recipeLevelAboveQuestLevel`, `codex`.
- `.../e27-doh-LTW/<id>.json` x9 (65724, 65641, 65745, 65642, 65671, 65599, 65587, 65597, 65600): definitions of quests that need only talk / hand-over / guild-join, with steps, NPC placements, item requirements (item id, name, count, recipe), NpcTrade literals, rewards, and `gates`.
- `tools/e27-doh-ltw/`: `_common.py`, `build_register.py` (rebuilds everything; writes only `--out`), `check_doh_ltw.py`, `test_check_doh_ltw.py`.
Switches: none; nothing is registered. Env for the tools: E27_LTW_ROOT, E27_LTW_REG_DIR, E27_FFXIV_ROOT.

## Chain Lv1-50 (MEASURED: data/story/jobquests/LTW.json + quest records + Quest sheet export)
65724 如何加入皮革師行會 (guild join, 蘭德爾 1000352, terr 133); 65641 皮革師蓋娃大姐 L1 (talk); 65745 一枚的可能性 L1 hand over 鞣革 5275 x1; 65642 革製品的重要性 L5 鞣革項環 4304 x3; 65671 飛・烏爾與皮革師 L10 硬革 5276 x12 (NpcTrade literal 12); 65672 飛・烏爾的骨氣 L15 硬革戰靴 3772 + 硬革項環 4308 + emote 下跪; 65673 生命的潮流 L20 山羊革護腿 3784 with a materia; 65587 冒牌皮革師 L25 巨蟾蜍革 5280 (check at 蓋娃, hand to 艾馬 1000542 terr 132, report); 65597 傑作的使命 L30 巨蟾蜍革皮甲 3100; 65599 榜樣 L35 野豬革手箍 3616; 65600 品牌效應 L40 野豬革耐熱手套 3639; 65601 危機來臨 L45 盜龍革半指護手 3651 / 盜龍革皮盾 2270 / 盜龍革項環 4360 to three NPCs; 65602 生命的光彩 L50 event item 蓋娃的項環 2000807, 盜龍革皮衣 3206 + 器識魔晶石參型 5696, cutscene 291. All 11 NPCs are placed (npcs/132|133.json, checker re-verifies instanceId + position). Each 〔…〕 placeholder is bound to an Item id by decoding the journal SeString payloads (structure MEASURED); counts of the bare-number NpcTrade scenes come from the journal text (INFERRED), HQ requirement OPEN. 67611+ (Lv50-70, 9 quests, 伊修加爾德 419) are listed under `beyond50` only.

## Gates (why `quests` is empty)
Every defined quest has: `scene-map-missing` (no data/original-client/quests/scenes/<id>.json; records.json/index-quests.json hold no LTW quest, so the e25 builder and scene_mapper cannot see them), `class-12-not-modelled` (ClientQuests.cs ClassJobIds has no crafter, CategoryJobs no 皮革師, AcceptBlock judges the selected job's level; the class comes from script param CLASSJOB 12, the Quest sheet has no ClassJobUnlock for 12), `hand-over-flag-default-off` (OF_QUEST_ALLOW_HANDOVER=1). Hand-over quests add `item-not-obtainable-in-front` (crafting has no host/front verb: work/e26/plan/systems-wiring.md; HandOver neither checks nor removes items, the client NpcTrade window needs the real item INFERRED); 65587/65597/65600 add `inspect-then-hand-over-retention-open`; 65641 adds `guild-join-prerequisite-65724` (65724 has ClassJobUnlock 0, GuildJoin completes it and unlocks nothing; guild-join-results.json has no LTW row, proposal in the register, same shape as the nine, Yes branch result 7).
Blocked (no file, reasons in register): 65672 emote unserved; 65673 materia meld; 65601 three NPCs in one sequence = closed hand-over-multi token (which NPC takes which item OPEN); 65602 materia + event item + cutscene 291 over four NPCs.

## Item sources (MEASURED sheets; shops and drops are labelled)
Quest items are all craftable by LTW (RecipeLookup LTW column agrees with Recipe.ItemResult for all 10,878 rows). Leaves: crystals have 58-106 gathering points; hides/sinews/leathers have 0 gathering points: gil shops (items/shops.json, TC sheet data, not client-verified; e.g. 奧絲吉絲 terr 133 sells 柔軟的粗皮, 不光滑的粗皮, 結實/柔韌的筋腱) or monster drops (items/loot.json community table, REFERENCE, no probabilities). 器識魔晶石參型 5696 has no source in the local data. Observation: recipes for 65587 (巨蟾蜍革) and 65599 (野豬革手箍) are Lv26 and Lv36, one above the quest level (RecipeLevelTable.ClassJobLevel).

## Codex crafting/gathering packs vs sheets (work/codex/systems/handoff/apply-order.md packs 6 and 8)
Value DIFFS: 0 (sample recipes 1-3 and sample points 30012/30013/32843 equal the sheets; the pack's extract rule raises on 0 of the 1,918 LTW recipes; empty slots are item -1/0 with amount 0 and are skipped by its quantity test). GAPS: no LTW recipe in the sample (only CraftType 1); no ClassJob->CraftType map (sheet: DohDolJobIndex 4 for ClassJob 12; CraftType order CRP..CUL, name link INFERRED); `Simple` refuses recipes with gate fields (770 of 1,918 LTW recipes, none of the Lv1-50 quest recipes); no HQ, materia or inspect-return trade; LTW gathers nothing, GatheringPoint rows are not placements. Never ran replay.py/extract.py (they write under work/codex).

## Ran / not run
Ran (venv python -I -B -X utf8, scratch only): build_register (0 codex diffs), check_doh_ltw (issues 0, with sheets), test 9/9, `git apply --check`, apply into empty scratch dir + checker + tests. Not run: .NET, front tests, any server or client. Checker evidence lines (ClientQuests.cs etc.) drift when the writer edits those files: it reports ISSUE then; rebuild with `build_register.py --out <e27-doh-LTW folder>`.

## Questions only a live session can answer
1. Does the client's NpcTrade accept a bought (not crafted) 鞣革, and is HQ or a count per item enforced (Quest sheet item columns not decoded)? 2. Does a 查看 trade return the item (65587/65597/65600)? 3. How does the client unlock class 12 (65641 reward scene vs 65724)? 4. Which NPC takes which item in 65601?
