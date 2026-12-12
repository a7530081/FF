# Review: open-dye
Verdict: integrate (optional nit below).
- git apply --check OK; 4 new files only under data/original-client/e27-open-dye/; inert (register.json inert:true, nothing in src/ reads it).
- No network/process code. Only absolute path: build_dye_table.py:7 default TC_EXD "D:/Download/FINAL FANTASY XIV TC/..." (env TC_EXD overrides; builder-only, not read at runtime). Nit: acceptable per repo convention for tools; no private data.
- Re-ran check_open_dye.py with REPO_ROOT: OK 19 checks. Asserts are real (ids, counts, item names/categories vs items.json, quest 66235 facts, absence from definitions).
- Spot-check 14 stain rows' dye item names vs data/original-client/items/items.json: all match (松節油, 羅蘭莓染劑, 樹皮棕染劑, 沙漠黃染劑, 龍騎藍染劑, 霓虹綠染劑...), plus 柳橙汁 4745, 玫瑰粉/骸骨白/寒冰藍染劑 5735/5762/5788. Stain row name 陸行鳥黃 vs item 沙漠黃染劑 differs (Stain sheet vs Item sheet; plausible, not a defect).
- STATUS.md honest: labels INFERRED (link 14), lists not-run items and live-only questions; claims match what ran.
