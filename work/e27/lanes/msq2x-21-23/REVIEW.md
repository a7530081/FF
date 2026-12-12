# Review: lane msq2x-21-23 (read-only)

Reviewed 2026-12-12 at HEAD 1d5c77b. Static review only. No suites, game or servers were run, and nothing outside this file was written.

## Checks

- **Patch applies:** `git apply --check 0001-e27-msq2x-21-23.patch` from the repo root returned exit 0 at HEAD 1d5c77b. STATUS records ba05409, so HEAD has moved since and the patch still applies.
- **Files touched:** 6 new files and no modifications:
  - `data/original-client/quests/e27-msq2x-21-23/{69415.json, 66993.json, scenes/66993.json, register.json}`
  - `tools/original-client/quests/e27_msq2x_21_23/{check.py, test_check.py}`
- **Inert until registered:** grep of src/, work/original-client-run/, tools/ and tests/ (.cs/.py/.json) finds no reference to `e27-msq2x-21-23` or `e27_msq2x`. Nothing reads the folder until the integrator merges it into playable.json and replaces scenes/66993.json.
- **No private data:** the patch contains no drive-letter paths, user names or `Users` paths.
- **No network/process code:** the patch contains no `socket`, `subprocess`, `Popen`, `os.system`, `urllib`, `requests` or `http`. The test writes only to a temporary directory.
- **Names are verbatim:** 33 names were spot-checked against the installed TC sheets with the tools/story/build_msq.py reader (ENpcResident Singular, Quest Name, Item Column0), and all match.
  - Quests: 69415 拂曉的使命 and 66993 先鋒組織.
  - Items: 5825 亞拉戈銀幣, 6237 禦敵英雄耳墜, 6238 制敵英雄耳墜, 6239 精準英雄耳墜.
  - NPCs, each id/name pair as it appears in the patch:
    - 1007724 敏菲利亞, 1008597 桑克瑞德, 1008595 雅・修朵拉, 1002058 弗弗魯帕, 1009021 阿爾菲諾
    - 1009128-1009132 阿爾菲諾, 1009133 里奧爾, 1003282 雷納, 1000915 卡爾瓦蘭, 1000918 羅絲溫, 1001000 赫・納恩薩
    - 1009138 勞倫修斯, 1009139 阿麗亞娜, 1000248 賽因古蕾德, 1006263 于爾桑代爾, 1009140 伊西多爾
    - 1009135 威爾雷德, 1009136 奧爾森, 1001679 辛特戈特, 1001657 蘭德伯特, 1001691 耶蘿・姆恩
    - From the 66996 proposal: 1009142 威爾雷德, 1009147 尤尤哈塞, 1009148 伊爾伯德
- **Values cited:** each claim in STATUS is labelled MEASURED, INFERRED or OPEN.
  - The patch split (2.1/2.2/2.3) is labelled INFERRED from consolegameswiki and cross-checked against the local issuers.
  - The 66993 remap rests on speaker keys and the actor define order, and the 12 romanisation-only joins are labelled INFERRED.
  - I found no invented values.
- **Tests assert something:** test_check.py has 17 plain-assert cases, including 12 negative mutations, plus a post-merge equality check and a check that nothing reads the folder.
- **STATUS is honest about what ran:** it states that nothing was played in the client and that no game, server or suites were run. It labels the .NET probe as an engineering result only.

## Not verified by this review

- I did not re-run check.py or test_check.py. The scratch-apply attempt was blocked by the permission system.

## Notes for the integrator (not blockers)

1. `scenes/66993.json` is a **replacement** of `quests/scenes/66993.json`.
   - Regenerating playable.json from definitions-e25d drops the merge.
   - The `speaker-pair` rank 0 and `mappedForPlay: false` will appear in weak-mapping lists.
2. Both quests need `OF_SCENES_NEW=1` to play.
3. Neither quest is reachable without test grants: `questgrant 66728`, `69414` or `66992`.
4. Several things remain OPEN and need client evidence:
   - Cutscenes 460 (69415 scene 6) and 538 (66993 scene 36) are not played.
   - The scene 7 fade-in after the skipped fade-out is unexamined.
   - 69415 has no window for its choice reward.
5. After merging, rerun `check.py --merged` and `test_check.py`.

## Verdict

**integrate.** Apply the merge steps in register.json `merge` and treat the OPEN client items above as live questions.
