# READY: blk-qb-enemies

Verdict: READY to apply as data. These are data-level bindings, not client-verified ones.

Read this first:
- A `bound` row means three things agree: the TC Level placement, an independent observation of the same base and NameId in that battle territory (AkuTrack, REF-observation, international client), and non-empty TC BNpcName text. 979 bound enemy rows also have the Sapphire 3.3 candidate agreeing. For 255 bound enemy rows AkuTrack is the only name source: 247 have no Sapphire candidate and 8 are QB78, where Sapphire differs.
- `nameplateCheck` is OPEN in every row. The existing gate (`statusRule` in `instance-bindings.json` and spec section 5) defines bound as placement evidence AND a client nameplate check. The integrator decides whether the instance host accepts this lane's `bound` as is, or keeps the `names=candidate` token until the client check (L-5) is done.

Apply:
- `git apply work/e27/lanes/blk-qb-enemies/blk-qb-enemies.patch` (new files only; `--check` rc 0 at 990d16b7).
- Then run `work/original-client-study/venv/Scripts/python.exe -I -B -X utf8 tools/quest-battles/blk_qb_enemies/check_blk_qb_enemies.py --selftest`. Add `--rescan` to re-verify the observations against the gz; it takes about 2 minutes.

What it unblocks:
- Enemy names for QB37, QB18, QB15 and QB29. The 30 vs 750 conflict is resolved to 30 泥土魔像, with 750 kept as the script talk name.
- 90 of 98 battles have every non-helper enemy bound: 1234 of 1331 enemies and 167 of 174 BNpc allies.
- To consume it, overlay rows keyed by `(questBattleId, levelRow, param)` into the `work/e26/tools/build_qb_bindings.py` output and into the qb-1..qb-4 registers. `(qb, levelRow)` alone is not unique (QB30, QB94).
- Copy `bnpcNameId`, `name`, `matchLevel`, `nameplateCheck`, `evidenceTier` and `evidencePaths`.
- Set the generator's `status` to `bound` only if the integrator accepts data-level binding. Otherwise keep it `candidate`, so the host gate does not open silently.
- Skip `helperLike` rows in kill-wave counts.

Still open:
- QB22 (2 rows), QB57 (1), QB58 (1), QB90-92 (8 candidates).
- The QB87/88 arena (368/369, INFERRED) and QB53 params.
- Levels, waves and actions.
- The client nameplate check.

See STATUS.md.
