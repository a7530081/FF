# Lane doh-CRP: carpenter (TC sheet name 木工師, ClassJob 8) class quests Lv1-50 + Codex crafting/gathering check

Result: inventory + 13 closed per-quest definitions + checker + Codex mismatch list. **Nothing is registerable**: `register.json` has `register: []`. Nothing outside `work/e27/lanes/doh-CRP/` was written. Static data only: no client, server, game, listener or .NET was run, so nothing here claims client behaviour. Labels: MEASURED (file:key or sheet row read), INFERRED (rule stated), OPEN (no data).

Naming: the lane line says 刻木匠; the TC sheet (ClassJob row 8, Abbreviation CRP) and every quest/guild text say **木工師** (guild 木工師行會「古橡大堂」, master 貝亞坦). The sheet name is used. `class:CRP` is this lane's own label (work/quest-data/scope.py has no crafting family, so no `class-CRP-*.json`, no e25 definitions and no playable.json row exist for these quests: MEASURED by grep of data/original-client/quests).

## Delivered (new files only; `git apply --check` from the repo root = OK, HEAD 1233ceb; also applied into an empty scratch repo, checker + tests ran from there: 13/13)
`0001-doh-CRP-quest-definitions-and-checker.patch` (20 files):
- `data/original-client/quests/e27-doh-CRP/<questId>.json` x13: 65720 (guild join), 65674, 65741, 65675, 65676, 65677, 65678, 65704, 65705, 66072, 66073, 66074, 66075. Each: requirements, issuer/receiver, NPC placement check, derived steps (accept/talk/deliver-item/show-item/report), per-step trade rows (item id, TC name, quantity, HQ flag, raw extra args), item recipe + gathering availability, F1-measured scene dispatch plus the INFERRED mapper candidates, rewards and unlock instructions, needed capabilities, coded blockers with labels, `registrable:false`. 65720 additionally carries `e27.guildJoinRow` (the missing CRP row of guild-join-results.json, data only).
- `register.json` (`register: []`, `capabilityClean`, preconditions P1-P3, outsideRange), `inventory.json`, `codex-compare.json`, `scene-dispatch-candidates.json` (INFERRED snapshot).
- `tools/e27-doh-CRP/{crp_lib.py, check_doh_crp.py, test_doh_crp.py}`.
Switches: none; no loader reads the folder, nothing touches playable.json / definitions / indices (inert until the integrator registers).
`build_lane.py`, `make_snapshot.py`, `stage/` in the lane folder regenerate the patch (read-only on the repo).

## Quests (all MEASURED from data/story/quests + data/story/scenes hooks + TC sheets; chain order from previousQuests)
Chain: 65720 -> 65674 (Lv1) -> 65741 (Lv1) -> 65675 (5) -> 65676 (10) -> 65677 (15) -> 65678 (20) -> 65704 (25) -> 65705 (30) -> 66072 (35) -> 66073 (40) -> 66074 (45) -> 66075 (50). 67533 尋找長槍的主人 (Lv50, Heavensward, also needs MSQ 65964) is outsideRange (listed in register.json, no definition). All issuers/receivers: 考格 (65720/65674 issuer) and 貝亞坦 (guild master, 格里達尼亞新街 132).

