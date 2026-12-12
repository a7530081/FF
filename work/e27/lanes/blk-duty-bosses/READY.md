# blk-duty-bosses READY

**Verdict: ready-data-only.** The final boss and boss order are bound for all 13 blocked duties, plus 57.
- 13 of the 14 are confirmed by local name, local observation and a web identification. For 8 of them (57, 58, 59, 60, 61, 72, 77 and 79) the web place is shared with other territories. Their verdict reads "confirmed-name": the base-to-territory link comes from local legacy and observation only.
- 830 is confirmed by name only; the web gives no match for 1048. Its terminal body 14592 is INFERRED.
- These are engineering checks. Nothing was seen in the client, and no death-to-clear trigger is proven.

Version: ours. work/codex/takeover2 has no blk-duty-bosses folder.

Patch: `blk-duty-bosses.patch`, sha256 5e0f3da25366c1b13f46864ad92e201482cfcd0e54804ceb5da768d874a8bc9e, against HEAD 10037f07. It adds 16 new files, LF only. It applies alone, and it also applies after the duty-1/2/3 and duty2x-a/b/c FINAL patches.

## What it unblocks
The tracked `data/original-client/duties/cfc-{15,16,27,32,57,58,59,60,61,72,77,79,830,84}.json` all have `bosses: []`. `ClientDuties.cs:36` turns `bosses[]` entries with `bnpcNameId > 0` and `tcName` into `DutyBoss`. `DutySession.BossDown` clears the duty when every `final` is down. With the bosses filled in, `event boss-down {bnpcName}` can register boss-down for these duties and clear them.

## Integrator hook (one step per duty)
Copy the `role`, `bnpcNameId` and `tcName` of each entry in `boss-<cfc>.json` `bosses` into the cfc-N.json `bosses` array, in order.
- Update `counts.bosses` in both the cfc file and its `duties/index.json` entry. `tools/check_duty_data.py:34` compares that count with `len(bosses)`. Its `:28` name check applies to these entries and passes, because the names are verbatim. Its `:30-32` bossMod and adaptedScript checks skip entries without those fields. Both points come from reading the code; it was not run.
- No builder for `lane-duty/2026-12-07.1` exists under tools/ (grep), so this is a hand edit. Optional extra fields such as `observedBases` and `placementGroups` can be copied from `creditBases` and `legacyGroups`. A duty still needs a `duties/index.json` entry before DutyHost can enter it, and boss spawning in the instance; this lane does neither.

## Hazards (must be handled by whoever sends boss-down)
- Boss-down is keyed by BNpcName only. Helpers carry the boss's name, and so does the 830 phase-1 body:
  - ModelChara 480 helpers: 434, 9020, 1570-1572, 2696, 2765, 2988, 3105-3107, 3374 and 3707.
  - 830 phase-1 body: 14587.
  - Only `creditBases` may raise boss-down; the `rejectedForDeathCredit` entries must not.
- 59: nine legacy 1185/209 rows share the same base. Only the main body's spawn id should count, and that id is OPEN.
- 16: never credit 11285 蓋烏斯的幻影 (same ModelChara as Gaius).
- 59/60/61 have no quest step, so the clear must not advance quest 65899.

## Still needed (live session)
- For each duty, record the final actor's Name, Base and spawn id at death, together with the clear banner, in the same session. Do 830, 72 and 59 first.
- 32: the nameplate text.
- 84: which arena holds the final.
- 15: whether 2117 appears.
- The full flow: chest, exit and the reward on return.
