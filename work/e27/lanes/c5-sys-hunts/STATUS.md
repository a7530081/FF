# c5-sys-hunts lane: 狩獵（怪物通緝令 / 危險標的怪物通緝令）

Patch lane; the main tree is untouched. HEAD at check time: f353b0fe.

## Delivered
- `c5-sys-hunts-0001.patch`: 5 NEW files, nothing existing edited.
  - `data/original-client/e27-sys-hunts/build_hunts_table.py`: reads the TC sheets read-only (field names from the local xivdev/EXDSchema copy, every used column pinned to its physical type/offset) and repo data -> `hunts-table.json` (22 order types, 316 bills, 810 targets, 267 ARR lines, rewards, reward caps, source hashes).
  - `data/original-client/e27-sys-hunts/check_hunts.py`: fresh-rebuild equality + 36 fact checks (sheets, decoded board script, NPC/EObj data, unlock quests, spawn coverage) + inertness report.
  - `data/original-client/e27-sys-hunts/register.json`: lane data, switch, test commands. Touches no shared list.
  - `src/Reimagined.OriginalFront/E27/HuntBills.cs`: default-off ARR bill rules (Accept / OnKill / Claim / View) and `SelfCheck` offline replay (25 checks). Depends only on System.*.
- `HOOKS.md`: no hook required now; the deferred kill-listener hook is written out.
- `stage/` = the same files unpacked (builder/checker/compile were run from there).
- No front file (`work/original-client-run/e27_hunts_*.py`): no packet our docs describe carries hunt state (see O1-O3), so a front module would be invented wiring.

## Switches
- `OF_E27_HUNTS=1` is the only switch; `HuntBills.Attach` returns null otherwise (verified: `attach-off=True`). Even when on, nothing calls Accept, so it stays inert until O1/O2 are measured and the hook in HOOKS.md is added.

## Decisions
| Item | Decision | Reason |
|---|---|---|
| Codex proposal `work/codex/systems/solo-round2/hunts` (README, rules.patch `hunts.py` Bill, check.py) | 要改 | Its checked values hold (see MEASURED 1-4), but: it reads only subrow 0 of bill 1 and ignores the two FATE marks per daily bill (100 of 250 ARR daily lines); its `unlocked` flag has no source (the real gate is quests 67099-67101, Lv50 + GC rank 9); it would be a second, Python rule set while rules live in .NET. Replaced by HuntBills.cs (one rule set); Codex's Python is not used. |
| Single version vs other lanes | 接 this lane only | No other lane covers MobHunt*. `open-hunting-log` is a different system (MonsterNote / 討伐筆記) and is kept separate; `open-grand-company` owns GC membership/seals, which this lane only references (unlock gate, currency OPEN). `c5-sys-treasure-hunt` is 寶物庫 (unrelated). |
| Bill table (ARR + all expansions, data only) | 接 | All values read from the TC sheets, names verbatim; rebuild equality is checked. |
| ARR daily/weekly bill rules (HuntBills.cs), default-off | 接 | Pure, inert, conservative where INFERRED; only ARR order types 0/4 served. |
| FATE marks (daily line type 2, 100 lines) | 先留 (code refuses) | FieldKillView (Reimagined.Server/FieldWorld.cs:29) has no FATE id and no FATE system is served; such kills never count (counted in `FateUnknown`). |
| Weekly elite marks (order type 4, 17 bills) | 先留 | Rule accepts them, but none of the 17 BNpcNames has a spawn group in data/original-client/spawns (checker) and their spawn/respawn rules are OPEN. |
| Expansion boards (order types 1-3, 5-21; Ishgard..., quests 67655...) | 先留 | Outside current priority (2.0); rule refuses `order-type-not-served`. |
| Paying rewards (gil / exp / CurrencyReward) | 先留 | Currency id of CurrencyReward (8/20/100) is OPEN (HowToPage says 同盟徽章 but the id mapping is unverified); exp is 0 for ARR rows anyway. Claim only returns the row. |
| Board / bill / progress client wiring (front) | 先留 | Undocumented packets (O1-O3). |
| Persistence, period reset times | 先留 | In-memory only; host supplies `Period`. |