| id | name | Lv | items the client Lua asks for (itemId, qty, HQ) | recipe / gathering availability in local sheets | blockers (codes) |
|---|---|---|---|---|---|
| 65720 | 如何加入木工師行會 | 1 | - | guild-join dialogue (scene 0, YesNo; return `select{if GetClassLevel(CLASS_JOB_WOODWORKER)>=0 then result 7}`) | class-model-no-crp, guild-join-row-missing |
| 65674 | 木工師貝亞坦師傅 | 1 | - (reward 風化手鋸; unlock recipe book 17, gear set 1905) | - | class-model-no-crp, prerequisite-chain-closed, unlock-side-effects |
| 65741 | 木材的教誨 | 1 | 楓木木材 5361 x1 (NQ or HQ) | CRP recipe 1008 (Lv1: 楓木原木 x3 + 風之碎晶 x1); 楓木原木 5380 gatherable (採伐 Lv5) | + hand-over-no-inventory, no-item-source |
| 65675 | 蘊藏著力量 | 5 | 楓木方盾 2219 x3 (NQ and HQ filter) | CRP recipe 1014 (Lv5: 楓木木材, 青銅鉚釘 x2 [BSM/ARM only], 風/冰之碎晶) | same |
| 65676 | 為師之心痛 | 10 | 梣木木材 5364 x12 | CRP recipe 1023 (Lv10: 梣木原木 x3 + 風之碎晶) | same |
| 65677 | 木工師之愛 | 15 | 犬牙漁槍 1823 x1 -> 伊維因 1000254 (槍術士行會, terr 133); 梣木短弓 1895 x1 -> 呂西安娜 1000200 (弓術士行會, terr 132) | CRP recipes 1029 / 1035 | + multi-npc-hand-over |
| 65678 | 磐石般的意志 | 20 | 黑鐵騎槍 1827 x1 with materia (extra args `[...,1]` OPEN) | CRP recipe 1046 (Lv20: 榆木木材, 黑鐵錠 x2 [cross-class], 硬革) | + extra-trade-condition-open |
| 65704 | 健壯的小樹 | 25 | 胡桃木材 5371 x1 **HQ** | CRP recipe 1056 (Lv25) | + hq-required |
| 65705 | 包容之心 | 30 | 胡桃木牧杖 2015 **HQ** x1, shown to 貝亞坦, then handed to 蓋伊爾哈德 1000125 and 波內特 1000235 (terr 133) | CRP recipe 1064 (Lv29) | + show-item-typed-investigate, scene-dispatch-weak (seq3/4 order-dp) |
| 66072 | 遠征的準備 | 35 | 橡木長弓 1917 **HQ** x1 (貝亞坦, then 蓋伊爾哈德) | CRP recipe 1077 | + show-item-typed-investigate |
| 66073 | 託付夢想的長弓 | 40 | 橡木複合弓 1925 **HQ** x1 (貝亞坦, then 蓋伊爾哈德) | CRP recipe 1085 (柔韌的筋腱 5319 has no Recipe/Gathering row: OPEN) | same |
| 66074 | 愛別離苦 | 45 | 紫杉長弓 1937, 鈷鐵戰戟 1862, 翡翠手杖 2039, all **HQ** (journal: 各1把, quantity not in Lua: OPEN) | CRP recipes 1095 / 1090 / 1091 | same |
| 66075 | 青出於藍，進取不斷 | 50 | 紫檀木材 5376 **HQ** x1 (貝亞坦); 蟹甲戰弓 1942 **HQ** with a melded item (extra args `[15,2,0..,1]` OPEN) -> 蓋伊爾哈德 1003072 (北部林區 154) | CRP recipes 1092 / 1099 | + npc-unplaced (ENpc 1003074, empty name), cutscene (NCUT_EVENT_001 = 148), extra-trade-condition-open |

Item facts: quantity = `GetTodoArgs` max where the hook reads an item count (65675 3, 65676 12, others 1); HQ flag = `GetListenItems` arg 2; both client-lua-static. Recipe/gather columns are from Recipe / GatheringItem / GatheringPointBase / GatheringPoint (EXH hashes checked against the R10 catalog); only direct ingredients are expanded (cross-class intermediates 青銅鉚釘, 黑鐵錠, 硬革, 草線... are labelled, not expanded).

## Why nothing is registerable (3 preconditions, `register.json`)
1. P1 class gate (MEASURED ClientQuests.cs): `ClassJobIds` has no CRP and `CategoryJobs` has no 木工師; an unknown category does not restrict, so a registered 65675 (Lv5) would be offered to any job. AcceptBlock also reads the selected job's level; no crafter class/level model exists in src or the front (grep CRP/木工 = 0 hits in src and work/original-client-run).
2. P2 guild join: guild-join-results.json classes = ACN ARC CNJ GLA LNC MRD PGL ROG THM (no CRP), so 65720 and everything after it is unreachable. The row is supplied as data in `65720.json` (`e27.guildJoinRow`); the class-level creation is unmeasured.
3. P3 hand-over: `HandOver` only checks the NPC (its comment: items are EventItems, nothing removed); these quests hand over real crafted Item rows with qty/HQ, and the player cannot obtain them (no crafting/gathering/vendor flow is served; CraftingRules/GatheringRules are unmerged default-off Codex proposals, apply-order rows 6 and 8).
Further: 65677 hands two different items to two NPCs in one sequence (no trade-multi.json row); five quests have "show item" steps (`查看`, ENpc listener with GetListenItems) that the e25 generator would type `investigate` = capability eobj-interact (unserved) although the target is an ENpc (INFERRED typing, recorded as blocker `show-item-typed-investigate`).
`capabilityClean` (all needed capabilities served, dispatch/NPC/multi-trade checks pass, still blocked by P1-P3): 65720, 65674, 65741, 65675, 65676, 65678, 65704, 66072, 66073, 66074.

