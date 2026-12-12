# x-dt-2 FINAL (2026-12-12): Dawntrail main story slice 2 of 3, positions 43-84 (70438 為守護笑容而戰 .. 70479 以手撫痛)

## Verdict
ready-data-only

This lane is inert data plus a builder and a checker. It registers 0 quests and all 42 stay OPEN. No game, client or server was involved. The lane had no REVIEW.md, so I wrote ../REVIEW.md in this pass.

## Codex version
None. work/codex/takeover2 has no x-dt-2 folder. Codex's work/codex/dt-base is a clue only (`orderCheck.equalsCodexMainJson` = true), never a value.

## Files the patch adds
FINAL/x-dt-2-e27-definitions.patch: 17 new files, 0 deletions, sha256 d06b2ec8...37b80. All are under data/original-client/quests/e27-x-dt-2/:
- register.json (a copy is in FINAL/register.json)
- inventory.json
- 11 drafts: 70440, 70441, 70446, 70447, 70453, 70454, 70464, 70468, 70471, 70473, 70477 (.json)
- inventory.md, territories.md
- build_xdt2.py, check_xdt2.py

Changes from ../x-dt-2-e27-definitions.patch:
- Data regenerated with the builder against the current tree. The output is identical except `head` (31931bf2 -> 4dbd7f33, the build commit).
- The two build_xdt2.py docstring fixes from REVIEW.md: no absolute path, and the clue folder is named dt-base, not sb-base.

## Hooks the integrator must add
None. The lane has no switch and no hook.
- Optional: register `python -I -B -X utf8 data/original-client/quests/e27-x-dt-2/check_xdt2.py --selftest` in the quest suite. The env vars XDT2_ROOT / XDT2_DIR are needed only outside the repo.
- tools/suite/map.json already maps the `data/original-client/quests/` prefix.

## Switch name
None.

## Playable after integration: 0
The 11 drafts are not loadable. All 42 quests touch 14 territories that have no NPC data: 1170, 1171, 1185, 1186, 1189, 1190, 1191, 1194, 1198, 1207, 1211, 1212, 1213, 1219.

What each still needs:
- **Territory NPC data and serving.** Once it exists, 70441 雙血教 (1189), 70446 新的黎明 (1185) and 70464 理王斯菲茵 (1191) pass the rule by data alone (`onlyTerritoryBlocked`). They still need a live scene-dispatch check.
- **Area/arrival targets.** The register's `onlyAreaBlocked` group, 10 quests (70443, 70448, 70458, 70459, 70460, 70463, 70469, 70470, 70476, 70479), needs one live arrival measurement, for example 70448 step 2 PopRange.
- **Scene dispatch** for 27 complete=false quests and 10 inferred-order quests. Measure by talking through each one and recording the scene ids.
- **Closed capabilities:**
  - eobj-interact: 31 quests
  - event-enemies: 5 quests (no BNpcName bindings)
  - quest battles: QB 5070 (70438), 5069 (70444), 5075 (70478)
  - instance duties: CFC 829 神聖禁地深空天坑 (70445) and CFC 831 前哨基地先鋒營 (IC 97, t1198, 70462)
  - emote: 1 quest
- **Hand-over carrier** for 70473 (M2 carrier; TradeMulti has no row for it).
- **Level ramp** 94 -> 99 (Lv99 start not verified).

## Checks run
- `git apply --check --whitespace=error FINAL/x-dt-2-e27-definitions.patch` from the repo root: OK. Re-checked at the final HEAD; see below.
- Real apply into a scratch `git archive HEAD` tree: OK.
- `check_xdt2.py --selftest` on the applied copy (XDT2_ROOT=D:/Download/remake, XDT2_DIR=applied folder): `0 failures, 8 selftests caught`. Without --selftest: `0 failures`.
- An independent spot check of 27 values against the TC sheets via local_excel.py, all verbatim (list in ../REVIEW.md).
- Patch label: 7.0 for all 42 (catalogue/msq.json, T_VER700_02_23 .. T_VER700_04_12). MEASURED.
- Not run: .NET, run-suites, tools/suite, the front, the client, any server.

## Conflicts with other lanes defining the same ids (register.json scan)
- **c5-dt-duties.** It has duty and QB records for 70438, 70444, 70445, 70462 and 70478 (CFC 829, QB 5069, 5070, 5075). This is complementary: x-dt-2 only inventories these quests and drafts none of them. Duty facts come from c5-dt-duties.
- **c5-dt-currents.** It names 70445 and 70461 with owner "x-dt-2 (held, no definition file)". That is consistent.
- **x-dt-3.** It cites 70479 only as `previousSliceLast`, so it does not redefine it.
- **c5-shb-optional / x-sb-4.** They mention 829 only as TerritoryType 829 艾奧傑亞同盟軍大本營, not CFC 829, so there is no conflict.

**Final re-check (part of the checks run).**
At HEAD 1e7f4146 (HEAD moved during this pass: 26eea7f6 -> 54c880c4 -> 4dbd7f33 -> 1e7f4146), `git apply --check --whitespace=error` passes for this FINAL patch from the repo root. `git diff 26eea7f6 1e7f4146` shows no change under src/Reimagined.OriginalFront, src/Reimagined.Runs, the hooked or imported front files (event_flow, bridge_front, travel_flow, travel_packets, event_packets), or the data/tools inputs (data/original-client/{travel,items,quests,npcs,duties}, data/story, data/territories, tools/story). The scratch runs above therefore hold at that HEAD.
