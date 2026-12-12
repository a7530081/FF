# READY: enc-arr-d4

Verdict: ready-data-only (default-off). Engineering checks only; nothing seen in the client.

Patch: `enc-arr-d4.patch`, sha256 b179603de37e5f716e32a6f97a2c1ea9b44954d5cfd3d5bf1083bffa760d9eee, HEAD aea32d93, 13 new files, LF. `git apply --check` passes. After apply: `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/e28/check_enc_arr_d4.py --selftest` (needs the installed TC sheets and the world evidence pack; expect 9 encounters, 0 issues).

Switch: none. `registered:false`, `enabled:false`, `clear.trigger:"OPEN"`, `finalDeathBinding:null` in every file (checker-enforced). Nothing reads the folder until HOOKS.md items are added.

Unblocks: boss lists, credit bases and ability rows (TC names, casts) plus a boss-only 改編 rotation with helper links and OPEN-trigger enrage rows for CFC 15, 16, 27, 32, 59, 60, 61, 77 and 830 (two phase bodies); a cactbot timeline for 60; legacy trash packs for 15 and 16.

Conflicts: no path collision with any lane patch. Meaning overlap: CFC 56/57/58 were removed (enc-arr-d1/d2/d3 own them); HOOKS item 1 equals the blk-duty-bosses edit (do once); CFC 27/32/59/60/61/77 and 830 are covered by no sibling encounter lane (enc-x2-d1/d2 exclude them or name them as other lanes). The credit bases live in the builder's CONFIG; a change in the bindings needs a rebuild.
Open: boss HP, clear trigger, chest pools, helper cast delays, in-client names, CFC 72/79/84.
