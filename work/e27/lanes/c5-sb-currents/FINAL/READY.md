# c5-sb-currents FINAL (2026-12-12; patch built and checked at HEAD f61df076-39ef0c3f, `git apply --check` re-run OK at cd242cec; no data/, src/ or config/ change in that range)

## Verdict
ready-data-only. The review (REVIEW.md, written in this pass because none existed) gives "integrate", with no must-fix items.

## Version chosen
- **Codex alternative in work/codex/takeover2:** none. There is no `takeover2/c5-sb-currents`, and a grep of `takeover2/wave*` for sb-/Stormblood/紅蓮 finds nothing.
- **Codex `flight-currents/native.json`:** used only as a cross-check, 6/6 zones equal.
- **Codex `CurrentFlight.cs` / `flight-currents.patch`:** stays 先留. It edits the existing `ClientTravel.cs`, and its README says the FlightZones path bypasses it. There is one rule description only (HOOKS H2).
- **The patch is the reviewed lane patch, byte-identical:** `FINAL/c5-sb-currents.patch` = `c5-sb-currents-0001.patch`, sha256 b890ba8c...1c52.
  - A rebuild against the current tree gives a byte-identical `sb-currents.json`, so there was nothing to regenerate.

## Files the patch adds
5 new files under `data/original-client/e27-sb-currents/`; it modifies nothing:
- build_sb_currents.py
- sb-currents.json
- check_sb_currents.py
- register.json (copy in FINAL/)
- HOOKS.md (copy in FINAL/)

## Hooks the integrator must add (all default-off; see FINAL/HOOKS.md)
- **H1:** rows for 612, 613, 614, 620, 621 and 622 in the shared `data/original-client/travel/territories.json`, plus `npcs/<T>.json` and `spawns/<T>.json` for those zones. This needs owner decision D1; the default is no.
- **H2:** a per-zone "all 9 currents done" rule in `FlightUnlock` (src/Reimagined.Runs/ClientTravel.cs), plus a persisted per-character attuned-current set. The rule is INFERRED.
  - It is the same hook as c5-hw-currents H2 (sets 1-6). Write it once for both lanes.
  - Do not add `milestones."7".."12"` to `flight-e17.json`.
- **H3:** the front PlayerSetup current bitmap (+0x99F, bit = row - 0x2B0000), the comp-flag bytes and ACS 164. Only after H1 and H2.

## Switch
None exists. Everything is inert until H1 to H3 are added.

## Playable after integration
0.
- **6 zones × 9 currents = 54** stay closed. 612 基拉巴尼亞邊區, 613 紅玉海, 620 基拉巴尼亞山區, 614 延夏, 621 基拉巴尼亞湖區 and 622 太陽神草原 each still need:
  - the zone served (H1);
  - the 風脈泉 interaction: 24 field currents, capability `eobj-interact` (closed), interaction event id OPEN;
  - the quest currents' quests served;
  - live measurement U-F1: whether the client honours the per-current bits and set flags for these zones (`flight current 2818128 7` in 612, then `flight canfly 1`);
  - the ACS 164 ScreenImage value.
- **Quest currents:**
  - **6 MSQ ones** sit in x-sb-2 (68026, 68035) and x-sb-3 (68052, 68069, 68082, 68089). All are OPEN.
  - **24 side ones:** correcting STATUS, they *are* inventoried by c5-sb-optional (23 not registered, with blockers; 68296 緘默之民 is an inert draft). Each has a territory blocker, a system blocker and, for 23 of them, a scene/step blocker.

## Checks run
- `git apply --check FINAL/c5-sb-currents.patch` from the repo root: OK.
- Scratch `git archive HEAD` export (own `git init`): the patch was really applied with `git -c core.autocrlf=false apply`, together with the other three c5-sb FINAL patches, with no collision. The applied files equal `stage/`.
- `check_sb_currents.py --selftest`:
  - Root = the scratch export: OK. The sheet part was skipped, because the sheets are located at `ROOT.parent`.
  - Root = the live repo (read-only) with `--dir` = the scratch-applied folder: the sheet part ran. 7/7 mutations DETECTED; flight.json 54/54; flight-e17 6/6; Codex native 6/6; OK.
- Rebuild comparison: byte-identical.
- 10+ independent sheet spot-checks (REVIEW.md): all equal.
- Not run: .NET, run-suites, any game or server.

## Conflicts with other lanes defining the same ids
- **AetherCurrent rows 2818128-2818215 and sets 7-12:** no other lane patch defines them.
  - The existing `config/travel/flight.json` groups 7-12 and `flight-e17.json` sets 7-12 hold the same values (54/54, 6/6). These are the same data, not a conflict.
- **Quest ids:** this lane defines none. 68296 has a definition only in c5-sb-optional.
- **Shared hooks with c5-hw-currents:** `travel/territories.json` and the FlightUnlock per-zone rule. One implementation must serve both.
- **The 66060 → 70058 milestone question** (WAVE5) is set 19 only. This lane has no milestone.
