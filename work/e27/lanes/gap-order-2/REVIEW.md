# REVIEW gap-order-2 (2026-12-12, read-only on the main tree)

**Verdict: integrate.** One minor fix was applied in FINAL: the checker's TC path can now be overridden.

## Applies cleanly
- `git apply --check` passes from the repo root at HEAD 5e744f74, for both the lane patch and FINAL.

## New files only
- The patch adds 5 new files, all under `data/original-client/quests/e27-gap-order-2/`.

## Inert, default-off
- Nothing reads that folder:
  - the C# loaders open named files under `data/original-client/quests`;
  - `JobEngine.Checks` recurses only into `data/jobs`;
  - no `tools/` glob recurses into `quests/`.
- The register sets `playableJsonChange` to false.
- The scene files are copies that the integrator would have to place by hand.

## No drift against HEAD
- I compared `scenes/65637.json` and `scenes/66337.json` with the current `data/original-client/quests/scenes/<id>.json`, both normalised with sorted keys. Only the e27 pin fields differ (`confidence`, `basis`, `e27GapOrder2*`), plus the recomputed `readiness`.
- The checker enforces this too: interaction equality outside the allowed keys, and top-level equality.

## Names are verbatim
I spot-checked 15 entries independently with `tools/job_audit/local_excel.py` against the installed TC exd, not through the lane checker. All 15 match:

| sheet | entries checked |
|---|---|
| Quest | 65589 第四分隊的危機, 65637 如何加入雙劍士行會, 66337 達爾坦庫爾家的悲劇, 66392 口哨隨風, 69419 手握武器的人們 |
| ENpcResident | 1009112 阿麗亞娜, 1010252 黑市商人, 1004224 負傷的劍術士, 1002300 生氣的商人, 1006263 于爾桑代爾, 1007716 彌彌德亞, 1009944 隆沃爾德 |
| EObjName | 2004928 東方木人, 2002083 指定地點, 2001999 莊園大門 |

## Nothing invented
- The pins re-derive from the decoded script: the checker calls `build_gap_order_2.solve` on today's repo map.
- 65637 SOLE: the script has one scene and the map has one interaction.
- 66337 NAMEORD: speaker key URSANDEL resolves to 于爾桑代爾 by elimination.

## Tests assert something
- The checker passes on the applied FINAL tree: "2 scene file(s), 29 register entries, 0 error(s)".
- I ran a mutation test with one actor name changed in the scene file and one quest name changed in the register. It gave 7 errors and a non-zero exit.
- With a bad `--tables` path the checker fails loudly. It does not skip silently.

## Notes for the integrator (not blocking)
1. **66337 seq 4 is labelled `order-exact` on INFERRED evidence.** The NAMEORD rule rests on elimination with 0 confident anchors. Its out-of-sample record is 214 agree and 1 disagree (66057 希德). The quest stays closed because step 1 is still order-dp and it needs eobj-interact and instance-duty. Even so, if a later gate rule treats `order-exact` as measured, keep the `e27GapOrder2.label = INFERRED` visible.
2. **65637 is already in `playable.json`.** It needs only guild-join, which the front serves. The SOLE pin confirms the existing head scene 0; it does not make a new quest playable.
3. **The checker needs two local inputs.** It reads `state/test-work/story-schemas/...Quest.yml` and the TC install, both read-only. The builder also reads the untracked `work/quest-data/cache/records.json`. The checker does not.
4. **The NOOP candidate sets are not applied.** That is correct: they record that the scene choice is immaterial, not which scene is the head.
5. **The "small issue" from the WAVE3 summary, whose text was cut off.** The likeliest candidate is STATUS's own caveat: the shared scratchpad helper names may have overwritten another lane's files. That affects only scratch, not this patch.
