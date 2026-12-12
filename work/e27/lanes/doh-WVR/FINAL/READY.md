# doh-WVR FINAL / READY (2026-12-12, HEAD 5e744f74)

**Verdict: ready** (after the one must-fix; 2 registrable quests, 11 held).
**Codex version:** merged. Codex's takeover2 `doh-WVR.patch` (sha256 a2213ec1...) is the original patch with only `build_defs.py` changed to a required `--tc`. I verified that claim: diff of Codex's patch vs the original touches only that file. Decision per fix: path fix -> take Codex's idea (no hard-coded install), but keep ours in form: `--tc` with env `E27_TC` fallback and a clear `ap.error` if neither is given (E27_TC is the same convention as adapt-crafting-gathering's tools; a required flag alone breaks `build_defs.py` without args for no gain). Codex's `verify.py`/SHA256SUMS not used (they only re-derive the patch it produced). Codex's own OPEN note (hold registration until the owner chooses the producing/gathering class model) is kept as a gate in HOOKS.md step 3-4.
**Patch:** `FINAL/doh-WVR.patch` (sha256 prefix 8498c2c97441b700), regenerated against HEAD.

## Files the patch adds (20)
- `data/original-client/quests/e27-doh-WVR/`: `register.json`, `sheet-snapshot.json`, `65725.json`, `66070.json` (registrable), held: `66071 66123 66125 66126 66127 66128 66129 66187 66188 66189 66190`, `scenes/65725.json`, `scenes/66070.json`
- `tools/e27-doh-WVR/build_defs.py`, `check_defs.py`; `tests/e27-doh-WVR/test_check_defs.py` (21 tests)
`FINAL/register.json` = shipped register; merge steps in `HOOKS.md`.

## Hooks: see HOOKS.md. Switch: none (inert; nothing enumerates the folder, grep in STATUS.md).

## Would make playable
- 2 after registration + class model: 65725 如何加入裁縫師行會 (guild-join, YesNo result 8; ClassJobUnlock = 0 so it unlocks nothing), 66070 秀麗的裁縫師雷多倫特・羅斯 (talk/report, gil 115, 風化縫針). Live measurement still needed: client scene 1 of 66070 and its class-change prompt, the 65725 YesNo answer carrier (same as 65637, unmeasured), whether WVR (13) is admitted.
- 11 held (66071-66190): need bag-item hand-over with HQ/quantity/melded (66127) and crafting; 66188 recipe Lv41 > quest Lv40; cross-class intermediates (白銀錠, 綠金錠 ...) need a design decision.

## Checks run
- `git apply --check` from repo root OK; real apply into empty scratch git dir OK.
- `check_defs.py`: 0 issues over 13 records. `unittest` 21 tests OK.
- `build_defs.py` without `--tc`: argparse error as intended. With `--repo <repo> --out <scratch> --tc "D:/Download/FINAL FANTASY XIV TC"`: records 13, recipes 34, items 57; output `diff -r` against the shipped data folder = IDENTICAL (closes the review's open point on byte-identical regeneration).
- Spot-check: 13 quest names == data/story; 62 item pairs == Item sheet (0 mismatch); NPCs 瑪隆妮 1002283, 雷多倫特・羅斯 1003818 == ENpcResident. No absolute paths in the patch (grep).
- No client, server, .NET run.

## Conflicts with other lanes (same ids)
- adapt-crafting-gathering HOOKS A-reg registers 65725 and 66070 from this lane's register.json (intended consumer); its stage1.json also holds 65725, 66070, 66071, 66123, 66125 as data (separate folder). Register each id once.
- No other lane defines 66071-66190 WVR ids. doh-GSM/LTW recipe rows overlap only as identical sheet rows.
