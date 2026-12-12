# open-retainer lane (E27) — STATUS

Scope: 2.0 open content "僱員" (retainers): unlock quests, the summoning bell (TC name 傳喚鈴, no item is called 僱員鈴), ventures (探索委託).
Result: a DATA-ONLY patch plus an exact gap list. Nothing in the retainer feature can be served by the capabilities the front serves today
(FrontServedCapabilities = guild-join, scene-zone-move, hand-over, cutscene; src/Reimagined.Runs/ClientQuests.cs:105), so no code and no playable listing is patched.

## Deliverable
- `open-retainer.patch` (9 NEW files, `git apply --check` from repo root: OK; no existing file is touched; line endings LF in the patch)
  - `data/original-client/e27-open-retainer/retainer-unlock-quests.json` the three quests, full records
  - `.../retainer-desks.json` the three city desks (CustomTalk 720905) + CustomTalk/DefaultTalk rows
  - `.../retainer-items.json` 11 items verbatim (7064 傳喚鈴, 21072 探險幣, ...)
  - `.../retainer-venture-sheets.json` RetainerTask* sheets: row counts, column types, 3 sample rows, sha256 (column meaning OPEN)
  - `.../retainer-script-calls.json` engine calls/queries the decoded desk and bell scripts make
  - `.../retainer-gaps.json` 15 gaps, each MISSING/STUB/PARTLY/TRIAL-ONLY with file:line evidence
  - `.../register.json` for the integrator: 3 data-ready quests (waitsForFront) + 3 desks. Inert: nothing reads it. **Do not add the quests to playable.json.**
  - `tools/original-client/e27-open-retainer/build_retainer_data.py` regenerates all data from local read-only sources
  - `tools/original-client/e27-open-retainer/check_retainer_data.py` 71 checks (structural + names verbatim against TC sheets + committed == rebuilt)
- Switches: none (no code path reads these files). Default state = inert.

## What the original requires (MEASURED unless marked)
- Quests (Quest sheet, Lv17, class category 所有職業, no PreviousQuest, mutually exclusive via QuestLock; any city, same reward 418 gil + 探險幣 21072 x6):
  - 66968 僱員大探險（格里達尼亞）: issuer 很困惑的冒險者 1008950 (132 @29.193,-1.412,52.66) -> rescue 新人僱員 1008951 in 152 (kill 2x 飢餓禿鷲 BNpcName 2757, EObj 2004103, EVENTRANGE0 level row 4696194) -> desk 帕內爾 1000233 (133).
  - 66969 僱員大探險（利姆薩・羅敏薩）: issuer 1005412 (129) -> 新人僱員 1005413 in 138 (2x 凶殘螳螂 2755, EObj 2004104) -> desk 弗里德維布 1003275 (129).
  - 66970 僱員大探險（烏爾達哈）: issuer 1008798 (130) -> 新人僱員 1008799 in 145 (2x 狂熱土狗 2756, EObj 2004105) -> desk 恰恰比 1001963 (131).
  - Scene 10 of each: QuestReward, QuestCompleted, ScreenImage(UNLOCK_RETAINER), SystemTalk x2. QuestParams UNLOCK_RETAINER = 179 (name MEASURED; "179 = ScreenImage id" INFERRED).
  - Enemy instance -> BNpcName pairing comes from data/story ("reference-derived, Sapphire spawn capture"), names are verbatim TC sheet rows.
- Desks: CustomTalk 720905 (CmnDefRetainerDesk_00009, menu text 管理僱員) on 1003275 / 1000233 / 1001963 (standing, MEASURED npcs/*.json); rows 720906 傳喚僱員 (CmnDefRetainerCall_00010), 720907 解雇僱員 (CmnDefRetainerRemove_00011).
  Desk script scenes: 0 menu, 1 hire (LoadRetainerCreation, SendRetainerCharaMake, PromptName, CreateRetainer), 2 dismiss, 3 default talk, plus market registration and remake.
- Bell: CmnDefRetainerBell_00544 (item 7064 傳喚鈴: 能夠叫出僱員的鈴鐺。只能夠設置一個。) — ~40 calls (OpenRetainerBag, RetainerTaskAccept, RetainerJobChange, OpenMarketFromRetainer ...).
- Ventures: sheets RetainerTask 1104 rows, RetainerTaskNormal 972, RetainerTaskRandom 125 (names like 探索委託：平地1級), RetainerTaskParameter 741, LvRange 21, ParameterLvDiff 101, FortuneRewardRange 101, ItemRetainerLevelUp 5.

## What the server already has
- Lobby: DistRetainerInfo 23 sent as 536 zero bytes (lobby_b.py:188-189), so 0 retainers; RemakeRetainer is a name in the action table only (chara_lobby.py:35).
- Opcode names only: 16 UpdateRetainerSlotsReply, 23 DistRetainerInfo, 693 RetainerInformation (opcodes-tc-7.3.json:61/64/4716). Nothing answers 693 (docs/original-client-features.md:233 plans "empty").
- No Retainer type in src/ (grep -ril retainer src = empty); no UNLOCK_RETAINER / ScreenImage handling in src/ or work/original-client-run/*.py.
- event-enemies exists only as a trial switch (OF_QUEST_EVENT_ENEMIES=1, StationTrial.cs:26; QuestHost.cs:24-26).

## Exact gaps (full list with evidence: retainer-gaps.json)
event-npc, eobj-interact (EObj + EVENTRANGE search), unlock-screen-image (scene 10 + client unlock flag), catalog listing, CustomTalk 720905 flow (event_flow.py:77 treats CustomTalk as scene-unsafe), retainer roster store, retainer maker packets, RetainerInformation 693 payload and the retainer inventory packets, bell placement/use, venture timers/results (column meaning of RetainerTask* is OPEN), market board.

## OPEN (only a live session or more sources can answer)
1. Gate of hiring: sheet puts UNLOCK_RETAINER on the three quests (Lv17, no previous quest); docs/references/tw-7-3/FFXIV_TW_7_3_Reference.md:732 says after 拂曉血盟 66045. The decoded desk script has no quest check (scene 0 menu unconditional). Which gate the client applies (and whether it greys the "hire" entry) is unknown.
2. Whether the TC 7.3 client shows the 179 image from our ScreenImage or needs another packet.
3. The retainer maker UI packet (not named in opcodes-tc-7.3.json); RetainerInformation 693 layout.
4. Whether the bell item (7064) needs a placed object (housing) or an item action in 2.0 cities.
5. Column meaning of RetainerTask* (tables carry no names; nothing vendored).

## What I ran / could not run
- Ran: build_retainer_data.py (scratch --out), check_retainer_data.py --repo . => `71 checks, 0 failed [structural+sources]`; `git apply --check` => OK.
  Python: work/original-client-study/venv/Scripts/python.exe -I -B -X utf8. Scratch: C:/Users/a7530081/AppData/Local/Temp/claude/s/190163945200/scratchpad/openret.
- Not run: .NET (no code patched), the game/front/server, any live check. No client behaviour is claimed. Test is a data check only.
- After applying the patch: `python -I -B -X utf8 tools/original-client/e27-open-retainer/check_retainer_data.py` (default tables path D:/Download/nj4h96/tables).
