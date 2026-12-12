# REVIEW enc-arr-d2 (2026-12-13) - verdict: integrate
- git apply --check OK; 7 new files only (4 enc-N.json, index.json, tools/e28/check_enc_arr_d2.py, tests/E28EncArrD2/test_enc_arr_d2.py); no existing file touched.
- Inert: registered:false / enabled:false in every data file; checker flags non-inert; nothing reads encounters/e28-arr-d2 (HOOKS.md).
- No network code, no user-home paths. Only absolute path is the default of E27_EXD (read-only TC install exd folder, env-overridable): minor, same as sibling tools.
- Names: all 54 distinct bnpcName/tcName pairs in the patch matched BNpcName column 0 verbatim (0 mismatches; first 10 e.g. 442 豹尾花, 441 守衛鞭, 444 霸星蛛蠍, 92 心火蛛蠍).
- Labels: MEASURED-static / INFERRED / web-sourced / OPEN are separated in STATUS; HP etc. left OPEN, not invented; Gamer Escape 403 disclosed.
- Tests assert (clean run returncode 0, selftest negative controls must not print MISSED). I did not run them (read-only rules); they need local TC data.
- STATUS honest: engineering-only, no client evidence, .NET/check_enemy_names not run. Note: check_enemy_names.py should be run after integration.
