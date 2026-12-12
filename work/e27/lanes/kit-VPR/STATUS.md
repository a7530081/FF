# kit-VPR STATUS

Lane output only under work/e27/lanes/kit-VPR/. Patch `kit-VPR.patch` = 14 NEW files (data/jobs/e28-kits/VPR/*, ViperRules.cs, tests/Reimagined.VprKit.Checks, tools/e28-kits/vpr/{build_vpr,apply_hooks}.py); `git apply --check` from repo root: OK.

## Ran (scratch copies outside the repo; no listener, no game, no run-suites/run.py)
- build_vpr.py -> "ok 44 abilities 26 brackets" (build-time asserts: sheet recast = gcd/cd, venom/boost bonuses constant across brackets).
- FINAL runs, all on a fresh scratch copy of the main tree's src + data/jobs as of this session (HEAD 182ae008 era) with kit-VPR.patch applied by `git apply`: (1) patch only + ViperRules.cs, no hooks, tier A data: 81/81; (2) apply_hooks.py applied (5 anchors found), tier B data: 81/81; (3) hooked engine with tier A data: 81/81. Openers/oracle in the shipped data come from run (2)'s predecessor pass on the same code; Reawaken is gated on 猛襲 and 疾速 being up.
- Levels: 1,5,10,15,20,25,29,30,34,35,40,45,49,50,54,55,59,60,64,65,69,70,73,74,75,79,80..92(each of 80-91 listed),95,96,99,100; 70 s dummy per case, run twice (determinism).
- Asserts (driving RunService{OriginalKitRuns} + CombatWorld + SpecRotations + client-timed ConfirmIntent as tools/suite/tests/route_rotation does): only owned actions; sheet UnlockLevel <= level and no UnlockLink; HP/MP/resources in [0,max]; gauge maxima per level; GCD spacing (x0.85 under 疾速 in tier B); oGCD group recast; charge count; comboAfter legality; gaugeCost payable; zero GCD outside the spec bracket; AoE list used on a 4-target pack; boosted/plain damage ratio (tier B).

## MEASURED
- Sheet data: data/jobs/generated/vpr/{actions,traits,statuses}.json (nested `sheet`, `parsed.levelBrackets`); every action id, level, recast, cast, cost, potency, charge in data/jobs/e28-kits/VPR/kit-table.json (54 sheet rows incl. 3 limit-break rows marked not-applicable, 15 traits, gauges, statuses).
- Loader positions: src/Reimagined.Runs/JobData.cs (fixed paths generated/curated/strategies/spec-rotations); keys whitelist src/Reimagined.Runs/GameplayKeys.cs; role abilities melee.* carry jobIds PGL/LNC/ROG so VPR defines vpr.second_wind/vpr.leg_sweep.
- Tier B hooks: Casting.cs potency, Kit.cs GaugeRestriction / GaugeTransactions / GcdTicks (apply_hooks.py asserts unique anchors).
## INFERRED
- Rotation ORDER (web-informed, sources S2/S3/S5 of data/jobs/rotations/vpr.json; not re-fetched): coils > Vicewinder > Uncoiled Fury > finishers > steps; aoeMinTargets 3.
- Bookkeeping status windows 30 s (sheet gives none); 靈力值 maximum 100; 疾速 multiplier 0.85 from the TC tooltip text.
- Openers under each bracket's `oracle` are the planner's own first 16 casts at that level (single and pack), not game footage.
- GCD length of the charged weaponskills Vicewinder/Vicepit (34620/34623: sheet GCD flag true, recast 40 s = charge time, 2 charges, group 15): the sheet has no GCD length, the engine default 2.5 s is used by the catalog and the checker.
## OPEN
- Behaviour in the real client; positional hit/miss; ClassJob 41 StartingLevel 80 re-read; Slither as gapCloser unverified in play; whether bookkeeping statuses show in the client status bar.
## Engine lacks
pets/ground targets (none needed by VPR); party buffs (猛襲 modelled as self multiplier); status-conditional potency, multi-status consume, alternative cost, weaponskill-applied haste (tier B adds these); True North/Feint/Bloodbath/Arm's Length (tactical dispositions only); hidden-status flag; gauge decay on 祖靈降臨 expiry; JobProgress starting level 80; ClassJobIds ends at NIN=30; quest MAX_LEVEL=50; AI-companion job/role selection for VPR.
