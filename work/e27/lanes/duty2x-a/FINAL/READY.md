# duty2x-a FINAL

Verdict: **ready-data-only**. The data is default-off and needs no hooks. These are engineering checks only; nothing has been seen in the client.

Version chosen: **merge**. Codex's takeover2/duty2x-a `proposal.patch` was compared line by line with ours. The nine duty files are identical, and it differs in two places:
- register.json `bossIdentity:"candidate"` for 20 and 24, plus `patchSplit:"INFERRED"`. **Taken from Codex.** These are labels only and they match STATUS.md. The resulting register.json is byte-identical to Codex's.
- The checker's TABLES. Codex reads `E27_EXD` and refuses to run when it is unset. **Merged instead.** We use `$E27_EXD` when set and otherwise the install path, because Codex's version makes the checker and tests fail in any default run.
- Codex's verify.py and verified.json are static hash claims against base c8be4ac6. They were not reused; everything was re-run at HEAD f61df076.

Additional fix (ours): the lane patch put `check_e27_2x_a.py` and `test_check_e27_2x_a.py` under `data/original-client/duties/e27-2x-a/`, and `.gitignore:121 /data/**` ignores `*.py` there (only `duties/**/*.json` is re-included). A plain `git add` would silently have dropped the checker and its tests. They are moved to `tools/e27/check_e27_2x_a.py` and `tests/E27Duty2xA/test_check_e27_2x_a.py`. The checker's default `--dir` still points at the duty folder. `$E27_QUEST_SCHEMA` was added so the pinned Quest schema can be read in place (default `<repo>/state/test-work/story-schemas/04c6c083….Quest.yml`, unchanged).

## Patch
`FINAL/duty2x-a.patch` (sha256 72f827116fcbb9a3206a52975e767913e3c77414f4b6654537c1cfd966220d18, against HEAD f61df076, LF only, 12 new files):
- data/original-client/duties/e27-2x-a/duty-{17..25}.json. The data is byte-identical to the lane patch.
- data/original-client/duties/e27-2x-a/register.json (Codex labels). A copy is in FINAL/register.json.
- tools/e27/check_e27_2x_a.py (moved, with env overrides).
- tests/E27Duty2xA/test_check_e27_2x_a.py (moved, with imports adjusted).
- Not in the patch: lane-local `build_e27_2x_a.py`, which needs the 1.7 GB evidence DB.

The lane-root copies `duty2x-a/check_e27_2x_a.py`, `test_check_e27_2x_a.py` and `duty2x-a.patch` are superseded by FINAL. The same `/data/**` ignore trap for `.py` applies to duty2x-c, c5-dt-duties and c5-ew-duties, which also place checkers under `data/original-client/duties/`; integrators should check them too.

## Hooks the integrator must add
None. Nothing reads `duties/e27-2x-a/`: loaders use `duties/index.json`, and the files are named `duty-N.json`. None of the new paths is git-ignored; this was checked with `git check-ignore`. The tests need the installed sheets, and the Quest-sheet part needs the pinned schema under state/. Without it, 1 test skips and the checker reports `questSheetChecked:false`.

## Switch
None. The in-file flags `registered:false`, `enabled:false`, `completion.finalDeathBinding:null` and `clearSequence:[]`, plus register.json `enabled:false`, are enforced by the checker.

## What it would make playable
0 after integration. There are no tracked `duties/cfc-17..25.json` files and no index.json entries for these duties, so DutyHost cannot even enter them yet.

| CFC | duty | boss | state | still needs |
|---|---|---|---|---|
| 17 | 領航明燈天狼星燈塔 | 2265 賽蓮, base 2287 | registered-inert (name confirmed) | a cfc-17.json duty file and index entry; live: final actor at death, banner, exit |
| 18 | 騷亂坑道銅鈴銅山 | 2289 復仇者 烏拉諾斯, base 2386 | registered-inert (confirmed) | same |
| 19 | 惡靈府邸靜語莊園 | 2346 哈利卡納蘇斯, base 2419 | registered-inert (confirmed) | same |
| 22 | 腐壞遺跡無限城市街古跡 | 2564 迪亞布羅斯, base 2684 | registered-inert (confirmed) | same |
| 20 | 紛爭要地布雷福洛克斯野營地 | 2547 6號哥布林坦克, base 2796 | registered-inert (candidate) | same, plus name confirmation |
| 24 | 慘劇靈殿塔姆・塔拉墓園 | 2860 雄壯的阿維爾, base 3059 | registered-inert (candidate) | same, plus native confirmation |
| 21 | 劍鬥領域日影地修練所 | none (IC link 1197 conflicts) | held | which actor's death ends it |
| 23 | 財寶傳說破艦島 | 2904 克拉肯 | held | single clear event (arms and tentacles vs Kraken) |
| 25 | 激戰城塞石衛塔 | 2774 吉魯維伽諾斯 (name only) | held | base and placement |

All nine need the instance-duty capability and the duty-unlock effect (gap-unlock lanes). For 23-25, how the Duty Finder unlocks them is OPEN. All bases are legacy-layout tier, weaker than duty-1 and duty-2. The live order is 17, 18, 19, 22.

## Current HEAD (f61df076) duty path, read from the source
`duties/index.json` lists only CFC 4, 2, 3, 56, 66 and 1, so DutyHost cannot enter any duty in this lane yet. DutyHost (src/Reimagined.OriginalFront/DutyHost.cs) does not spawn monsters or bosses in instance territories. It marks a boss down only through the test aid `duty clear` or an `event boss-down {bnpcName}` op, matched against the cfc-N.json `bosses` list. DutyQuestResults (src/Reimagined.Runs/DutyQuestResults.cs) loads `duties/result-contracts/*.json` into a dictionary keyed by CFC alone, and a duplicate CFC throws. So each duty still needs: an index.json entry, boss spawning in the instance, a live final-death -> boss-down signal, and the clear presentation (banner, sound, coffers, exit, return reward).
There are no tracked cfc-17..25.json files at all.

## Checks run (scratch outside the repo)
- `git apply --check FINAL/duty2x-a.patch` from the repo root: OK.
- The patch was applied alone onto a `git archive HEAD` subset. Checker with defaults: 9 checked, 0 issues, `questSheetChecked:false`. With `E27_QUEST_SCHEMA` pointing at the repo's pinned schema (read in place, not copied): 9 checked, 0 issues, `questSheetChecked:true`. Tests with the schema: 15/15 OK, 0 skipped.
- All four duty lanes applied together: same results.
- Independent spot-check: 61/61 BNpcName pairs, 9/9 CFC names and 10/10 quest names verbatim.
- With E27_EXD set to a missing folder, the checker exits 1.
- Not run: .NET, server, game, run-suites.
- The log is in FINAL/verify.log.

## Conflicts with other lanes
- The gap-unlock-1 register mentions CFC 17, 18 and 20-24. Per this lane's STATUS, gap-unlock-1, gap-data-2 and gap-unlock-2 define the unlock quests for 17-22, and no lane defines unlocks for 23-25. gap-unlock-2 lists 20 and 22 as candidates. Their notes say "no data/original-client/duties/cfc-17.json". They expect a `cfc-<n>.json` with `unlock.msqQuest` = the quest, which this lane does not provide (it holds `duty-N.json` only). Whoever writes cfc-17..25.json must take boss data from here and unlock data from gap-unlock-1/2. This lane references them and does not redefine them.
- side-lanoscea lists CFC 17 as an `instances` reference (capability instance-duty). It is not a definition.
- duty2x-b covers 26 and later and does not overlap. c5-hw-optional mentions 18 as a reference only. c5-sys-weather-time is a lookup table.
