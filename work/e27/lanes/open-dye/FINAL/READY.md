# READY: open-dye (2026-12-12, HEAD 147766fd)

## Verdict
**ready-data-only.** Inert data plus a checker. Nothing in src/ or the front reads it.

## Codex version
**None.** `work/codex/takeover2/open-dye/` does not exist. Our version is kept as is.

## Fixes applied
None needed. REVIEW.md said "integrate"; its only nit (builder default path `D:/Download/FINAL FANTASY XIV TC/...` in build_dye_table.py:7, env `TC_EXD` overrides) is repo convention for builders (tools/job_audit does the same) and is left. The patch was only re-checked and its line endings verified as LF (0 CR bytes).

## Files the patch adds (4 new, edits nothing)
`FINAL/open-dye.patch`, SHA-256 8cbb884b4cdc66af4991b74cc315029b1545783e0ff405671d187b7017d5ac62:
- data/original-client/e27-open-dye/build_dye_table.py
- data/original-client/e27-open-dye/check_open_dye.py
- data/original-client/e27-open-dye/dye-table.json
- data/original-client/e27-open-dye/register.json (copy in FINAL/register.json)

## Hooks the integrator must add
None. No HOOKS.md. Keep the path `data/original-client/e27-open-dye/dye-table.json`: c5-sys-glamour's register.json already points at it.

## Switch
None (data). The register's unlock-link-14 grant has `defaultOn:false`.

## Playable after integration
**0 now.** Would serve 1 quest (66235 色彩斑斕的世界) plus the dye window, once these exist: a hand-over of a real inventory Item (柳橙汁 4745, not an EventItem), a QuestReward grant of GeneralAction 15 with ScreenImage 249 and HowTo 95, a 66235 definition (the side-thanalan lane holds it as HELD-UNLOCK), the npcs/140.json spawn policy for 斯威爾蓋姆 (lists 68554 only), and the unknown client packets of the dye window (apply, consume, 松節油). Live measurement still needed: does a fresh character already have dyeing without link 14, which packet opens the window, and whether 66235 is offerable at Lv15 (TC row says yes).

## Checks run (scratch apply with autocrlf off, outside the repo; venv python -I -B -X utf8)
- `git apply --check` from the repo root at HEAD: OK.
- Real apply in an empty scratch directory: OK; `check_open_dye.py` with REPO_ROOT=repo: OK 19 checks.
- Rebuild with TC_EXD set: `dye-table.json` identical to the committed one (the builder writes CRLF on Windows; identical after removing CR).
- Independent spot-check of 12 random Stain rows against the TC Stain and Item sheets (stain name and dye item name, e.g. 41 日影黃 / 5769 日影黃染劑, 121 羅蘭紫 / 48167): 12 of 12 match verbatim. 129 Stain rows, 126 dye items, 14 dye shops.
- Not run: .NET, game, any server.

## Conflicts with other lanes
No shared id in any register.json. Quest 66235 has a held definition file in side-thanalan (data/original-client/quests/e27-side-thanalan/, a different folder; no path collision). The dye checker's "66235 absent from playable/definitions-e25c/e25d" assertion stays true while that lane holds the quest; it must be relaxed on the day 66235 is made playable. c5-sys-glamour reads this table (dye costs/names); no overlap in files.
