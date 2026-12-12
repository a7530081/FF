# fate-1 review
Verdict: integrate-after-fix (minor).
- `git apply --check` OK. 4 NEW files, all under data/original-client/e27-fate-1/. register.json enabled:false, playable:[] (inert). No network/process code in checker.
- Spot-check vs fate_tc / bnpcname_tc sheets: 15 random FATEs (name, level, Location all equal) + 22 BNpc tcNames, 0 mismatches. STATUS.md honest (0 playable, roles OPEN, inferred vs measured separated).
- Fix 1: check_fate_1.py hard-codes absolute `D:/Download/FINAL FANTASY XIV TC/...` (RAW, optional); make it an env var / skip by default.
- Fix 2 (optional): STATUS.md cites an absolute scratchpad path under C:/Users/a7530081; drop it. Overlap with c5-sys-fates is documented; integrator must pick one source for position.