## Evidence
MEASURED (TC sheets via `tools/store/exdio`-style reads in build_hunts_table.py; repo files):
1. MobHuntOrderType row 0: Quest 0, EventItem 2001361 怪物通緝令, OrderStart 1, OrderAmount 50, Type 1; row 4: EventItem 2001362 危險標的怪物通緝令, bills 51..67, Type 2. 22 rows (rows 1-3/5 Ishgard quests 67655-67658 伊修加爾德的初級狩獵任務 ...).
2. MobHuntOrder (variant-2 subrow sheet): bill 1 subrows 0-4 = targets 1,2,3 (3 kills each, line type 1, reward 1) and 4,5 (1 kill, line type 2, reward 2). ARR daily lines: 150 plain + 100 FATE (line type 2 <=> FATE != 0 for every daily line); weekly: 17 lines, type 3, 1 kill, reward 3.
3. MobHuntTarget 1: BNpcName 785 伐木巨人, "TerritoryType" column = Map 53 -> Map.TerritoryType 155 -> TerritoryType.Map 53 (round trip holds for every target); 785 has an ambient group in data/original-client/spawns/155.json (tier legacy_layout_candidate). Target 4: 長腿老爹, territory 140, Fate 366 為老不尊——長腿老爹.
4. MobHuntReward 1/2/3 = (exp 0, gil 1000, currency 8) / (0, 2000, 20) / (0, 5000, 100). MobHuntRewardCap 101 rows (level -> exp cap).
5. HowToPage 1711: daily 怪物通緝令 and weekly 危險標的怪物通緝令 posted in 大國防聯軍, reward 同盟徽章.
6. Board: EObj 2004438 (128) / 2004439 (132) / 2004440 (130) 狩獵任務告示板, EObj.Data 721098 = CustomTalk ComDefMobHuntBoard_00202 (data/story/scenes/custom/comdefmobhuntboard_00202.json): ORDER_TYPE_DAILY_20 = 0, ORDER_TYPE_WEEKLY_20 = 4; ARR menu 怪物通緝令（每日更新） / 危險標的怪物通緝令（每週更新） / 取消 -> script call `MobHuntBoard(orderType, GC_*)`. Expansion boards check `IsMobHuntOrderTypeUnlocked`.
7. Officer: 狩獵任務負責人 ENpc 1009552 (128) / 1009152 (132) / 1001379 (130), CustomTalk 721076 ComDefMobOfficer_00180 (REWARD_MOB_HUNT 99) + SpecialShops.
8. Unlock: 67099/67100/67101 維持治安的狩獵任務（雙蛇黨/黑渦團/不滅隊）: classJobLevel 50, grandCompanyRank 9, questLock on the other two, systemReward 99, unlockParams HOW_TO_ALLIANCE_BADGE 179, UNLOCK_IMAGE_MOBHUNT 216, LOG_MOBHUNT_ORDER_UNLOCK 3709 (data/story/quests/quests/67099.json).
9. Server today: kills reach `FieldWorlds.KillListener` (FieldWorld.cs:1563-1570) with BNpcNameId + territory, unique reward key; no hunt/GC state anywhere (grep MobHunt in src/, work/original-client-run: none).

INFERRED (used conservatively in HuntBills.cs): one held bill per order type per period; kill credit = BNpcName + territory match, once per kill key, capped at NeededKills; party kills credit the human because FieldWorld invokes the listener with the human session; stale-period bills neither count nor claim; reward per completed line (each subrow has its own reward row). MobHuntOrder column `Rank` meaning (1-5) not used.

OPEN:
- O1 Which client->server packet carries "take bill N" after `MobHuntBoard` opens the client UI, and which server->client packet holds held bills + kill counts (no entry in data/original-client/opcodes-tc-7.3.json or docs/original-client-*-packets.md).
- O2 Where the unlock state for `IsMobHuntOrderTypeUnlocked` / the ARR board lives (quest-reward unlock 216/3709 path; GC rank not served at all).
- O3 How a kill progress update and line completion are shown (log message, window refresh), and when the reward is paid (on last kill vs. at the officer, REWARD_MOB_HUNT 99).
- O4 CurrencyReward id -> currency item (同盟徽章?), exp cap use of MobHuntRewardCap.
- O5 Daily/weekly reset boundaries and whether an old bill is kept across the reset.
- O6 FATE-credit rule (inside FATE only? participation?) and the weekly elite spawn rules.

Shortest live measurement (owner session, after GC rank 9 + 67099 exist on a character, which our server cannot produce today): capture one original-client session at a GC hunt board: talk to 狩獵任務告示板, pick 怪物通緝令（每日更新）, take a bill, kill one mark, open the hunt window; record client->server opcodes after the menu and the server->client packets that change the window (settles O1, O3; O2 partly). Without an official server this capture is impossible here, so O1-O3 stay OPEN until a packet reference is found by static analysis of the TC exe (search the handler behind the `MobHuntBoard` Lua call).

## Owner decisions (conservative default taken)
- Whether ARR hunt bills should be reachable before GC rank 9 / Lv50 (default: keep the original gate; nothing unlocks).
- Whether stale bills survive the daily reset (default: they do not count).
- Whether companion kills count (default: yes, as for story kills, because FieldWorld credits the human).
- Whether to pay rewards before the currency id is verified (default: no).

## Ran
- `REPO_ROOT=D:/Download/remake work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 build_hunts_table.py` (in stage) -> wrote the table.
- `... check_hunts.py` (in stage) -> `PASS 36 c5-sys-hunts data checks`, references outside lane files: none (inert).
- .NET 8 (work/engine_route/dotnet, DOTNET_CLI_HOME/NUGET_PACKAGES absolute, MSBuildEnableWorkloadResolver=false, private --artifacts-path) built a scratch console outside the repo (Nullable + TreatWarningsAsErrors, compiling only HuntBills.cs + a 2-line Main) -> 0 warnings; run -> `PASS 25 hunt-bill replay checks`, `attach-off=True`. Not compiled inside Reimagined.OriginalFront itself.
- `git apply --check work/e27/lanes/c5-sys-hunts/c5-sys-hunts-0001.patch` from repo root -> OK.
- Not run: game, any server/listener, run-suites.sh, web research. No client behaviour is claimed.
