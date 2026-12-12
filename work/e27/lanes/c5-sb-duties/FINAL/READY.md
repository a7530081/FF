# c5-sb-duties FINAL (2026-12-12; patch built and checked at HEAD f61df076-39ef0c3f, `git apply --check` re-run OK at cd242cec; no data/, src/ or config/ change in that range)

## Verdict
ready-data-only. The review verdict was "integrate". The one must-fix comes from the WAVE5 cross-lane finding (the off-by-one in `replay()`), and it is fixed here.

## Version chosen
- **Codex alternative in work/codex/takeover2:** none. There is no `takeover2/c5-sb-duties`, and a grep of `takeover2/wave*` for sb-/Stormblood/紅蓮 finds nothing.
- **Codex `work/codex/sb-base/duties`:** stays 要改, not applied. The reasons are unchanged from the lane:
  - `bosses: []`;
  - its cfc-59 duplicates the ARR file;
  - it embeds absolute `D:\` paths;
  - its contracts are declared-only.
  - Its clear steps agree with this lane's steps.
- **replay fix: we take the c5-dt-duties version** (`acceptedAtSeq` / `advancesToSeq` stored in each `clearSequence` entry). The reasons:
  - It is the same field shape as c5-dt-duties.
  - It is the same reading as `src/Reimagined.Runs/DutyQuestResults.cs:39`, which accepts when `progress.Seq` is in `clearSequence`.
  - c5-hw-duties FINAL computes the same next seq with `next_seq()`. Both give one rule.
- **MEASURED:** for 68005, 68043, 68089 and 68610, the 5010000 listener sits in `objectives.sequences` at seq = `completesSeq`. The builder now asserts this for every clear step.

## Changes against the reviewed patch
- **Builder** (`FINAL/build/build_e27_sb.py`): each `clearSequence` entry gets `acceptedAtSeq` (= `completesSeq`) and `advancesToSeq` (the next todo's seq), and the tier text is updated. All other data is byte-identical.
  - New values: 238 68005 4→5, 239 68089 3→4, 240 68043 1→2, 241 68060 4→5, 242 68080 6→7, 247 68089 1→2, 279 68500 4→5, 537 68610 3→4.
- **Checker** (`check_e27_sb.py`):
  - `replay()` credits only while the quest is AT `acceptedAtSeq` and moves it to `advancesToSeq`.
  - `check()` re-derives both values from `data/story/msq/quests` and the listener position in `objectives.sequences`.
  - Two new mutations: accept-early and advance. The selftest is now 14.
- **Test** (`test_e27_sb.py`):
  - The replay test starts at `acceptedAtSeq`, expects the quest at `advancesToSeq`, and expects no credit at -1 or +1.
  - 68089 checks: CFC 247 credits only at 1→2 and CFC 239 only at 3→4; the old start (seq 2) gives no credit.
  - 68080: credits at 6→7.
- `register.json` is byte-identical to the reviewed one (copy in FINAL/).
- STATUS row 240 nit fixed: 右翼 is BNpcName 6183 / base 7178, and 左翼 is 6184 / 7179.
- Rebuild: `FINAL/build/build_e27_sb.py --repo <repo> --out <stage>/data/original-client/duties/e27-sb`, then copy `FINAL/build/src/*.py` into the stage, then `FINAL/build/make_patch.py <stage> FINAL/c5-sb-duties.patch`.
- **Drift check against HEAD f61df076:** the unmodified lane builder rebuilt against the live tree gives JSON identical to the reviewed patch, so the data has not drifted.

## Files the patch adds
`FINAL/c5-sb-duties.patch` (sha256 7634414d...73cb, LF). It adds 11 new files under `data/original-client/duties/e27-sb/` and modifies nothing:
- cfc-238.json, cfc-239.json, cfc-240.json, cfc-241.json, cfc-242.json, cfc-247.json, cfc-279.json, cfc-537.json
- register.json
- check_e27_sb.py
- test_e27_sb.py

## Hooks the integrator must add
None for the data, which is inert. Before any duty goes live:
1. **Key `DutyQuestResults` by (cfc, quest), not by cfc** (shared code). A CFC 59 / 68025 SB contract (register.json `crossExpansionCredit`) would collide with the ARR CFC 59 contract. 68089 uses two different CFCs (247 and 239), so it does not collide.
2. **Write one DutyQuestResults contract per duty** from these files: cfc, territory, quest, `clearSequence` = `acceptedAtSeq`, and the objectives.
3. **Add the duty to `duties/index.json`** only after one live death record sets `finalDeathBinding`.

## Switch
None. The checker fails if any of these change: `registered:false`, `enabled:false`, `completion.enabled:false`, `finalDeathBinding:null`, placement `OPEN`.

## Playable after integration
0.
- **8 bound but inert:** 238 漂流海域賽蓮海, 240 試煉行路巴兒達木霸道, 241 解放決戰多瑪王城, 242 巨砲要塞帝國白山堡, 247 紅蓮決戰阿拉米格, 279 沉沒神殿斯卡拉遺跡, 239 神龍殲滅戰, 537 月讀殲滅戰.
  - Each still needs:
    - the instance-duty capability: entry, arrival PopRange, boss spawn;
    - one live death record (BNpcName, BNpcBase, spawn id) plus the quest stage change;
    - the clear image and sound, chest, exit and return-reward flow;
    - recruited AI companions by role.
  - Their entry quests are also not served: the SB MSQ (x-sb-1..4) and the SB fields.
- **Held, one death record each to pick the terminal body:** 585 (9265/9268), 243 (6903/6904/7300), 263 (7712/7715), 611 (7857/7858/7861, name row 7857 or 7859).
- **15 MSQ solo quest battles:** need the scripted solo-battle capability.

## Checks run
- `git apply --check FINAL/c5-sb-duties.patch` from the repo root: OK at f61df076 and again at 39ef0c3f.
- Scratch export: `git archive HEAD` (f61df076, full tree) into the session scratchpad, its own `git init`. The patch was really applied there with `git -c core.autocrlf=false apply`, together with the other three c5-sb FINAL patches, with no collision.
  - With `E27_REPO` = the scratch export and the sheets from the read-only TC named_tables:
    - `check_e27_sb.py --selftest`: checked 8 duty files (sheets read), 0 issues; 14/14 mutations detected.
    - `test_e27_sb.py`: Ran 8 tests, OK.
    - Sanity check: with the old `completesSeq - 1` rule put back into a scratch copy of the checker, `test_e27_sb.py` reports FAILED (failures=3).
- The builder reads `work/world-evidence-pack` (untracked), so it was run against the live repo, read-only.
- Not run: .NET, run-suites, any game or server.

## Conflicts with other lanes defining the same ids
- **Duty files:** none. No other lane patch adds `cfc-238/239/240/241/242/247/279/537.json` (scan of every `work/e27/lanes/**/*.patch`). HEAD has no file for these CFCs.
- **References only, not conflicts:**
  - x-sb-1 and x-sb-3 list 238/247 as an OPEN blocker.
  - c5-sys-weather-time names cfc 239 as a field.
- **Shared rule:** c5-hw-duties, c5-dt-duties and c5-ew-duties use the same death-credit reading after this fix.
