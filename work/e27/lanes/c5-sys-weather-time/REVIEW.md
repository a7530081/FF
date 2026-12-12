# REVIEW c5-sys-weather-time (read-only review, 2026-12-12)

Verdict: **integrate-after-fix** (one data-label fix; no rule or runtime change needed).

## Checks
- `git apply --check c5-sys-weather-time-0001.patch` from repo root: OK. Patch = 3 new files only
  (`work/original-client-run/e27_weather_time_duty.py`, `work/original-client-run/e27_weather_time_check.py`,
  `data/original-client/e27-sys-weather-time/duty-weather.json`); lane-only extras (`build_duty_weather.py`, `harness/hook_replay.py`, HOOKS.md) stay in the lane folder.
- Inert: not imported anywhere until HOOKS.md F1/F2 are added; `duty_weather()` returns the caller's fallback unless `OF_E27_WEATHER_DUTY=1` (read per call).
- No sockets / subprocess / HTTP in patch, builder or harness. Only absolute path is the read-only TC export folder (`D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`), the same pattern as other data/original-client JSON sources; no user-profile paths or private data.
- One rule set: module only reads `weather_front.table()`; no second forecast, Codex `Forecast.update` roll rejected, no ET helper duplicated. No multi-human features.
- Checker asserts real values (switch off/on bytes for all 1000 rows, InitZone byte/flags/territory, period edges, 233 bytes, hook anchors unique).
- Spot-check against installed TC sheets (ContentFinderCondition -> TerritoryType col 12 -> WeatherRate -> Weather), 16 rows, all match patch JSON:
  CFC 11 對龍城塞石衛塔 1042/27 小雪; 27 凜冽洞天披雪大冰壁 1062/42 暴雪; 32 幻龍殘骸密約之塔 1063/74 妖霧; 56 伊弗利特討伐戰 1045/25 熱浪;
  57 泰坦討伐戰 1046/23 煙霧; 58 迦樓羅討伐戰 1047/26 暴風; 72 真 利維坦殲滅戰 281/38 暴風雨; 77 真 拉姆殲滅戰 374/43 雷雲; 79 真 濕婆殲滅戰 377/46 極光;
  66 善王莫古爾・莫古XII世殲滅戰 1067/30 妖霧; 1/4/15/16/84/830 -> rate 0 晴朗. Counts 1000 rows / 793 single confirmed.
  The TC display names quoted in STATUS.md are verbatim (CFC source column 43).
- STATUS.md honest about MEASURED/INFERRED/OPEN and states no client verification; with one exception below.

## Fix before integration
1. `build_duty_weather.py` uses CFC source column 0 as `cfcName`, and STATUS.md / duty-weather.json `source.columns` say "CFC source column 0 = name".
   Source column 0 is the internal short code (`r1d1_re`); the TC display name (`對龍城塞石衛塔`) is source column 43.
   Either take `cfcName` from source column 43 (and keep the short code as `cfcShortCode`) or rename the field, then rebuild the JSON,
   correct the column note in STATUS.md / `source.columns`, and regenerate the patch + sha256. Not used by runtime code, so no behaviour change.
