# Review: lane msq2x-24-25 (read-only review, 2026-12-12)

Verdict: **integrate** (the nits below are optional and do not block it)

## Checks done

- `git apply --check` of 0001-e27-msq2x-24-25.patch at HEAD 70a50a6 passed. STATUS cites b0fb1bd, so the patch still applies after HEAD moved.
- Scope: 6 new files only. They sit under data/original-client/quests/e27-msq2x-24-25/ and tools/quest_e27_msq2x_24_25/. No existing file is modified, and none of these paths exist yet.
- Inert: no .cs or .py file under src/, work/original-client-run/ or tools/ names the folder or the tool package. The lane's own test `test_nothing_reads_the_folder` checks the same thing. There are no switches.
- Network and processes: no socket, http or urllib code. `subprocess` appears twice:
  - the checker runs `git cat-file -e`, which is a read-only git query;
  - the test runs the lane builder through `sys.executable -I` into a temporary output folder.
  Both are local and acceptable.
- Paths and private data: the patch contains no user-profile path. The checker has the default `INSTALL_EXD = D:/Download/FINAL FANTASY XIV TC/素材提取/named_tables/exd`. That is the read-only install folder, and other repo tools use the same path (tools/story/build_enemy_bindings.py:29), so this is not private data.
- Names checked independently against the installed TC sheets, using tools/story/_msq_schema.py with my own script (not the lane checker):
  - Quest Name and Id: all 42 inventory rows (stations 180-221) match verbatim, with 0 mismatches.
  - ENpcResident Singular: 敏菲利亞 1008969, 勞班 1008700, 阿爾菲諾 1010078 and 伊爾伯德 1009959 match. 1009960 has an empty Singular, which fits the lane removing it from serving.
  - Item names: 宵光手鎧 7296, 星光護臂 7306, 暮光手甲 7312 and 亞拉戈銀幣 5825 match.
- Values: Quest 65588 has GilReward 901, ExpFactor 20, ClassJobLevel[0] 50 and PreviousQuest[0] 66996 (join 1). These match the definition. The scene-6 remap is cited to the decoded luab event order and the text sheet, and it agrees with the earlier e25c candidate. It is labelled INFERRED, which is honest.
- Tests: 24 cases, about 40 assertions. 17 are mutation tests, and each one asserts its own error string. There is also a builder byte-reproduction test and a front-consumer test. I did not run them, as this review was told not to run suites.
- STATUS.md says plainly that nothing was played in the client. It lists what was not run and labels each claim MEASURED, INFERRED or OPEN.

## Nits (optional)

1. The checker has no `--exd` CLI override. The install path is only a constructor default. Adding a flag would match the reproducibility of other tools.
2. STATUS.md names a scratch path under the user profile. That path is only in STATUS.md, not in the patch, so it is harmless. It is still worth keeping out of committed docs.
3. The integration needs extra steps: append to playable.json and set `order`, replace scenes/65588.json, and update the blocked/index lists. Regenerating from definitions-e25d.json drops this fix, and the lane documents that hazard. The quest stays unreachable without a 66996 test grant, and it is a dead end until 65589 (event-enemies) is served.
