Review of duty-3.patch (read-only, 2026-12-12, HEAD f61df076)

Verdict: integrate-after-fix (minor).

- Applies: `git apply --check` passes from the repo root. All 7 files are new: `data/original-client/duties/e27-3/cfc-{59,60,61,79,84}.json`, `tools/duty_audit/check_e27_3_duties.py` and `tests/Duty3E27/test_e27_3.py`.
- Inert: every file has registered=false, clear.finalDeathBinding=null and clear.trigger="OPEN", and the checker enforces all three. Nothing reads `duties/e27-3/`. DutyHost and ClientDuties go through `duties/index.json`. The only globs under duties/ are on `result-contracts/` and are non-recursive. A grep of src/, tools/, tests/ and work/original-client-run/*.py found no recursive enumeration of duties/. This closes STATUS.md open item 4.
- Names: an independent spot-check read the installed TC sheets directly. Results: 27/27 BNpcName pairs verbatim (bosses 2994 濕婆, 1185 伊弗利特, 1801 泰坦, 1644 迦樓羅 and 3287 那布里亞勒斯, plus same-text rows and observed adds). Also 5/5 duty names against ContentFinderCondition Column0, 5/5 unlock quests (65620 冷若霜雪的冰神濕婆, 65899 艾奧傑亞的支柱 x3, 65905 迎戰尊嚴王) and 5/5 previous quests against Quest Column0.
- Values: the checker re-reads base, ModelChara, rank and model path. Sequences for 79 and 84 match result-contracts, and 59, 60 and 61 stay empty (OPEN). Nothing looked invented.
- Tests: there are 3 unittest cases plus `--selftest`, which runs 6 negative controls.
- Cross-lane: c5-hw-duties (CFC 60 -> quest 67881 step 8) and c5-sb-duties (CFC 59 -> quest 68025) record crossExpansionCredit on these CFCs. That is compatible with our empty sequences, but a future result registry keyed by CFC alone cannot hold both (WAVE5 "CFC 60 撞鍵").

Fixes applied in FINAL:
1. TABLES can be overridden with $E27_EXD. The default is the install path.
2. The checker now also tests the duty tcName and the unlock and previous quest names against the sheets, adding a 7th negative control. The test expects 7.
