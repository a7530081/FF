# Review duty2x-a (read-only)
Verdict: integrate-after-fix (minor).
- git apply --check OK; 12 NEW files, all under data/original-client/duties/e27-2x-a/; none registered in duties/index.json, all enabled:false, finalDeathBinding null, clearSequence [] (inert).
- No network/process code; no user-home paths (0 hits). Checker hardcodes TABLES = D:/Download/FINAL FANTASY XIV TC/... (install path, read-only; same convention as repo tools).
- Spot-checked 14 BNpcName ids against sheet: 2265 賽蓮, 2289 復仇者 烏拉諾斯, 2346 哈利卡納蘇斯, 2547 6號哥布林坦克, 2564 迪亞布羅斯, 2860 雄壯的阿維爾, 2904 克拉肯, 2774 吉魯維伽諾斯, 2602, 2917, 1197, 1417, 5633 all verbatim; IC Column38 (17,18,19,20,22 = names; 21=1197; 23-25=0) and text rows 4604/4802/5002/5402/6005 match; 12 tcNames match.
- Checker asserts real comparisons; 34 assert/test lines incl. negative mutations. STATUS.md honest (INFERRED/OPEN labelled; held 21/23/25).
Fixes: (1) checker TABLES path should be overridable (env/arg) rather than only hardcoded; (2) mark 20/24 candidates clearly "candidate" in register.json (already so) and keep patch split as INFERRED when integrating; (3) rerun checker + tests after integration (not run in this review).
