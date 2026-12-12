# open-levequest lane (理符任務: unlock and levemetes; patch lane, main tree untouched)

## Delivered
- open-levequest-0001.patch (`git apply --check` OK from repo root): 6 NEW files under data/original-client/e27-open-levequest/: build_leve_tables.py, check_open_levequest.py (357 checks, OK), register.json (enabled:false, capabilities:[]), leve-unlock-table.json (16 quests), levemete-table.json (53 ARR levemetes), arr-battle-leves-lv1-15.json (88 leves).
- stage/ = the same files unpacked (used to run builder/checker; `REPO_ROOT=<repo>`). Inert: nothing in src/ or the front reads them. Nothing is added to playable.json / FrontServedCapabilities.
- Inputs are existing tracked data only: work/lane-leves (earlier offline TC-sheet extract, 2026-12-07; its own check-result.json: 0 failures), data/story/scenes/<q>.json (static decode of the client quest Lua), data/original-client/npcs/*.json (client layout, re-read independently by the checker).

## What the original requires (MEASURED unless marked)
- City unlock quests, all named 挑戰理符任務, Lv10: 65756 Gridania (previous 牢獄之影 65665; issuer 貢特朗 1000101, levemete 蒂爾尼 1000105, handler 393217), 66223 Ul'dah (prev 成功的兩面 65856; 尤斯塔斯 1001794 -> 托托諾瓦 1001796, handler 393223), 66229 Limsa (prev 背叛的代價 66005; 茶・莫克莉 1000970 -> 斯威古斯奇夫 1001788, handler 393225). Sources: data/story/scenes/{65756,66223,66229}.json (defines GL_ASSIGNMENT, LEVE, actors, scenes); previous quests/levels from work/lane-leves/out/unlock-gates.json (sheet Quest).
- NEW finding: each unlock quest embeds a real leve (define LEVE): 546 追擊任務：驅趕離群的安樂蜥 (Gridania), 566 追擊任務：討伐毒蜥蜴 (Ul'dah), 556 追擊任務：破壞漁場的巨型陸蟹 (Limsa); all rule BattleLevePursuit, Lv10. Their quest scenes use QuestOffer/QuestAccepted/HowTo/SystemTalk/QuestReward/ScreenImage, so the quest cannot finish without the leve accept + run loop.
- 13 camp 理符開放 quests (ARR): 65757, 66224, 66230 (Lv15), 65979, 66231 (Lv20), 66228 (Lv25), 65980, 66232 (Lv30), 65550, 65552 (Lv35), 65551, 65553 (Lv40), 65554 (Lv45). Each lists the three city quests as previous, and each also embeds a leve (rules: Pursuit 3 incl. city, Guide 3, Conciliate 2, Hunt 2, Detect/Orb/Search/Round/Drop/Sweep 1 each across all 16).
- Levemetes: handler class = id>>16: 0x6 GuildLeveAssignment (rows 393216+), 0xC company officer, 0xE CraftLeveClient. 53 ARR levemetes tabulated with name, handler, gate quest, territory, client-layout placement. 51 are placed; 1003888 格瑞斯芙・尚 (West Thanalan, Ul'dah leves) and 1003889 吉吉尤恩 (craft client) have NO placement in data/original-client/npcs (OPEN: why the layout dropped them).
- ARR battle leves Lv1-15: 88 (Pursuit 15, Search 15, Conciliate 14, Sweep 11, Round 11, Drop 10, Detect 6, Guide 6). Kill-credit only = Sweep 11; kill + drop roll = Drop 10; 67 need rule mechanics. Names are verbatim TC (BNpcName ids kept).

## Already served (MEASURED, grep)
- Nothing for leves. event_flow.py:77 lists GuildleveAssignment and CraftLeve in SCENE_UNSAFE_KINDS (started and finished without a scene). FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene (ClientQuests.cs:105). index-quests / playable contain none of the 16 unlock quests. docs/gap-ledger.md Q06 (non-MSQ quests incl. leves not built) and Q02/N06 (no BattleNPC layout) still apply.

## Gap list (capability or packet missing; nothing here can be patched safely as data)
1. Quest records for the 16 unlock quests do not exist in the quest catalog; adding them needs capabilities beyond the four served ones (leve accept/run) -> listing them now would lock skills via Reachable() wrongly, so they are NOT registered.
2. Levemete event handler 0x6xxxx scenes 0-7 (talk, menu 領取報酬/傭兵任務/採集/製作, GuildLeve window via native GuildleveAssignmentList): not served; window-filling packet for LeveWork[16], allowance count/time, completed bitset UNKNOWN.
3. Leve director 0x8001 chain (AC 100 InitDirector, DirectorVars 834, start/result/return notices): unmeasured; only 0x8003/0x8004/0x800C known.
4. Journal triggers (accept from window, start, abandon, retry, difficulty): client opcodes unknown.
5. Leve run controller: private spawn of the slot monsters, kill credit, 20 min timer, return warp; no BattleNPC layout exists in the client, so spawn positions need a project choice (labelled newly created / legacy_layout_candidate).
6. Rewards: ExpReward is 0 on sampled rows (formula open), item groups/probabilities, seals; allowance regeneration (+3 per 12 h, cap 100, cost AllowanceCost per TC text) proposal in work/lane-leves/rules.md section 3.
7. Rule mechanics for 67 of 88 Lv1-15 leves (flee, emotes, EObj/event items, escorts); gathering/craft/GC leves need job systems.

## OPEN / not claimed
- Any-of vs all-of join for camp quests' previous list (likely any-of). Whether the three tutorial leves are mandatory runs or can be skipped (scene logic not traced beyond kinds). EXP formula. Placement of 1003888/1003889.
- INFERRED: the kill-credit-only classification (Sweep/Drop) is from earlier-lane reading of battleleve*.luab variable use.

## Ran / not run
Ran: build_leve_tables.py, check_open_levequest.py (OK, 357 checks), `git apply --check`. Not run: .NET, game, any server/listener, live client. No client behaviour is claimed.
Live-only questions: does the client show the GuildLeve window from a bare scene return; CT 801 reply for 0x8001; packet carrying LeveWork/allowances.
