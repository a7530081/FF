# c5-sys-weather-time FINAL

Verdict: **ready** (default-off; hooks needed; engineering checks only, nothing seen in the client)

Version chosen: **ours, with Codex's single fix merged** (Codex takeover2 `replacement.patch` = our 0001 patch + the cfcName fix; its claims re-checked: CFC column 0 = internal short code, column 43 = TC display name, 1000 rows / 201 empty display names / 793 single / 207 multi all reproduced from the installed sheets). Reason: same content, fix identical in effect; ours regenerated from the builder so the evidence table is reproducible, LF line endings, and the builder keeps the lane-local harness. Codex's `Forecast.update(roll)` / `from_clock` stay rejected (second, non-deterministic weather rule; see STATUS.md items 1-2).

## Files the patch adds (FINAL/c5-sys-weather-time-0002.patch, sha256 5a4a682e9db76bba7dcb951ced6beac718a75694b667f69802c5e7e8725d259e, against HEAD f61df076)
- work/original-client-run/e27_weather_time_duty.py
- work/original-client-run/e27_weather_time_check.py
- data/original-client/e27-sys-weather-time/duty-weather.json (1000 CFC rows; now `cfcShortCode` = source col 0, `cfcName` = source col 43 TC display name)
Lane-only (not in the patch): build_duty_weather.py (fixed to emit both fields, LF), harness/hook_replay.py.

## Hooks the integrator must add: FINAL/HOOKS.md (2 one-line additions in bridge_front.py: import after line 101, duty_weather call after line 3268 in duty_enter_zone). Add OF_E27_WEATHER_DUTY to the suite runner's unset list.
## Switch: OF_E27_WEATHER_DUTY=1 (default OFF = today's byte, `--weather` default 2).

## Makes playable
Not new content. Changes the weather byte of duty InitZone for single-entry-WeatherRate instances: 793 CFC rows (212 named rows where the weather differs from today's fixed 晴朗, e.g. 對龍城塞石衛塔 小雪, 真 濕婆殲滅戰 極光). Multi-entry (207) keep the fallback. Playable-after-integration count for new quests/duties/items: 0 (212 duties get changed weather).
Needs: live measurement L1 (enter CFC 11 / 79 with switch on; screenshot + E27 WEATHER log line vs switch off); L2 ET clock reading; L3 multi-entry instances. The INFERRED claim (retail sends instance territory's weather in the instance InitZone) is unverified.

## Checks run (scratch, main tree untouched)
- builder rerun from installed sheets: 1000 rows, 793 single, 0 shared-table mismatches, Codex sample rows 1-3 all match.
- spot-check CFC 1/4/11/27/32/56/57/58/66/72/77/79 vs sheet chain (name, territory, WeatherRate, Weather): all match (names verbatim TC col 43).
- `git apply --check` from repo root: OK. Real apply onto `git archive HEAD` subset in scratch: OK; checker `6620 checks passed`; hook_replay: switch 0 -> byte 2, switch 1 -> byte 15 + log line.
- No sockets/subprocess; patch is 3 new files, inert until hooked.

## Conflicts with other lanes
None: grep of all lanes for OF_E27_WEATHER_DUTY / e27_weather_time / e27-sys-weather-time / duty_enter_zone hooks found only this lane. qb-1/2/3 carry weatherRate as data only (no shared ids); c5-sys-collections ET helper not duplicated.
