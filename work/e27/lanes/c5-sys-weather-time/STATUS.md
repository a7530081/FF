# c5-sys-weather-time — 天氣與艾歐澤亞時間 (patch lane, 2026-12-12)

Engineering checks only. Nothing here was seen in the client; no claim of client behaviour is made from code or data.

## Deliverables
- `c5-sys-weather-time-0001.patch` (sha256 0b620d0929d5ef33631c546790f41fbb4da66f8c6a5f74eec1c2e980d406f679): 3 NEW files
  - `work/original-client-run/e27_weather_time_duty.py` — duty-instance InitZone weather from the instance territory's single-entry WeatherRate
  - `work/original-client-run/e27_weather_time_check.py` — offline checker / replay (6620 checks)
  - `data/original-client/e27-sys-weather-time/duty-weather.json` — evidence table, all 1000 CFC rows that have a territory with a WeatherRate
- `HOOKS.md` — 2 one-line additions in `bridge_front.py`
- `build_duty_weather.py` — rebuilds the evidence table from the installed TC sheets (writes only into the root given as argv[1])
- `harness/hook_replay.py` — inserts the hooks into a scratch copy and replays `BridgeConn.duty_enter_zone`

## Switch
`OF_E27_WEATHER_DUTY=1` enables; default OFF. Off = the duty InitZone weather byte is exactly today's (`self.a.weather or 1`, i.e. `--weather`, default 2).
Field/town weather is NOT touched (it is already default-ON in HEAD via `weather_front.py`, `OF_WEATHER`).

## One rule set (decision between versions)
- Existing main-tree version: `work/original-client-run/weather_front.py` (E19) — port of the client's own forecast function 0xc85b50, 1400 s periods,
  InitZone weather at login/zone change (`zone_c.py:328`, `bridge_front.py:4623`), WeatherChange 233 timer (`bridge_front.py:613-660`). **This is the one version.**
- Codex proposal (`work/codex/systems/task25-coverage.md:16`, `work/codex/systems/solo-round1/weather/`): a `Forecast` class with `update(zone, period, row, roll)`
  and a `from_clock` cache over `weather_front`. Not taken (see items 1-2). This lane's module only reads weather_front's table and never computes weather itself.
- Other lanes: `qb-1/2/3` only carry `weatherRate` as data and quest-battle `DEF_WEATHER_BOSS/RETURN` instructions (quest-battle scope, not wired here);
  `c5-sys-collections` has its own Eorzea clock-window helper for its log rows — not duplicated here (this lane adds no ET helper).
  `work/codex/paths/proposed/work/original-client-run/weather_front.py` differs from the current file only in how the sheet path is found (build(), line 142,
  `project_paths.local_paths()`); no weather rule change, outside this lane, not taken here.
  `config/story/battle-weather.json` is Godot-era render data (used only by `src/Reimagined.Client/*.gd`), not a server rule.

## Decisions
| # | Item | Decision | Reason |
|---|------|----------|--------|
| 1 | Codex `Forecast.update(zone, period, row, roll)` | 要改 (rejected as written) | Caller-supplied random `roll` is a second weather rule. The client's forecast is deterministic (weather_front.py header, MEASURED-STATIC 0xc85b50), so a rolled weather would disagree with the client's own forecast UI. |
| 2 | Codex `Forecast.from_clock` (expired-period guard / cache) | 先留 | Redundant: `bridge_front._weather_send_if_changed` already de-duplicates by `(territory, weather)` and the Timer uses a generation token. No new behaviour. |
| 3 | Codex `sample.json` (WeatherRate rows 1-3) and its 1399/1400/2799/2800 claim | 接 (as evidence only) | Re-checked: rows 1-3 equal the sheet (`codexSampleRecheck` in duty-weather.json); period edges and relog re-run on weather_front in the checker, step 4. |
| 4 | Duty-instance weather from the instance territory's WeatherRate (single-entry rows only) | 接 (default-off, this patch) | HEAD sends fixed 2 晴朗 into every duty InitZone (`bridge_front.py` duty_enter_zone; `duty_flow.py:188`), while e.g. 對龍城塞石衛塔 (CFC 11, territory 1042) has WeatherRate 27 = 小雪 100 and 真 濕婆殲滅戰 (CFC 79, 377) WeatherRate 46 = 極光 100. Single-entry ⇒ result independent of the clock. |
| 5 | Multi-entry instance rates (207 of 1000 CFC rows) | 先留 | Whether instances follow the 1400 s cycle / get 233 is not measured; fallback kept, logged as OPEN. |
| 6 | InitZone flag 0x200 (forced weather) in duties | 先留 | Doc names the flag (travel-packets row 916) but the effect on an instance is unmeasured; not set. |
| 7 | Eorzea time | 接 (no change needed) | Already follows the IPC header timestamp (`lobby_b.build_ipc` writes `int(time.time())`; travel-packets.md:46 and §5.6). No time packet exists in our docs; none invented. FixedTime is client-side (TerritoryType +0x18, §5.6). |
| 8 | Host (.NET) port of the weather algorithm (`src/Reimagined.OriginalFront/E27/`) | 先留 | No rules-side consumer (grep of src/ for Eorzea/weather finds only Godot files). A port would be a second implementation. |
| 9 | Weather-forecast NPC scenes (`data/story/scenes/custom/cmndefweatherforecast_00204.json`, `cmndefweatherforecastinterritory_00310.json`, `ctsmkdweatherforecast_00925.json`) | 先留 (content closed) | Event/custom-talk wiring is event-system scope; which NPC/ENpc opens them is not verified here. |
| 10 | Scripted weather changes in quest battles / duties (`DEF_WEATHER_BOSS`, `DEF_WEATHER_RETURN` in qb lanes) | 先留 | Belongs to the quest-battle director lanes; payload = 233 (documented) but trigger/values per battle unmeasured. |

