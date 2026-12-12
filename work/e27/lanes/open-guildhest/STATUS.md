# open-guildhest lane (行會令: unlock and the 14 guildhests; patch lane, main tree untouched)

ENGINEERING CHECK ONLY: nothing was run in a client or against a server. Labels: MEASURED (sheet row / repo file read) / INFERRED / OPEN.

## Result in one line
Nothing is registerable. The patch adds inert DATA plus a checker: a 14-row guildhest table, a 10-captain table, the 3 unlock quests, and an empty `register.json` with the exact gap list (G1-G10). No src/ or front file is edited.

## Patch
`open-guildhest-0001.patch` (8 NEW files, `git apply --check` from repo root: OK), all under `data/original-client/e27-open-guildhest/` plus one test:
- `_common.py`, `build_guildhest_tables.py` (deterministic; `--out <dir>`), `check_open_guildhest.py` (`--no-sheet` skips the rebuild comparison), `register.json` (`enabled:false`, `quests/duties/capabilities: []`, `blocked` = G1-G10), `guildhest-table.json` (14), `officer-table.json` (10), `unlock-quests.json` (3).
- `tests/E27OpenGuildhest/test_open_guildhest.py` (11 tests, 5 of them negative cases).
- Switches: none. Nothing reads the folder; nothing is added to playable.json, FrontServedCapabilities, duties/index.json or any shared list.

## What the original requires (MEASURED unless marked)
- 14 guildhests = ContentFinderCondition 42-55 (ContentType 3 行會令; names verbatim, e.g. 42 完成集團戰訓練！ Lv10 / 55 制止三方混戰的巨人族，守住遺物！ Lv40), InstanceContent rows 10001-10014 (30 min, BGM 40, WinBGM 18, type 3), instanced territories 214 190 215 216 191 192 220 219 221 222 223 298 299 300 (TerritoryType names go001-go014 in CFC order). 13 are 4-player, CFC 55 is 8-player (ContentMemberType 3). InstanceContent reward/boss columns are all 0; CFC.UnlockQuest = 0 and ReqInstance = 0 for all 14.
- GuildOrder sheet rows 1-14: objective, two hints, description (verbatim in the table), captain id (Column0), numbers Column5-8 (INFERRED reward amounts, unnamed), InstanceContentTextData objective ranges (1400-1411 ... 3300-3322, verbatim lines in the table).
- GuildOrder row n <-> CFC 41+n is INFERRED; the checker enforces a keyword that occurs in both the CFC name and the row text for every pair (e.g. 金幣龜, 炸彈, 巨人族) and that the row's captain is the city captain of the territory background (s1 提落落, f1 里巴爾德, w1 羅斯特・拉比特, r1 西多妮亞, l1 阿奇姆巴爾特).
- Captains (ENpcResident title 行會令特務隊長): each of the 5 has two ENpc ids with the same name: field captain (ENpcBase Column2 = 0x17xxxx GuildOrderGuide row 1-5: 1004741 里巴爾德, 1004743 羅斯特・拉比特, 1004745 提落落, 1006742 西多妮亞, 1006744 阿奇姆巴爾特) and an instance-side captain (Column2 = 0x18xxxx GuildOrderOfficer row 1-5: 1004742, 1004744, 1004746, 1006743, 1006745; GuildOrder.Column0 names these). Only three field captains are placed in the client layout (148, 140, 138, layer Guild_order, with the Quest handler); 西多妮亞 (155) and 阿奇姆巴爾特 (156) are placed with no handler (`decor`); no instance-side captain is placed anywhere.
- Unlock: three quests, all 行會特令 Lv10 (65594 西薩納蘭: 托托諾瓦 -> 羅斯特・拉比特; 65595 拉諾西亞: 斯威古斯奇夫 -> 提落落; 65596 黑衣森林: 蒂爾尼 -> 里巴爾德). Each lists the leve unlock quest 挑戰理符任務 (66223 / 66229 / 65756) as previous, each of those lists a story quest battle (65856 / 66005 / 65665). Reward: optional 治療劑 x3 / 乙太藥 x3, system reward 7 = QuestRewardOther 天書奇談, Quest.InstanceContentUnlock = CFC 42 (InstanceContent 10001); scene 2 plays ScreenImage 21 and 91, HowTo 134 (blank name in sheet) and 71 (行會令), "開放了「任務搜尋器」". UNLOCK_IMAGE_GUILDORDER 21 is on the three leve unlock quests. No other quest in data/story (5262 records) unlocks CFC 43-55.

## What our server already has (MEASURED, source text)
- Duty session machinery (DutyHost/DutyCatalog, `duty start <cfc>` aid, OF_DUTY) loads `data/original-client/duties/index.json`; none of the 14 has a file. Unlock = `DutyDef.UnlockQuest` (single int from duty.unlock.msqQuest) and level (DutyHost.Unlocked()).
- The only mention of guildhests in code is the project currency rule `guildhest base 20` (ClientStore.cs:154/174), a project rule.
- FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105). None of the six chain quests (65856 66005 65665 66223 66229 65756) nor 65594-6 is in playable.json.

## Gap list (what is missing; full text in register.json `blocked`)
G1 unlock path: Quest.InstanceContentUnlock "any one of three quests" has no representation (single-int UnlockQuest) -> code change. G2 availability rule of CFC 43-55 is not in any local sheet (OPEN, not invented). G3 merge hazard: adding the 14 as ordinary duty files would open all by level alone. G4 Duty Finder/unlock bitmask/CFNotify packets unrecorded. G5 handler kinds 0x17/0x18 are not in event_packets.HANDLER_TYPE (talk starts and finishes without a scene); menu contents unknown, GuildOrderGuide/Officer columns unnamed. G6 no npcs/spawns/encounters for the 14 instance territories (backgrounds are field bgs; 190=219, 192=220, 223=298, 299=300 share one). G7 enemies/waves/win rules OPEN (prose names are not BNpcName bindings). G8 GuildOrder Column5-8 meaning. G9 prerequisite chain (quest battle + leve run loop) not served. G10 scene kinds of the unlock quest (QuestReward, ScreenImage, SystemTalk, HowTo) and the grant of system reward 7 unmeasured.

## Ran
- builder (`REPO_ROOT=<repo>`), checker (issues 0, 2 notes, sheets compared), 11 tests OK, all with `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8`; `git apply --check` from the repo root; patch applied into an empty scratch directory and checker + tests re-run there with `REPO_ROOT` pointing at the repo.
- NOT run: .NET, the front test-suites, any server, the game. No web search (a community reference for the CFC 43-55 availability rule would be the next research step; none was used, nothing is claimed from memory).

## Questions only a live session / more research can answer
1. How does a fresh character see the guildhest list: do CFC 43-55 appear after 65594-6 or by level alone? (G2)
2. What do the captains' 0x17 / 0x18 handlers play (menu, register, enter)? Which scene numbers? (G5)
3. What do GuildOrder Column5-8 pay, and where do the first-clear bonus and the 理符-style "報酬" show up? (G8)
4. Are the instance-side captains (0x18) spawned inside the instance or only at the entrance? Where? (G6)
