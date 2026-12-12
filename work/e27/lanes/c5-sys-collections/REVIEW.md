# Review: c5-sys-collections
Verdict: integrate (no required fixes).

Checked:
- `git apply --check` is OK. The patch creates 3 new files: `data/original-client/e27-sys-collections/sightseeing.json`, `work/original-client-run/e27_collections_rules.py` and `work/original-client-run/e27_collections_check.py`. No existing file is modified, and the lane folder has no extra files.
- It is inert. The library has no caller and nothing is registered. `on()` needs `OF_COLLECTIONS=1`, and `try_log` raises `PermissionError` when it is off. The checker asserts this. `register.json` has `queued_for_integration:false`.
- No absolute user paths, private data, network or process code. Paths come from `__file__`.
- Names: I read all 340 rows through `work/codex/systems/solo-round2/native.py`, which checks columns against the R10 schema, against the installed TC sheets Adventure, Emote and PlaceName (read-only). All 340 match exactly on name, place name, emote id and emote name, MinTime, MaxTime, MinLevel and Level row, with 0 mismatches. That covers more than the 12 required entries. Samples: 梭魚碼頭, 撒拉奧斯的遺骸, 喀恩埋沒聖堂, 悲嘆飛泉, 隔離實驗島, 寒爐村, 弓束官邸, 廢船街, 朵瓦特里沉沒神殿, 巨膽石採掘場, 瓦丘恩佩洛, 永護塔.
- Nothing is invented. The data comes from the sheets, and the unverified parts (time-window inclusivity, position radius meaning, weather conditions) are labelled INFERRED or OPEN in the code and in STATUS.md.
- No second rule set. Orchestrion rolls are explicitly left to the store lane. No multi-human features.
- The checker asserts real behaviour: row counts, 21 overnight windows, time boundaries, each gate, the off switch, and the already-logged and unknown-row cases.
- STATUS.md is honest: it separates MEASURED from INFERRED from OPEN and says the live packet and offset are unmeasured. I did not re-verify its measured claims about the 772 orchestrion rolls and the 39 name mismatches.

Nits (not blocking):
- The position gate (`distance <= Level.Radius`, radius about 0.43 to 0.67) is probably stricter than the real game. It is labelled INFERRED and the log is default-off, so decide before wiring.
- The checker depends on `data/original-client/store/unlock-items.json` and hard-codes the count 772, so it will fail if the store lane's data changes.
- I did not run the lane checker.
