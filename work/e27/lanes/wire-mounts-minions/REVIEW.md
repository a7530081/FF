# REVIEW: wire-mounts-minions (read-only review, 2026-12-12)

Verdict: **integrate** (default-off; register HOOKS.md H1, H2, F1 and F2, and add OF_E27_MOUNTS_MINIONS to the unset list in run-suites.sh as HOOKS.md says).

## Checks done (review only; no suites, client, front or server were run)
- `git apply --check work/e27/lanes/wire-mounts-minions/wire-mounts-minions.patch` on the real tree: OK. 5 files, all `new file` (/dev/null): src/Reimagined.OriginalFront/E27/E27MountsMinions{Host,Checks}.cs and work/original-client-run/e27_mounts_minions_{front,replay_test,hook_test}.py. These match register.json. Nothing existing is modified. The lane folder is untracked and only holds the lane deliverables.
- Inert: Host.Wrap returns `handle(m)` unless OF_E27_MOUNTS_MINIONS=1 and op is water/dismount. The front `water_result_steps` returns [] when the switch is off. Nothing calls the new code until the hooks are added. Each hook anchor occurs exactly once in the current working tree: Program.cs `if (travelHost.Handle(m) is { } travelAnswer)` and `TrialMoveChecks.Run(a, dir, Check);`, and bridge_front.py `try:   # E17 flight / dive / pillion` and `        if op == 'water' and meta.get('dive') is not None and ffl is not None:`. The F2 names exist (`_travel_actor_ids`, `_tsteps`, `ffl.on`, `pillion_seats`).
- The APIs used exist: RunService.Alight (RunService.Travel.cs:310), Water "swim" clears Passengers only (:343), Dismount released = passengers only (:272). travel_flow.alight_steps / CT_BEGIN_SWIMMING, flight_front.pillion_alight and store_flow.minion_steps also exist. TravelHost.Result is an anonymous object with lowercase names, so the SerializeToNode keys match, and Emit(object) accepts a JsonObject.
- No absolute user paths and no private data. No sockets, subprocesses or network. The hook test stubs Conn/Link. The harness csproj uses a relative Root.
- Names were spot-checked against the installed TC sheets (named_tables/exd, read with tools/original-client/travel/_sheets.py named=False, which writes nothing). 17/17 verbatim:
  - Mount 1 專屬陸行鳥, 4 古卜, 5 遺產陸行鳥, 6 魔導裝甲, 34 大陸行鳥, 41 典禮陸行鳥, 52 紅大陸行鳥, 83 天陽馬阿斯特洛珀, 84 胖莫古利, 151 雷格里亞TYPE-G
  - Companion 1 微炸彈, 2 自走人偶001號, 3 巧兒陸行鳥, 4 凱特西娃娃, 5 凶惡巨獸寶寶, 6 碧海人偶003號
  - PlaceName 西薩納蘭 (territory 140)

  Mount rows 0, 2, 3 and 7 have no name in the sheet and are also nameless in mounts.json, so they are not mismatches.
- Nothing is invented. CT 608 is labelled REFERENCE/OPEN. Releasing own-mount members is labelled an implementation choice, AC 930 from an NPC is labelled UNMEASURED (U-P2), and the rider gets nothing. That matches the evidence.
- The tests assert concrete behaviour:
  - off is byte-identical to TravelHost.Handle
  - released lists and cleared sets
  - flying refusal kept
  - dismount on/off difference
  - pass-through of other ops
  - front AC 930 sources and payloads
  - pillion seat freed
  - minion path never touched

  The harness returns non-zero on any failure or when zero checks ran.
- STATUS.md is honest. Everything is labelled ENGINEERING CHECK ONLY, the Bridge self-test is listed as not run, and 6 items are OPEN with live steps. The lane's run results (13/13, 8, 6/6, 28/28) were not re-run in this review.

## Notes (not blocking)
1. Wrap calls Alight before Water, so a crash or exception in between can leave members released while the rider is still mounted (STATUS OPEN 3). If handle() returns null after the alights, the release is not reported to the front.
2. harness/ is not part of the patch and is only needed to run the checks outside the Bridge. After H2 the Bridge self-test covers them.
3. This overlaps with the Codex mounts.patch (Water overload). The integrator should pick one and not apply both.
