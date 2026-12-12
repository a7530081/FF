# Review doh-WVR
Verdict: integrate-after-fix
- git apply --check passes; 20 new files only (data/.../e27-doh-WVR, tests/e27-doh-WVR, tools/e27-doh-WVR); inert (nothing reads folder), no network/process code.
- 15 names spot-checked present verbatim in local data (npcs/131, items.json, WVR.json, shops, cutscene 285).
- Held quests honest (hand-over-inventory-item not served); STATUS states nothing was run; tests assert negative cases (not re-run here).
- Fix: tools/e27-doh-WVR/build_defs.py hardcodes TC = D:/Download/FINAL FANTASY XIV TC (install path, not user private); make it an --tc argument/env default. Minor.
- Not verified by me: 21/21 tests and byte-identical regeneration (suites not run per instructions).
