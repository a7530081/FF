# REVIEW kit-BRD (read-only review)

Verdict: INTEGRATE (after the lane-ordering conditions below; no content fix required)

- Applies: `git apply --check 01-kit-brd.patch` rc=0. All 10 diffs are `new file mode`; no edits or deletions of existing files. Existing-file changes are only the 8 one-line hooks (HOOKS.md / hooks/apply_hooks.py, `hooks/` does not exist yet, no clash).
- Inert: kit data lives in data/jobs/e28-kits/BRD and is merged only by BardKitE28.Merge/Finish (H7/H8); BardGauges.cs methods are unreferenced until H2-H6. Check project fails fast with a clear message if hooks are missing.
- No absolute user paths in the patch (grep for drive letters and /Users: none).
- Spot-check vs data/jobs/generated/brd/actions.json (12 of 15): ids, 繁中 names, unlock levels, recasts all match: 伶牙俐齒 3560 Lv56; 烈毒咬箭 7406 / 狂風蝕箭 7407 Lv64; 輝煌箭 7409 Lv70; 影噬箭 16494 Lv72; 爆裂射擊 16495 Lv76; 絕峰箭 16496 Lv80; 百首龍牙箭 25783 Lv82; 爆破箭 25784 Lv86; 光明神的最終樂章 25785 Lv90 110 s; 碎心箭 36975 Lv92 15 s; 共鳴箭 36976 Lv96; 返場餘音 36977 Lv100; 行吟 7405 Lv62 120 s; 大地神的抒情戀歌 7408 Lv66 120 s. Potencies in the abilities file (100/150/100/260/200/200/100 base/600/140/180/640/600) agree with the potencies STATUS cites as sheet-measured and with known game values. Not re-verified: every per-level table row and the 28 spec brackets (large generated files).
- Labelling: STATUS separates MEASURED / INFERRED / OPEN; web used only for identification and rotation order, labelled. Invented items are declared INFERRED (coda duration 120 s, linear Apex Arrow between gauge steps) and OPEN items left unset (poison status ids, Army's Paeon, 後躍射擊).
- Tests: tests/Reimagined.BrdKit.Checks reads the sheets independently and asserts owned-only actions, unlock level/quest, GCD spacing, recasts, gauge bounds, determinism, Blast/Resonant/Encore preconditions, potency tables. checks-output.txt: 204 PASS, 0 FAIL. Engineering checks only, honestly stated.
- STATUS honesty: good (rules-engine gaps and no client evidence disclosed). Nit: one duplicated sentence in the "rerun after adding" line; opener info lines in checks-output.txt are mojibake (console encoding), harmless.

Conditions for integration
1. Conflicts with lane rotation-ARC (BRD overlay, H1/H3 activation decision): take this lane for BRD, drop the overlay.
2. Shared ARC abilities are patched in memory (barrage, straight_shot, wide_volley): rerun ARC checks; BRD JobSim goldens will change.
3. Hook anchors in GameplayKeys.cs, Casting.cs, Kit.cs, BardSong.cs, JobData.cs overlap other lanes: run apply_hooks.py last.
4. Not run by the reviewer (read-only rule): build, suite, hook application.
