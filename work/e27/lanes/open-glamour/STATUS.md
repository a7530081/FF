# open-glamour lane (patch lane; main tree untouched)

2.0 open content: 武具投影 unlock quests and 投影台. Labels: MEASURED = file:line / sheet row read; INFERRED = joined by value or name; OPEN = no source found.

## Delivered
- open-glamour-0001.patch (`git apply --check` OK from repo root, 0 CR bytes): 4 NEW files under data/original-client/e27-open-glamour/
  - build_glamour_dossier.py (reads only existing repo data + optional TC sheets via tools/job_audit/local_excel.py; env REPO_ROOT, TC_EXD)
  - glamour-dossier.json (27 KB; quests, scenes, placements, shops, 投影台 chain, territory serving flags, sheet rows)
  - check_open_glamour.py (offline; joins quest/NPC names, rewards, shop rows, sheet joins; `--rebuild` compares with a fresh build)
  - register.json (INERT: every quest `offer:false`, unlock-link grant `defaultOn:false`)
- stage/ = the same files unpacked (used to run them with REPO_ROOT=<repo>). Nothing in src/ or the front reads any of it. No switch needed: it is data.

## What the original requires (MEASURED, TC names verbatim)
- Two parallel unlock quests, each gives 武具投影 (GeneralAction 22) and 投影範本 (25) by LearningAction, HowTo 164 武具投影 / 247 善用投影台, ScreenImage UNLOCK_PATTERN_MAKING 172, items 幻象棱晶 x12 + 綠色貝雷帽 (data/story/quests/quests/<id>.json rewards; quest-rewards.json agrees):
  - 66957 身著幻影的男人 (SubCts806_01421, lv15, 所有職業): issuer/target 維斯卡德 1006969 (territory 156 摩杜納, l1f1), hands an item to 羅薇娜 1001304 (156), scene 2 NpcTrade, reward scene 5.
  - 68553 華麗的投影世界 (SubCts896_03017, lv15, 所有職業): issuer/target 斯威爾蓋姆 1004990 (140 西薩納蘭), talk to 福爾克琳德 1004096 (140) who gives event item 血柳橙汁, scenes 4/5 NpcTrade, reward scene 5.
  - questLock cross-links 66957 <-> 68553 (INFERRED: one route per character).
- Follow-ups (crafter category 能工巧匠 id 33, lv15), reward 純淨棱晶 x1, and each opens one shop gate (shops.json questGate):
  - 66958 出售幻影的男人 (after 66957; 維斯卡德 / 羅薇娜, 156) -> shop 262459
  - 68554 美與幻影的秘笈 (after 68553; 斯威爾蓋姆 / 福爾克琳德 / target 格貝林 1024586, 140; trade scenes 4, 7, 8) -> shop 262901
- Vendors: 塔塔羅伽 1006970 (幻象商人, 156, instance 4615597) and 格貝林 1024586 (貿易人員, 140, instance 7138828), both list GilShop 262459 + 262901 (19 items each: 7 秘笈幻象之卷 300, 純淨棱晶 200, 驅幻晶 500, 皇帝的新… gear) and SpecialShop 1769713 / 1769815 「回收幻象棱晶」, plus a SwitchTalk handler.
- 投影台: EObjName 2009439 投影台 -> EObj row Data 721347 -> CustomTalk 721347 = script CmnDefPrismBox_00451 (defines HOW_TO_ID_1 248 裝備幻影化, HOW_TO_ID_2 247, REWARD_PROJECTION 15). Scene 0: if `IsReward(15)==false` SystemTalk 「無法使用，尚未開啟「武具投影」功能。」(data/story/scenes/custom/cmndefprismbox_00451.json), else HowTo 248/247 once, PlaySharedGroupTimeline, `OpenPrismBox`.
- Unlock link join: GeneralAction 22 and 25 column 4 = 15 = REWARD_PROJECTION 15 (MEASURED values; INFERRED that column 4 is UnlockLink, same column is 4 for 傳送 and 1 for 返回 = Action 5/6 UnlockLink).

