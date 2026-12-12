# READY: gap-order-3 (2026-12-12, HEAD 875044fd)

## Verdict
**ready-data-only.** Inert evidence data; it makes no quest playable. 0 quests resolved in the lane's own words.

## Codex version
**None.** `work/codex/takeover2/gap-order-3/` does not exist. Ours is used unchanged. `REVIEW.md` (existing, verdict integrate) was re-checked, see Checks.

## Files the patch adds (9, nothing edited)
All under `data/original-client/quests/e27-gap-order-3/`: `register.json`, `65887.json`, `65951.json`, `66050.json`, `66572.json`, `66992.json`, `67255.json`, `build_gap_order_3.py`, `check_gap_order_3.py`.
`FINAL/gap-order-3.patch` is REGENERATED from the applied scratch tree (the original `gap-order-3.patch` is kept beside it). Only change: `check_gap_order_3.py` compares the builder output newline-insensitively (the original gave 7 byte-for-byte errors when files were written as CRLF). `git apply --check` passes at HEAD 875044fd.

## Fixes applied
One fix applied: the CRLF-sensitive rebuild comparison in `check_gap_order_3.py` (see Line endings). Otherwise none needed (REVIEW.md: integrate; its nits were a hard-coded install path in the builder, which is a project path, and the 65887 conflict that needs a live check). Both are recorded, not changed.

## Hooks the integrator must add
None to merge (see `FINAL/HOOKS.md`): H1 map labels `speaker-pair` / `interval` to rank 1 if pins are ever merged (unknown labels rank 0 in `scene_flow.py`), H2 67255 is owned by this lane (gap-cap-4 defers to it), H3 do not change a scene number for 65887 before the live check.

## Switch
None. No loader reads `e27-gap-order-3`; every file has `enabled/registered/live = false`.

## Quests / duties / items made playable
**0.** 18 quests analysed, 11 covered by other lanes, 6 definition files (65887 65951 66050 66572 66992 67255), all closed.
Capability or measurement each still needs:
- 66050: instance-duty; one live pass (talk 布盧瓦西朗 at seq 1 expect scene 2, seq 2 expect 3, duty entry cutscene 4).
- 66572: **retired version, out-of-scope, never offered** (WAVE3-SUMMARY point 4: issuer 1034221 has no name or placement; successor 70057; `arr-quest-status-v2.json` state out-of-scope). Its file here is evidence only; do not register it.
- 65951: event enemies / eobj (trial-only); 65887: step 3 no scene mapping, quest battle 41, conflict on scene 4; 66992: step 2 no scene mapping, quest battle; 67255: K2 event enemies.
- Others in the slice stay OPEN (see register.json liveMeasurement).

## Checks I ran (scratch repo outside the tree, core.autocrlf=false, venv python -I -B -X utf8)
- `git apply --check` from repo root at HEAD 875044fd: OK. Real apply in scratch: OK (9 files).
- `check_gap_order_3.py --root D:/Download/remake --selftest` on the FINAL patch applied in scratch under autocrlf=true AND false: 6 definition files, 18 quests, 0 errors in both; self-test tampered scene -> 3 errors, tampered actor -> 4 errors; slice 173 -> 29 recomputed.
- My own sheet check: every enpcBaseId / eobj id with a name in all files of this lane (34 unique refs) equals ENpcResident / EObjName Column0 of the TC sheets: 0 mismatches. Scene content spot checks (66050 scenes 2, 3 talk and 4 cutscene) match the claims.
- Cross-lane: ids defined elsewhere: 66572 gap-data-1, 66992 gap-data-4, 67255 gap-cap-4 (deferred to this lane), 65887 appears in gap-data-3 register. gap-data lanes are the primary definitions; this lane's pins equal the existing head scenes and change no number.

## Conflicts with other lanes defining the same ids
- One owner per id (from `arr-quest-status-v2.json` definitionLane and the sibling FINAL registers read just before handback): 66572 gap-data-1 (out-of-scope, nobody registers it); 66992 definition gap-data-4 (this lane is order evidence only, compare rows 13 and 21); 67255 this lane (gap-cap-4 FINAL register defers it here); 65887 this lane per v2 (state missing-data; gap-data-3 and gap-cap-4 FINAL registers also list it, check them before registering).
- 67255: only this lane ships the definition (gap-cap-4 deferred it).
- 65887: gap-data-3 register lists it; conflict finding here is unconfirmed.

## Line endings (checked)
The repo has `core.autocrlf=true`, no `.gitattributes`, and existing data files are committed as CRLF (`git ls-files --eol`: i/crlf w/crlf). Applying the patch under autocrlf=true writes CRLF files. FINAL checkers were made newline-insensitive where they compare against the builder output; I applied the FINAL patch in a scratch repo with autocrlf=true and with false and ran the checker(s) in both: same result (see Checks).
