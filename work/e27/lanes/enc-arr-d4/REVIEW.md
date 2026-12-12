# REVIEW: enc-arr-d4 (read-only review, 2026-12-13)

Verdict: integrate (minor notes only)

- Applies: `git apply --check` rc 0 at HEAD; sha256 matches READY.md (b179603d...d9eee); 13 files, all new (data/original-client/encounters/e28-arr-d4/*.json, tools/e28/build_enc_arr_d4.py, check_enc_arr_d4.py, tests/E28EncArrD4/test_enc_arr_d4.py). No product code touched.
- Inert/default-off: nothing reads the new folder; HOOKS.md lists the optional gated hooks (env switch not yet existing). Files carry registered:false, enabled:false, clear.trigger OPEN.
- Paths/network: no user-profile paths. Builder/checker reference the read-only TC install `D:/Download/FINAL FANTASY XIV TC/...` (input only, same convention as other tools). No socket/urllib/requests/subprocess in the code; URLs are only sourceUrl strings (github BossMod/cactbot, garlandtools, consolegameswiki), never fetched.
- Names: 10+ bnpcNameId/tcName pairs re-read from the installed BNpcName sheet and matched verbatim (11285 蓋烏斯的幻影, 1185 伊弗利特, 1801 泰坦, 1644 迦樓羅, 114 冰元精, 1186, 1645-1649 ...). 109 distinct pairs in the patch; checker re-reads them as well.
- Web values: BossMod/cactbot rows carry commit+line URLs and INFERRED labels; Livia 18% / Gaius 5% thresholds labelled web-sourced-to-verify (consolegameswiki, read once); HP left OPEN, 349333 for CFC 60 labelled INFERRED. Nothing invented. Fallback rotation labelled 改編.
- Tests: 6 unittest tests plus selftest with 16 negative controls; they assert boss-only casters, no enrage in rotation, OPEN triggers, TC name equality. Real assertions.
- STATUS honest: scope mapping stated as INFERRED, engineering-only, nothing seen in the client, OPEN items listed.
- Notes: (1) the "帝國南方堡外圍激戰" label is not covered (owned by enc-arr-qb); (2) consider dropping the two consolegameswiki thresholds if that site is unacceptable; (3) HOOKS item 1 duplicates blk-duty-bosses, apply once.