## What our server already has (MEASURED)
- Capabilities served: `cutscene, guild-join, hand-over, scene-zone-move` (ClientQuests.cs:105 = event_flow.py:374); hand-over needs OF_QUEST_ALLOW_HANDOVER=1, multi-NPC trades OF_QUEST_TRADE_MULTI (E27 trade-multi pilot 66207).
- GilShop routing + buy (event_flow.py:1116), SwitchTalk variation resolution (event_flow.py:973); shop questGate NOT enforced (RunService.Quests.cs:308, IC-SHOP-GATE-1); SpecialShop is in the "started and finished without a scene" kinds (event_flow.py:78), so 回收幻象棱晶 does nothing.
- UnlockLink wire: PlayerSetup bitmask 0x363 (zone_c.py:156, default links 1 and 4) and ACS 41 {link,1} (bridge_front.py:1246, MEASURED-STATIC per comment; used for mount speed and dive). Link 15 is never set.
- HowTo seen bits: zone_c.py:144 (INFERRED offset). The quest scene itself calls HowTo/LearningAction/ScreenImage inside the client script.
- Territory 140 served with npcs/appearance true; territory 156 (Mor Dhona) served as field but `npcs:false, npcAppearance:false` (data/territories/served-index.json), so 維斯卡德/羅薇娜/塔塔羅伽 do not appear.

## Why the quests are not playable now (exact gaps)
1. None of 66957/66958/68553/68554 is in definitions-e25c/d, playable*.json or coverage-arr.json: the typed generator (work/e24/quest-tools/build_playable_general.py) only builds group members (class:*, msq:*). A generic side-quest group (or a trial file built from a typed object) is needed; I did not hand-write playable shapes (scene order of NpcTrade/event-item scenes would be guessed). The dossier gives the scene tags per quest to feed that generator.
2. Server grant of UnlockLink 15 on completing 66957 or 68553: no quest-complete hook sends ACS 41 {15,1} (capability "unlock-link" missing; wire exists). Needs a live check that the client enables GeneralAction 22/25 from that bit (OPEN: whether GeneralAction gating uses UnlockLink at all).
3. 68553/68554 event items (血柳橙汁 2002416, 東方風味柳橙汁 2002417, 介紹信 2002407) come from a second NPC (福爾克琳德) and a two-step trade (68554 scenes 4,7,8): needs trade-multi data entries (E27 builder pattern) and event-item bookkeeping; not authored.
4. 投影台 cannot be started: EObj 2009439 has no placement in data/original-client/npcs/*.json eobjs (placementsInNpcIndex = []); the layout instances are not extracted. Even when placed, `OpenPrismBox` opens a client UI that talks to the server for Glamour Dresser / Mirage plates / prism inventory; no such packet or container is served (docs/original-client-features.md:132 UNTESTED; PrepareCastGlamour 439 etc. community-only). Missing: glamour dresser inventory container, GlamourDressers/Cabinet sheets, stain/prism consumption, item-appearance write (equip display) packets.
5. 回收幻象棱晶 SpecialShop: no routing; sheet rows 1769713/1769815 read (raw columns show 純淨棱晶 7671 x4 -> 2級純淨棱晶 7672 pattern; INFERRED, column roles not verified, not asserted as data).
6. Mor Dhona NPC spawn data absent (156), so the 66957 branch and vendor 塔塔羅伽 are unreachable; West Thanalan branch (68553) is the only reachable route today.

## Ran / not run
Ran: builder, checker (`OK`, with `--rebuild` identical), `git apply --check`. Not run: .NET, any front/server, game, live client. Nothing here claims client behaviour.

## Questions only a live session can answer
- Does the client grey out 武具投影 without UnlockLink 15 and enable it after ACS 41 {15,1} alone?
- Does the Glamour window open from the 投影台 CustomTalk with only EventPlay of scene 0, and which Mirage packets does it send?
- Does the client or server pick which of the two same-seller shops (262459 vs 262901) opens (SwitchTalk / TopicSelect)?
