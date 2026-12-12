# c5-sb-jobs FINAL (2026-12-12; patch built and checked at HEAD f61df076-39ef0c3f, `git apply --check` re-run OK at cd242cec; no data/, src/ or config/ change in that range)

## Verdict
ready-data-only. The review verdict is "integrate". No must-fix items. One nit is left as is: the TC install path appears in a docstring and in the `installedBuild` string. It is a read-only reference with no user data.

## Version chosen
- **Codex alternative in work/codex/takeover2:** none. There is no `takeover2/c5-sb-jobs`, and a grep of `takeover2/wave*` for sb-/Stormblood/紅蓮 finds nothing.
- **Codex `expansion-handoff/job-quests`:** clue only. It covers 45 of the 150 ids (SAM/RDM/BLU/MCH/DRK/AST) and registers nothing.
  - **Do not merge Codex `job-quests.patch` / `new-job-definitions.json` for these ids** as well. Two inventories would disagree.
  - WAVE5 routes only the three HW ids 67645, 67646 and 67659 to Codex job-quests; none of them is here.
- **Patch regenerated against the current tree.** The shipped builders `build_quests.py` and `build_abilities.py` were re-run against the live repo (read-only).
  - The only differences from the reviewed patch are `head` (6b6b0b52 → 39ef0c3f) in register.json and inventory.json, and the ownership scan count (180 → 244 lane patches scanned).
  - `idsOwnedElsewhere` is still empty. Every definition, ability table and blocker list is byte-identical.

## Files the patch adds
`FINAL/c5-sb-jobs.patch` (sha256 185732bb...965a, LF). It adds 110 new files and modifies nothing:
- **`data/original-client/quests/e27-sb-jobs/`:**
  - 89 `<id>.json` definitions, all `registered:false`, `enabled:false`, "do not load";
  - register.json (`quests: []`; copy in FINAL/);
  - inventory.json;
  - build_quests.py;
  - check_c5_sb_jobs.py.
- **`data/original-client/e27-sb-abilities/`:**
  - 15 job tables: PLD WAR DRK MNK DRG NIN SAM BRD MCH BLM SMN RDM WHM SCH AST (112 action rows, 33 traits);
  - index.json;
  - build_abilities.py.

## Hooks the integrator must add
None. Nothing reads either folder, and there is no rule code. Registering a quest later means:
1. merge its definition into `quests/playable.json`;
2. add a confirmed `quests/scenes/<id>.json`;
3. move it into `register.quests`.

The checker refuses this while any blocker remains.

## Switch
None.

## Playable after integration
0 of the 89 definitions; another 61 are held without a file (55 crafter/gatherer, 6 BLU).
- **Nearest three (要改): 67962 MNK 新的決意, 68107 PLD 鬥技大會, 68459 SCH 失蹤的提燈怪.** They need:
  - a scene-map file;
  - the level cap above 50 (`MAX_LEVEL = 50`) and quest-exp rows 61-70 (see c5-sb-optional `quest-exp-61-70.json`);
  - their predecessors served.
  - Live: record which scene each talk plays.
- **68095 SAM 武士之路 and 68112 RDM 成為赤魔道士:** need the job modelled (SAM/RDM are not in `ClassJobIds`) and the job grant served (soul crystal, unlock-image params).
  - Live: complete one grant and record what the client needs.
- **Remaining 84 definitions:**
  - predecessors served (87 of 89 are blocked on them);
  - capabilities event-enemies (40), quest-battle (36), eobj-interact (30), emote and use-action;
  - quest-battle data (36);
  - 54 unserved territories;
  - for 39 of them, the SAM/RDM/MCH/DRK/AST job model (owner decision);
  - 16 quest-gated actions (client flag packet UNKNOWN);
  - kill targets: BNpcName OPEN everywhere, no name invented.
- **Abilities:** 6 of 112 rows already have combat catalog/kit data (WAR 猛攻 動亂, BLM 魔紋步 超雷電 三連詠唱 穢濁). The other 106 have none. The values are the TC 7.3 sheet, not the 4.0 kit.

## Checks run
- `git apply --check FINAL/c5-sb-jobs.patch` from the repo root: OK.
- **Scratch tree:** `git archive HEAD` export with its own `git init`. The patch was really applied with `git -c core.autocrlf=false apply`, together with the other three c5-sb FINAL patches, with no collision.
  - `check_c5_sb_jobs.py` was run with `--root` = the live repo (read-only, because it imports the untracked `work/quest-data` / `work/lane-scenes` and reads the untracked `data/story/quests/quests`) and `--data` = the scratch-applied `data/original-client`.
  - Result: RESULT PASS (89 definitions, `register.quests=[]`, 15 jobs, 112 rows, 33 traits, implemented 6).
  - `--negative`: 12/12 mutations FAIL as intended, RESULT PASS.
- **Independent spot-check** with `tools/job_audit/local_excel`, 10 entries. All are equal to the sheet:
  - Quest names 68463 穿越時空的夙願, 68438 心中的野獸, 68115 追蹤暗殺團, 68116 紫炎與深紅, 68105 討伐雨月, 67954 角尊的寶貝;
  - Action names 7498 心眼, 7549 牽制, 7421 三連詠唱, 7420 超雷電.
- The builders ran with `-I -B` (no bytecode written) and write only to the given out dir. work/quest-data is gitignored, so `git status` cannot prove it unchanged. Builder inputs from work/codex (`sb-base/quest-status.json`, `expansion-handoff/job-quests/scope.json`) did not change between f61df076 and cd242cec.
- Not run: .NET, run-suites, check_enemy_names.py (no enemy name written), any game or server.

## Conflicts with other lanes defining the same ids
- **Quest definition files:** none. A scan of every `work/e27/lanes/**/*.patch` for an added `<id>.json` with these 89 ids finds only this lane. HEAD has no file with these ids.
- **c5-shb-jobs** register.json lists 30 of these ids as `sheetPrevious` / `neededBy` predecessors of ShB job quests, for example 68106 → 68759. This is a dependency, not a duplicate definition. ShB job quests cannot open before these are served.
- **c5-sys-blue-mage** owns BLU 69525-69530; not defined here.
- **c5-hw-jobs** owns the MCH/DRK/AST Lv1-60 rows; not here.
- **c5-sb-optional** shares no id with this lane: its 430 are non-job genres.
- **Codex job-quests:** 45 overlapping ids. Do not merge both (see above).