## Scene dispatch
- MEASURED (rule F1, defines `SEQ_n_ACTORk[_suffix]`): 65674 (offer scene 0, 貝亞坦 scene 1), 65741 (offer 0; trade at 貝亞坦 head 1, OK 100, NO 99), 65704 (0; 尼科利奧 1; 貝亞坦 trade head 2, OK 100, NO 99). F1 corrects the mapper, which put the 65741/65704 receiver on scene 100 and the talk NPC at order-dp.
- INFERRED (work/lane-scenes scene_mapper run in scratch, snapshot in `scene-dispatch-candidates.json`): the other quests; structure/join/order-exact except 65705 seq3 (蓋伊爾哈德) and seq4 (蓋伊爾哈德, 波內特) = order-dp. 65720 offer is order-dp (like the other guild joins it is a talk-then-YesNo scene 0).

## Codex rule packs vs the local sheets (`codex-compare.json`, re-derived by the checker)
- OK (MEASURED): Codex recipe rows 1-3 and gathering points 30012/30013/32843 equal the sheets (recipes, RecipeLevelTable level, gathering slots/items). All 15 quest items have a CraftType 0 recipe that passes Codex's `simple` gate; none has CanHq false; CRP recipes total 1493 (940 simple, 982 CanHq).
- GAP: Codex sample has only 鍛造 (CraftType 1) recipes and two gathering types (0,2): **no carpenter (CraftType 0) coverage**. Ingredients craftable only by other classes (14 items, listed) and 6 ingredients with neither Recipe nor Gathering row (柔韌的筋腱 5319, 盜龍筋腱 5322, 山羊角 5436, 綠陸蟹甲殼 5456, 紅珊瑚 5462, 六識之血 5494: drop/vendor/fishing OPEN). The gathering class for 採伐 is not in the sheets read (INFERRED botanist), so CRP depends on a second class or vendors (65741 journal says 楓木原木 is sold at the guild entrance: INFERRED from text, GilShopItem is a subrow sheet not read).
- MISMATCH (MEASURED): CraftingRules `CompleteNormal`/`TakeMaterials` are normal-quality only (HQ stacks skipped as inputs, only NQ granted) but the client Lua requires HQ for 9 items (胡桃木材, 紫檀木材, 胡桃木牧杖, 橡木長弓, 橡木複合弓, 紫杉長弓, 鈷鐵戰戟, 翡翠手杖, 蟹甲戰弓): quests 65704-66075 cannot be satisfied by that pack.
- HAZARD: `Start` compares `r.CraftType != craftType`; CraftType 0 is the carpenter, so a caller leaving craftType at 0 passes the class check for every CRP recipe (code reading). GatheringRules.Open refuses nodes with a bonus or subcategory: 101 of 232 node rows for the raw-ingredient logs would be refused (special-node-unverified), including the common ones near 翡翠湖濱 (30012 is Codex's own example).
- INFERRED: CraftType row c <-> ClassJob 8+c (name prefix match 木工/木工師 ... 烹調/烹調師; no explicit link in the sheets). Crystal ids used by the CRP recipes are 3 (冰之碎晶) and 4 (風之碎晶), inside Codex's 2..19 -> Crystals slot item-2 rule; the container layout was not re-measured.

## What I ran / could not run
Ran (read-only, in scratch outside the repo): work/quest-data build_record + work/lane-scenes scene_mapper on the 13 quests (snapshot), sheet readers via tools/job_audit/local_excel.py, build_lane.py, `check_doh_crp.py` (17 data files, 0 failures), `test_doh_crp.py` (13/13: 1 positive, 8 negative mutations: registering 65674, renamed item, dropped blocker, registrable:true, unlabeled blocker, drifted served set, changed quantity, stray file; plus 4 data assertions), `git apply --check` and an apply into an empty scratch repo. The checker re-reads FrontServedCapabilities, ClassJobIds, CategoryJobs, guild-join-results, trade-multi.json and the sheets at run time; it does not re-derive the INFERRED scene snapshot (only checks that its scene numbers exist in the quest Lua).
Not run: .NET (no change), the run-suites, the game, any server or listener, anything in the client.

## Questions only a live session can answer
- Does the client's NpcTrade window offer crafted items from the TC inventory and what answer does it send (M2, unmeasured); do the HQ filters `NUM_OF_ITEMS_FILTER_HQ` and the 13-wide listen groups (65678, 66075: `15,2,...,1`) mean a melded-materia condition?
- Do "show item" steps (`查看`) consume the item, and is the same item then required again at the next NPC (65705 three NPCs, 66072/66073 two)?
- Scene played for 66075's three 255 listeners (1003072/73/74, the last one unnamed and unplaced) and the cutscene 148 order; scene for 65705 seq3/4.
- Does completing 65674 on the real client open the recipe book / crafting UI (UNLOCK_RECIPE_BOOK 17, GEARSET_UNLOCK 1905) without server support?
