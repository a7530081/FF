# c5-sys-weather-time hooks (integrator only; 2 one-line additions, no existing line changes)

Apply `c5-sys-weather-time-0001.patch` first (3 new files: `work/original-client-run/e27_weather_time_duty.py`,
`work/original-client-run/e27_weather_time_check.py`, `data/original-client/e27-sys-weather-time/duty-weather.json`).
Then add the two lines below. Line numbers are HEAD 63e94e35 / working tree 2026-12-12; the anchor text is what counts (each anchor is a whole
line that occurs exactly once in `bridge_front.py` in both; `e27_weather_time_check.py` asserts that).
Both hooks are inert unless `OF_E27_WEATHER_DUTY=1` (read per call in `e27wt.on()`): with the switch unset the duty InitZone keeps today's byte.
Add `OF_E27_WEATHER_DUTY` to the unset list of the suite runner together with the other OF_* switches.
No host (.NET) hook: the rules side has no weather consumer.

## Front: work/original-client-run/bridge_front.py

F1. AFTER `import weather_front as wf` (HEAD line 93, working tree line 101):
```
import e27_weather_time_duty as e27wt  # noqa: E402  (E27 c5-sys-weather-time: inert unless OF_E27_WEATHER_DUTY=1)
```
F2. AFTER `        weather = getattr(self.a, 'weather', None) or 1` (inside `duty_enter_zone`; HEAD line 3236, working tree line 3268; `terr` is in scope):
```
        weather = e27wt.duty_weather(terr, weather, self.L)   # E27 c5-sys-weather-time: duty WeatherRate (OF_E27_WEATHER_DUTY=1 only)
```

Not hooked (deliberately): `duty_flow.py` line 188 (`zone_into_duty_steps(..., tf.DEFAULT_WEATHER, ...)`) builds the documentation/plan steps
only; leave it, or pass the same `e27wt.duty_weather(terr, tf.DEFAULT_WEATHER)` there later if the plan output must match the live bytes.

## Verify after hooking
```
work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 work/original-client-run/e27_weather_time_check.py
```
Expected: `e27_weather_time_check: 6620 checks passed (1000 CFC rows, 793 single-entry)`.
`harness/hook_replay.py <scratch copy>/work/original-client-run` inserts F1/F2 into a scratch copy and calls `BridgeConn.duty_enter_zone`
for CFC 11 (territory 1042): byte @0x10 = 2 with the switch off, 15 (小雪) with it on.