Counts: 接 3 (items 3, 4, 7) / 要改 1 (item 1) / 先留 6.

## Evidence
- MEASURED (sheet): ContentFinderCondition source column 0 = name, 1 = TerritoryType (found by matching CFC 1/11/27/56/79/830 → 1039/1042/1062/1045/377/1048);
  TerritoryType source column 12 = WeatherRate; WeatherRate even/odd = Weather/Rate; Weather column 0 = TC name. Read via `tools/job_audit/local_excel.read_sheet`
  from `D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`; source fingerprints stored in duty-weather.json `source`.
- MEASURED (cross-check): the sheet rebuild equals `data/original-client/weather/weather-rates.json` for every CFC territory (`sharedTableMismatches: []`).
- MEASURED (doc): InitZone 916 u8 weather @0x10, flags @0x12 incl. 0x80 instanced, 0x200 forced weather (`docs/original-client-travel-packets.md:97`);
  WeatherChange 233 8 B (`:95`); weather/time (`:46`, `:206-207`).
- INFERRED: that retail sends the instance territory's (single) WeatherRate weather in the instance InitZone.
- OPEN: client display of the duty weather; multi-entry instance weather; 0x200; scripted changes; one in-game ET clock reading vs unix/175 (carried from weather_front.py header);
  `test_weather_front.py` named in the weather_front.py header does not exist in the tree (Glob) — this lane's checker step 4 covers period edges / relog / 233 bytes.

Sample (TC names verbatim): CFC 11 對龍城塞石衛塔 → 15 小雪; 27 凜冽洞天披雪大冰壁 → 16 暴雪; 32 幻龍殘骸密約之塔 → 17 妖霧; 56 伊弗利特討伐戰 → 26 熱浪;
57 泰坦討伐戰 → 29 煙霧; 58 迦樓羅討伐戰 → 28 暴風; 72 真 利維坦殲滅戰 → 23 暴風雨; 77 真 拉姆殲滅戰 → 22 雷雲; 79 真 濕婆殲滅戰 → 35 極光;
66 善王莫古爾・莫古XII世殲滅戰 → 27 妖霧 (a different Weather row with the same TC name as 17); the 2.0 dungeons 1/2/3/4/6/8/15/16 and 830/84 → 2 晴朗 (= today's byte).

## What was run (all in scratch `%TEMP%/c5wt`, main tree read-only)
1. `python -I -B -X utf8 work/e27/lanes/c5-sys-weather-time/build_duty_weather.py <scratch>/tree` → `rows {'cfcRows': 1000, 'single': 793, 'multi': 207} shared mismatches 0 codex [all True]`.
2. Checker on a scratch copy of the working tree: `e27_weather_time_check: 6620 checks passed (1000 CFC rows, 793 single-entry)`.
3. `git archive HEAD` subset → scratch, `git apply` the patch, checker again: 6620 passed; `harness/hook_replay.py` on that HEAD copy: switch 0 → byte 2, switch 1 → byte 15 + log line `E27 WEATHER duty InitZone territory 1042 weather 15 (WeatherRate 27 single entry 15 小雪)`.
4. `git apply --check work/e27/lanes/c5-sys-weather-time/c5-sys-weather-time-0001.patch` from the repo root: OK (writes nothing).

## Shortest live measurements
- L1 (decides item 4): with `OF_E27_WEATHER_DUTY=1`, enter CFC 11 對龍城塞石衛塔 (or 79 真 濕婆殲滅戰); screenshot: is snow (aurora) shown, and does the log show the E27 WEATHER line? Then the same with the switch off for comparison.
- L2 (ET): one in-game clock reading in the field at a known unix time; expect ET hour = (unix // 175) % 24.
- L3 (items 5/6): one duty with a multi-entry rate, stay across a 1400 s boundary; record whether retail-like weather changes are expected (needs a reference source first).

## Owner decisions (conservative default taken)
- Enable duty weather by default? Default kept OFF until L1 is seen.
- Multi-entry instance rates: keep fixed fallback (default) vs draw by clock like the field.
- Weather-forecast NPCs: left closed.
