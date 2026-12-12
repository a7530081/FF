# REVIEW kit-BLM (read-only review, 2026-12-13)

Verdict: integrate (opt-in; add the hook lines after a clean `git apply`).

- Applies: `git apply --check` passes at HEAD 4c2b736e (the lane was built at 182ae008). Hook anchors still hold: OriginalFront/Program.cs:137 and Server/Program.cs:27.
- New files only: 10 `--- /dev/null` entries, no modifications. Inert: no module initializer or static constructor, and `Apply` is called only from the documented env-gated hook. No absolute user paths found in the patch.
- Sheet match: all 39 kit.json actions were compared programmatically with `data/jobs/generated/{blm,thm}/actions.json` on name, unlock level, cast, recast, charges, cost type and value, and per-bracket potency. 0 mismatches. A 12-action spot-check (大暴雪, 魔紋重置, 悖論, 崩潰, 超暴雪, 異言, 昏亂, 暴雪, 絕望, 超雷電, 耀星, 高階雷電) agrees on levels and quest ids. Trait 460 (quest 67217) and Trait 174 (quest 68128) gates match traits.json.
- Web-informed parts: the BLM order is labelled "web-informed (order only)" and cites thebalanceffxiv. Thresholds (9600 MP, ttk 9/15/20, 2400 floor) are labelled INFERRED or taken from existing data. I found nothing invented.
- Tests: the checks assert real rules (owned actions, MP, gauge oracle, GCD, recast, determinism, no refused confirms). The negative control fails 75 checks on today's data and `run-final.txt` has 112 PASS and 0 FAIL, so the checks do bite. I did not rerun them.
- STATUS: honest. It says headless engineering evidence only, lists the not-run suites, and lists 7 OPEN items and 2 accepted regressions (AoE Lv90-92 -4%, no-gate Lv56-71 -13%).
- Caveats for the integrator: Ley Lines and Between the Lines are not positioned. The kit supersedes the rotation-THM overlay's BLM Lv40-49 entries. Hooking it in must be followed by the Server.Checks and JobSim golden suites, which the lane did not run.
