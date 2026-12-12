# READY: open-guildhest (2026-12-12, HEAD 147766fd)

## Verdict
**ready-data-only.** Inert data, a checker and a unittest file. `register.json` is `enabled:false` with empty `quests/duties/capabilities` and the blocking list G1-G10. Do NOT turn the 14 rows into ordinary duty files (G3): their UnlockQuest would be 0 and all 14 would open by level alone.

## Codex version
**None.** `work/codex/takeover2/open-guildhest/` does not exist.

## Review (REVIEW.md was missing; done here)
- Applies cleanly at HEAD; 8 new files only; inert (register enabled:false; nothing reads the folder); no network or process code. The only absolute path is the repo-convention default in `_common.py:17` (env `E27_EXD` overrides), builder-only.
- Names spot-check against the TC sheets: all 14 ContentFinderCondition names (rows 42-55, e.g. 完成集團戰訓練！, 捕獲金幣龜！, 制止三方混戰的巨人族，守住遺物！) and all 10 captain names (ENpcResident 1004741-6, 1006742-5: 里巴爾德, 羅斯特・拉比特, 提落落, 西多妮亞, 阿奇姆巴爾特) verbatim: 24 of 24. Quest names 行會特令 (65594-6) and 挑戰理符任務 (66223/66229/65756) match data/story.
- Nothing invented: the CFC-to-GuildOrder pairing, GuildOrder Column5-8, and the availability of CFC 43-55 are labelled INFERRED/OPEN, and the checker enforces a text keyword for the pairing.
- Tests assert something: 11 unittest cases, 5 negative (wrong officer, moved unlock reward, broken row link...).
- STATUS.md is honest (engineering check only; lists what was not run). No fix needed.

## Files the patch adds (8 new, edits nothing)
`FINAL/open-guildhest.patch`, SHA-256 8e780fccfd41387248d447959173ff413c9133ba1e8309092c49a61f592eadbc:
- data/original-client/e27-open-guildhest/{_common.py, build_guildhest_tables.py, check_open_guildhest.py, guildhest-table.json, officer-table.json, unlock-quests.json, register.json}
- tests/E27OpenGuildhest/test_open_guildhest.py (run with env E27_GH_DATA = the data folder when the data is not yet in REPO_ROOT)
`FINAL/register.json` is a copy of the data register.

## Hooks the integrator must add
None. No HOOKS.md. (Future code work, not hooks: G1 any-of unlock for DutyDef.UnlockQuest; G5 handler kinds 0x17/0x18 in event_packets.HANDLER_TYPE.)

## Switch
None (data).

## Playable after integration
**0 now.** Would make 14 guildhest duties (CFC 42-55) plus 3 unlock quests (65594 西薩納蘭, 65595 拉諾西亞, 65596 黑衣森林, 行會特令) playable once: the any-one-of-three unlock path (G1), the CFC 43-55 availability rule is found (G2, OPEN), the Duty Finder/CFNotify packets are recorded (G4), captain handlers 0x17/0x18 (G5), instance spawns/waves/win rules for 190/192/214-223/298-300 (G6/G7, BNpcName bindings needed), and the prerequisite chain 66223 etc. (G9). Live measurement: how a fresh character sees the list, what the captains play, GuildOrder Column5-8 payouts.

## Checks run (scratch apply with autocrlf off, outside the repo; venv python -I -B -X utf8)
- `git apply --check` from the repo root at HEAD: OK.
- Real apply in an empty scratch directory: OK; `check_open_guildhest.py` with REPO_ROOT=repo: issues 0, 2 notes (G5 and G1 still hold), sheetChecked True; 11 tests OK.
- Not run: .NET, game, any server, web search for the CFC 43-55 availability rule (next research step; not claimed).

## Conflicts with other lanes
No shared id in any register.json. The unlock chain quests 65594/65595/65596 have held definitions in side-thanalan/side-lanoscea/side-shroud (their own folders); 66223/66229/65756 are in open-levequest and side-* patches; 65856/66005/65665 in gap-data/gap-order lanes. None writes to e27-open-guildhest or tests/E27OpenGuildhest. When open-levequest and the side lanes are integrated, re-run `check_open_guildhest.py`: it prints a note (not a failure) if a chain quest has become playable.
