# REVIEW rotation-THM (read-only review, 2026-12-12)
- All 3 patches pass `git apply --check`. Files touched: SpecOverlay.cs, overlays/{thm,blm}.json, tests/Reimagined.ThmRotation.Checks (new), SpecRotation.cs (0002), JobData.cs (0003). All inside lane scope.
- No absolute user paths, no network/process code. The tests use a temp dir and env vars only.
- Names: 14 of 14 spot-checked names (大火焰, 大暴雪, 星靈移位, 醒夢, 魔泉, 崩潰, 魔法護盾, 冰寒, 大雷電, 火光, 中暴雪, 中火焰, 中雷電, 靈極魂) occur in data/original-client/progression/THM.json. All except 靈極魂 also occur in generated actions.json, as expected.
- Thresholds are copied from generated brackets. The entry order is INFERRED from a single-seed dummy simulation, and STATUS.md labels it that way. The tests assert idle, legality, quest gates and sheet parity, so they do assert something. They are engine-only: no client and no party were run.
- 0001: integrate (inert until the hook). 0003: integrate together with 0001. Fix first: make_overlays.py hashes blm.json, so rerun it if blm.json is regenerated.
- 0002: hold. It changes BLM too (a damage change, and 魔泉 is no longer cast at Lv42+), and it bypasses the overkill/Swiftcast guard of PlanElemental. STATUS.md says it was not measured in a party. Without 0002 the THM overlay still works; the Fire III entries are just dead.
