# open-dye lane (patch lane; main tree untouched)

## Delivered
- open-dye-0001.patch (`git apply --check` OK): 4 NEW files in data/original-client/e27-open-dye/: dye-table.json (129 Stain rows joined to dye items, unlock quest facts, dye shops, juice vendors, quest dye rewards), build_dye_table.py (reads TC sheets read-only), check_open_dye.py (19 checks, run OK against the real repo with REPO_ROOT), register.json (inert merge notes). stage/ = the same files unpacked. Nothing in src/ or the front reads them.

## What the original requires (MEASURED unless marked)
- Unlock quest 66235 色彩斑斕的世界 (SubSea921_00699, 西薩納蘭 side quest, Lv15, all classes). Quest sheet: no previous quest, no questLock (the community "airship" prerequisite is NOT in the TC row; web only). Issuer = target = ENpc 1004990 斯威爾蓋姆 @140, Level row 4201198, pos (-441.6, 23.7, -359.0) (data/story/quests/quests/66235.json).
- Flow (data/story/scenes/66235.json): scene 0 offer, asks for 柳橙汁; scene 1 NpcTrade prompt (RITEM0 = Item 4745 柳橙汁, a real inventory Item, NOT an EventItem); scene 2 thanks, QuestReward, LearningAction(ACTION_KIND_GENERAL, GeneralAction 15 染色), ScreenImage(UNLOCK_IMAGE_DYEING 249), HowTo(HOW_TO_SENSYOKU 95) only if not yet seen; scene 3 reminder.
- Rewards: 3x 玫瑰粉染劑 5735, 3x 骸骨白染劑 5762, 3x 寒冰藍染劑 5788; GeneralActionReward 15; ExpFactor 100; no gil.
- Juice source: shop 262807 (4745, 7 gil) on 雜用商人 1004038 @140, pos (-466.4, 23.5, -379.8), same area as the issuer (= the quest text "黃昏灣的雜貨店"). Other 柳橙汁 shops exist in 129/131/133/141/144.
- Dye data: Stain 129 rows (0 = 無染色/松節油 5728, 1..125 named with RGB, rows 126-128 empty); StainTransient maps stain row -> dye Item id (Item.AdditionalData = stain row); dye Items are ItemUICategory 55 染料, no ItemAction. Ungated dye shops: 262181/262191/262201 (33 dyes, cities 133/129/131), 262463, 262516, 262871, 263014, 262910 霞 (144, 7 dyes); beast-tribe shops gated by quests 66754/66789/66857/66911/67023. 28 quests reward dyes (list in dye-table.json), e.g. 66216-66218 前行之路, 66235.
- Adjacent (same NPC, same Lv15): 68553 華麗的投影世界 (GeneralAction 22 武具投影, 25 投影範本, 12 幻象棱晶 + 綠色貝雷帽) and 68554 美與幻影的秘笈 (prev 68553). Glamour is a separate system, only recorded.

## What our server has (MEASURED by grep)
- Dye-visible fields exist but are always 0: ItemInfo +0x3b stains (inventory_packets.py:117-127), ModelEquip gear u32 stain byte and 10 second stains (inventory_packets.py:194-208), CommonSpawn dye<<24 (bridge_front.py:220-226). docs/original-client-features.md:132 "Glamour / dye" UNTESTED; docs/tasks.md:55 "染色（目前一律 0）".
- Item dye-count, stain colours, dye items are in sheets only; no dye ItemStack field, no dye packet, no dye shop gating in code. HowTo seen-list (CT 306, howto-seen.json) and ACS 41 {link,1} unlock grant (bridge_front.py:1246/1294) exist and are reusable.
- Quest 66235 is in no definitions-e25c/e25d, playable.json or trial/ file. FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105); trial 66207 shows hand-over serves EventItems only.

## Gap list (what is missing, exact)
1. Quest 66235 definition (not in the catalogue; data exists in data/story). Needs capabilities: hand-over of a real Item (NpcTrade with inventory item 4745), QuestReward granting GeneralAction 15, ScreenImage 249, HowTo 95. None served.
2. npcs/140.json spawns 1004990 quest-gated on [68554] only; 66235 would not spawn her.
3. Unlock gate (INFERRED, label): GeneralAction row 15 col4 = 14 while rows 7/8 col4 = 4/1 equal their Action UnlockLink; so link 14 (PlayerSetup byte 0x364 mask 0x40). Not measured whether the client dye window checks link 14 or what LearningAction sends.
4. Dye use itself: the client packets for the dye window (apply dye to equipped/inventory item, consume a dye, 松節油 removal) are unknown; docs call 'PrepareCastGlamour (439) etc.' community ClientTrigger commands, DyeInformation 24 B unnamed. Server side needs ItemStack stains (2 per item; DyeCount 0/1/2 per equipment per lane-gear-audit), persistence, then ItemInfo/ModelEquip/CommonSpawn stain bytes. Equipment appearance with stain also needs the render check in the client (colour palette rows).
5. Dye shop quest gates (66754...) are data only; shop front gating not verified.

## Ran / not run
Ran: TC sheet reads (Stain, StainTransient, Quest via tools/story, GeneralAction, Item), builder, checker (OK 19), `git apply --check`. Not run: .NET, game, any server, live client.

## Live-only questions
- Does a fresh character already have the dye option without link 14? Which menu entry or packet opens the dye window and what the dye-apply request looks like.
- Is 66235 offerable at Lv15 without the airship quest (TC row says yes)?
- Real Item hand-over prompt behaviour (NpcTrade with HQ/NQ filter).
