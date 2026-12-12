# Review: open-glamour
Verdict: integrate-after-fix (optional, minor).
- git apply --check OK; 4 new files only under data/original-client/e27-open-glamour/; register.json inert (all offer:false, defaultOn:false); no network/process code.
- 19 TC names spot-checked against data/story and npcs (all present verbatim).
- Fix: build_glamour_dossier.py:81 hardcodes a D:/Download/FINAL FANTASY XIV TC default path; make TC_EXD env or repo config required (or share the project constant).
- Checker asserts joins and closed register; STATUS honest (no .NET/game run). Did not run the checker myself.
