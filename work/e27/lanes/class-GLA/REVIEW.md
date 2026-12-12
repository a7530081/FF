# Review class-GLA-01-blockers-checker.patch

Verdict: integrate-after-fix.

- Applies cleanly (git apply --check). Adds only 4 new files (blockers.json, register.json, tools/e27/class_gla.py, test_class_gla.py). The lane is inert: register is empty and nothing imports it. The patch has no network or process code.
- Names spot-checked: 13 names (quests 粉碎戰斧的劍風, 蠢動的黑暗, 納爾札爾雙劍; enemies 粗野的斧術士, 疾風怒濤, 蜥蜴人破壞者, 鉗蠍幫貞潔術士, 黑影之民傭兵; items and NPCs 特製治療劑, 蠍紋戒指, 運輸商品, 害怕的商人, 毒藥交易帳單). All were found in project data/original-client files. I did not re-read the TC sheets myself. The checker reads them independently.
- Tests assert via check(); I counted 48 assertion sites. Inert by design, and STATUS.md is candid about what was run (engineering checks only, not run in a client). I did not re-run the suite.
- Fix 1: class_gla.py line ~2004 hardcodes EXD0 = 'D:/Download/FINAL FANTASY XIV TC/...'. Replace it with an env var or a CLI-only argument (the --exd flag already exists). It is a user-specific absolute path.
- Fix 2 (minor): 11 EObjs with no placement and 3 unbound 65801 enemy names are reported as OPEN. Fine as honest gaps, but keep register.json empty until they are resolved.
