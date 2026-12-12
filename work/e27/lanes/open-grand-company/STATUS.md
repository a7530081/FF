# open-grand-company lane (patch lane; main tree untouched)

## Delivered
- open-grand-company-0001.patch (`git apply --check` OK from repo root): 5 NEW files under data/original-client/e27-open-grand-company/:
  build_gc_table.py (regenerates the table from the installed TC sheets, read-only), gc-table.json (~39 KB), gc_rules.py (pure enlist/seal/promotion functions), check_open_grand_company.py (30 checks), register.json.
- stage/ = the same files unpacked (used to run builder/checker; `REPO_ROOT=D:/Download/remake`).
- INERT: nothing in src/ or the front imports or reads these files (the checker asserts it). No switch exists; register.json suggests OF_GC (not created). Default-off by construction.

## What the original requires (MEASURED = sheet row / repo file)
- Chain (Quest sheet via data/original-client/quests/msq-arr.json, npcs/*.json): 66047 英雄之卵 -> choose ONE of 66216 前行之路（雙蛇黨）/ 66217（黑渦團）/ 66218（不滅隊） (Lv20, mutually exclusive by questLock; issuer = the matching 軍官 ENpc 1004884/1004885/1004883 in territory 212 砂之家; each has a quest battle: 66216 -> QuestBattle 46 (territory 277), 66218 -> 47, 66217 -> see quest-battles/index.json) -> 66219 森林的意志給我指引 / 66220 直至大海吞噬一切 / 66221 為了財富為了國家 (issuer = 人事負責人 ENpc 1002394 (132) / 1002388 (128) / 1002391 (130); receiver 拂曉血盟成員 ENpc 1005012 in 212; reward 1025 gil, ExpFactor 400; unlockParams HOW_TO_GRANDCOMPANY 87, HOW_TO_SUPPLY 89, HOW_TO_MONSTERNOTE 45, SCREENIMAGE0 32, SCREENIMAGE1 69).
- Sheets: GrandCompany (1 黑渦團, 2 雙蛇黨, 3 不滅隊), GrandCompanyRank (20 rows), GCRank{Limsa,Gridania,Uldah}{Male,Female}Text (rank names, 19 ranks: e.g. 二等甲兵 ... 提督 / 二等牙兵 ... 蛇將 / 二等鬥兵 ... 鬥聖; male = female in all 19), GCShop (rows 0x160000..3), GCShopItemCategory (軍用品/武器/防具), GCSupplyDuty (101 rows x 66 cols), GCSupplyDutyReward (796 rows), GCSupplyDefine, Quest.GrandCompany/GrandCompanyRank/GCTypeReward.
- Seal items: 20 黑渦團軍票, 21 雙蛇黨軍票, 22 不滅隊軍票, stack 200000 (items.json).
- Rank quests (Quest sheet): 66664/5/6 來自北方的協助請求 (Lv44, requires rank 7), 66667/8/9 黃金谷掃蕩作戰 (Lv47, requires rank 8); GrandCompanyRank rows 8 and 9 carry them in cols 5-7 (order 黑渦團, 雙蛇黨, 不滅隊, asserted by name).
- 24 quests in the Quest sheet have GC/GCTypeReward values (gcGatedQuests in the table): 66236-8 chocobo, 66640-2 獄中鬥狼, 66664-9, 67063-5 法外紛爭, 67099-101 維持治安的狩獵任務, 67925-7 榮光與分隊同在 (rank 9), plus 65665/65856/66005 with GCTypeReward 5 (meaning OPEN; docs call the earlier heuristic wrong).
- GC NPCs (6, in table gcNpcs): 人事負責人 (CustomTalk 720969 ComDefGrandCompanyOfficer_00073 + 720971 ComDefGCSupplyDuty_00075) and 補給負責人 (GCShop 1441793/4/5) at territories 128 / 132 / 130, positions in the table.

## What our server already has (MEASURED by grep)
- playable.json lists 66219/66220/66221 (capabilities cutscene/hand-over, tier B, needsTestGrant 66216/66217/66218). 66216-66218 are in playable-blocked(-e25c/d): capabilities quest-battle (+scene-zone-move), steps mapped by order only. FrontServedCapabilities (ClientQuests.cs:105) = guild-join, scene-zone-move, hand-over, cutscene -> no quest-battle.
- Nothing stores or sends Grand Company membership: src/ only has ItemCatalog.GrandCompany and ClientInventory EquipContext.GrandCompany=0 (GC gear refused, "grand-company-restricted"). No seal balance, rank, promotion, supply-duty or GC shop code anywhere in src/ or work/original-client-run. docs/gap-ledger.md P04: GC CustomTalk conditions not decoded.

## Authored here (INFERRED rules, labelled in code)
- gc-table.json: one place for names/caps/costs/quests/NPCs. gc_rules.py: enlist at rank 1, seal cap by rank (Column0), promotion cost (Column1) needing an explicit basis 'current'|'target', rank-8/9 quest gate, 200000 hard cap.
- INFERRED: Column0 = seal cap (matches the well-known caps and the item stack at rank 19); Column1 = promotion seals (rows 1-9 only); quest in row r promotes to r (MEASURED that it requires r-1). OPEN: whether Column1 is keyed by rank left or rank reached (the quest columns are keyed by rank reached), so the code refuses to guess.

## Exact gaps (capability / packet missing)
1. Membership state: no per-character GC field in the store; no TC 7.3 opcode for GrandCompanyInfo (Kawari opcode 166, 8 bytes: active id + 3 rank bytes; not in opcodes-tc-7.3.json; field order is Kawari-only -> OPEN). Whether PlayerSetup also carries GC bytes: not found in Kawari's player_setup.rs, OPEN.
2. 66216-66218: need quest-battle capability + scene-zone-move for the officer hand-in (quest-battle lane); the chain cannot start. 66219-21 are servable only with a test grant today.
3. What completing 66219-21 does to the character (sets GC, grants first rank, first seals?) is not in a sheet; the enlistment effect is done by Lua/server in the original -> INFERRED only.
4. Menus: CustomTalk 720969/720971 and barracks entry 721221 are Lua 5.1 bytecode in game_script/custom (not decoded; P04); no NPC in npcs/*.json carries handler 721221 (entry object not located). Promotion UI, supply-duty menu and GC shop window need front scenes/packets not served.
5. GCShop inventory: no GCShopItem sheet in the local named_tables (only GCShop, GCShopItemCategory, GCScrip*); the shop list is unavailable offline -> closed.
6. Seal income: GCSupplyDuty/Reward/Define column meaning OPEN (counts only recorded); per-kill seals (ParamGrow MonsterNoteSeals name appears in level_packets.py:243) not wired; quest seal rewards: no seal column found in the Quest schema read.
7. Quest gating on Quest.GrandCompany / GrandCompanyRank is not evaluated anywhere in src/; needed before listing any of the 24 gated quests.
8. Currency container for items 20-22: not verified here (OPEN).
9. Out of scope/unchecked: 3.0+ ranks (rows 10-19 have cost 0 in this sheet), GC transfer cost, expeditions (GcArmy* sheets exist, untouched), Hall of the Novice-style tutorials, mounts 66236-8 (record only).

## Ran / not run
Ran: builder (reads install sheets read-only + repo data), checker (OK 30 checks), `git apply --check`. Not run: .NET, game, any server, live client, web research (no unknown was resolved by web; rank-cost basis stays OPEN).

## Live-session questions
- After 66219-21, what do the client's GC-related windows show (HOW_TO_GRANDCOMPANY), which packet makes the rank/GC appear, and is the first rank 1 (二等兵)?
- Promotion price basis (left vs reached rank) and seal cap behaviour at rank change.
